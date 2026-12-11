"""Check fixed drawings against labelled Unicode figures after local construction."""

import argparse
from collections import defaultdict, Counter
import csv
import hashlib
from pathlib import Path
import sqlite3
import sys
import zlib

import freetype as ft
from PIL import Image
import numpy as np

from local_drawing import WORK, SOURCES, REGIONS, STYLES, read_targets

sys.path.insert(0, str(WORK / "hk-growth"))
from assess_release import counter_signature, distance, tsv, write_rows
from chart import chart_images, normalized
from evidence import bitmap, checked


def index(inputs, db):
    pins = WORK / "hk-growth/references.sha256"
    for line in pins.read_text().splitlines():
        sha, name = line.split()
        if name.startswith("U") and name.endswith(".pdf"):
            checked(inputs / name, sha)
    figures = chart_images(inputs, read_targets().keys())
    with sqlite3.connect(db) as con:
        con.execute(
            "CREATE TABLE IF NOT EXISTS figures(cp INTEGER,source TEXT,chart TEXT,page INTEGER,image BLOB,PRIMARY KEY(cp,source,chart,page))"
        )
        con.execute("DELETE FROM figures")
        con.executemany(
            "INSERT INTO figures VALUES(?,?,?,?,?)",
            (
                (cp, s, c, p, zlib.compress(im.tobytes()))
                for cp, records in figures.items()
                for c, p, s, im in records
            ),
        )
    print("Charted targets", len(figures), flush=True)


def source_region(source):
    # KP and UK are separate IRG sources; SAT is a separate submission series.
    if source.startswith(("KP", "UK")):
        return None
    return next((k for k, v in SOURCES.items() if source.startswith(v)), None)


def thumb(im):
    return (
        np.asarray(
            Image.fromarray(im).resize((24, 24), Image.Resampling.BOX), dtype=np.float32
        ).ravel()
        / 255
    )


def features(files, variable, wanted):
    images = {}
    for file in files:
        face = ft.Face(str(file))
        if variable:
            face.set_var_design_coords([400])
        for cp, gid in face.get_chars():
            if cp in wanted and gid:
                assert cp not in images
                images[cp] = normalized(bitmap(face, cp))
    return images


def review(folder, db, published, out, style, region):
    rows = tsv(folder / f"{style}-{region}.tsv")
    wanted = {int(r["target"][2:], 16) for r in rows if r["status"] == "regional analogy"}
    local = features(folder.glob("*.ttf"), True, wanted)
    assert set(local) == wanted
    if published:
        import uharfbuzz as hb

        files = list(published.glob("*.otf"))
        # Every face has its own prior inventory. Empty directories must not turn
        # every code point into a reported addition.
        expected = "CJKFont1" + style + region + "Part"
        if not files or any(not p.stem.startswith(expected) for p in files):
            raise ValueError(f"Missing or wrong baseline for {style} {region}")
        repertoire = set().union(*(set(hb.Face(p.read_bytes()).unicodes) for p in files))
        if len(repertoire) < 30000 or not {ord("一"), ord("山")} <= repertoire:
            raise ValueError(f"Incomplete baseline for {style} {region}")
        old = features(files, False, wanted)
    else:
        old = {}
    target = read_targets()
    refs = defaultdict(list)
    peers = defaultdict(set)
    with sqlite3.connect(db) as con:
        for cp, src, chart, p, blob in con.execute("SELECT * FROM figures ORDER BY cp,source"):
            im = np.frombuffer(zlib.decompress(blob), dtype="uint8").reshape(88, 88)
            refs[cp].append((src, chart, p, im, thumb(im), counter_signature(im)))
    for cp in refs:
        form = target[cp]
        for side in (1, 2):
            peers[form[0], side, form[side]].add(cp)
    results = []
    for cp in sorted(wanted):
        form = target[cp]
        im = local[cp]
        values = refs.get(cp, [])
        native = [v for v in values if source_region(v[0]) == region]
        relevant = native or values
        others = (peers[form[0], 1, form[1]] | peers[form[0], 2, form[2]]) - {cp}
        small = thumb(im)
        nearest = sorted(others, key=lambda j: min(np.mean((v[4] - small) ** 2) for v in refs[j]))[
            :4
        ]
        wrong, foil = min(
            ((distance(im, r[3]), j) for j in nearest for r in refs[j]), default=(0, None)
        )
        holes = counter_signature(im)
        choices = [(distance(im, v[3]), v) for v in relevant if v[5] == holes]
        good = False
        chosen = None
        score = None
        margin = None
        if choices:
            score, chosen = min(choices, key=lambda item: (item[0], item[1][0]))
            margin = wrong - score if foil else None
            # A nominal match to the least dissimilar rival is insufficient for admission.
            good = margin is not None and margin > 0 and score <= 1.6
        status = ("local-source comparison" if native else "regional analogy") if good else "held"
        prior = old.get(cp)
        results.append(
            dict(
                style=style,
                region=region,
                target=f"U+{cp:X}",
                status=status,
                local_target_sources=" ".join(v[0] for v in native),
                all_target_sources=" ".join(v[0] for v in values),
                comparison=chosen[0] if chosen else "",
                chart=chosen[1] if chosen else "",
                page=chosen[2] if chosen else "",
                ink_distance=round(score, 3) if score is not None else "",
                enclosures=holes,
                foil=f"U+{foil:X}" if foil else "",
                margin=round(margin, 3) if margin is not None else "",
                previous_mapping=(
                    "present" if cp in old else ("missing" if published else "unmeasured")
                ),
                previous_distance_to_same_source=(
                    round(distance(prior, chosen[3]), 3) if prior is not None and chosen else ""
                ),
                previous_enclosures=counter_signature(prior) if prior is not None else "",
            )
        )
    write_rows(out, results)
    print(style, region, Counter(r["status"] for r in results), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="mode", required=True)
    s = subs.add_parser("index")
    s.add_argument("inputs", type=Path)
    s.add_argument("db", type=Path)
    s = subs.add_parser("review")
    for arg in ("folder", "db", "out"):
        s.add_argument(arg, type=Path)
    s.add_argument("style", choices=STYLES)
    s.add_argument("region", choices=REGIONS)
    s.add_argument("--published", type=Path)
    args = vars(p.parse_args())
    if args.pop("mode") == "index":
        index(**args)
    else:
        review(**args)
