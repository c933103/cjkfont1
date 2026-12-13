"""Create concise, comparable counts and ranked review queues from the per-edition files."""

import csv
from collections import Counter
from pathlib import Path
import sys


def read(file):
    with file.open() as f:
        yield from csv.DictReader(f, delimiter="\t")


def write(file, rows):
    with file.open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def report(root, out):
    out.mkdir(parents=True, exist_ok=True)
    totals = []
    priorities = []
    challenges = []
    candidates = set()
    for style in ("Sans", "Serif", "SansMono"):
        for region in ("JP", "KR", "SC", "TC", "HK"):
            edition = style + "-" + region
            folder = root / edition
            counts = Counter()
            for r in read(folder / "inventory.tsv"):
                counts[r["status"]] += 1
                if r["status"] == "awaits character comparison":
                    candidates.add(r["target"])
            # Count each missing character only against its sole outstanding role.
            for r in list(read(folder / "priorities.tsv"))[:10]:
                r["examples"] = " ".join(r.pop("targets").split()[:4])
                priorities.append(r)
            row = dict(
                edition=edition,
                scanned=counts.total(),
                upstream=counts["upstream"],
                previously_considered=counts["previous inventory"],
                one_missing_role=counts["missing one role"],
                two_missing_roles=counts["missing both roles"],
                no_description=counts["no structure"],
                conflicting_descriptions=counts["ambiguous structure"],
                needs_confirmation=counts["needs second description"],
                other_layout=counts["other layout"],
                competing_shapes=counts["competing local stroke structures"],
                fit_failed=counts["local contexts or variable fit disagree"],
                candidates=counts["awaits character comparison"],
            )
            if sum(list(row.values())[2:]) != row["scanned"]:
                raise ValueError("Unclassified code points")
            totals.append(row)
            for cohort in ("control", "challenge"):
                records = list(read(folder / (cohort + ".contrast.tsv")))
                previous = [r for r in records if r["legacy_pass"] == "True"]
                challenges.append(
                    dict(
                        edition=edition,
                        sample=cohort,
                        withheld=sum(1 for _ in read(folder / (cohort + ".tsv"))),
                        reconstructed=len(records),
                        old_pass=len(previous),
                        local_among_passes=sum(
                            r["regional_test"] == "local preference" for r in previous
                        ),
                        ambiguous_among_passes=sum(
                            r["regional_test"] == "ambiguous" for r in previous
                        ),
                        other_among_passes=sum(
                            r["regional_test"] == "other preference" for r in previous
                        ),
                        shared_among_passes=sum(r["regional_test"] == "shared" for r in previous),
                        indistinct_among_passes=sum(
                            r["regional_test"] == "indistinguishable" for r in previous
                        ),
                        persistent_counter_difference_among_passes=sum(
                            r["topology"] == "disagrees" for r in previous
                        ),
                    )
                )
    write(out / "coverage.tsv", totals)
    write(out / "priorities.tsv", priorities)
    write(out / "controls.tsv", challenges)
    releases = list(read(root / "release-checks.tsv"))
    for row in releases:
        row["topology"] = row.pop("topology")
    write(
        out / "review.tsv",
        [r for r in releases if r["topology"] != "matches" or r["shared_donor_controls"]],
    )
    print(
        len(candidates),
        "distinct candidate characters,",
        sum(r["candidates"] for r in totals),
        "edition assignments",
    )


if __name__ == "__main__":
    report(*map(Path, sys.argv[1:]))
