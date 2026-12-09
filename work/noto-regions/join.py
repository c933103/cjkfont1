"""Combine the independent face checks into the release drawing inventory."""

import csv, sys
from collections import defaultdict
from pathlib import Path
from artwork import HERE, STYLES, REGIONS, mappings
from discover import FIELDS

sys.path.insert(0, str(HERE.parent / "formats"))
from multipart import CORE


def join(gaps, scores, islands, checks, out):
    regions = defaultdict(dict)
    for style in STYLES:
        for row in mappings(checks / f"accepted-{style}.tsv"):
            regions[row["target"]][style + "-" + row["region"]] = tuple(
                map(float, (row["whole"], row["sides"]))
            )
    gap_scores = {r["target"]: r for r in mappings(scores)}
    records = []
    for method, rows in [("gap", mappings(gaps)), ("islands", mappings(islands))]:
        for row in rows:
            cp = row["target"]
            if int(cp, 16) in CORE:
                continue
            if method == "gap":
                faces = set(row["faces"].split())
                values = gap_scores[cp]
                whole = values["minimum_whole"]
                side = values["minimum_component"]
            else:
                selected = regions[cp]
                # The independent witness has a serif design. A passing Serif
                # comparison in any region confirms the two-component structure.
                # Where only Sans or Mono passes, require the tighter reference
                # thresholds in the individual regional editions themselves.
                if not any(k.startswith("Serif-") for k in selected):
                    selected = {k: v for k, v in selected.items() if v[0] >= 0.94 and v[1] >= 0.90}
                if not selected:
                    continue
                faces = set(selected)
                whole = f"{min(x for x,y in selected.values()):.4f}"
                side = f"{min(y for x,y in selected.values()):.4f}"
            masks = {
                style: f'{sum(1<<i for i,r in enumerate(REGIONS) if style+"-"+r in faces):02x}'
                for style in STYLES
            }
            records.append(
                dict({f: row[f] for f in FIELDS}, method=method, whole=whole, sides=side, **masks)
            )
    assert len({r["target"] for r in records}) == len(records)
    with out.open("w") as f:
        w = csv.DictWriter(
            f,
            fieldnames=[*FIELDS, "method", "whole", "sides", *STYLES],
            delimiter="\t",
            lineterminator="\n",
        )
        w.writeheader()
        w.writerows(sorted(records, key=lambda r: int(r["target"], 16)))


if __name__ == "__main__":
    join(*map(Path, sys.argv[1:]))
