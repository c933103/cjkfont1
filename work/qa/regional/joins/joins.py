"""Evidence for changes in internal stroke contact in the same component slot."""

import sys
from pathlib import Path
from functools import lru_cache
from collections import defaultdict
import json
import freetype as ft
import numpy as np
from scipy.ndimage import label
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "neighbours"))
from neighbours import (
    code,
    key,
    Native,
    shape,
    LANG,
    Descriptions,
    regional_secondary,
    source_structures,
)
from nesting import binary, bounds
from segments import partition, paint
from local_drawing import seams, difference
from treatment import bits
from study import cases_for


def signature(view):
    mask = view >= 128
    y, x = np.nonzero(mask)
    if not len(x):
        return
    crop = mask[y.min() : y.max() + 1, x.min() : x.max() + 1]

    def count(m):
        cc, _ = label(m)
        return int((np.bincount(cc.ravel())[1:] >= 6).sum())

    ink = bits(
        np.asarray(
            Image.fromarray(crop.astype("uint8") * 255).resize((48, 48), Image.Resampling.BOX)
        )
        >= 128
    )
    return (count(crop), count(np.pad(~crop, 1, constant_values=True)) - 1), ink


def raster(native, gid, indices):
    face = native.ft
    face.set_pixel_sizes(0, 256)
    face.load_glyph(gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_NO_BITMAP)
    return signature(paint(face.glyph.outline._FT_Outline, indices, 256, (0, 31)))


def overlap(x, y):
    return 2 * (x & y).bit_count() / max(1, x.bit_count() + y.bit_count())


def index(native, inputs, excluded):
    region = native.edition[1]
    local, forms, _ = source_structures(inputs)
    desc = Descriptions(
        (local, forms, regional_secondary(inputs / "cjkvi-ids.txt", region)), region
    )
    if set(cases_for(native, desc)) != excluded:
        raise ValueError("Control sample changed")
    ids = {shape(native.hb, cp, v) for cp in excluded for v in LANG.values()} - {0}

    @lru_cache(None)
    def split(gid, axis):
        _, boxes, spans = seams(native.ft, gid, axis)
        pair = partition(boxes, spans, axis == "⿱")
        if not pair:
            return
        b = [bounds([boxes[k] for k in ix]) for ix in pair[:2]]
        if any(min(u - x, v - y) < 130 for x, y, u, v in b):
            return
        return [(ix, box) for ix, box in zip(pair[:2], b)]

    measure = lru_cache(12000)(lambda gid, ix: raster(native, gid, ix))
    groups = defaultdict(list)
    for cp in sorted(set(desc.local) & native.cmap.keys() - excluded):
        f = desc.read(cp)
        if not binary(f):
            continue
        shaped = {r: shape(native.hb, cp, v) for r, v in LANG.items()}
        gid = shaped[region]
        if not gid or gid in ids:
            continue
        group = split(gid, f[0])
        if not group:
            continue
        for i, c in enumerate(f[1:]):
            groups[f[0] + str(i) + c].append((cp, f, gid, group, shaped))
    out = {}
    for role, items in groups.items():
        if len(items) < 2:
            continue
        i = int(role[1])
        anchors = []
        for cp, f, gid, pair, shaped in items:
            ix, box = pair[i]
            for alt in sorted(set(shaped.values()) - ids - {gid, 0}):
                b = split(alt, f[0])
                if not b or max(difference(b[j][1], pair[j][1]) for j in [0, 1]) > 85:
                    continue
                a1 = measure(gid, ix)
                a2 = measure(alt, b[i][0])
                if not a1 or not a2 or a1[0] == a2[0] or overlap(a1[1], a2[1]) < 0.44:
                    continue
                anchors.append((cp, alt, a2[0], a2[1]))
        if not anchors:
            continue
        samples = []
        for cp, f, gid, pair, shaped in items:
            ix, box = pair[i]
            v = measure(gid, ix)
            if v:
                samples.append((cp, f, gid, ix, box, v[0], v[1]))
        out[role] = [anchors, samples]
    return out


if __name__ == "__main__":
    folder, inputs, out = map(Path, sys.argv[1:])
    native = Native(*folder.name.split("-"))
    data = index(native, inputs, {code(t) for t in key(folder / "controls.tsv")})
    print(folder, len(data), sum(len(v[1]) for v in data.values()), flush=True)
    (out / (folder.name + ".json")).write_text(json.dumps(data, ensure_ascii=False))
