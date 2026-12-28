"""Check the exported Sans Mono spacing and outlines against the Sans source bank."""

from argparse import ArgumentParser
from pathlib import Path
import unicodedata

from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
import freetype as ft
import uharfbuzz as hb

from mono_hangul import HALFWIDTH, METRICS

MODERN = "".join(map(chr, range(0xAC00, 0xD7A4)))
DECOMPOSED = unicodedata.normalize("NFD", MODERN)


def shape(font, text, direction):
    buf = hb.Buffer()
    buf.add_str(text)
    buf.script, buf.language, buf.direction = "hang", "ko", direction
    hb.shape(font, buf)
    return [
        (g.codepoint, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
        for g, p in zip(buf.glyph_infos, buf.glyph_positions)
    ]


def check_run(sans, mono):
    assert mono.get_glyph_h_advance(mono.get_nominal_glyph(32)) == 500
    gaps = []
    for direction in ("ltr", "ttb"):
        run = shape(mono, MODERN, direction)
        assert run == shape(mono, DECOMPOSED, direction)
        assert len(run) == len(MODERN)
        for ch, (gid, x, y, dx, dy) in zip(MODERN, run):
            assert gid and gid == mono.get_nominal_glyph(ord(ch))
            if direction == "ttb":
                assert (x, y, dx, dy) == (0, -1000, -500, -880)
            else:
                assert (x, y, dx, dy) == (1000, 0, 0, 0)
                ink = mono.get_glyph_extents(gid)
                gaps.append((ink.x_bearing, 1000 - ink.x_bearing - ink.width))
        for text in ("ᄒᆞᆫ", "ᄫᅡᆨ", "ᅟᅠᆨ", "ᄀ", "ᅡ", "ᆨ", "ㅋ", "가〮", "가〯"):
            old = shape(sans, text, direction)
            new = shape(mono, text, direction)
            assert len(new) == len(old)
            # Spacing tone marks lead the base in the shaped run. Their
            # vertical alternates also have nominal width 920, independently.
            if text.endswith(("〮", "〯")):
                assert old[0] == new[0] and len(old) == 2
                old, new = old[1:], new[1:]
            assert sum(sans.get_glyph_h_advance(g) for g, *_ in old) == 920
            for (gid, x, y, dx, dy), actual in zip(old, new):
                a = sans.get_glyph_h_advance(gid)
                assert a in (0, 920)
                if direction == "ltr":
                    x += 80 if a else 0
                else:
                    dx += -40 if a else 40
                assert actual == (gid, x, y, dx, dy), (text, direction, actual)
    for text, width in (
        ("한글", 2000),
        ("ㅋㅋ", 2000),
        ("대학 도서관", 5500),
        ("大學 圖書館", 5500),
        ("A한 B", 2500),
    ):
        run = shape(mono, text, "ltr")
        assert all(g for g, *_ in run)
        assert sum(p[1] for p in run) == width, (text, run)
    left, right = zip(*gaps)
    lo, hi = min(left) + min(right), max(left) + max(right)
    assert min(left) >= 0 and min(right) >= 0 and hi < lo + 500
    return lo, hi


def check_bank(source, target, sans, mono):
    order = source.getGlyphOrder()
    top = source["CFF "].cff.topDictIndex[0]
    group = top.FDSelect[sans.get_nominal_glyph(0xAC00)]
    assert mono.face.glyph_count == len(order) + 52
    # The optional marks builder can append its own 40 slots after padding.
    clones = sorted(
        mono.get_nominal_glyph(c) for c in HALFWIDTH if c in mono.face.unicodes
    )
    split = clones[0]
    assert clones == list(range(split, split + 52))
    assert target.getGlyphOrder()[:split] == order[:split]
    assert len(order) - split in (0, 40)
    old_h, new_h = source["hmtx"], target["hmtx"]
    counts = {0: 0, 920: 0}
    for gid, name in enumerate(order):
        to = gid if gid < split else gid + 52
        advance, left = old_h[name]
        dx = extra = 0
        if top.FDSelect[gid] == group:
            counts[advance] += 1
            dx = 40 if advance else -40
            extra = 80 if advance else 0
        expected, actual = RecordingPen(), RecordingPen()
        sans.draw_glyph_with_pen(gid, TransformPen(expected, (1, 0, 0, 1, dx, 0)))
        mono.draw_glyph_with_pen(to, actual)
        assert actual.value == expected.value, ("outline", gid, to)
        assert new_h[target.getGlyphName(to)] == (
            advance + extra,
            left + (dx if actual.value else 0),
        )
        assert mono.get_glyph_h_advance(to) == advance + extra
        assert mono.get_glyph_v_advance(to) == sans.get_glyph_v_advance(gid)
        x, y = sans.get_glyph_v_origin(gid)
        assert mono.get_glyph_v_origin(to) == (x + extra // 2, y)
    assert counts == {0: 737, 920: 12742}


def check_raster(path, index):
    # All regions share the same modern Hangul outlines. Exercise the CFF
    # hints at small and large text sizes with a representative Mono face.
    face = ft.Face(str(path), index=index)
    for size in (12, 16, 24, 32, 48):
        face.set_pixel_sizes(0, size)
        for ch in MODERN:
            face.load_char(ch, ft.FT_LOAD_RENDER)
            g = face.glyph
            assert g.advance.x == size * 64, (size, ch)
            assert any(g.bitmap.buffer), (size, ch)
            assert 0 <= g.bitmap_left <= size - g.bitmap.width, (size, ch)


def check_mono(path, faces, regions):
    checked = set()
    ranges = set()
    for i in range(regions):
        sans, mono = faces[i], faces[regions + i]
        assert mono.face.get_name(1) == sans.face.get_name(1).replace(
            " Sans ", " Sans Mono "
        )
        assert sans.face.upem == mono.face.upem == 1000
        for lo, hi in (
            (0x1100, 0x11FF),
            (0x3131, 0x318E),
            (0xA960, 0xA97C),
            (0xAC00, 0xD7A3),
            (0xD7B0, 0xD7C6),
            (0xD7CB, 0xD7FB),
        ):
            for c in range(lo, hi + 1):
                gid = sans.get_nominal_glyph(c)
                assert gid and gid == mono.get_nominal_glyph(c)
                assert sans.get_glyph_h_advance(gid) == 920
                assert mono.get_glyph_h_advance(gid) == 1000
        aliases = [c for c in HALFWIDTH if c in mono.face.unicodes]
        assert len(aliases) == 52
        for c in aliases:
            before, after = sans.get_nominal_glyph(c), mono.get_nominal_glyph(c)
            assert before != after
            a, b = RecordingPen(), RecordingPen()
            sans.draw_glyph_with_pen(before, a)
            mono.draw_glyph_with_pen(after, b)
            assert a.value == b.value
            for metric in (
                "get_glyph_h_advance",
                "get_glyph_v_advance",
                "get_glyph_v_origin",
            ):
                assert getattr(sans, metric)(before) == getattr(mono, metric)(after)
        with TTFont(path, fontNumber=i, lazy=True) as source, TTFont(
            path, fontNumber=regions + i, lazy=True
        ) as target:
            key = tuple(
                f.reader.tables[t].offset for f in (source, target) for t in METRICS
            )
            if key not in checked:
                check_bank(source, target, sans, mono)
                checked.add(key)
        ranges.add(check_run(sans, mono))
    check_raster(path, regions)
    (bounds,) = ranges
    lo, hi = bounds
    print(
        f"{path.name}: {regions} Mono editions, gaps {lo}–{hi}, spaced {lo+500}–{hi+500}"
    )


def check_collection(path):
    data = hb.Blob(path.read_bytes())
    count = hb.Face(data).count
    assert count in (16, 28)
    check_mono(path, [hb.Font(hb.Face(data, i)) for i in range(count // 2)], count // 4)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("fonts", nargs="+", type=Path)
    for path in cli.parse_args().fonts:
        check_collection(path)
