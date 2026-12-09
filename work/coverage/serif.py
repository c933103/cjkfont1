"""Reconstruct HK Serif drawings from identified, whole contours in the cloned TTC."""

import csv
from functools import lru_cache
from pathlib import Path
import sys

from fontTools.misc.transform import Transform
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "regular"))
from build import standalone


def drawings(font, recipes):
    gly = font.getGlyphSet()
    cmap = font.getBestCmap()

    @lru_cache(maxsize=1024)
    def contours(cp):
        r = RecordingPen()
        gly[cmap[cp]].draw(r)
        pieces = []
        part = None
        for op, pts in r.value:
            if op == "moveTo":
                part = RecordingPen()
            getattr(part, op)(*pts)
            if op == "closePath":
                bounds = BoundsPen(None)
                part.replay(bounds)
                pieces.append((part, bounds.bounds))
        return pieces

    for row in csv.DictReader(recipes.open(), delimiter="\t"):
        target = RecordingPen()
        limits = []
        for side in ("left", "right"):
            cp = int(row[side + "_donor"], 16)
            cut = int(row[side + "_cut"])
            dx, dy = int(row[side + "_dx"]), int(row[side + "_dy"])
            pen = TransformPen(target, Transform(1, 0, 0, 1, dx, dy))
            boxes = []
            pieces = contours(cp)
            if any(x0 < cut < x1 for _, (x0, y0, x1, y1) in pieces):
                break
            for piece, (x0, y0, x1, y1) in pieces:
                if (side == "left" and x1 <= cut) or (side == "right" and x0 >= cut):
                    piece.replay(pen)
                    boxes.append((x0 + dx, y0 + dy, x1 + dx, y1 + dy))
            if not boxes:
                break
            limits.append(
                (
                    min(b[0] for b in boxes),
                    min(b[1] for b in boxes),
                    max(b[2] for b in boxes),
                    max(b[3] for b in boxes),
                )
            )
        if len(limits) != 2:
            continue
        a, b = limits
        if not 9 <= b[0] - a[2] <= 100:
            continue
        if (
            min(a[0], b[0]) < -10
            or max(a[2], b[2]) > 1010
            or min(a[1], b[1]) < -125
            or max(a[3], b[3]) > 910
        ):
            continue
        yield int(row["target"], 16), target, row
