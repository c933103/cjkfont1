"""Count gains and losses on exactly the same previously missing targets."""

from pathlib import Path
import sys
from screened import read, write, passed


def controls(folder):
    return {
        (f.parent.name, r["target"]): passed(r)
        for f in folder.glob("*/recovered.tsv")
        for r in read(f)
    }


def run(old, new, dest):
    a, b = controls(old), controls(new)
    report = []
    for ed in sorted({k[0] for k in a.keys() | b.keys()}):
        rec = dict(edition=ed)
        for label, f in [("before", a), ("after", b)]:
            s = [f[k] for k in f if k[0] == ed]
            rec[label] = len(s)
            rec[label + "_pass"] = sum(s)
        for label, keys, f in [("lost", a.keys() - b.keys(), a), ("new", b.keys() - a.keys(), b)]:
            cases = [f[k] for k in keys if k[0] == ed]
            rec[label] = len(cases)
            rec[label + "_pass"] = sum(cases)
        both = [k for k in a.keys() & b.keys() if k[0] == ed]
        rec.update(
            paired=len(both),
            improved=sum(b[k] and not a[k] for k in both),
            regressed=sum(a[k] and not b[k] for k in both),
        )
        report.append(rec)
    report.append(
        dict(
            edition="TOTAL",
            **{k: sum(rec[k] for rec in report) for k in report[0] if k != "edition"}
        )
    )
    write(dest, report)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
