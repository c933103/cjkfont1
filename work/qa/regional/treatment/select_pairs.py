"""Make a small working overlay from a frozen, independently measured comparison."""

from pathlib import Path
import csv
import sys
from collections import Counter, defaultdict
from fontTools.ttLib import TTFont
from fontTools import subset

HERE = Path(__file__).resolve().parent


def read(file):
    with file.open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write(file, rows):
    with file.open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def plan(folder):
    families = {
        (r["edition"], r["axis"], r["side"], r["component"], r["contrast"]): r["status"]
        for r in read(folder / "families.tsv")
    }
    selected = []
    for region in ("JP", "KR", "SC", "TC", "HK"):
        tests = {(r["edition"], r["target"]): r for r in read(folder / f"transfer-{region}.tsv")}
        for r in read(folder / f"charts-{region}.tsv"):
            v = tests[r["edition"], r["target"]]
            status = families[r["edition"], r["axis"], r["side"], r["component"], v["comparison"]]
            if status == "conflict" or v["status"] != "repeat":
                continue
            if r["evidence"] != "regional" or r["after"] != "pass":
                continue
            if float(r["new_distance"]) > float(r["old_distance"]):
                continue
            selected.append(
                dict(
                    edition=r["edition"],
                    target=r["target"],
                    component=r["component"],
                    source=r["source"],
                    prior=v["prior"],
                    chosen=v["chosen"],
                    comparison=v["comparison"],
                    peers=v["examples"],
                    whole_control=status,
                )
            )
    return selected


def fingerprint(font, cp):
    name = font.getBestCmap()[cp]
    glyph = font["glyf"][name]
    if glyph.isComposite():
        raise ValueError("Unexpected composite")
    points, ends, flags = glyph.getCoordinates(font["glyf"])
    tuples = font["gvar"].variations[name]
    return (
        tuple(points),
        list(ends),
        [x & 1 for x in flags],
        font["hmtx"][name],
        font["vmtx"][name],
        [(t.axes, list(t.coordinates)) for t in tuples],
    )


def build(source, out, rows):
    out.mkdir(exist_ok=True, parents=True)
    by_face = defaultdict(dict)
    for row in rows:
        by_face[row["edition"]][row["target"]] = row
    for edition, expected in by_face.items():
        folder = source / edition
        dest = out / edition
        dest.mkdir()
        pending = {int(k[2:], 16) for k in expected}
        choices = {r["target"]: r for r in read(folder / "choices.tsv") if r["kept"] == "1"}
        for target, r in expected.items():
            if any(
                r[k] != choices[target][k] for k in ("component", "prior", "chosen", "comparison")
            ):
                raise ValueError("Mismatched study")
        recipes = [r for r in read(folder / "recipes.tsv") if r["target"] in expected]
        if len(recipes) != len(expected):
            raise ValueError("Missing receipt")
        write(dest / "recipes.tsv", recipes)
        for path in sorted(folder.glob("*.ttf")):
            with TTFont(path, recalcTimestamp=False) as f:
                wanted = pending & f.getBestCmap().keys()
                if not wanted:
                    continue
                original = {cp: fingerprint(f, cp) for cp in wanted}
                axes = {
                    a.axisTag: (a.minValue, a.defaultValue, a.maxValue) for a in f["fvar"].axes
                }
                avar = f["avar"].segments.copy()
                opts = subset.Options()
                opts.name_IDs = ["*"]
                opts.name_languages = ["*"]
                opts.glyph_names = True
                cutter = subset.Subsetter(options=opts)
                cutter.populate(unicodes=wanted)
                cutter.subset(f)
                for n in f["name"].names:
                    if n.nameID in (1, 3, 4, 6, 16, 25):
                        text = (
                            n.toUnicode()
                            .replace("Treatment Study", "Transfer Study")
                            .replace("TreatmentStudy", "TransferStudy")
                        )
                        n.string = text.encode(n.getEncoding())
                file = dest / path.name.replace("TreatmentStudy", "TransferStudy")
                f.save(file)
            with TTFont(file) as result:
                assert set(result.getBestCmap()) == wanted
                assert result["avar"].segments == avar
                assert {
                    a.axisTag: (a.minValue, a.defaultValue, a.maxValue)
                    for a in result["fvar"].axes
                } == axes
                for cp in wanted:
                    if fingerprint(result, cp) != original[cp]:
                        raise ValueError((edition, cp, "Outline, variation or metrics changed"))
            pending.difference_update(wanted)
        if pending:
            raise ValueError((edition, pending))
    write(out / "selected.tsv", rows)
    print(len(rows), Counter(r["edition"] for r in rows))


if __name__ == "__main__":
    build(
        Path(sys.argv[1]),
        Path(sys.argv[2]),
        plan(Path(sys.argv[3]) if len(sys.argv) > 3 else HERE),
    )
