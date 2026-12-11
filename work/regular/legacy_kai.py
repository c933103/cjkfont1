"""Reproduce previously released Kai transfers without treating a matching Serif CID as new Kai evidence."""

import csv
import hashlib
from functools import lru_cache
import json
from pathlib import Path
from fontTools.pens.t2CharStringPen import T2CharStringPen


def outline_digest(drawing):
    pen = T2CharStringPen(1000, None)
    drawing.replay(pen)
    return hashlib.sha256(
        json.dumps(pen.getCharString().program, separators=(",", ":")).encode()
    ).hexdigest()


@lru_cache(maxsize=1)
def recorded():
    with Path(__file__).with_name("legacy-kai-assignments.tsv").open() as f:
        return {
            (r["stage"], region, int(r["target"], 16), r["sha256"])
            for r in csv.DictReader(f, delimiter="\t")
            for region in r["regions"].split()
        }


def check_transfer(stage, region, cp, drawing):
    if (stage, region, cp, outline_digest(drawing)) not in recorded():
        raise ValueError(
            f"{region} Kai U+{cp:X} has no recorded Kai treatment for that edition. A shared Serif CID cannot approve a new assignment."
        )
