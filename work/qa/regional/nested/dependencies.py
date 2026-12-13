"""Group held recipes by missing evidence and track the impact of a suspect cut."""

from collections import defaultdict
from pathlib import Path
import csv
import sys

from summary import Descriptions, read, regional_secondary, source_structures, REGIONS, STYLES


def save(path, fields, data):
    with path.open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(data)


def run(inputs, prior, current, charts, output):
    local, forms, _ = source_structures(inputs)
    issues = defaultdict(set)
    cuts = defaultdict(set)
    results = {(r["edition"], r["target"]): r for r in read(charts)}
    missing = set()
    for region in REGIONS:
        d = Descriptions(
            (local, forms, regional_secondary(inputs / "cjkvi-ids.txt", region)), region
        )
        for style in STYLES:
            edition = style + "-" + region
            now = {r["target"]: r for r in read(current / edition / "recipes.tsv")}
            for r in read(prior / edition / "recipes.tsv"):
                if r["target"] in now:
                    continue
                for field in ("target", "first", "first_parallel", "second", "second_parallel"):
                    cp = int(r[field][2:], 16)
                    if not d.read(cp):
                        key = (
                            region,
                            r[field],
                            "|".join(sorted(d.local.get(cp) or forms[cp])),
                            "|".join(sorted(d.second.get(cp, ()))) or "-",
                        )
                        issues[key].add((style, r["target"]))
                        missing.add((edition, r["target"]))
            for target, r in now.items():
                for slot in range(1, 4):
                    for role in ("source", "witness"):
                        name = role + str(slot)
                        if r[name] != "-":
                            cuts[edition, r[name], r[name + "_gid"], r[name + "_indices"]].add(
                                (target, role)
                            )
    output.mkdir(exist_ok=True, parents=True)
    ranking = sorted(issues.items(), key=lambda v: (-len(v[1]), v[0]))
    save(
        output / "held.tsv",
        [
            "region",
            "needs_evidence",
            "primary",
            "eligible_secondary",
            "affected",
            "style_and_target",
        ],
        [(*k, len(v), " ".join(a + "/" + b for a, b in sorted(v))) for k, v in ranking],
    )
    # Include all direct drawings in the impact count even though the chart audit
    # only covers the other two methods. Never attribute a target failure to a
    # particular contour merely because it participated in the construction.
    risks = []
    for key, uses in cuts.items():
        scores = {t: results[key[0], t] for t, _ in uses if (key[0], t) in results}
        flags = [t for t, r in scores.items() if r["screen"] in ("enclosures", "distance")]
        if len(flags) < 2:
            continue
        affected = len(uses)
        risks.append(
            (
                *key,
                affected,
                sum(role == "source" for _, role in uses),
                len(scores),
                sum(scores[t]["reference"] == "region" for t in flags),
                len(flags),
                " ".join(sorted(flags)),
            )
        )
    risks.sort(key=lambda row: (-row[7], -row[8], -row[4], row[:4]))
    save(
        output / "cuts.tsv",
        [
            "edition",
            "host",
            "gid",
            "contours",
            "all_uses",
            "as_source",
            "screened",
            "local_flags",
            "all_flags",
            "flagged_targets",
        ],
        risks,
    )
    print(
        len(missing),
        "held mappings,",
        len(issues),
        "evidence questions,",
        len(risks),
        "recurring cuts",
    )


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
