"""Run against an unpacked CJKFont1-NTM-preview-Sans-Regular artifact."""
from itertools import product
from pathlib import Path
import sys

import uharfbuzz as hb

from layout_marks import Run, layout
from demo_layout_marks import faces, mark_path
from name_title_marks import REGIONS

PAIRS = (("＿\ufe00", "＿\ufe01", "name"), ("《\ufe00", "》\ufe00", "primary"),
         ("〈\ufe00", "〉\ufe00", "secondary"))


def raw(runs, vertical):
    advance = ink = 0
    for run in runs:
        s, f = run.text, run.font
        buf = hb.Buffer()
        buf.add_str(s)
        buf.guess_segment_properties()
        buf.direction = "ttb" if vertical else "ltr"
        hb.shape(f, buf)
        for info, p in zip(buf.glyph_infos, buf.glyph_positions):
            length = -p.y_advance if vertical else p.x_advance
            advance += run.size * length / f.scale[int(vertical)]
            if not length and f.get_glyph_extents(info.codepoint).width:
                ink += 1
    return advance, ink


def signature(result):
    return [(p.cluster.start, p.cluster.end, p.cluster.glyphs, p.cluster.advance,
             p.pos, p.line) for p in result.placements], result.fragments


def check(font, han, region, marked, vertical):
    def plan(*chunks, **kwargs):
        return layout([x if isinstance(x, Run) else Run(x, font) for x in chunks],
                      region=region, marked=marked, vertical=vertical, **kwargs)

    def visible(result):
        return "".join(result.source[c.start:c.end] for c, _, _ in result.placements)

    for op, cl, kind in PAIRS:
        text = op + "李白" + cl
        assert raw([Run(text, font)], vertical) == (2, 2)
        assert raw([Run(op+"李", font), Run("白"+cl, font)], vertical) == (4, 0)
        expected = plan(text)
        assert visible(expected) == "李白" and expected.source == text
        frag, = expected.fragments
        assert (frag.span.kind, frag.start, frag.end) == (kind, 0, 2)
        assert all(len(p.cluster.glyphs) == 1 for p in expected.placements)
        for i in range(1, len(text)):
            assert signature(plan(text[:i], text[i:])) == signature(expected)

        mixed = [Run(op + "李", font), Run("𠀀", han), Run("白" + cl, font)]
        assert raw(mixed, vertical) == (5, 0)
        assert not font.get_nominal_glyph(0x20000)
        result = plan(*mixed)
        mid = result.placements[1].cluster
        assert mid.run == 1 and mid.glyphs[0].gid == han.get_nominal_glyph(0x20000) != 0
        assert visible(result) == "李𠀀白" and len(result.fragments) == 1
        assert result.fragments[0].end == 3
        wrap = plan(*mixed, width=2.25, tracking=.125)
        assert [(m.line, m.start, m.end, m.first, m.last) for m in wrap.fragments] == [
            (0, 0, 2.125, True, False), (1, 0, 1, False, True)]
        adjacent = plan(text, text)
        assert [(m.start, m.end) for m in adjacent.fragments] == [(0, 2), (2, 4)]
        def inline(point):
            return float(point.lstrip("M").split(",")[int(vertical)])
        paths = [mark_path(m, vertical).split(" L") for m in adjacent.fragments + wrap.fragments]
        assert [(inline(path[0]), inline(path[-1])) for path in paths] == [
            (.07, 1.93), (2.07, 3.93), (.07, 2.125), (0, .93)]
        for s in (op+"李", "白"+cl, op+cl, op+"李\r\n白"+cl):
            result = plan(*s)
            assert not result.spans and visible(result) == s.replace("\r\n", "")
        assert bool(plan(op[0]+"李", "白"+cl[0]).spans) == marked

    for s in ("＿\ufe02李白＿\ufe02", "《\ufe01甲》\ufe01", "〈\ufe01乙〉\ufe01"):
        result = plan(*s)
        assert not result.spans and visible(result) == s
        assert sum(p.cluster.advance for p in result.placements) == 3 + ("白" in s)
    for base, vs in (("李", "\U000e0100"), ("不", "\ufe00")):
        gid = font.get_variation_glyph(ord(base), ord(vs))
        assert gid and gid != font.get_nominal_glyph(ord(base))
        result = plan("＿\ufe00"+base, Run(vs, han), "＿\ufe01")
        p, = result.placements
        assert (p.cluster.start, p.cluster.end, p.cluster.run) == (2, 4, 0)
        assert p.cluster.glyphs[0].gid == gid
    nested = plan("《\ufe00甲", "〈\ufe00乙", "〉\ufe00丙》\ufe00")
    assert [(m.span.kind, m.start, m.end) for m in nested.fragments] == [
        ("primary", 0, 3), ("secondary", 1, 2)]
    literal = plan("《\ufe00甲", "〈\ufe01乙", "〉\ufe01丙》\ufe00")
    assert visible(literal) == "甲〈\ufe01乙〉\ufe01丙" and len(literal.fragments) == 1
    assert not plan("《\ufe00甲", "》\ufe01").spans
    if marked:
        explicit = plan("＿\ufe00甲", "＿乙", "＿\ufe01")
        assert visible(explicit) == "甲＿乙" and explicit.fragments[0].end == 3
        assert visible(plan("＿甲", "＿乙＿", "丙＿")) == "甲乙丙"
        assert visible(plan("＿甲", "＿\ufe00乙＿\ufe01")) == "＿甲乙"
    if not vertical:
        prop = plan("《\ufe00甲", "i", "乙》\ufe00", tracking=.1)
        advance = prop.placements[1].cluster.advance
        assert 0 < advance < 1 and abs(prop.fragments[0].end - 2.2 - advance) < 1e-8


def long_cases(font, marked, vertical):
    for op, cl, _ in PAIRS:
        for n in (1, 2, 8191, 8192, 8193):
            chunks = (op, "甲" * (n//2), "甲" * (n-n//2), cl)
            result = layout([Run(s, font) for s in chunks], region="HK",
                            marked=marked, vertical=vertical)
            m, = result.fragments
            assert len(result.placements) == n and m.end == n


def check_macau(font, marked, vertical):
    # Keep both MSARG plain forms and explicit alternates inside marked text.
    for base, selector in ((0x237C2, 0xE0100), (0x8534, 0xE0103)):
        plain = font.get_nominal_glyph(base)
        alternate = font.get_variation_glyph(base, selector + 1)
        assert plain and alternate and plain != alternate
        assert plain == font.get_variation_glyph(base, selector)
        text = chr(base) * 2 + chr(selector) + chr(base) + chr(selector + 1)
        for op, cl, kind in PAIRS:
            if marked:
                op, cl = op[0], cl[0]
            runs = [Run(op + text[:2], font), Run(text[2:] + cl, font)]
            result = layout(runs, region="MO", marked=marked, vertical=vertical)
            frag, = result.fragments
            assert frag.span.kind == kind
            assert [p.cluster.glyphs[0].gid for p in result.placements] == [plain, plain, alternate]


def main(root):
    for region, marked in product(REGIONS, (False, True)):
        font, han = faces(root, region, marked)
        for vertical in (False, True):
            check(font, han, region, marked, vertical)
            if region == "MO":
                check_macau(font, marked, vertical)
            if region == "HK":
                long_cases(font, marked, vertical)
            print("PASS", region, "marked" if marked else "conventional",
                  "TTB" if vertical else "LTR")
    for region in ("JP", "KR", "KX"):
        font, _ = faces(root, region, False)
        result = layout([Run("＿\ufe00甲", font), Run("乙＿\ufe01", font)],
                        region=region, marked=True)
        assert not result.fragments and len(result.placements) == 4
    print("PASS excluded editions, HK lengths through 8193")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
