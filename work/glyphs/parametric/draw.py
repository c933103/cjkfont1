"""Editable, unencoded recipes in the 1000-unit Noto CJK design space."""

import csv
from itertools import groupby
from pathlib import Path

from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.misc.roundTools import otRound
import pathops

FORMS = Path(__file__).with_name("forms.tsv")


def contours(face, char):
    pen = RecordingPen()
    face.getGlyphSet()[face.getBestCmap()[ord(char)]].draw(pen)
    return [
        list(items)
        for keep, items in groupby(pen.value, lambda x: x[0] != "closePath")
        if keep
    ]


def part(out, ops, adjust=lambda x, y: (x, y)):
    for op, points in ops:
        getattr(out, op)(*(tuple(map(otRound, adjust(x, y))) for x, y in points))
    out.closePath()


def hook(sc, serif):
    """SC 元 top, crossbar, left fall and bent leg. The middle stem ends as in 干."""
    top, body = contours(sc, "元")
    (stem,) = contours(sc, "干")
    assert (len(body), len(stem)) == ((24, 21) if serif else (18, 16))
    out = RecordingPen()
    part(out, top)
    # Raise the lower horizontal to leave white space above both outer legs.
    lift = 71 if serif else 79
    end = -4 if serif else -2
    x1 = stem[2][1][0][0]
    x2 = stem[10 if serif else 5][1][0][0]
    if not 380 < x1 < x2 < 620:
        raise ValueError("Changed central stem")
    base = body[1][1][0][1] + lift
    bar = [(op, tuple((x, y + lift) for x, y in pts)) for op, pts in body]
    mid = stem[7:10] if serif else stem[3:5]
    part(
        out,
        bar[:2]
        + [("lineTo", ((x1, base),))]
        + mid
        + [("lineTo", ((x2, base),))]
        + bar[end:],
    )

    # Detach both legs at the original underside of the bar. Move their
    # uprights out without also shifting the outer tip or the hook terminal.
    def left(x, y):
        return x - min(90, max(0, (x - 100) * 0.47)), y

    def right(x, y):
        return x + min(82, max(0, (855 - x) * 0.49)), y

    part(out, [("moveTo", body[2][1])] + body[3:6], left)
    part(out, [("moveTo", body[6][1])] + body[7:end], right)
    return out


def ruby(jp, serif):
    """JP annotation design. Open the gap under the dot even at Black."""
    water1, water2, water3, king = contours(jp, "汪")
    original = contours(jp, "注")
    assert len(king) == (26 if serif else 20)
    out = RecordingPen()
    # Move left ink slightly inwards. The annotation has stronger white
    # channels than body text and a shorter, independently drawn dot.
    for contour in (water1, water2, water3):
        part(out, contour, lambda x, y: (x * 0.94 + 8, y * 0.96 + 14))
    if serif or len(original) == 5:
        dot = original[0]
    else:
        # The heavier Sans sources join the dot to the horizontal in 注.
        a = original[-1]
        assert len(a) == 25
        dot = [("moveTo", a[20][1])] + a[21:]
    part(out, dot, lambda x, y: (632 + (x - 605) * 0.91, 827 + (y - 840) * 0.81))

    # Shift entire horizontal bands. Preserve the original stem thickness.
    def band(x, y):
        return (
            x + (24 if serif and x < 400 else 0),
            y - (163 if y > 550 else 80 if y > 190 else 0),
        )

    part(out, king, band)
    return out


def rectangle(pen, x0, y0, x1, y1):
    assert x0 < x1 and y0 < y1
    pen.moveTo((x0, y0))
    pen.lineTo((x1, y0))
    pen.lineTo((x1, y1))
    pen.lineTo((x0, y1))
    pen.closePath()


def bars(pattern, weight):
    # As in the source black square, centre on (500,380) and use 800 units.
    out = RecordingPen()
    n = len(pattern)
    thickness = round({1: 143, 2: 133, 3: 111, 4: 102, 6: 80}[n] * weight)
    gap = round(138 + 26 * weight)
    pitch = min(246, (820 - thickness) / max(1, n - 1))
    for i, segments in enumerate(map(int, pattern)):
        y = otRound(380 + ((n - 1) / 2 - i) * pitch - thickness / 2)
        width = (800 - (segments - 1) * gap) / segments
        for j in range(segments):
            x = 100 + j * (width + gap)
            rectangle(out, otRound(x), y, otRound(x + width), y + thickness)
    return out


def rods(kind, value, weight):
    out = RecordingPen()
    width = round(81 * weight)
    a, b = width // 2, width - width // 2
    if kind in ("horizontal", "vertical"):
        count = value if value <= 5 else value - 5
        if kind == "horizontal":
            if value > 5:
                top = 0 + 148 * (count - 1)
                rectangle(out, 500 - a, top, 500 + b, 764)
            else:
                top = 380 + 74 * (count - 1)
            for i in range(count):
                y = top - i * 148
                rectangle(out, 124, y - a, 876, y + b)
        else:
            if value > 5:
                rectangle(out, 124, 760 - width, 876, 760)
            for i in range(count):
                x = 500 + 158 * i - 79 * (count - 1)
                rectangle(out, x - a, 0, x + b, 760 if value <= 5 else 760 - a)
    elif kind == "tally":
        rectangle(out, 65, 809 - width, 935, 809)
        if value >= 2:
            rectangle(out, 500 - a, -50, 500 + b, 809 - a)
        if value >= 3:
            rectangle(out, 500, 400 - a, 878, 400 + b)
        if value >= 4:
            rectangle(out, 195 - a, -50, 195 + b, 381)
        if value == 5:
            rectangle(out, 56, -59, 944, -59 + width)
    elif kind == "slash":
        for x in ([500] if value == 1 else [200, 400, 600, 800]):
            rectangle(out, x - a, -22, x + b, 782)
        if value == 5:
            rectangle(TransformPen(out, (1, 0.26, 0, 1, 0, 250)), 40, -a, 960, b)
    else:
        raise ValueError(kind)
    # Union intentional junctions so winding and counters survive conversion.
    path = pathops.Path()
    out.replay(path.getPen())
    path.simplify()
    result = RecordingPen()
    path.draw(result)
    return result


def artwork(sc, jp, family, weight):
    from signs import sign

    serif = family == "Serif"
    # Limit gain at heavy weights to preserve all six white/black intervals.
    scale = min(1.32, (1 + (weight - 400) * 0.00077) * (0.96 if serif else 1))
    result = {}
    with FORMS.open(encoding="utf-8") as source:
        for row in csv.DictReader(source, delimiter="\t"):
            key, kind, pattern = row.values()
            if key in result:
                raise ValueError(key)
            if kind == "hook":
                pen = hook(sc, serif)
            elif kind == "ruby":
                pen = ruby(jp, serif)
            elif kind == "sign":
                pen = sign(jp, pattern, serif)
            elif kind == "bars":
                pen = bars(pattern, scale)
            else:
                pen = rods(kind, int(pattern), scale)
            result[key] = pen
    return result
