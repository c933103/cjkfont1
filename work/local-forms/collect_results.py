"""Summarize receipt counts by edition, keeping characters and edition assignments separate."""

import argparse
import csv
from pathlib import Path

REGIONS = ("JP", "KR", "SC", "TC", "HK")
STYLES = ("Sans", "Serif", "SansMono")


def read(p):
    with p.open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def write_table(path, fields, rows):
    with path.open("w") as f:
        writer = csv.DictWriter(
            f, fields, delimiter="\t", lineterminator="\n", extrasaction="ignore"
        )
        writer.writeheader()
        writer.writerows(rows)


def report(root, out):
    out.mkdir(parents=True, exist_ok=True)
    counts = []
    all_new = set()
    sources = []
    existing_flags = []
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
            recipes_by_target = {r["target"]: r for r in recipes}
            sources.extend({**recipes_by_target[row["target"]], **row} for row in new)
            # A different counter count in the actual previous OTF is an observable
            # discrepancy. Raster thresholds and design differences still need review.
            existing_flags.extend(
                row
                for row in passing
                if row["previous_mapping"] == "present"
                and row["status"] == "local-source comparison"
                and row["enclosures"] != row["previous_enclosures"]
            )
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
    write_table(out / "EDITION-RESULTS.tsv", list(counts[0]), counts)
    write_table(
        out / "ADDITION-SOURCES.tsv",
        [
            "target",
            "style",
            "region",
            "structure",
            "first_host",
            "first_parallel",
            "second_host",
            "second_parallel",
            "status",
            "comparison",
            "chart",
            "page",
            "ink_distance",
            "foil",
            "margin",
        ],
        sorted(sources, key=lambda r: (int(r["target"][2:], 16), r["style"], r["region"])),
    )
    write_table(
        out / "EXISTING-DISAGREEMENTS.tsv",
        [
            "target",
            "style",
            "region",
            "comparison",
            "chart",
            "page",
            "previous_enclosures",
            "enclosures",
            "previous_distance_to_same_source",
            "ink_distance",
        ],
        existing_flags,
    )
    print(
        "Distinct encoded characters",
        len(all_new),
        "edition assignments",
        sum(r["new_mappings"] for r in counts),
    )


if __name__ == "__main__":
    import sys

    report(*map(Path, sys.argv[1:]))
