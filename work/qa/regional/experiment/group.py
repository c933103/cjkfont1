"""Rank specific component donors for review, using the unzipped regional-review reports."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path


def rows(path):
    with path.open(encoding="utf8") as f:
        yield from csv.DictReader(f, delimiter="\t")


def slots(edition, form, hosts):
    assert len(hosts) == 4 and len(form) == 3
    positions = {"⿰": ("left", "right"), "⿱": ("top", "bottom")}[form[0]]
    for i, position in enumerate(positions):
        yield (edition, position, form[i + 1], hosts[2 * i])


def group(reports, out):
    seen = defaultdict(set)
    flagged = defaultdict(set)
    affected = defaultdict(set)
    impact = defaultdict(set)
    for folder in sorted(reports.glob("*-*")):
        if not folder.is_dir():
            continue
        edition = folder.name
        for test in ("control", "challenge"):
            for row in rows(folder / (test + ".contrast.tsv")):
                for key in slots(edition, row["structure"], row["hosts"].split()):
                    seen[key].add(row["target"])
                    # A whole-character alert cannot attribute fault to either side.
                    if row["topology"] == "disagrees" or row["regional_test"] == "other preference":
                        flagged[key].add(row["target"])
        for row in rows(folder / "candidates.tsv"):
            for method in ("context_hosts", "contrast_hosts"):
                if row[method]:
                    for key in slots(edition, row["structure"], row[method].split()):
                        if key in flagged:
                            impact[key].add(row["target"])
    sources = Path(__file__).resolve().parents[3] / "local-forms/ADDITION-SOURCES.tsv"
    for row in rows(sources):
        edition = row["style"] + "-" + row["region"]
        hosts = [row[k] for k in ("first_host", "first_parallel", "second_host", "second_parallel")]
        for key in slots(edition, row["structure"], hosts):
            if key in flagged:
                affected[key].add(row["target"])
    control = {
        (r["edition"], r["target"])
        for r in rows(reports / "release-checks.tsv")
        if r["shared_donor_controls"]
    }
    assert control == {(k[0], cp) for k in affected for cp in affected[k]}
    keys = sorted(
        set(affected) | set(impact),
        key=lambda k: (-len(affected[k]), -len(impact[k]), -len(flagged[k]), k),
    )
    with out.open("w", encoding="utf8") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(
            [
                "edition",
                "position",
                "component",
                "host",
                "flagged",
                "tested",
                "published",
                "proposed",
                "controls",
                "published_targets",
                "proposed_targets",
            ]
        )
        for k in keys:
            writer.writerow(
                [
                    *k,
                    len(flagged[k]),
                    len(seen[k]),
                    len(affected[k]),
                    len(impact[k]),
                    *(" ".join(sorted(d[k])) or "-" for d in (flagged, affected, impact)),
                ]
            )
    print(
        len(keys),
        "groups,",
        len(control),
        "published,",
        len({(k[0], cp) for k in keys for cp in impact[k]}),
        "proposed",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reports", type=Path)
    p.add_argument("out", type=Path)
    group(**vars(p.parse_args()))
