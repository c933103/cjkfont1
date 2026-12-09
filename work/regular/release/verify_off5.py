"""Validate the delivered repertoire, variation sequences, metrics, shaping, and 24-bit paths."""
import argparse
import json
import subprocess
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont


def shape(font, text, language, direction):
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    buffer.language = language
    buffer.direction = direction
    hb.shape(font, buffer)
    return [(g.codepoint, g.cluster, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
            for g, p in zip(buffer.glyph_infos, buffer.glyph_positions)]


def verify(original, new, ttc, raster, probe=False):
    old = hb.Font(hb.Face(original.read_bytes()))
    font = hb.Font(hb.Face(new.read_bytes()))
    hk = original.name == "CJKFont1SerifHK-Regular.otf"
    with TTFont(original) as compat, TTFont(ttc if hk else original, fontNumber=4 if hk else 0) as base:
        cmap = compat.getBestCmap()
        extras = sorted(cmap.keys() - base.getBestCmap().keys())
        first = 131072 if probe else len(base.getGlyphOrder())
        ids = base.getReverseGlyphMap().copy()
        # Added CIDs in the compact CFF may reuse IDs absent from its reachable
        # layout. In the extended face those same names can be occupied.
        by_old_gid = {i: ids[name] for i, name in enumerate(compat.getGlyphOrder()) if name in ids}
        by_old_gid.update({compat.getGlyphID(cmap[cp]): first + i for i, cp in enumerate(extras)})
        assert font.face.glyph_count == first + len(extras)
        assert set(font.face.unicodes) == set(cmap)
        for cp in cmap:
            a, b = old.get_nominal_glyph(cp), font.get_nominal_glyph(cp)
            assert by_old_gid[a] == b, (new, hex(cp), a, b)
            for method in ("get_glyph_h_advance", "get_glyph_v_advance", "get_glyph_v_origin"):
                assert getattr(old, method)(a) == getattr(font, method)(b), (new, hex(cp), method)
        pairs = [(cp, sel) for t in compat["cmap"].tables if t.format == 14
                 for sel, rows in t.uvsDict.items() for cp, _ in rows]
        examples = [chr(cp) + chr(sel) for cp, sel in pairs]
        if hk:
            examples += ["香港「骨青」𫬷𭉝ŋɐɔɛɪɵʃʊˆ", "AV office", "㇯𭉝。"]
            samples = ["2BB37", "2D25D", "014B", "2FFF", "31E5", "9AA8"]
        elif "Study" in original.name:
            examples += ["骨青靑"]
            samples = ["9AA8", "9752", "9751"]
        else:
            examples += ["青靖靘靚靜靕靗", "骨黃黑", "AV office"]
            samples = ["9752", "9755", "9757", "9AA8"]
        for text in examples:
            for lang in ("zh-HK", "zh-Hans", "zh-Hant", "ja", "ko", "und"):
                for direction in ("ltr", "ttb"):
                    expected = [(by_old_gid[gid], *other) for gid, *other in shape(old, text, lang, direction)]
                    assert expected == shape(font, text, lang, direction), (new, text, lang, direction)
        if hk:
            assert len(cmap) == 44795 and len(extras) == 18
            assert font.get_nominal_glyph(0x2D25D) == (131089 if probe else 65552)
        subprocess.run([str(raster.resolve()), str(original), str(new), str(font.face.glyph_count), *samples], check=True)
        return dict(face=new.name, glyph_count=font.face.glyph_count, mapped_characters=len(cmap),
                    variation_sequences=len(pairs), sampled_gids={s:font.get_nominal_glyph(int(s,16)) for s in samples})


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for arg in ("source_ttc", "compatibility_dir", "off5_dir", "capacity_probe", "raster_executable", "report"):
        ap.add_argument(arg, type=Path)
    args = ap.parse_args()
    results = []
    for new in sorted(args.off5_dir.glob("*-OFF5.ttf")):
        old = args.compatibility_dir / (new.name.removesuffix("-OFF5.ttf") + ".otf")
        results.append(verify(old, new, args.source_ttc, args.raster_executable))
    assert len(results) == 9
    probe = verify(args.compatibility_dir / "CJKFont1SerifHK-Regular.otf", args.capacity_probe,
                   args.source_ttc, args.raster_executable, probe=True)
    args.report.write_text(json.dumps({"harfbuzz": hb.version_string(), "faces":results,
                                       "capacity_probe_not_distributed":probe}, indent=2) + "\n")


if __name__ == "__main__":
    main()
