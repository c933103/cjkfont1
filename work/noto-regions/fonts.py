"""Build named, weight-matched CFF, CFF2 and TrueType extension parts."""

from copy import deepcopy
from io import BytesIO
from pathlib import Path
import sys
from fontTools.fontBuilder import FontBuilder
from fontTools.misc.psCharStrings import T2CharString
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from artwork import at, factor, HERE, WEIGHTS, REGIONS

sys.path.insert(0, str(HERE.parent / "formats"))
from multipart import names as original_names
import uharfbuzz as hb

VERSION = "0.103"
STAMP = 3805891200


def naming(font, family, style):
    original_names(font, family, style)
    font.recalcTimestamp = False
    font["head"].modified = STAMP
    font["head"].fontRevision = float(VERSION)
    names = font["name"]
    ps = names.getDebugName(6)
    for rec in list(names.names):
        if rec.nameID in (3, 5):
            names.setName(
                VERSION + ";" + ps if rec.nameID == 3 else "Version " + VERSION,
                rec.nameID,
                rec.platformID,
                rec.platEncID,
                rec.langID,
            )


def subfont(face, cps, axis=None):
    opts = hb.SubsetInput()
    opts.flags = (
        hb.SubsetFlags.NOTDEF_OUTLINE
        | hb.SubsetFlags.GLYPH_NAMES
        | hb.SubsetFlags.NAME_LEGACY
        | hb.SubsetFlags.NO_BIDI_CLOSURE
    )
    for values in (
        opts.layout_feature_tag_set,
        opts.layout_script_tag_set,
        opts.name_lang_id_set,
        opts.name_id_set,
    ):
        values.clear()
        values.invert()
    # Keep variation selectors paired with bases in this particular part.
    opts.unicode_set.update(set(cps) | set(face.variation_selectors))
    if axis:
        assert opts.set_axis_range(face, "wght", *axis)
    data = opts.subset(face).blob.data
    result = hb.Face(data)
    assert set(result.unicodes) == set(cps)
    for selector in face.variation_selectors:
        assert set(result.variation_unicodes(selector)) == set(
            face.variation_unicodes(selector)
        ) & set(cps)
    return TTFont(BytesIO(data), recalcTimestamp=False, recalcBBoxes=False)


def charstring(glyph, cff2=False, width=1000):
    pen = T2CharStringPen(None if cff2 else width, None, CFF2=cff2)
    glyph.draw(pen, None)
    return pen.getCharString(optimize=not cff2)


def blended(pair):
    a, b = [charstring(g, True).program for g in pair]
    if len(a) != len(b):
        raise ValueError("Incompatible cubic master topology")
    out = []
    for initial, final in zip(a, b):
        if isinstance(initial, str):
            assert initial == final
            out.append(initial)
        elif initial == final:
            out.append(initial)
        else:
            out.extend([initial, final - initial, 1, "blend"])
    return T2CharString(program=out)


def make_growth(
    master,
    style,
    region,
    weight,
    part,
    shapes,
    prior,
    font_family,
    flavor="static",
    alternates=None,
    locl=None,
):
    variable = flavor != "static"
    fb = FontBuilder(1000, isTTF=flavor == "TTF")
    cmap = {cp: f"u{cp:05X}" for cp in sorted(shapes.keys() | prior.keys())}
    pairs = {cmap[cp]: pair for cp, pair in shapes.items()}
    pairs.update(alternates or {})
    ns = [".notdef", *cmap.values(), *(alternates or {})]
    fb.setupGlyphOrder(ns)
    fb.setupCharacterMap(cmap)
    family = f"{font_family} Part {part}"
    weight_name = min(WEIGHTS[style], key=WEIGHTS[style].get) if variable else weight
    fb.setupNameTable(
        {
            "familyName": family,
            "styleName": weight_name,
            "psName": family.replace(" ", "") + "-" + weight_name,
            "version": "Version " + VERSION,
        }
    )
    if variable:
        axis = master.axis
        fb.setupFvar(
            [("wght", axis.minValue, axis.defaultValue, axis.maxValue, "Weight")],
            [dict(location={"wght": v}, stylename=k) for k, v in WEIGHTS[style].items()],
        )
        fb.font["avar"] = deepcopy(master.font["avar"])
    ratio = 0 if variable else factor(master.font, WEIGHTS[style][weight])
    glyphs = {n: at(pair, ratio) for n, pair in pairs.items()}
    metrics = {".notdef": (1000, 0), **{n: (1000, g.xMin) for n, g in glyphs.items()}}
    vertical = {".notdef": (1000, 0), **{n: (1000, 880 - g.yMax) for n, g in glyphs.items()}}
    if flavor == "TTF":
        assert not prior
        fb.setupGlyf({".notdef": Glyph(), **glyphs})
        tuples = {}
        for n, (lo, hi) in pairs.items():
            deltas = [(r - x, t - y) for (x, y), (r, t) in zip(lo.coordinates, hi.coordinates)] + [
                (0, 0)
            ] * 4
            tuples[n] = [TupleVariation({"wght": (0.0, 1.0, 1.0)}, deltas)]
        fb.setupGvar(tuples)
    elif flavor == "OTF":
        assert not prior
        strings = {
            ".notdef": T2CharString(program=[]),
            **{n: blended(pair) for n, pair in pairs.items()},
        }
        fb.setupCFF2(strings, regions=[{"wght": (0.0, 1.0, 1.0)}])
    else:
        strings = {
            ".notdef": charstring(Glyph()),
            **{key: charstring(g) for key, g in glyphs.items()},
        }
        for cp, (drawing, metric, vmetric) in prior.items():
            pen = T2CharStringPen(metric[0], None)
            drawing.replay(pen)
            n = cmap[cp]
            strings[n] = pen.getCharString()
            metrics[n] = metric
            vertical[n] = vmetric
        ps = family.replace(" ", "") + "-" + weight_name
        fb.setupCFF(
            ps,
            {"FullName": family + " " + weight_name, "FamilyName": family, "Weight": weight_name},
            strings,
            {},
        )
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=master.font["hhea"].ascent, descent=master.font["hhea"].descent)
    fb.setupVerticalMetrics(vertical)
    fb.setupVerticalHeader(ascent=500, descent=-500)
    fb.setupOS2(
        usWeightClass=WEIGHTS[style][weight_name],
        sTypoAscender=880,
        sTypoDescender=-120,
        usWinAscent=1160,
        usWinDescent=288,
    )
    fb.setupPost(isFixedPitch=style == "SansMono")
    f = fb.font
    f["head"].created = STAMP
    if flavor != "TTF":
        vorg = newTable("VORG")
        vorg.majorVersion = 1
        vorg.minorVersion = 0
        vorg.defaultVertOriginY = 880
        vorg.VOriginRecords = {}
        f["VORG"] = vorg
    donor = master.font["name"]
    for code in (0, 13, 14):
        value = donor.getDebugName(code)
        if value:
            f["name"].setName(value, code, 3, 1, 0x409)
    if locl:
        from fontTools.feaLib.builder import addOpenTypeFeaturesFromString

        tags = dict(zip(REGIONS, ("JAN", "KOR", "ZHS", "ZHT", "ZHH")))
        lines = ["languagesystem DFLT dflt;", "languagesystem hani dflt;"]
        lines.extend("languagesystem hani " + tag + ";" for tag in tags.values())
        lines.extend(["feature locl {", "script hani;"])
        for r, substitutions in locl.items():
            if not substitutions:
                continue
            lines.append("language " + tags[r] + " exclude_dflt;")
            lines.extend("sub " + base + " by " + alt + ";" for base, alt in substitutions.items())
        lines.append("} locl;")
        addOpenTypeFeaturesFromString(f, "\n".join(lines))
    naming(f, family, weight_name)
    return f


def name_base(style, region, subset=False):
    return f'CJKFont1 {"Sans Mono" if style=="SansMono" else style} {region}' + (
        " Subset" if subset else ""
    )


def save_font(font, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    font.save(path, reorderTables=False)
    return path
