"""Exercise the shared layout with real Marks v2 Regular and Bold collections."""
from itertools import product
from pathlib import Path
import sys
from xml.etree import ElementTree

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen

from demo_layout_marks import faces, mark_path, render
from demo_mixed_styles import CASES, PAIRS, sample, slanted
from layout_marks import Run, layout
from name_title_marks import REGIONS
from test_layout_marks import raw


def outline(font, gid):
    pen = SVGPathPen(None)
    font.draw_glyph_with_pen(gid, pen)
    return pen.getCommands()


def native_marks(text, font, vertical):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.direction = "ttb" if vertical else "ltr"
    hb.shape(font, buf)
    return [outline(font, g.codepoint) for g, p in zip(buf.glyph_infos, buf.glyph_positions)
            if p.x_advance == p.y_advance == 0 and font.get_glyph_extents(g.codepoint).width]


def check_case(regular, middle, size, angle, pair, bare, options, *, weight=False):
    runs = sample(regular, middle, pair, size, bare)
    source = "".join(r.text for r in runs)
    vertical = options["vertical"]
    result = layout(runs, **options)
    assert result.source == source
    assert [p.cluster.run for p in result.placements] == [0, 1, 2]
    assert [p.pos for p in result.placements] == [0, 1, 1 + size / 16]
    frag, = result.fragments
    assert (frag.start, frag.end, frag.span.kind) == (0, 2 + size / 16, pair[2])
    glyph, = result.placements[1].cluster.glyphs
    assert glyph.gid == middle.get_nominal_glyph(ord(runs[1].text)) != 0
    if weight or angle:
        original = regular.get_nominal_glyph(ord(runs[1].text))
        assert outline(middle, glyph.gid) != outline(regular, original)
    if weight:
        assert raw(runs, vertical) == (5, 0)
        expected = native_marks(source, regular, vertical)
        assert len(expected) == 3 and expected == native_marks(source, middle, vertical)
        ref, = layout([Run(source, regular)], **options).fragments
        # The only allowed difference is a rigid shift for ink clearance.
        assert mark_path(frag._replace(depth=ref.depth), vertical) == mark_path(ref, vertical)

    # Check the actual paths, independent of the layout's cached clearance.
    svg = ElementTree.fromstring(render(runs, 0, 0, 16, vertical=vertical,
                                       marked=options["marked"], region=options["region"]))
    _, changed, _, stroke = list(svg)
    assert changed.get("d") == outline(middle, glyph.gid)
    scale = size / 16 / middle.face.upem
    assert changed.get("transform").endswith(f"scale({scale} {-scale})")
    assert float(stroke.get("stroke-width")) == .032
    assert stroke.get("d") == mark_path(frag, vertical)
    depths = []
    for point in stroke.get("d")[1:].split(" L"):
        x, y = map(float, point.split(","))
        depths.append(-x if vertical else y)
    nominal = (.38 if vertical else 0) + (.284 if pair[2] == "primary" else .194)
    extent = .016 + (0 if pair[2] == "name" else .032)
    required = nominal
    for placed in result.placements:
        c = placed.cluster
        run = runs[c.run]
        g, = c.glyphs
        pen = BoundsPen(None)
        run.font.draw_glyph_with_pen(g.gid, pen)
        low = pen.bounds[0 if vertical else 1] * run.size / run.font.face.upem
        ink = (-g.x if vertical else g.y) - low
        required = max(required, ink + .06 + extent)
        assert min(depths) - .016 - ink >= .06 - 1e-5
    assert abs(frag.depth - required) < 1e-8


def check_combined(regular, bold, fallback):
    tilted = slanted(bold, 12)
    for vertical in (False, True):
        runs = [Run("《\ufe00李", regular), Run("〈\ufe00馬", tilted, 1.5),
                Run("〉\ufe00", regular), Run("𠀀", fallback, .75), Run("》\ufe00", regular)]
        result = layout(runs, region="HK", vertical=vertical, width=2.625, tracking=.125)
        assert [p.line for p in result.placements] == [0, 0, 1]
        a, b, inner = result.fragments
        assert (a.end, b.end, inner.start, inner.end) == (2.625, .75, 1.125, 2.625)
        assert a.first and not a.last and not b.first and b.last
        assert a.depth - inner.depth >= .112 - 1e-9
        assert a.depth > b.depth
        # The scaled cluster must affect the break decision itself.
        smaller = layout(runs, region="HK", vertical=vertical, width=2.49)
        assert [p.line for p in smaller.placements] == [0, 1, 1]
    for invalid in (0, -1, float("inf"), float("nan")):
        try:
            layout([Run("甲", regular, invalid)], region="HK")
        except ValueError:
            continue
        raise AssertionError("invalid size accepted")


def main(regular_root, bold_root):
    weights = styles = 0
    for region, marked in product(REGIONS, (False, True)):
        regular, fallback = faces(regular_root, region, marked)
        bold = next(faces(bold_root, region, marked, "Bold"))
        for vertical, pair in product((False, True), PAIRS):
            options = dict(region=region, marked=marked, vertical=vertical)
            for bare in ((False, True) if marked else (False,)):
                check_case(regular, bold, 16, 0, pair, bare, options, weight=True)
                weights += 1
                for size, angle in CASES:
                    check_case(regular, slanted(regular, angle), size, angle, pair, bare, options)
                    styles += 1
        if region == "HK" and not marked:
            check_combined(regular, bold, fallback)
    print("PASS", weights, "weight cases,", styles, "size/slant cases, combined layout and guards")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
