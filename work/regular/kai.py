"""Editable brush strokes for the HK Regular Kai drawing study.

Coordinates use the 1000-unit Noto Serif HK em and a y-up baseline. The h
instructions follow horizontal edges measured in the actual source glyph.
Other anchors are annotated in kai-strokes.txt against the same drawings.
"""
from math import hypot
from pathlib import Path

import pathops
from fontTools.pens.recordingPen import RecordingPen
from fontTools.misc.transform import Transform


def horizontal_edges(glyph):
    outline = RecordingPen()
    glyph.draw(outline)
    edges = []
    point = start = None
    for op, args in outline.value:
        end = start if op == "closePath" else args[-1]
        if op in ("lineTo", "closePath") and point[1] == end[1] and abs(point[0] - end[0]) >= 75:
            edges.append((min(point[0], end[0]), max(point[0], end[0]), end[1]))
        if op == "moveTo":
            start = end
        point = end
    return edges


def source_horizontal(edges, y):
    nearby = [e for e in edges if abs(e[2] - y) <= 36]
    if not nearby:
        raise ValueError(f"No source horizontal near {y}")
    return min(e[0] for e in nearby), sum(e[2] for e in nearby) / len(nearby), max(e[1] for e in nearby)


# Positions along the stroke are fractions of its length. Transverse offsets
# are measured in stroke widths. A second displacement on long falling strokes
# follows the brush as it turns and lifts.
CONTOURS = {
    "h": [
        ("M", 0,.03), ("L", .028,.32), ("C", .11,.14, .18,.10, .35,.13),
        ("C", .60,.15, .81,.31, .91,.55), ("C", .95,.60, 1.01,.38, 1,.02),
        ("C", .99,-.20, .97,-.28, .92,-.26), ("C", .60,-.18, .29,-.36, .08,-.50),
        ("C", .045,-.51, .012,-.22, 0,.03)],
    "hook": [
        ("M",0,-.49),("C",.02,-.14,.04,.35,.065,.55),("C",.19,.30,.69,.23,.85,.29),
        ("C",.94,.38,.99,.11,1,-.45),("C",.95,-.63,.91,-1.32,.865,-2.05),
        ("L",.846,-2.01),("C",.871,-1.12,.898,-.56,.869,-.49),
        ("C",.69,-.39,.19,-.35,.055,-.33),("L",0,-.49)],
    "v": [
        ("M",0,-.48),("C",.006,-.22,.024,.30,.067,.57),("C",.18,.38,.68,.24,.89,.26),
        ("C",.95,.24,.99,.06,1,-.19),("C",1,-.32,.97,-.49,.91,-.52),
        ("C",.63,-.37,.20,-.32,.065,-.32),("L",0,-.48)],
    "needle": [
        ("M",0,-.49),("C",.01,-.20,.025,.33,.065,.58),("C",.20,.31,.64,.26,.79,.24),
        ("C",.90,.18,.98,-.06,1,-.26),("C",.90,-.34,.85,-.45,.78,-.45),
        ("C",.46,-.33,.19,-.32,.06,-.32),("L",0,-.49)],
    "pie": [
        ("M",0,-.43),("C",.014,-.13,.026,.35,.085,.61),("C",.22,.24,.52,.15,.74,.13),
        ("C",.86,.11,.95,.04,1,-.09),("C",.83,-.21,.60,-.42,.37,-.53),
        ("C",.19,-.55,.07,-.42,0,-.43)],
    "na": [
        ("M",0,.07),("C",.14,.18,.37,.17,.63,.35),("C",.79,.43,.90,.23,1,.15),
        ("C",.93,-.03,.84,-.35,.76,-.61),("C",.70,-.78,.64,-.67,.57,-.50),
        ("C",.28,-.16,.12,-.01,0,.07)],
    "rise": [
        ("M",0,.12),("L",.05,.53),("C",.20,.40,.63,.12,1,.01),
        ("C",.76,-.16,.30,-.31,.08,-.46),("L",0,.12)],
    "dot": [
        ("M",0,.04),("C",.19,.13,.51,.53,.72,.48),("C",.92,.43,1,.15,.99,-.19),
        ("C",.96,-.52,.77,-.66,.63,-.50),("C",.45,-.31,.21,-.07,0,.04)],
}


def stroke(pen, kind, points, strength):
    x, y, ex, ey = points
    dx, dy = ex - x, ey - y
    length = hypot(dx, dy)
    nx, ny = -dy / length, dx / length
    width = {"h":65, "v":78, "needle":78, "pie":77, "na":86, "dot":80, "hook":80, "rise":67}[kind] * strength
    bend = {"h":-.006, "pie":.09, "na":-.075}.get(kind, 0) * length
    for op, *coords in CONTOURS[kind]:
        pts = []
        for i in range(0, len(coords), 2):
            t, spread = coords[i:i + 2]
            offset = spread * width + 4 * t * (1 - t) * bend
            pts.append((x + dx*t + nx*offset, y + dy*t + ny*offset))
        {"M":pen.moveTo, "L":pen.lineTo, "C":pen.curveTo}[op](*pts)
    pen.closePath()


def brush_outline(strokes):
    path = pathops.Path()
    pen = path.getPen()
    fit = Transform(.93, 0, 0, .93, 36, 26)
    for kind, (x, y, ex, ey), weight in strokes:
        start = fit.transformPoint((x, y))
        end = fit.transformPoint((ex, ey))
        stroke(pen, kind, (*start, *end), weight)
    recording = RecordingPen()
    pathops.simplify(path, clockwise=False).draw(recording)
    return recording


def stroke_designs(font):
    source = font.getGlyphSet()
    cmap = font.getBestCmap()
    designs = {}
    for line in Path(__file__).with_name("kai-strokes.txt").read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        char, *commands = line.split("|")
        edges = horizontal_edges(source[cmap[ord(char)]])
        strokes = []
        for command in commands:
            op, *args = command.split()
            if op == "H":
                x, y, end = source_horizontal(edges, float(args[0]))
                # Slight rise and an inset accommodate the brush head and foot.
                center = (x + end) / 2
                length = (end - x) * (float(args[1]) if len(args) > 1 else 1)
                center += float(args[2]) if len(args) > 2 else 0
                x, end = center-length/2, center+length/2
                rise = min(42, (end-x) * .055)
                strokes.append(("h", (x+15, y-rise/2, end-10, y+rise/2), 1))
            elif op == "part":
                key, *args = args
                sx, sy, tx, ty, factor = map(float, args)
                trans = Transform(sx, 0, 0, sy, tx, ty)
                for kind, (x,y,ex,ey), weight in designs[key]:
                    strokes.append((kind, (*trans.transformPoint((x,y)), *trans.transformPoint((ex,ey))), weight*factor))
            else:
                strokes.append((op, tuple(map(float, args)), 1))
        designs[char] = strokes
    return designs


def draw_kai(font):
    return {ord(ch): brush_outline(strokes) for ch, strokes in stroke_designs(font).items()}
