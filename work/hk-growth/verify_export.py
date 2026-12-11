"""Check that each admitted Regular outline survives packaging and that 口 and 日 stay distinct."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import freetype as ft
import numpy as np
import uharfbuzz as hb
from fontTools.pens.recordingPen import RecordingPen
from scipy.ndimage import label


def signatures(parts, wanted):
    output = {}
    for path in parts:
        font = hb.Font(hb.Face(path.read_bytes()))
        for cp in set(font.face.unicodes) & wanted:
            pen = RecordingPen()
            font.draw_glyph_with_pen(font.get_nominal_glyph(cp), pen)
            content = json.dumps(pen.value, separators=(",", ":")).encode()
            assert cp not in output
            output[cp] = hashlib.sha256(content).hexdigest()
    assert set(output) == wanted
    return output


def distinguish(parts):
    targets = {0x2A88C: 1, 0x2C058: 2}
    seen = set()
    for part in parts:
        face = ft.Face(str(part))
        face.set_pixel_sizes(0, 96)
        for cp, expected in targets.items():
            if not face.get_char_index(cp):
                continue
            seen.add(cp)
            face.load_char(cp, ft.FT_LOAD_RENDER | ft.FT_LOAD_NO_HINTING)
            ink = face.glyph.bitmap
            mask = np.zeros((96, 96), dtype=np.uint8)
            x = face.glyph.bitmap_left
            y = 85 - face.glyph.bitmap_top
            mask[y : y + ink.rows, x : x + ink.width] = np.array(
                ink.buffer, dtype=np.uint8
            ).reshape(ink.rows, ink.pitch)[:, : ink.width]
            for split in range(27, 35):
                labels, n = label(np.pad(mask[:, :split] < 128, 1, constant_values=True))
                assert sum(v >= 6 for v in np.bincount(labels.ravel())[2:]) == expected, (
                    part,
                    cp,
                    split,
                )
    assert seen == set(targets)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("digest", type=Path)
    p.add_argument("parts", type=Path, nargs="+")
    args = p.parse_args()
    with args.digest.open() as f:
        expected = {int(r["target"], 16): r["sha256"] for r in csv.DictReader(f, delimiter="\t")}
    assert signatures(args.parts, set(expected)) == expected
    distinguish(args.parts)
    print(
        "Verified",
        len(expected),
        "screened outlines and both distinguishing strokes in the compatibility release.",
    )
