"""Report paired blind results separately from selection on chart data."""

from pathlib import Path
import sys
from choose import role, adverse, passes, read, write, digest, choose
from collections import Counter, defaultdict


def run(study, chart, weights, out):
    charts = {(r["edition"], r["target"]): r for r in read(chart)}
    stats = []
    audit = defaultdict(list)
    for f in sorted(study.glob("*/recipes.tsv")):
        folder = f.parent
        ed = folder.name
        controls = read(folder / "controls.tsv")
        blocked = {role(r) for r in controls if adverse(r)}
        checks = {r["target"]: r for r in read(weights / (ed + ".tsv"))}
        measures = Counter()
        for r in read(f):
            t = r["target"]
            m = dict(**charts.pop((ed, t)))
            m.update(checks.pop(t))
            m["result"] = choose(r, m, blocked)
            audit[ed.split("-")[1]].append(m)
            measures["drawn"] += 1
            measures["moved"] += int(r["adjustment"]) != 0
            measures["local_chart"] += m["reference"] == "local"
            measures["kept"] += m["result"] == "keep"
            measures["new_passes"] += m["result"] == "keep" and m["before"] != "pass"
        if checks:
            raise ValueError("unmatched weight tests")
        row = dict(edition=ed, controls=len(controls))
        for label in ("old", "new"):
            row[label + "_pass"] = sum(passes(r, label) for r in controls)
            for reg in ("local", "other"):
                row[label + "_" + reg] = sum(
                    r[label + "_regional_test"].startswith(reg) for r in controls
                )
        row.update(measures)
        row.update(recipes_sha256=digest(f), controls_sha256=digest(folder / "controls.tsv"))
        stats.append(row)
    if charts:
        raise ValueError("unmatched charts")
    for region, rows in audit.items():
        write(out / ("audit-" + region + ".tsv"), rows)
    write(out / "coverage.tsv", stats)
    print({k: sum(r[k] for r in stats) for k in stats[0] if k != "edition" and "sha" not in k})


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
