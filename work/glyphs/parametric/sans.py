"""Position selected strokes from unmerged Sans source contours."""

import csv
from collections import defaultdict
from contextlib import ExitStack
from functools import cache
from pathlib import Path
from fontTools.misc.roundTools import otRound
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
import pathops

HERE = Path(__file__).resolve().parent


def indices(text):
    for term in text.split(","):
        ends = term.split("-")
        yield from range(int(ends[0]), int(ends[-1]) + 1)


def shapes(weight, check):
    with ExitStack() as stack:

        @cache
        def source(region):
            path = (
                HERE.parents[2]
                / "Sans/Variable/TTF"
                / f"NotoSansCJK{region.lower()}-VF.ttf"
            )
            check(path)
            font = stack.enter_context(TTFont(path, lazy=True))
            return font.getBestCmap(), font.getGlyphSet(location={"wght": weight})

        @cache
        def contours(region, c):
            cmap, gs = source(region)
            p = RecordingPen()
            gs[cmap[ord(c)]].draw(p)
            groups = []
            for op, pts in p.value:
                if op == "moveTo":
                    groups.append([])
                groups[-1].append((op, pts))
            return groups

        parts = defaultdict(list)
        with (HERE / "sans.tsv").open(encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                key, region, c, sel, sx, sy, dx, dy = r.values()
                sx, sy, dx, dy = map(float, (sx, sy, dx, dy))
                path = pathops.Path()
                pen = path.getPen()
                strokes = contours(region, c)
                for i in indices(sel):
                    for op, pts in strokes[i]:

                        def point(x, y):
                            # Compress the space between bars more than the stroke itself.
                            if c == "忐" and i < 2:
                                return otRound(sx * x + dx), otRound(
                                    (y - (656 if i == 0 else 441)) * 0.79
                                    + (750 if i == 0 else 642)
                                )
                            # Both outside ends terminate exactly at the bottom of the bar.
                            if c == "屮" and i in (1, 2) and y < 240:
                                y = min(
                                    p[1] for _, points in strokes[0] for p in points
                                )
                            return otRound(sx * x + dx), otRound(sy * y + dy)

                        getattr(pen, op)(*(point(*p) for p in pts))
                path.simplify()
                parts[key].append(path)
        result = {}
        for key, layers in parts.items():
            path = layers[0]
            for layer in layers[1:]:
                hit = abs(pathops.op(path, layer, pathops.PathOp.INTERSECTION).area)
                if hit > 1:
                    raise ValueError(("component collision", weight, key, hit))
                path.addPath(layer)
            path.simplify()
            shape = RecordingPen()
            path.draw(shape)
            result[key] = shape
        return result
