"""Keep chart, spacing and control evidence separately attributable."""

from pathlib import Path
from collections import Counter
import sys
from screened import read, write, basis, passed, plan, digest, flags


def report(root, charts, metrics, out):
    def at(r):
        return r["edition"], r["target"]

    data = {at(r): r for r in read(charts)}
    for f in metrics.glob("*.tsv"):
        for r in read(f):
            data[at(r)].update(r)
    coverage = []
    manifest = []
    for reg in ("JP", "KR", "SC", "TC", "HK"):
        review = []
        for folder in sorted(root.glob("*-" + reg)):
            ed = folder.name
            manifest.append(
                dict(
                    edition=ed,
                    recipes=digest(folder / "recipes.tsv"),
                    recovered=digest(folder / "recovered.tsv"),
                )
            )
            blind = read(folder / "recovered.tsv")
            cnt = Counter()
            for r, status in plan(folder, data):
                d = data[ed, r["target"]]
                d.update(basis=basis(r), decision=status)
                review.append(d)
                cnt["new"] += 1
                cnt["shared"] += basis(r) == "shared"
                cnt["balance"] += flags(d) != "-"
                cnt["region"] += d["reference"] == "region"
                cnt["region_pass"] += d["reference"] == "region" and d["screen"] == "pass"
                cnt["identity_pass"] += d["reference"] == "identity" and d["screen"] == "pass"
                cnt["study"] += status == "study"
            coverage.append(
                dict(
                    edition=ed,
                    **cnt,
                    rejected=(
                        len(read(folder / "rejected.tsv"))
                        if (folder / "rejected.tsv").exists()
                        else 0
                    ),
                    hidden=len(blind),
                    ink_and_counters=sum(map(passed, blind)),
                    local=sum(r["regional_test"] == "local preference" for r in blind),
                    other=sum(r["regional_test"] == "other preference" for r in blind)
                )
            )
        write(out / ("audit-" + reg + ".tsv"), review)
    write(out / "inputs.tsv", manifest)
    write(out / "coverage.tsv", coverage)
    print({k: sum(r[k] for r in coverage) for k in coverage[0] if k != "edition"})


if __name__ == "__main__":
    report(*map(Path, sys.argv[1:]))
