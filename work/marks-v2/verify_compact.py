"""Verify serialized Compact fonts using HarfBuzz and OTS, without an app adapter."""
from pathlib import Path
import argparse

import ots
import uharfbuzz as hb

from build_compact import REGIONS, MARK_REGIONS, donors, sources, modes
from name_title_marks import SEQUENCES


def metrics(f, gid):
    return (f.get_glyph_h_advance(gid), f.get_glyph_v_advance(gid),
            f.get_glyph_v_origin(gid), f.get_glyph_extents(gid))


def measure(font, text, vertical, lang):
    b = hb.Buffer()
    b.add_str(text)
    b.guess_segment_properties()
    b.direction = "ttb" if vertical else "ltr"
    b.language = lang
    hb.shape(font, b)
    total = ink = 0
    for info, pos in zip(b.glyph_infos, b.glyph_positions):
        assert info.codepoint, (text[:24], info.cluster)
        adv = -pos.y_advance if vertical else pos.x_advance
        total += adv
        if adv == 0 and font.get_glyph_extents(info.codepoint).width:
            ink += 1
    return total, ink


def verify(paths, out, region, marked, extra):
    index, _ = REGIONS[region]
    suffix = "-NTM" if marked else ""
    path = out / f"CJKFont1CompactSans{region}-Regular{suffix}.otf"
    check = ots.sanitize(str(path), capture_output=True)
    assert check.returncode == 0, check.stderr[:500]
    f = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))
    family = f"CJKFont1 Compact Sans {region}" + (" Name and Title Mark" if marked else "")
    assert f.face.get_name(1) == family
    original = hb.Font(hb.Face(hb.Blob.from_file_path(str(paths[0])), index))
    part2, part3, part4 = donors(paths, index)
    nominal = set(original.face.unicodes) | set(part2.face.unicodes)
    assert set(f.face.unicodes) == nominal | extra
    for src in (original, part2):
        for cp in src.face.unicodes:
            assert metrics(f, f.get_nominal_glyph(cp)) == metrics(src, src.get_nominal_glyph(cp)), hex(cp)
    for cp in extra - nominal:
        donor = next(font for font in (part3, part4) if font.get_nominal_glyph(cp))
        assert metrics(f, f.get_nominal_glyph(cp))[:3] == metrics(donor, donor.get_nominal_glyph(cp))[:3]

    def pairs(font):
        return {(cp, vs) for vs in font.face.variation_selectors for cp in font.face.variation_unicodes(vs)}

    old = pairs(original)
    assert not old & SEQUENCES
    assert pairs(f) == old | (SEQUENCES if region in MARK_REGIONS else set())
    for cp, vs in old:
        assert metrics(f, f.get_variation_glyph(cp, vs)) == metrics(original, original.get_variation_glyph(cp, vs))
    if region == "MO":
        for cp, vs in [(0x237C2, 0xE0100), (0x8534, 0xE0103)]:
            assert f.get_nominal_glyph(cp) == f.get_variation_glyph(cp, vs)
            assert f.get_variation_glyph(cp, vs + 1) not in (None, f.get_nominal_glyph(cp))
    if region not in MARK_REGIONS:
        assert not marked
        for vertical in (False, True):
            for sample in ("＿李白＿", "《史記》", "〈李白〉"):
                assert measure(f, sample, vertical, "und") == (4000, 0)
        print("PASS", path.name, len(f.face.unicodes), "nominal, no private mark sequences")
        return
    text = "李㐀" + "".join(map(chr, sorted(extra - nominal))) + "白"
    n = len(text)
    for vertical in (False, True):
        for lang in ("und", {"HK": "zh-hk", "TC": "zh-tw", "SC": "zh-cn"}[region]):
            def test(s, cells, marks):
                got = measure(f, s, vertical, lang)
                assert got == (cells * 1000, marks), (s[:20], lang, vertical, got)
            for op, cl in (("＿\ufe00", "＿\ufe01"), ("《\ufe00", "》\ufe00"), ("〈\ufe00", "〉\ufe00")):
                test(op + text + cl, n, n)
                test(op + "李\U000e0100㐀不\ufe00" + cl, 3, 3)
                test(op + text, n + 1, 0)
                test(op[0] + text + cl[0], n if marked else n + 2, n if marked else 0)
                test(op + "㐀" * 8193 + cl, 8193, 8193)
                # Independent buffers cannot see the opposite delimiter.
                test(op + "李", 2, 0)
                test("㐀" + cl, 2, 0)
            for op, cl in (("＿\ufe02", "＿\ufe02"), ("《\ufe01", "》\ufe01"), ("〈\ufe01", "〉\ufe01")):
                test(op + text + cl, n + 2, 0)
            test("《\ufe00史〈\ufe00㐀〉\ufe00記》\ufe00", 3, 4)
    print("PASS", path.name, f.face.glyph_count, "glyphs,", len(f.face.unicodes),
          "nominal,", len(old), "original sequences + 11, OTS, LTR and TTB")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--region", choices=REGIONS, action="append")
    parser.add_argument("--extra", default="")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("run with Python assertions enabled")
    paths = sources(args.source)
    for region in args.region or REGIONS:
        for marked in modes(region):
            verify(paths, args.out, region, marked, set(map(ord, args.extra)))
