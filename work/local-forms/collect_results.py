"""Summarize receipt counts by edition, keeping characters and edition assignments separate."""

import argparse
import csv
from pathlib import Path
from collections import Counter

REGIONS = ("JP", "KR", "SC", "TC", "HK")
STYLES = ("Sans", "Serif", "SansMono")


def read(p):
    with p.open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def report(root, out):
    out.mkdir(parents=True, exist_ok=True)
    counts = []
    all_new = set()
    for style in STYLES:
        for region in REGIONS:
            d = root / f"{style}-{region}"
            recipes = read(d / f"{style}-{region}.tsv")
            rows = read(d / "review.tsv")
            controls = read(d / "control.tsv")
            passing = [r for r in rows if r["status"] != "held"]
            new = [r for r in passing if r["previous_mapping"] == "missing"]
            assert all(r["previous_mapping"] in ("missing", "present") for r in rows)
            if not new:
                raise ValueError(f"Empty {style} {region}")
            all_new.update(r["target"] for r in new)
            counts.append(
                dict(
                    style=style,
                    region=region,
                    targets=len(recipes),
                    native_constructions=len(rows),
                    held_after_comparison=len(rows) - len(passing),
                    already_mapped=len(passing) - len(new),
                    new_mappings=len(new),
                    new_with_local_source=sum(
                        r["status"] == "local-source comparison" for r in new
                    ),
                    new_by_local_analogy=sum(r["status"] == "regional analogy" for r in new),
                    controls=len(controls),
                    constructed_controls=sum(bool(r["ink_distance_px"]) for r in controls),
                    matching_controls=sum(r["pass_identity_screen"] == "True" for r in controls),
                )
            )
    with (out / "EDITION-RESULTS.tsv").open("w") as f:
        w = csv.DictWriter(f, list(counts[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(counts)
    print(
        "Distinct encoded characters",
        len(all_new),
        "edition assignments",
        sum(r["new_mappings"] for r in counts),
    )


if __name__ == "__main__":
    import sys

    report(*map(Path, sys.argv[1:]))
