"""Find donor outlines for missing HK Serif characters using independent structural and visual checks."""

from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
import argparse
import re
import sys

import freetype
import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image
from scipy.ndimage import maximum_filter

SIZE = 96
ASCENT = 85
# Source character pairs with these components provide conventional narrow left forms.
LEFT = set(
    "亻氵扌木口日月女土忄王目石禾火虫米糸糹言訁金釒钅飠饣馬魚牜犭礻衤阜阝足⻊酉舟車革貝弓山彳巾耳歹身骨疒牙齒鸟氺冫立片方爿𧾷纟讠"
)
PATTERN = re.compile(r"^\^⿰([^{}？])([^{}？])\$(?:\(.*\))?$")


def pairs(file, left_forms=LEFT):
    results = {}
    for line in file.read_text(encoding="utf-8-sig").splitlines():
        if not line.startswith("U+"):
            continue
        fields = line.split("\t")
        matches = [PATTERN.fullmatch(value) for value in fields[2:]]
        if not matches or any(m is None for m in matches):
            continue
        structures = {m.groups() for m in matches}
        if len(structures) == 1:
            left, right = structures.pop()
            if left in left_forms:
                results[ord(fields[1])] = left, right
    return results


def bitmap(face, cp):
    face.load_char(
        cp, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_NO_BITMAP
    )
    slot = face.glyph
    b = slot.bitmap
    draw = np.zeros((SIZE, SIZE), dtype=np.uint8)
    if not b.rows or not b.width:
        return draw
    src = np.asarray(b.buffer, dtype=np.uint8).reshape(b.rows, b.pitch)[:, : b.width]
    x, y = slot.bitmap_left, ASCENT - slot.bitmap_top
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + b.width, SIZE), min(y + b.rows, SIZE)
    if x1 > x0 and y1 > y0:
        draw[y0:y1, x0:x1] = src[y0 - y : y1 - y, x0 - x : x1 - x]
    return draw


def component(image, lo, hi):
    cropped = image[:, lo:hi]
    y, x = np.nonzero(cropped > 75)
    if len(x) < 12:
        return None
    x0, x1, y0, y1 = int(x.min()), int(x.max() + 1), int(y.min()), int(y.max() + 1)
    sample = (
        np.asarray(Image.fromarray(cropped[y0:y1, x0:x1]).resize((30, 46), Image.Resampling.BOX))
        > 80
    )
    area = int(np.count_nonzero(sample))
    if area < 18:
        return None
    dilated = maximum_filter(sample, 3)
    return (x0 + lo, y0, x1 + lo, y1, sample, dilated, area)


def split(image):
    # An empty column separates whole painted components, including enclosed counters.
    blank = np.max(image, axis=0) < 12
    spans = []
    start = None
    for i in range(11, 60):
        if blank[i] and start is None:
            start = i
        elif not blank[i] and start is not None:
            spans.append((i - start, (start + i) // 2))
            start = None
    for width, cut in sorted(spans, reverse=True)[:3]:
        if not 17 <= cut <= 55:
            continue
        a, b = component(image, 0, cut), component(image, cut, SIZE)
        if a and b and a[3] - a[1] >= 35 and b[3] - b[1] >= 32:
            yield cut, a, b


def agreement(a, b):
    return min(np.count_nonzero(a[4] & b[5]) / a[6], np.count_nonzero(b[4] & a[5]) / b[6])


def shortlist(wanted, pool):
    result = []
    for donor in pool:
        a = donor[2]
        w, h = a[2] - a[0], a[3] - a[1]
        ww, hh = wanted[2] - wanted[0], wanted[3] - wanted[1]
        if not (0.79 <= ww / w <= 1.24 and 0.84 <= hh / h <= 1.17):
            continue
        if abs(a[1] - wanted[1]) > 13 or abs(a[0] - wanted[0]) > 13:
            continue
        if abs(a[6] - wanted[6]) > max(a[6], wanted[6]) * 0.24:
            continue
        similarity = agreement(a, wanted)
        if similarity < 0.88:
            continue
        score = similarity - 0.0008 * (abs(w - ww) + abs(h - hh) + abs(a[1] - wanted[1]))
        result.append((score, similarity, donor))
    return sorted(result, key=lambda r: (-r[0], r[2][0], r[2][1]))[:5]


def select(args):
    ids = pairs(args.ids)
    f = TTFont(args.source, fontNumber=4)
    original = set(f.getBestCmap())
    reference = TTFont(args.reference, lazy=True)
    witnessed = set(reference.getBestCmap())
    known = freetype.Face(str(args.source), index=4)
    witness = freetype.Face(str(args.reference))
    for face in (known, witness):
        face.set_pixel_sizes(0, SIZE)
    lefts, rights = defaultdict(list), defaultdict(list)
    # Sacrifice a deterministic set of existing glyphs as independent controls.
    controls = {cp for cp in ids.keys() & original & witnessed if cp % 29 == 0}
    for cp in sorted(ids.keys() & original - controls):
        left, right = ids[cp]
        for cut, a, b in split(bitmap(known, cp)):
            lefts[left].append((cp, cut, a))
            rights[right].append((cp, cut, b))
    # Many left radicals occur thousands of times. Sample deterministically across
    # the range of component sizes, keeping independent donor characters.
    for pool in [*lefts.values(), *rights.values()]:
        if len(pool) > 96:
            pool.sort(key=lambda d: (d[2][2] - d[2][0], d[2][3] - d[2][1], d[0]))
            pool[:] = [pool[i] for i in np.linspace(0, len(pool) - 1, 96, dtype=int)]
    unique = Counter(ids.values())
    target = (ids.keys() & witnessed) - original
    output = []
    validation = []
    for cp in sorted(target | controls):
        left, right = ids[cp]
        if unique[left, right] != 1 or not lefts[left] or not rights[right]:
            continue
        image = bitmap(witness, cp)
        best = None
        for _, a, b in split(image):
            l = shortlist(a, lefts[left])
            r = shortlist(b, rights[right])
            if not l or not r:
                continue
            # A rare component may have only one donor. Require a closer
            # match to the independent witness in that case.
            for group in (l, r):
                first = group[0]
                has_alternate = any(
                    other[2][0] != first[2][0] and agreement(first[2][2], other[2][2]) > 0.94
                    for other in group[1:]
                )
                if not has_alternate and first[1] < 0.94:
                    break
            else:
                score = min(l[0][0], r[0][0])
                if best is None or score > best[0]:
                    best = score, ((l[0], a), (r[0], b))
        if not best:
            continue
        row = []
        for match, wanted in best[1]:
            d, cut, src = match[2]
            # Keep stroke widths and heights from Noto. Only translate the component.
            dx = round(((wanted[0] + wanted[2] - src[0] - src[2]) / 2) * 1000 / SIZE)
            dy = round(((src[1] + src[3] - wanted[1] - wanted[3]) / 2) * 1000 / SIZE)
            row.extend([f"{d:X}", str(round(cut * 1000 / SIZE)), str(dx), str(dy)])
        record = [f"{cp:X}", left + right, *row, f"{best[0]:.4f}"]
        (validation if cp in controls else output).append(record)
    for file, rows in [(args.out, output), (args.controls, validation)]:
        file.write_text(
            "target\tcomponents\tleft_donor\tleft_cut\tleft_dx\tleft_dy\tright_donor\tright_cut\tright_dx\tright_dy\tscore\n"
            + "".join("\t".join(row) + "\n" for row in rows)
        )
    print(
        "donor candidates",
        len(original & ids.keys()),
        "missing examined",
        len(target),
        "selected",
        len(output),
        "held-out controls",
        len(validation),
        flush=True,
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ["source", "ids", "reference", "out", "controls"]:
        ap.add_argument(name, type=Path)
    select(ap.parse_args())
