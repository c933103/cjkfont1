"""Select destination-chart candidates and preserve exact source variation tuples."""

import hashlib
import sys
from pathlib import Path
from collections import Counter
from fontTools.ttLib import TTFont
from fontTools import subset

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "treatment"))
from select_pairs import fingerprint, read, write


def basis(r):
    return "shared" if "shared" in (r["witness1_basis"], r["witness2_basis"]) else "tagged"


def passed(r):
    return r["legacy_pass"] == "True" and r["topology"] == "matches"


def hosts(r):
    return {(i, r[f"source{i}_gid"], r[f"source{i}_indices"]) for i in [1, 2]}


def flags(m):
    return (
        "".join(
            c
            for c, k, t in [
                ("W", "weight_ratio_excess", 0.20),
                ("D", "size_excess", 0.06),
                ("P", "position_excess", 0.06),
            ]
            if float(m[k]) > t
        )
        or "-"
    )


def plan(folder, audit):
    blind = read(folder / "recovered.tsv")
    veto = set()
    for r in blind:
        if not passed(r) or r["regional_test"] == "other preference":
            veto.update(hosts(r))
    for row in read(folder / "recipes.tsv"):
        m = audit[folder.name, row["target"]]
        reasons = []
        if m["reference"] != "region":
            reasons.append("no_local_figure")
        if m["screen"] != "pass":
            reasons.append(m["screen"])
        if flags(m) != "-":
            reasons.append(flags(m))
        if veto & hosts(row):
            reasons.append("donor")
        yield row, ",".join(reasons) or "study"


def subset_font(src, dst, cps, *, family="Neighbour"):
    with TTFont(src, recalcTimestamp=False) as f:
        wanted = cps & f.getBestCmap().keys()
        if not wanted:
            return set()
        before = {cp: fingerprint(f, cp) for cp in wanted}
        axes = [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in f["fvar"].axes]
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
                n.string = (
                    n.toUnicode()
                    .replace(family + " Study", family + " Screen")
                    .replace(family + "Study", family + "Screen")
                    .encode(n.getEncoding())
                )
        file = dst / src.name.replace(family + "Study", family + "Screen")
        f.save(file)
    with TTFont(file) as f:
        if (
            set(f.getBestCmap()) != wanted
            or f["avar"].segments != avar
            or axes
            != [(a.axisTag, a.minValue, a.defaultValue, a.maxValue) for a in f["fvar"].axes]
        ):
            raise ValueError("Coverage or axis changed")
        for cp in wanted:
            if fingerprint(f, cp) != before[cp]:
                raise ValueError("Changed geometry")
    return wanted


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def build(studies, out, results):
    out.mkdir(parents=True)
    audit = {(r["edition"], r["target"]): r for f in results.glob("audit-*.tsv") for r in read(f)}
    count = Counter()
    for manifest in read(results / "inputs.tsv"):
        ed = manifest["edition"]
        src = studies / ed
        for name in ("recipes", "recovered"):
            if digest(src / (name + ".tsv")) != manifest[name]:
                raise ValueError(("Different receipts", ed, name))
        keep = []
        for row, status in plan(src, audit):
            if status != audit[ed, row["target"]]["decision"]:
                raise ValueError("selection drift")
            if status == "study":
                keep.append(row)
        if not keep:
            continue
        dst = out / ed
        dst.mkdir()
        write(dst / "recipes.tsv", keep)
        pending = {int(r["target"][2:], 16) for r in keep}
        for srcfile in sorted(src.glob("*.ttf")):
            pending.difference_update(subset_font(srcfile, dst, pending))
        if pending:
            raise ValueError("Missing candidates")
        count[ed] = len(keep)
    print(sum(count.values()), count)


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
