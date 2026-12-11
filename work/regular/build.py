"""Build the HK Serif extension, two KX development faces and the Kai drawing proof."""
import argparse
import json
from pathlib import Path

from fontTools import subset
from fontTools.fontBuilder import FontBuilder
from fontTools.misc.transform import Transform
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.svgLib.path import parse_path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RECIPES = json.loads((HERE / "regional.json").read_text(encoding="utf-8"))
FONT_DATE = 3805891200  # Fixed sfnt timestamp for reproducible generated fonts.


def source(family, index=4):
    return TTFont(ROOT / family / "OTC" / f"Noto{family}CJK-Regular.ttc", fontNumber=index,
                  recalcTimestamp=False)


def glyph_name(cp):
    return f"uni{cp:04X}" if cp <= 0xFFFF else f"u{cp:05X}"


def compose_hk(font):
    glyphs = font.getGlyphSet()
    cmap = font.getBestCmap()
    result = {}
    for char, pieces in RECIPES["hk"].items():
        target = RecordingPen()
        for donor, indices, matrix in pieces:
            recording = RecordingPen()
            glyphs[cmap[ord(donor)]].draw(recording)
            transform = Transform(*matrix)
            pen = TransformPen(target, transform)
            if transform.xx * transform.yy - transform.xy * transform.yx < 0:
                pen = ReverseContourPen(pen)
            contour = 0
            for op, args in recording.value:
                if indices == "all" or contour in indices:
                    getattr(pen, op)(*args)
                if op == "closePath":
                    contour += 1
        if char in RECIPES["paths"]:
            parse_path(RECIPES["paths"][char], target)
        result[ord(char)] = target
    return result


def names(family):
    ps = family.replace(" ", "") + "-Regular"
    return dict(familyName=family, styleName="Regular", fullName=family + " Regular",
                psName=ps, uniqueFontIdentifier="0.101;" + ps, version="Version 0.101")


def standalone(out, family, drawings, donor, advances=None):
    cmap = {cp: glyph_name(cp) for cp in sorted(drawings)}
    outlines = {".notdef": RecordingPen(),
                **{name: drawings[cp] for cp, name in cmap.items()}}
    donor.getGlyphSet()[".notdef"].draw(outlines[".notdef"])
    metrics = {}
    vertical = {}
    strings = {}
    for name, recording in outlines.items():
        width = (advances or {}).get(name, 1000)
        pen = T2CharStringPen(width, None)
        recording.replay(pen)
        strings[name] = pen.getCharString()
        bounds = BoundsPen(None)
        recording.replay(bounds)
        left, top = (round(bounds.bounds[0]), round(bounds.bounds[3])) if bounds.bounds else (0, 880)
        metrics[name] = (width, left)
        vertical[name] = (1000, 880 - top)
    fb = FontBuilder(1000, isTTF=False)
    fb.setupGlyphOrder(list(outlines))
    fb.setupCharacterMap(cmap)
    n = names(family)
    fb.setupCFF(n["psName"], {"FullName": n["fullName"], "FamilyName": family,
                             "Weight": "Regular", "Notice": donor["name"].getDebugName(0)}, strings, {})
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=donor["hhea"].ascent, descent=donor["hhea"].descent)
    fb.setupVerticalMetrics(vertical)
    fb.setupVerticalHeader(ascent=500, descent=-500)
    fb.setupOS2(fsType=donor["OS/2"].fsType, sTypoAscender=880, sTypoDescender=-120, usWinAscent=donor["OS/2"].usWinAscent,
                usWinDescent=donor["OS/2"].usWinDescent)
    n.update(copyright=donor["name"].getDebugName(0), licenseDescription=donor["name"].getDebugName(13),
             licenseInfoURL=donor["name"].getDebugName(14))
    fb.setupNameTable({k: v for k, v in n.items() if v})
    fb.setupPost()
    fb.font["head"].fontRevision = .101
    fb.font["head"].created = fb.font["head"].modified = FONT_DATE
    fb.font.recalcTimestamp = False
    fb.save(out)


def rename(font, family):
    n = names(family)
    ids = {1: family, 2: "Regular", 3: n["uniqueFontIdentifier"], 4: n["fullName"],
           5: n["version"], 6: n["psName"], 16: family, 17: "Regular"}
    table = font["name"]
    for rec in list(table.names):
        if rec.nameID in ids:
            table.setName(ids[rec.nameID], rec.nameID, rec.platformID, rec.platEncID, rec.langID)
    cff = font["CFF "].cff
    cff.fontNames[0] = n["psName"]
    top = cff.topDictIndex[0]
    top.FullName, top.FamilyName = n["fullName"], family
    for index, fd in enumerate(top.FDArray):
        fd.FontName = n["psName"] + f"-FD{index}"
    font["head"].fontRevision = .101


def set_mappings(font, changes):
    original = font.getBestCmap().copy()
    for table in font["cmap"].tables:
        if table.format == 14:
            for selector, rows in table.uvsDict.items():
                table.uvsDict[selector] = [
                    (cp, original[cp] if g is None and cp in original and cp in changes else g)
                    for cp, g in rows]
        elif table.isUnicode() and table.format in (4, 12):
            table.cmap.update({cp: g for cp, g in changes.items() if cp < 0x10000 or table.format == 12})


def extend_hk(font, additions, advances):
    # The original pan-CJK CFF already uses all 65,535 GIDs. Keep the entire
    # regional cmap, UVS and all layout features when pruning unreachable glyphs.
    opts = subset.Options()
    opts.layout_features = opts.layout_scripts = opts.name_IDs = opts.name_languages = ["*"]
    opts.name_legacy = opts.notdef_outline = opts.passthrough_tables = True
    opts.drop_tables = []
    sub = subset.Subsetter(options=opts)
    selectors = {selector for table in font["cmap"].tables if table.format == 14
                 for selector in table.uvsDict}
    sub.populate(unicodes=set(font.getBestCmap()) | selectors)
    sub.subset(font)
    top = font["CFF "].cff.topDictIndex[0]
    charstrings = top.CharStrings
    order = list(font.getGlyphOrder())
    used = set(order)
    free = (f"cid{i:05}" for i in range(1, 65535) if f"cid{i:05}" not in used)
    changes = {}
    for cp, recording in additions.items():
        name = next(free)
        bounds = BoundsPen(None)
        recording.replay(bounds)
        advance = advances.get(cp, 1000)
        model = font.getBestCmap()[ord("a" if cp in advances else "口")]
        fd = top.FDSelect[font.getGlyphID(model)]
        private = top.FDArray[fd].Private
        width = None if private.defaultWidthX == advance else advance - private.nominalWidthX
        pen = T2CharStringPen(width, None)
        recording.replay(pen)
        string = pen.getCharString(private=private, globalSubrs=font["CFF "].cff.GlobalSubrs)
        charstrings.charStrings[name] = len(order)
        charstrings.charStringsIndex.append(string)
        top.FDSelect.append(fd)
        order.append(name)
        changes[cp] = name
        font["hmtx"][name] = (advance, round(bounds.bounds[0]))
        font["vmtx"][name] = (1000, 880 - round(bounds.bounds[3]))
    top.charset = order
    font.setGlyphOrder(order)
    font["maxp"].numGlyphs = len(order)
    set_mappings(font, changes)


def select_kx(font, changes):
    set_mappings(font, changes)
    # Keep the explicitly selected KX glyph even if an app supplies a modern
    # CJK language. Explicit variation sequences retain their cmap14 mappings.
    gsub = font["GSUB"].table
    localized = {i for rec in gsub.FeatureList.FeatureRecord if rec.FeatureTag == "locl"
                 for i in rec.Feature.LookupListIndex}
    for i in localized:
        for subtable in gsub.LookupList.Lookup[i].SubTable:
            subtable = getattr(subtable, "ExtSubTable", subtable)
            if hasattr(subtable, "mapping"):
                for name in changes.values():
                    subtable.mapping.pop(name, None)


def build_kx(family, output):
    font = source(family)
    column = 0 if family == "Sans" else 1
    changes = {ord(c): f"cid{row[column]:05}" for c, row in RECIPES["kx"].items()}
    glyphs = font.getGlyphSet()
    drawings = {}
    for cp, name in changes.items():
        draw = RecordingPen()
        glyphs[name].draw(draw)
        drawings[cp] = draw
    face = f"CJKFont1 {family}-KX"
    standalone(output / f"CJKFont1{family}KX-Proof.otf", face + " Proof", drawings, font)
    select_kx(font, changes)
    rename(font, face)
    font.save(output / f"CJKFont1{family}KX-Regular.otf")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=("hk", "kx-sans", "kx-serif", "kai"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    if args.target == "hk":
        font = source("Serif")
        drawings = compose_hk(font)
        from phonetics import draw_phonetics
        phonetics, advances = draw_phonetics(font)
        drawings.update(phonetics)
        standalone(out / "CJKFont1SerifHK-Additions.otf", "CJKFont1 Serif HK Additions",
                   drawings, font, {glyph_name(cp): width for cp, width in advances.items()})
        extend_hk(font, drawings, advances)
        rename(font, "CJKFont1 Serif HK")
        font.save(out / "CJKFont1SerifHK-Regular.otf")
    elif args.target == "kai":
        from kai_regions import build_studies
        build_studies(out, source, standalone, RECIPES["kx"])
    else:
        build_kx("Sans" if args.target == "kx-sans" else "Serif", out)


if __name__ == "__main__":
    main()
