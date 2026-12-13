"""Compare the two nested construction strategies on common and newly drawable targets."""

from pathlib import Path
import csv
import sys


def load(path):
    with path.open() as f:
        return [r for r in csv.DictReader(f, delimiter="\t") if r["method"] == "nested"]


def controls(folder):
    return {
        (p.parent.name, r["target"]): r
        for p in folder.glob("*/controls.tsv")
        for r in load(p)
        if r["hosts"]
    }


def chart(path):
    return {(r["edition"], r["target"]): r for r in load(path)}


def compare(first, second, passed):
    keys = first.keys() & second.keys()
    return dict(
        previous=len(first),
        current=len(second),
        common=len(keys),
        fixed=sum(passed(second[k]) and not passed(first[k]) for k in keys),
        regressed=sum(passed(first[k]) and not passed(second[k]) for k in keys),
        kept_pass=sum(passed(first[k]) and passed(second[k]) for k in keys),
        kept_flag=sum(not passed(first[k]) and not passed(second[k]) for k in keys),
        new_pass=sum(passed(second[k]) for k in second.keys() - first.keys()),
        lost_pass=sum(passed(first[k]) for k in first.keys() - second.keys()),
    )


def run(before, after, a, b, output):
    first, second = chart(a), chart(b)
    table = []
    for evidence in ("region", "identity"):
        x, y = (
            {k: r for k, r in data.items() if r["reference"] == evidence}
            for data in (first, second)
        )
        table.append(dict(sample=evidence, **compare(x, y, lambda r: r["screen"] == "pass")))
    ok = lambda r: r["legacy_pass"] == "True" and r["topology"] == "matches"
    table.append(dict(sample="hidden", **compare(controls(before), controls(after), ok)))
    with output.open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(table)
    print(table)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
