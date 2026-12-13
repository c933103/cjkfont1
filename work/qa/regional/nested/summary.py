"""Compare two build runs, keeping a new construction distinct from a replacement."""

import csv
from pathlib import Path
import sys
from collections import Counter

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "nested-forms"))
from nesting import Descriptions, regional_secondary
from local_drawing import source_structures, REGIONS, STYLES


def read(file):
    with file.open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write(file, data):
    with file.open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)
        total = Counter()
        for row in data:
            total.update({k: v for k, v in row.items() if type(v) == int})
        writer.writerow(dict(edition="TOTAL", **total))
        print(file, dict(total))


def summarize(inputs, previous, studies, charts, out):
    local, forms, sec = source_structures(inputs)
    receipts = read(charts)
    coverage = []
    tests = {"nested": [], "regional": []}
    all_old = set()
    all_new = set()
    for region in REGIONS:
        d = Descriptions(
            (local, forms, regional_secondary(inputs / "cjkvi-ids.txt", region)), region
        )
        for style in STYLES:
            edition = style + "-" + region
            prior = read(previous / edition / "recipes.tsv")
            now = read(studies / edition / "recipes.tsv")
            older = {r["target"] for r in prior}
            newer = {r["target"] for r in now}
            all_old.update(older)
            all_new.update(newer)
            bad = {
                r["target"]
                for r in prior
                if any(
                    not d.read(int(r[k][2:], 16))
                    for k in ("target", "first", "first_parallel", "second", "second_parallel")
                )
            }
            for r in now:
                keys = [
                    "target",
                    *[
                        prefix + str(i + 1)
                        for prefix in ["source", "witness"]
                        for i in range(3 if r["method"] == "nested" else 2)
                    ],
                ]
                ids = {int(r[k][2:], 16) for k in keys}
                if len(ids) != len(keys) or not all(d.read(cp) for cp in ids):
                    raise ValueError((edition, r["target"], "source support"))
            assert len(newer) == len(now)
            grouped = Counter(r["method"] for r in now)
            coverage.append(
                dict(
                    edition=edition,
                    old=len(older),
                    new=len(newer),
                    added=len(newer - older),
                    missing=len(older - newer),
                    previous_tag_gap=len(bad),
                    rebuilt=len(bad & newer),
                    held=len(bad - newer),
                    direct=grouped["direct"],
                    regional=grouped["regional"],
                    nested=grouped["nested"],
                    explicit_nested=sum(len(r["structure"]) == 5 for r in now),
                )
            )
            controls = read(studies / edition / "controls.tsv")
            for mode in tests:
                sample = [r for r in controls if r["method"] == mode]
                rebuilt = [r for r in sample if r["hosts"]]
                a = [r for r in receipts if r["edition"] == edition and r["method"] == mode]
                assert len(a) == grouped[mode]
                tests[mode].append(
                    dict(
                        edition=edition,
                        hidden=len(sample),
                        built=len(rebuilt),
                        screen_and_counters=sum(
                            r["legacy_pass"] == "True" and r["topology"] == "matches"
                            for r in rebuilt
                        ),
                        local=sum(r["regional_test"] == "local preference" for r in rebuilt),
                        rival=sum(r["regional_test"] == "other preference" for r in rebuilt),
                        shared=sum(r["regional_test"] == "shared" for r in rebuilt),
                        unresolved=sum(
                            r["regional_test"] in ("ambiguous", "indistinguishable")
                            for r in rebuilt
                        ),
                        proposals=len(a),
                        local_figure=sum(r["reference"] == "region" for r in a),
                        local_pass=sum(
                            r["reference"] == "region" and r["screen"] == "pass" for r in a
                        ),
                        identity_figure=sum(r["reference"] == "identity" for r in a),
                        identity_pass=sum(
                            r["reference"] == "identity" and r["screen"] == "pass" for r in a
                        ),
                        no_figure=sum(r["reference"] == "absent" for r in a),
                    )
                )
    print("Distinct", len(all_old), len(all_new), len(all_new - all_old), len(all_old - all_new))
    out.mkdir(exist_ok=True, parents=True)
    write(out / "coverage.tsv", coverage)
    for mode, rows in tests.items():
        write(out / (mode + ".tsv"), rows)


if __name__ == "__main__":
    summarize(*map(Path, sys.argv[1:]))
