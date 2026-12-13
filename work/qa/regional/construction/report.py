"""Compare the contextual build and regional-review artifacts on identical sample sets."""

from pathlib import Path
import csv
from collections import Counter
import sys


def rows(file):
    with file.open() as f:
        return {r["target"]: r for r in csv.DictReader(f, delimiter="\t")}


def measure(sample, keys, prefix):
    data = [sample[k] for k in keys]
    passed = [r for r in data if r["legacy_pass"] == "True"]
    return {
        prefix + k: v
        for k, v in dict(
            built=len(data),
            pass_screen=len(passed),
            persistent=sum(r["topology"] == "disagrees" for r in data),
            local_pass=sum(r["regional_test"] == "local preference" for r in passed),
            rival_pass=sum(r["regional_test"] == "other preference" for r in passed),
            local_and_structure=sum(
                r["topology"] == "matches" and r["regional_test"] == "local preference"
                for r in passed
            ),
            rival=sum(r["regional_test"] == "other preference" for r in data),
        ).items()
    }


def run(studies, reports, out):
    targets = set()
    old_targets = set()
    summary = []
    for folder in sorted(studies.glob("*-*")):
        if not (folder / "recipes.tsv").exists():
            continue
        previous = reports / folder.name
        # Use the survey inventory so this works with either version of regional-review.
        prev = {
            cp
            for cp, r in rows(previous / "inventory.tsv").items()
            if r["status"] == "awaits character comparison"
        }
        new = rows(folder / "recipes.tsv")
        old_targets.update(prev)
        targets.update(new)
        a = rows(previous / "challenge.contrast.tsv")
        b = rows(folder / "hidden.tsv")
        common = a.keys() & b.keys()
        assert all(b[x]["structure"] == a[x]["structure"] for x in common)
        result = dict(
            edition=folder.name,
            prior=len(prev),
            contextual=len(new),
            both=len(prev & new.keys()),
            only_contextual=len(new.keys() - prev),
            only_prior=len(prev - new.keys()),
            shifted=sum(int(r["shift"]) != 0 for r in new.values()),
            right_U6534=sum(
                r["structure"][0] == "⿰" and r["structure"][2] == "攴" for r in new.values()
            ),
            top_bottom=sum(r["structure"][0] == "⿱" for r in new.values()),
        )
        for sample, keys, prefix in [
            (a, a, "prior_"),
            (b, b, "context_"),
            (a, common, "paired_prior_"),
            (b, common, "paired_context_"),
        ]:
            result.update(measure(sample, keys, prefix))
        summary.append(result)
    if len(summary) != 15:
        raise ValueError("Need all 15 editions for the comparison")
    totals = Counter()
    for row in summary:
        totals.update({k: v for k, v in row.items() if k != "edition"})
    print(
        len(summary),
        len(targets),
        len(old_targets),
        len(targets - old_targets),
        len(old_targets - targets),
        dict(totals),
    )
    with out.open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(summary)
        w.writerow(dict(edition="TOTAL", **totals))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
