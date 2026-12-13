"""Extract pinned source-labelled charts once and check compiled studies independently."""

import hashlib
import sys
from pathlib import Path
import csv
import sqlite3
import zlib
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "local-forms"))
from review import (
    source_region,
    checked,
    chart_images,
    features,
    WORK,
    tsv,
    counter_signature,
    distance,
)
import numpy as np


def index(inputs, db, targets):
    pins = WORK / "hk-growth/references.sha256"
    for line in pins.read_text().splitlines():
        hash_, name = line.split()
        if name.startswith("U") and name.endswith(".pdf"):
            checked(inputs / name, hash_)
    with sqlite3.connect(db) as con:
        con.execute(
            "CREATE TABLE IF NOT EXISTS reference(cp INTEGER, label TEXT, chart TEXT, page INTEGER, pixels BLOB, PRIMARY KEY(cp,label,chart,page))"
        )
        # Never reuse glyph images from a previous reference snapshot.
        digest = hashlib.sha256(
            pins.read_bytes() + (WORK / "hk-growth/chart.py").read_bytes()
        ).hexdigest()
        con.execute("CREATE TABLE IF NOT EXISTS revision(hash TEXT)")
        if con.execute("SELECT hash FROM revision").fetchone() != (digest,):
            con.execute("DELETE FROM reference")
            con.execute("DELETE FROM revision")
            con.execute("INSERT INTO revision VALUES(?)", (digest,))
        found = {cp for cp, in con.execute("SELECT DISTINCT cp FROM reference")}
        remaining = targets - found
        if remaining:
            seen = chart_images(inputs, remaining)
            con.executemany(
                "INSERT INTO reference VALUES(?,?,?,?,?)",
                (
                    (cp, s, c, p, zlib.compress(im.tobytes()))
                    for cp, options in seen.items()
                    for c, p, s, im in options
                ),
            )
            print("Retrieved", len(seen), "of", len(remaining), flush=True)


def compare(studies, db, out, *, include=None):
    refs = defaultdict(list)
    with sqlite3.connect(db) as con:
        for cp, label, chart, page, pixels in con.execute(
            "SELECT * FROM reference ORDER BY cp,label"
        ):
            im = np.frombuffer(zlib.decompress(pixels), dtype="uint8").reshape((88, 88))
            refs[cp].append((label, chart, page, im, counter_signature(im)))
    with out.open("w") as f:
        writer = csv.writer(f, delimiter="\t", lineterminator="\n")
        writer.writerow(
            [
                "edition",
                "target",
                "method",
                "reference",
                "source",
                "chart",
                "page",
                "screen",
                "distance",
            ]
        )
        for folder in sorted(studies.glob("*-*")):
            if not folder.is_dir():
                continue
            region = folder.name.split("-")[1]
            rows = {
                int(r["target"][2:], 16): r
                for r in tsv(folder / "recipes.tsv")
                if (include(r) if include else r["method"] != "direct")
            }
            images = features(folder.glob("*.ttf"), True, rows.keys())
            assert rows.keys() == images.keys()
            for cp, r in rows.items():
                local = [v for v in refs[cp] if source_region(v[0]) == region]
                base = [folder.name, r["target"], r["method"]]
                im = images[cp]
                holes = counter_signature(im)
                if not refs[cp]:
                    writer.writerow([*base, "absent", "-", "-", "-", "unknown", "-"])
                    continue
                options = local or refs[cp]
                mismatch, score, label, chart, page = min(
                    (count != holes, distance(im, ref), s, c, p)
                    for s, c, p, ref, count in options
                )
                status = "enclosures" if mismatch else "distance" if score > 1.6 else "pass"
                writer.writerow(
                    [
                        *base,
                        "region" if local else "identity",
                        label,
                        chart,
                        page,
                        status,
                        round(score, 4),
                    ]
                )


if __name__ == "__main__":
    folder, inputs, db, out = map(Path, sys.argv[1:])
    targets = {
        int(r["target"][2:], 16)
        for path in folder.glob("*/recipes.tsv")
        for r in tsv(path)
        if r["method"] != "direct"
    }
    index(inputs, db, targets)
    compare(folder, db, out)
