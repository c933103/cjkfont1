"""Build localized growth masters in both variable outline formats."""

from pathlib import Path
from collections import defaultdict
from argparse import ArgumentParser
import csv, sys
import hashlib
import uharfbuzz as hb
from artwork import Master, REGIONS, HERE, mappings
from fonts import make_growth, save_font, name_base

LANG = dict(zip(REGIONS, ("ja", "ko", "zh-Hans", "zh-Hant", "zh-HK")))


def shape(font, cp, lang, vertical=False):
    buf = hb.Buffer()
    buf.add_codepoints([cp])
    buf.guess_segment_properties()
    buf.script = "hani"
    buf.language = lang
    buf.direction = "ttb" if vertical else "ltr"
    hb.shape(font, buf)
    return buf.glyph_infos[0].codepoint


def fingerprint(pair):
    return tuple(
        (g.coordinates.array.tobytes(), bytes(g.flags), tuple(g.endPtsOfContours)) for g in pair
    )


def main(style, out):
    if hashlib.sha256((HERE / "recipes.tsv").read_bytes()).hexdigest() != "63b834fdbff816d97a8c97c1d1d2b6cbc5028247987498adc77027a38421225e":
        raise ValueError("The shared-box builder reproduces v0.103. Build new regional assignments with work/local-forms.")
    master = Master(style)
    rows = mappings()
    by_region = {r: {} for r in REGIONS}
    for row in rows:
        cp = int(row["target"], 16)
        by_gid = {}
        for i, r in enumerate(REGIONS):
            if not int(row[style], 16) & (1 << i):
                continue
            key = tuple(master.maps[r][int(row[s], 16)] for s in ("first", "second"))
            if key not in by_gid:
                by_gid[key] = master.shape(row, r)
                assert by_gid[key], (cp, style, r)
            by_region[r][cp] = by_gid[key]
    out.mkdir(parents=True, exist_ok=True)
    for default, pairs in by_region.items():
        alternates = {}
        locl = {r: {} for r in REGIONS}
        for cp, pair in pairs.items():
            base = f"u{cp:05X}"
            variants = {fingerprint(pair): base}
            for reg in REGIONS:
                other = by_region[reg].get(cp)
                if other is None:
                    continue
                key = fingerprint(other)
                if key not in variants:
                    name = base + "." + reg
                    variants[key] = name
                    alternates[name] = other
                if variants[key] != base:
                    locl[reg][base] = variants[key]
        rasters = []
        for fmt in ("TTF", "OTF"):
            f = make_growth(
                master,
                style,
                default,
                "Regular",
                0,
                pairs,
                {},
                name_base(style, default),
                fmt,
                alternates,
                locl,
            )
            path = save_font(f, out / (default + "." + fmt.lower()))
            shaper = hb.Font(hb.Face(path.read_bytes()))
            assert set(shaper.face.unicodes) == set(pairs)
            for reg in REGIONS:
                for base, alt in locl[reg].items():
                    cp = int(base[1:], 16)
                    for vert in (True, False):
                        assert shape(shaper, cp, LANG[reg], vert) == f.getGlyphID(alt)
            for w in [master.axis.minValue, 400, master.axis.maxValue]:
                shaper.set_variations({"wght": w})
                for cp in pairs:
                    gid = shaper.get_nominal_glyph(cp)
                    ext = shaper.get_glyph_extents(gid)
                    assert (
                        ext
                        and ext.width > 0
                        and ext.height < 0
                        and shaper.get_glyph_h_advance(gid) == 1000
                    )
                    assert (
                        shaper.get_glyph_v_origin(gid) == (500, 880)
                        and shaper.get_glyph_v_advance(gid) == -1000
                    )
            print(
                style,
                default,
                fmt,
                len(pairs),
                "mapped",
                len(alternates),
                "regional alternates",
                flush=True,
            )


if __name__ == "__main__":
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("style")
    ap.add_argument("out", type=Path)
    args = ap.parse_args()
    main(args.style, args.out)
