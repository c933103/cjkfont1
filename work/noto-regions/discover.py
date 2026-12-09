"""Find whole, position-specific Noto components for previously unmapped Han characters."""

import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path
import re, sys
import freetype
import numpy as np
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "coverage"))
from select_serif import bitmap, component, agreement, SIZE, ASCENT

FIELDS = [
    "target",
    "axis",
    "components",
    "first",
    "first_cut",
    "first_box",
    "second",
    "second_cut",
    "second_box",
    "score",
]


def structures(path):
    result = {}
    pattern = re.compile(r"^\^([⿰⿱])([^{}？])([^{}？])\$(?:\(.*\))?$")
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.startswith("U+"):
            continue
        fields = line.split("\t")
        matches = [pattern.fullmatch(expr) for expr in fields[2:]]
        if matches and all(matches) and len({m.groups() for m in matches}) == 1:
            result[ord(fields[1])] = matches[0].groups()
    return result


def cuts(im):
    blank = np.max(im, axis=0) < 12
    runs = np.flatnonzero(np.diff(np.r_[False, blank, False].astype(int))).reshape(-1, 2)
    for a, b in sorted(runs, key=lambda run: run[0] - run[1]):
        cut = (a + b) // 2
        if not 15 <= cut <= 75:
            continue
        first, last = component(im, 0, cut), component(im, cut, SIZE)
        if first and last and first[3] - first[1] > 24 and last[3] - last[1] > 24:
            yield int(cut), first, last


def island_cuts(im):
    from scipy.ndimage import label, find_objects

    labels, n = label(im > 60, structure=np.ones((3, 3)))
    if n < 2:
        return
    boxes = find_objects(labels)
    centers = [(box[1].start + box[1].stop) / 2 for box in boxes]
    order = sorted(range(n), key=centers.__getitem__)
    choices = []
    for i in range(1, n):
        low, high = centers[order[i - 1]], centers[order[i]]
        cut = (low + high) / 2
        if 15 <= cut <= 76 and high - low >= 3:
            choices.append((high - low, cut, i))
    for _, cut, i in sorted(choices, reverse=True)[:3]:
        mask = np.isin(labels, [j + 1 for j in order[:i]])
        a = component(np.where(mask, im, 0), 0, SIZE)
        b = component(np.where(mask, 0, im), 0, SIZE)
        if a and b and a[2] < b[2] and a[0] < b[0] and a[3] - a[1] > 22 and b[3] - b[1] > 22:
            yield round(cut), a, b


def best(pool, target):
    tx, ty, tx1, ty1 = target[:4]
    tw, th = tx1 - tx, ty1 - ty
    winner = None
    for cp, cut, g in pool:
        x, y, x1, y1 = g[:4]
        w, h = x1 - x, y1 - y
        if not 0.83 <= tw / w <= 1.21 or not 0.83 <= th / h <= 1.21:
            continue
        overlap = agreement(target, g)
        if overlap < 0.92:
            continue
        rating = (
            overlap - 0.0009 * (abs(w - tw) + abs(h - th)) - 0.0005 * (abs(x - tx) + abs(y - ty))
        )
        if winner is None or rating > winner[0]:
            winner = (rating, cp, cut)
    return winner


def box(data, vertical):
    x, y, r, b = data[:4]
    if vertical:
        x, y, r, b = y, x, b, r
    return " ".join(str(round(v * 1000 / SIZE)) for v in (x, ASCENT - b, r, ASCENT - y))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for n in ["source", "ids", "reference", "output"]:
        parser.add_argument(n, type=Path)
    parser.add_argument("--islands", action="store_true")
    args = parser.parse_args()
    ids = structures(args.ids)
    partitions = island_cuts if args.islands else cuts
    with TTFont(args.source, fontNumber=4) as f:
        native = set(f.getBestCmap())
    with TTFont(args.reference) as f:
        attested = set(f.getBestCmap())
    donors = freetype.Face(str(args.source), index=4)
    ref = freetype.Face(str(args.reference))
    for face in [donors, ref]:
        face.set_pixel_sizes(0, SIZE)
    counts = Counter(ids.values())
    pools = defaultdict(list)
    for cp in sorted(native & ids.keys()):
        direction, l, r = ids[cp]
        im = bitmap(donors, cp)
        for cut, a, b in partitions(im.T if direction == "⿱" else im):
            pools[direction, 0, l].append((cp, cut, a))
            pools[direction, 1, r].append((cp, cut, b))
    for pool in pools.values():
        if len(pool) > 80:
            pool.sort(key=lambda d: (d[2][2] - d[2][0], d[2][3] - d[2][1], d[0]))
            pool[:] = [pool[i] for i in np.linspace(0, len(pool) - 1, 80, dtype=int)]
    with args.output.open("w") as output:
        writer = csv.writer(output, delimiter="\t", lineterminator="\n")
        writer.writerow(FIELDS)
        for cp in sorted(ids.keys() & attested - native):
            direction, l, r = ids[cp]
            if (
                counts[direction, l, r] != 1
                or not pools[direction, 0, l]
                or not pools[direction, 1, r]
            ):
                continue
            im = bitmap(ref, cp)
            vertical = direction == "⿱"
            winner = None
            for _, a, b in partitions(im.T if vertical else im):
                p = best(pools[direction, 0, l], a)
                q = best(pools[direction, 1, r], b)
                if p is None or q is None:
                    continue
                rating = min(p[0], q[0])
                if winner is None or rating > winner[0]:
                    winner = (rating, p, q, a, b)
            if winner:
                rating, p, q, a, b = winner

                def split_at(v):
                    return round((ASCENT - v if vertical else v) * 1000 / SIZE)

                writer.writerow(
                    [
                        f"{cp:X}",
                        direction,
                        l + r,
                        f"{p[1]:X}",
                        split_at(p[2]),
                        box(a, vertical),
                        f"{q[1]:X}",
                        split_at(q[2]),
                        box(b, vertical),
                        f"{rating:.4f}",
                    ]
                )
    print("Candidate rows", len(args.output.read_text().splitlines()) - 1)


if __name__ == "__main__":
    main()
