"""Validate the assembled native outlines against the independent reference, per design and region."""

import csv, sys, tempfile, hashlib
from pathlib import Path
from artwork import Master, REGIONS, at, factor, mappings
from screen import trial, similarity, bitmap, SIZE
import freetype


def run(style, source, reference, out):
    rows = mappings(source)
    m = Master(style)
    ref = freetype.Face(str(reference))
    ref.set_pixel_sizes(0, SIZE)
    cache = {}
    refimgs = {}
    result = {}
    with tempfile.TemporaryDirectory() as tmp:
        for region in REGIONS:
            draw = {}
            keys = {}
            for r in rows:
                cp = int(r["target"], 16)
                if cp in m.maps[region]:
                    continue
                key = (
                    cp,
                    m.maps[region].get(int(r["first"], 16)),
                    m.maps[region].get(int(r["second"], 16)),
                )
                keys[cp] = key
                if key in cache:
                    continue
                pair = m.shape(r, region)
                cache[key] = None
                if pair:
                    draw[cp] = at(pair, factor(m.font, 400))
            if draw:
                fp = Path(tmp) / f"{region}.ttf"
                trial(fp, draw)
                face = freetype.Face(str(fp))
                face.set_pixel_sizes(0, SIZE)
                for r in rows:
                    cp = int(r["target"], 16)
                    if cp not in draw:
                        continue
                    if cp not in refimgs:
                        refimgs[cp] = bitmap(ref, cp)
                    pic = bitmap(face, cp)
                    w = refimgs[cp]
                    vertical = r["axis"] == "⿱"
                    if vertical:
                        pic = pic.T
                        w = w.T
                    a = list(map(int, r["first_box"].split()))
                    b = list(map(int, r["second_box"].split()))
                    cut = round(
                        (85 - (a[1] + b[3]) * SIZE / 2000)
                        if vertical
                        else (a[2] + b[0]) * SIZE / 2000
                    )
                    whole = similarity(pic, w)
                    parts = min(
                        similarity(pic[:, :cut], w[:, :cut]), similarity(pic[:, cut:], w[:, cut:])
                    )
                    if whole >= (0.94 if style == "Serif" else 0.87) and parts >= (
                        0.90 if style == "Serif" else 0.83
                    ):
                        cache[keys[cp]] = (whole, parts)
            passed = {cp: cache[key] for cp, key in keys.items() if cache.get(key)}
            result[region] = passed
            print(style, region, len(draw), len(passed), flush=True)
    with out.open("w") as f:
        wr = csv.writer(f, delimiter="\t", lineterminator="\n")
        wr.writerow(["target", "region", "whole", "sides"])
        for region, passed in result.items():
            for cp, (x, y) in sorted(passed.items()):
                wr.writerow([f"{cp:X}", region, f"{x:.4f}", f"{y:.4f}"])


if __name__ == "__main__":
    run(sys.argv[1], *map(Path, sys.argv[2:]))
