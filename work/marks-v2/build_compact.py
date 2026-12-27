"""Build a fixed-region, single-face Marks v2 preview from 0.111 Sans Regular."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont

from name_title_marks import Glyphs, install, rename, REGIONS as MARK_REGIONS

SOURCES = {
    "Unicode": "9b8e0767ece4d3cb586ec76e4c3117b97a99c95e38e2a93e4c97aa0ce99d7e5d",
    "Han": "bd79709d286adfef36f827fa6705d7436772c99b68a24d3d3c6844fbfda79328",
}
REGIONS = {"JP": (0, "JAN "), "KR": (1, "KOR "), "SC": (2, "ZHS "),
           "TC": (3, "ZHT "), "HK": (4, "ZHH "), "KX": (5, None), "MO": (6, None)}


def modes(region):
    return (False, True) if region in MARK_REGIONS else (False,)


def sources(root):
    paths = []
    for kind, digest in SOURCES.items():
        path = root / f"CJKFont1{kind}Sans-Regular.ttc"
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"wrong source {path}")
        paths.append(path)
    return paths


def compact_first(path, index, language):
    # Retain default and local language systems. Removing unreachable regional
    # lookups frees glyph IDs without dropping nominal or variation mappings.
    raw = BytesIO()
    with TTFont(path, fontNumber=index, lazy=True, recalcBBoxes=False, recalcTimestamp=False) as f:
        for tag in ("GSUB", "GPOS"):
            for record in f[tag].table.ScriptList.ScriptRecord:
                script = record.Script
                script.LangSysRecord = [r for r in script.LangSysRecord if r.LangSysTag == language]
                script.LangSysCount = len(script.LangSysRecord)
        f.save(raw)
    request = hb.SubsetInput()
    request.keep_everything()
    request.glyph_set.clear()
    result = hb.subset(hb.Face(raw.getvalue()), request)
    return TTFont(BytesIO(result.blob.data), recalcBBoxes=False, recalcTimestamp=False)


def donors(paths, index):
    for path, offset in ((paths[0], 14), (paths[1], 0), (paths[1], 14)):
        yield hb.Font(hb.Face(hb.Blob.from_file_path(str(path)), index + offset))


def extend(f, paths, index, extra):
    additions = {}
    g = Glyphs(f)
    private = g.top.FDArray[0].Private
    if private.defaultWidthX != g.upem:
        raise ValueError("unexpected CFF width")
    pending = set(extra) - f.getBestCmap().keys()
    for part, font in enumerate(donors(paths, index), 2):
        chosen = set(font.face.unicodes)
        if part != 2:
            chosen.intersection_update(pending)
        imported = {}
        for cp in sorted(chosen):
            gid = font.get_nominal_glyph(cp)
            if gid not in imported:
                if len(g.order) + 40 >= 65535:
                    raise ValueError("requested repertoire exceeds the single-face glyph budget")
                if (font.face.upem != g.upem or font.get_glyph_h_advance(gid) != g.upem
                        or font.get_glyph_v_advance(gid) != -g.upem
                        or font.get_glyph_v_origin(gid) != (500, 880)):
                    raise ValueError(f"unexpected metrics U+{cp:04X}")
                pen = T2CharStringPen(None, None)
                font.draw_glyph_with_pen(gid, pen)
                name = g.append(f"p{part}.{gid}")
                cs = pen.getCharString(private, f["CFF "].cff.GlobalSubrs)
                cs.compile()
                g.strings[name] = cs
                box = font.get_glyph_extents(gid)
                f["hmtx"][name] = g.upem, box.x_bearing
                f["vmtx"][name] = g.upem, 880 - box.y_bearing
                imported[gid] = name
            additions[cp] = imported[gid]
        pending.difference_update(chosen)
    if pending:
        raise ValueError(f"no donor for U+{min(pending):04X}")
    g.finish()
    for t in f["cmap"].tables:
        if t.format in (4, 12) and t.isUnicode():
            t.cmap.update({c: n for c, n in additions.items() if t.format == 12 or c < 0xffff})
    f["OS/2"].recalcUnicodeRanges(f)


def set_names(f, region):
    family = "CJKFont1 Compact Sans " + region
    ps = family.replace(" ", "") + "-Regular"
    values = {1: family, 3: "0.111;" + ps, 4: family + " Regular", 6: ps, 16: family}
    table = f["name"]
    for rec in list(table.names):
        if rec.nameID in values:
            table.setName(values[rec.nameID], rec.nameID, rec.platformID, rec.platEncID, rec.langID)
    cff = f["CFF "].cff
    cff.fontNames[0] = ps
    top = cff.topDictIndex[0]
    top.FamilyName, top.FullName = family, values[4]


def build(paths, region, out, extra):
    index, language = REGIONS[region]
    with compact_first(paths[0], index, language) as f:
        extend(f, paths, index, extra)
        set_names(f, region)
        data = BytesIO()
        f.save(data)
    print(region, "base bytes", data.tell(), flush=True)
    for marked in modes(region):
        with TTFont(BytesIO(data.getvalue()), recalcBBoxes=False, recalcTimestamp=False) as font:
            if region in MARK_REGIONS:
                install(font, region, marked)
            if marked:
                rename(font)
            dest = out / (font["name"].getDebugName(6) + ".otf")
            font.save(dest)
            print(dest.name, len(font.getBestCmap()), len(font.getGlyphOrder()), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--region", choices=REGIONS, action="append")
    parser.add_argument("--extra", default="", help="additional literal characters from Parts 3 and 4")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    paths = sources(args.source)
    for region in args.region or REGIONS:
        build(paths, region, args.out, set(map(ord, args.extra)))
