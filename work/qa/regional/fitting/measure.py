"""Compare additive fitting with the frozen two-level builder on identical inputs."""

from collections import Counter
import csv
from tempfile import TemporaryDirectory
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "nested"))
from charts import index, compare
from local_drawing import REGIONS, STYLES


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def keyed(path):
    data = read(path)
    result = {r["target"]: r for r in data}
    assert len(result) == len(data)
    return result


def write(path, rows, totals=True):
    with path.open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
        if totals:
            total = {k: sum(r[k] for r in rows) for k in rows[0] if k != "edition"}
            print(path.name, total, flush=True)
            writer.writerow(dict(edition="TOTAL", **total))


def adaptive(row):
    return row["fitting"] != "baseline"


def hidden(edition, old, new, mode):
    before = keyed(old / "controls.tsv")
    after = keyed(new / "controls.tsv")
    receipts = keyed(new / "control-recipes.tsv")
    assert before.keys() == after.keys()
    assert all(r == after[k] for k, r in before.items() if r["hosts"])
    cases = [k for k, r in after.items() if r["method"] == mode]
    previous = sum(bool(before[k]["hosts"]) for k in cases)
    gained = [k for k in cases if after[k]["hosts"] and not before[k]["hosts"]]
    assert set(gained) == {k for k, r in receipts.items() if adaptive(r) and r["method"] == mode}
    counts = Counter(after[k]["regional_test"] for k in gained)
    return dict(
        edition=edition,
        hidden=len(cases),
        previous=previous,
        built=previous + len(gained),
        added=len(gained),
        shortened=sum(receipts[k]["fitting"] == "shorten" for k in gained),
        passed=sum(
            after[k]["legacy_pass"] == "True" and after[k]["topology"] == "matches"
            for k in gained
        ),
        local=counts["local preference"],
        rival=counts["other preference"],
        shared=counts["shared"],
        unresolved=counts["ambiguous"] + counts["indistinguishable"],
    )


def run(prior, studies, inputs, db, out):
    out.mkdir(parents=True, exist_ok=True)
    additions = {
        (p.parent.name, r["target"])
        for p in studies.glob("*/recipes.tsv")
        for r in read(p)
        if adaptive(r)
    }
    targets = {int(t[2:], 16) for _, t in additions}
    index(inputs, db, targets)
    with TemporaryDirectory() as tmp:
        chart = Path(tmp) / "charts.tsv"
        compare(studies, db, chart, include=adaptive)
        scores = {(r["edition"], r["target"]): r for r in read(chart)}
    for region in REGIONS:
        write(
            out / f"charts-{region}.tsv",
            [r for (edition, _), r in scores.items() if edition.endswith("-" + region)],
            False,
        )
    assert set(scores) == additions
    measures = []
    tests = {"regional": [], "nested": []}
    mouse = []
    prior_union = set()
    current_union = set()
    withheld = read(HERE.parent / "nested/landmarks.tsv")
    for region in REGIONS:
        for style in STYLES:
            edition = style + "-" + region
            old, new = prior / edition, studies / edition
            before = keyed(old / "recipes.tsv")
            after = keyed(new / "recipes.tsv")
            prior_union.update(before)
            current_union.update(after)
            assert set(before) == {k for k, r in after.items() if not adaptive(r)}
            for k, r in before.items():
                if not r.items() <= after[k].items():
                    raise ValueError(("Baseline recipe changed", edition, k))
            rejects = keyed(new / "contact-rejections.tsv")
            assert not rejects.keys() & after.keys()
            extra = after.keys() - before.keys()
            passing = Counter(
                (scores[edition, k]["reference"], scores[edition, k]["screen"]) for k in extra
            )
            local = sum(scores[edition, k]["reference"] == "region" for k in extra)
            identity = sum(scores[edition, k]["reference"] == "identity" for k in extra)
            measures.append(
                dict(
                    edition=edition,
                    baseline=len(before),
                    current=len(after),
                    added=len(extra),
                    direct=sum(after[k]["method"] == "direct" for k in extra),
                    regional=sum(after[k]["method"] == "regional" for k in extra),
                    nested=sum(after[k]["method"] == "nested" for k in extra),
                    shortened=sum(after[k]["fitting"] == "shorten" for k in extra),
                    rejected=len(rejects),
                    local=local,
                    local_pass=passing["region", "pass"],
                    identity=identity,
                    identity_pass=passing["identity", "pass"],
                    no_chart=len(extra) - local - identity,
                )
            )
            for mode in tests:
                tests[mode].append(hidden(edition, old, new, mode))
            for row in withheld:
                if row["edition"] != edition or row["new_source"] != "-":
                    continue
                k = row["target"]
                r = after.get(k, {})
                mouse.append(
                    dict(
                        edition=edition,
                        target=k,
                        result=r.get("fitting", "contact" if k in rejects else "unfitted"),
                        structure=r.get("structure", "-"),
                        left=r.get("source1", "-"),
                        right=r.get("source2", "-"),
                        first_strip=r.get("strip1", "-"),
                        second_strip=r.get("strip2", "-"),
                        chart=scores.get((edition, k), {}).get("screen", "-"),
                    )
                )
    print("Distinct", len(prior_union), len(current_union), len(current_union - prior_union))
    print("Mouse", Counter(r["result"] for r in mouse))
    write(out / "mouse.tsv", mouse, False)
    write(out / "coverage.tsv", measures)
    for mode, rows in tests.items():
        write(out / (mode + ".tsv"), rows)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
