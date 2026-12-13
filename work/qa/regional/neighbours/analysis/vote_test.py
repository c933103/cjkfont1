"""Paired results for keeping the earlier drawing when a change lacks support."""

from collections import Counter
from pathlib import Path
import sys
from screened import read, write, HERE


def prefer(r, method):
    n = int(r["peers"])
    if method in ("always", "never"):
        return method == "always"
    if n < 7 or int(r["pixels"]) < 24:
        return False
    if method == "nearest":
        return int(r["near_votes"]) >= 5
    if method == "all_peers":
        return 7 * int(r["global_votes"]) >= 5 * n
    raise ValueError(method)


def measure(studies, votes, out):
    cases = {
        (r["edition"], r["target"]): r["result"]
        for r in read(HERE.parents[1] / "treatment" / "component-tests.tsv")
    }
    by_ed = {}
    for p in studies.glob("*/controls.tsv"):
        by_ed[p.parent.name] = {r["target"]: r for r in read(p) if r["changed"] == "1"}
    results = []
    for method in ("never", "always", "all_peers", "nearest"):
        n = Counter()
        seen = set()
        for ed, controls in sorted(by_ed.items()):
            for r in read(votes / (ed + ".tsv")):
                change = prefer(r, method)
                if r["group"] == "addition":
                    n["alternatives"] += int(change)
                    continue
                k = (ed, r["target"])
                if k in seen:
                    raise ValueError(k)
                seen.add(k)
                c = controls[k[1]]
                if change:
                    n[cases[k]] += 1
                m = "new_" if change else "old_"
                n["local"] += c[m + "regional_test"] == "local preference"
                n["other"] += c[m + "regional_test"] == "other preference"
                n["pass"] += c[m + "legacy_pass"] == "True" and c[m + "topology"] == "matches"
                n["changes"] += change
        if seen != cases.keys():
            raise ValueError("incomplete paired comparison")
        results.append(
            dict(
                method=method,
                cases=len(seen),
                **{
                    k: n[k]
                    for k in [
                        "changes",
                        "closer",
                        "farther",
                        "equal",
                        "unavailable",
                        "local",
                        "other",
                        "pass",
                        "alternatives",
                    ]
                }
            )
        )
    write(out, results)


if __name__ == "__main__":
    measure(*map(Path, sys.argv[1:]))
