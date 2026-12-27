"""Paint Marks v2 paragraphs as standalone SVG with reusable outline paths."""
from html import escape
from math import ceil, pi, sin

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.teePen import TeePen

from layout_marks import AMPLITUDE, STROKE, radius


def mark_path(fragment, vertical):
    """Use Marks v2 geometry in em. Trim only true span ends, never run seams."""
    f = fragment
    trim = min(.07, (f.end - f.start) / 4)
    start = f.start + trim * f.first
    end = f.end - trim * f.last
    wave = f.span.kind != "name"
    steps = max(1, ceil((end - start) * 32)) if wave else 1
    points = []
    for i in range(steps + 1):
        pos = start + (end - start) * i / steps
        depth = f.depth - (AMPLITUDE * sin(4 * pi * (pos - f.start)) if wave else 0)
        x, y = (-depth, pos) if vertical else (pos, depth)
        points.append(f"{x:.5f},{y:.5f}")
    return "M" + " L".join(points)


def document(runs, paragraph, *, vertical=False, em=48, metadata=""):
    """Fit each line to its ink, advances and decorations. Vertical columns run RTL."""
    outlines = {}
    rows = [[] for _ in range(paragraph.lines)]
    # cross-axis distances on the previous and next sides of each baseline
    bands = [[.5, .5] if vertical else [.88, .12] for _ in rows]
    lo = hi = 0

    def fit(line, x0, y0, x1, y1):
        nonlocal lo, hi
        start, end, before, after = (y0, y1, x1, -x0) if vertical else (x0, x1, -y0, y1)
        lo, hi = min(lo, start), max(hi, end)
        prev, nxt = bands[line]
        bands[line] = [max(prev, before), max(nxt, after)]

    for c, line, pos in paragraph.placements:
        run = runs[c.run]
        font = run.font
        sx, sy = (run.size / scale for scale in font.scale)
        hi = max(hi, pos + c.advance)
        for gid, dx, dy in c.glyphs:
            if not gid:
                raise ValueError(f"missing shaped glyph at code point offset {c.start}")
            key = (font, gid)
            if key not in outlines:
                pen, bounds = SVGPathPen(None), BoundsPen(None)
                font.draw_glyph_with_pen(gid, TeePen(pen, bounds))
                outlines[key] = f"g{len(outlines)}", pen.getCommands(), bounds.bounds
            ident, _, box = outlines[key]
            if box is None:
                continue
            x, y = (dx, dy + pos) if vertical else (dx + pos, dy)
            left, bottom, right, top = box
            fit(line, x + left*sx, y - top*sy, x + right*sx, y - bottom*sy)
            rows[line].append(f'<use xlink:href="#{ident}" data-range="{c.start} {c.end}" '
                              f'transform="translate({x} {y}) scale({sx} {-sy})"/>')

    for frag in paragraph.fragments:
        band = bands[frag.line]
        band[1] = max(band[1], frag.depth + radius(frag.span))
        rows[frag.line].append(
            f'<path data-mark="{frag.span.kind}" data-range="{frag.span.start} {frag.span.end}" '
            f'd="{mark_path(frag, vertical)}" fill="none" stroke="currentColor" stroke-width="{STROKE}"/>')

    cursor = 0
    groups = []
    for row, (before, after) in zip(rows, bands):
        baseline = cursor + before
        x, y = (-baseline, 0) if vertical else (0, baseline)
        groups.append(f'<g transform="translate({x} {y})">{"".join(row)}</g>')
        cursor = baseline + after + .35
    cross = cursor - .35
    x, y, w, h = (-cross, lo, cross, hi-lo) if vertical else (lo, 0, hi-lo, cross)
    x, y, w, h = x-.4, y-.4, w+.8, h+.8
    defs = "".join(f'<path id="{i}" d="{path}"/>' for i, path, _ in outlines.values() if path)
    # XML parsers normalise literal carriage returns, including CRLF.
    title = escape(paragraph.source).replace("\r", "&#13;")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{w*em:.4f}" height="{h*em:.4f}" viewBox="{x} {y} {w} {h}" '
            'color="#142942" fill="currentColor" role="img">'
            f'<title>{title}</title><metadata>{escape(metadata)}</metadata>'
            f'<defs>{defs}</defs>{"".join(groups)}</svg>\n')
