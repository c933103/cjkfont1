"""Unencoded symbol masters. Coordinates are in the 1000-unit CFF design grid."""

from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path
import pathops as po


def line(d, width):
    path = po.Path()
    parse_path(d, path.getPen())
    path.stroke(width, po.LineCap.BUTT_CAP, po.LineJoin.MITER_JOIN, 5)
    path.convertConicsToQuads(0.15)
    path.simplify()
    return path


def symbol_art(fonts, weight):
    out = {}
    widths = {}
    heights = {}
    jp, sc = fonts[0], fonts[2]
    stem = round(21 + (weight - 100) * 0.097)

    def save(key, path, width=1000):
        out[key] = RecordingPen()
        path.draw(out[key])
        widths[key] = width

    def master(font, c):
        g = font.get_nominal_glyph(c)
        path = po.Path()
        font.draw_glyph_with_pen(g, path.getPen())
        return path, font.get_glyph_h_advance(g)

    def combine(a, b):
        return po.op(a, b, po.PathOp.UNION)

    for name, c, font in [("figure", 48, jp), ("wide", 0xFF10, jp)] + (
        [("fixed", 48, fonts[5])] if len(fonts) > 5 else []
    ):
        zero, width = master(font, c)
        x, y, r, t = zero.bounds
        mid = (r + x) / 2
        cy = (t + y) / 2
        dx = (r - x) * 0.22
        dy = (t - y) * 0.38
        bar = line(f"M{mid-dx} {cy-dy} L{mid+dx} {cy+dy}", stem * 0.78)
        save("slash-" + name, combine(zero, bar), width)
        if name == "figure":
            bar = line(f"M{x-13} {y-65} L{r+13} {t+65}", stem * 0.86)
            save(
                "empty-long",
                combine(zero, bar).transform(1, 0, 0, 1, (1000 - width) / 2, 0),
            )
    for name, c, corner, opening in [
        ("open", 0x2018, 0xFE41, True),
        ("close", 0x2019, 0xFE42, False),
        ("open2", 0x201C, 0xFE43, True),
        ("close2", 0x201D, 0xFE44, False),
    ]:
        # Width and sidebearings come from the matching weight.
        west, w = master(jp, c)
        east, e = master(sc, c)
        assert e == 1000 and w < 1000
        save("west-" + name, west, w)
        save("east-" + name, east)
        save("east-" + name + ".vert", master(jp, corner)[0])
        x, y, r, t = west.bounds
        narrow = round(r - x + 104)
        save("sibe-" + name, west.transform(1, 0, 0, 1, 52 - x, 835 - t), narrow)
        save(
            "sibe-" + name + ".vert",
            west.transform(1, 0, 0, 1, (90 - x if opening else 910 - r), 835 - t),
        )
        heights["sibe-" + name + ".vert"] = round(t - y + 96)
        save("west-" + name + ".vert", west.transform(0, -1, 1, 0, 120, 880))
        heights["west-" + name + ".vert"] = w

    def draw(key, *recipes):
        shape = po.Path()
        for d in recipes:
            shape = combine(shape, line(d, stem))
        save(key, shape)

    cap = "M250 70 V450 C250 785 750 785 750 450 V70"
    cup = "M250 690 V310 C250 -25 750 -25 750 310 V690"
    for key, d, y in [("cap-serif", cap, 70), ("cup-serif", cup, 690)]:
        draw(key, d, f"M145 {y} H355", f"M645 {y} H855")

    def lazy(y, flip=False):
        k = -1 if flip else 1
        return f"M194 {y-k*77} C35 {y+k*13} 214 {y+k*280} 399 {y+k*92} L601 {y-k*92} C786 {y-k*280} 965 {y-k*13} 806 {y+k*77}"

    draw("lazy-reverse", lazy(380, True))
    draw("lazy-equal", lazy(528), "M125 204 H875")
    draw("lazy-pair", lazy(578), lazy(182))
    for mirror, sign in [(False, "less"), (True, "greater")]:

        def reflect(key, path):
            if mirror:
                path = path.transform(-1, 0, 0, 1, 1000, 0)
            save(key, path)

        a = line("M775 785 L205 555 L775 325", stem)
        b = line("M239 167 C232 508 745 -55 764 170", stem)
        reflect(sign + "-wave", combine(a, b))
        a = line("M758 828 L242 713 L758 598 M242 162 L758 47 L242 -68", stem * 0.68)
        b = line("M245 553 L755 388 M245 372 L755 207", stem * 0.70)
        reflect(sign + "-stack", combine(a, b))
        a = line("M785 746 H460 C115 746 115 287 460 287 H785 M200 107 H785", stem)
        # Slash keeps the same direction for subset and superset.
        if mirror:
            a = a.transform(-1, 0, 0, 1, 1000, 0)
        save(sign + "-slash", combine(a, line("M409 -11 L591 416", stem)))
    circle = "M850 380 C850 573 693 730 500 730 S150 573 150 380 S307 30 500 30 S850 187 850 380 Z"
    draw("rim-plus", circle, "M278 380 H722 M500 158 V602")
    draw("rim-times", circle, "M343 223 L657 537 M343 537 L657 223")
    return out, widths, heights


def hooked_top(jp):
    """Preserve the Noto Sans design except the detached rising stroke."""
    source = po.Path()
    jp.draw_glyph_with_pen(jp.get_variation_glyph(0x59FF, 0xE0102), source.getPen())
    keep = po.Path()
    detached = []
    for contour in source.contours:
        x, y, r, t = contour.bounds
        if r < 360 and 350 < y < 420 and t < 630:
            detached.append(contour)
        else:
            keep.addPath(contour)
    (part,) = detached
    width = abs(part.area) / 313
    # The lower endpoint turns down in MJ009691. Keep room for the
    # strokes of the lower component and the dot at the upper left.
    bar = line(
        f"M68 525 Q136 495 160 531 L{288-0.49*width} {655-0.50*width}", width * 0.71
    )
    leg = line("M154 524 L129 407", width * 0.80)
    for p in (bar, leg):
        keep = po.op(keep, p, po.PathOp.UNION)
    out = RecordingPen()
    keep.draw(out)
    return out
