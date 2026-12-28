"""Build named, conventional OpenType collections with protected variation glyphs."""

import argparse
from hashlib import sha1
from io import BytesIO
from pathlib import Path
import sys

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTCollection, TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph
from fontTools.ttLib.tables.DefaultTable import DefaultTable
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
import uharfbuzz as hb

from extension import compile_drawings, core_pairs, for_codes
from mono_hangul import METRICS as SHARED, pad_collection
from repertoire import (
    symbols,
    rows,
    EXT_H,
    PUNCT,
    REGIONS,
    ROOT,
    WORK,
    kx,
    macao,
    partition,
    resolve,
    source_fonts,
)

sys.path[:0] = [str(WORK / "glyphs/parametric"), str(WORK / "noto-regions")]
sys.path.insert(0, str(WORK / "glyphs/extended"))
from reference import references
from selector_art import symbol_art, hooked_top
from draw import artwork
from sans import shapes
from artwork import WEIGHTS, collection

sys.path.insert(0, str(WORK / "formats"))
from multipart import names

STAMP = 3880137600
VERSION = "0.113"


def subset(face, group, require):
    opts = hb.SubsetInput()
    opts.keep_everything()
    opts.flags &= ~hb.SubsetFlags.RETAIN_GIDS
    opts.flags |= hb.SubsetFlags.GLYPH_NAMES | hb.SubsetFlags.NO_BIDI_CLOSURE
    opts.glyph_set.clear()
    opts.glyph_set.update(require)
    opts.unicode_set.clear()
    opts.unicode_set.update(group | set(face.variation_selectors))
    return hb.SubsetPlan(face, opts)


def shared_plans(fonts, group, extra):
    # Different locl paths can retain different glyphs. Close their union so
    # the CFF, CID allocation and metrics can be shared by every face.
    required = {f.get_nominal_glyph(c) for f in fonts for c in group} | extra
    while True:
        plans = [subset(f.face, group, required) for f in fonts]
        maps = [dict(p.old_to_new_glyph_mapping) for p in plans]
        if all(m == maps[0] for m in maps):
            return maps[0], plans
        bigger = required.union(*maps)
        if bigger == required:
            raise ValueError("Inconsistent CFF ordering across source faces")
        required = bigger


def vertical_forms(fonts):
    # Resolve each intended punctuation position in a face which uses it.
    vertical = {}
    for c in PUNCT:
        for v, index, lang in [(0xFE00, 2, "zh-Hans"), (0xFE01, 3, "zh-Hant")]:
            font = fonts[index]
            gid = font.get_variation_glyph(c, v)
            buf = hb.Buffer()
            buf.add_codepoints([c, v])
            buf.script, buf.language, buf.direction = "hani", lang, "ttb"
            hb.shape(font, buf, {"locl": False})
            (info,) = buf.glyph_infos
            if gid != info.codepoint:
                vertical[gid] = info.codepoint
    return vertical


class StrokeDrawing:
    """Replay the same KAGE quadratic source into a CFF pen or bounds pen."""

    def __init__(self, data):
        self.data = data

    def replay(self, pen):
        Glyph(bytes(self.data)).draw(pen, None)


def append_glyphs(font, remap, protected, drawings, special, widths, heights, first):
    """Keep subroutine calls, hint bytes and FD selection for every clone."""
    order = list(font.getGlyphOrder())
    top = font["CFF "].cff.topDictIndex[0]
    strings = top.CharStrings
    h, v, origin = font["hmtx"], font["vmtx"], font["VORG"]
    used = set(order)
    free = (f"cid{i:05d}" for i in range(1, 65536) if f"cid{i:05d}" not in used)
    if len(order) + len(protected) + len(drawings) + int(first) > 65535:
        raise ValueError("16-bit part capacity exceeded")

    def append(fd, string, metrics, vertical, y):
        name = next(free)
        strings.charStrings[name] = len(order)
        strings.charStringsIndex.append(string)
        top.FDSelect.append(fd)
        order.append(name)
        h[name] = metrics
        v[name] = vertical
        origin[name] = y
        return name

    def clone(gid):
        idx = remap[gid]
        name = order[idx]
        return append(top.FDSelect[idx], strings[name], h[name], v[name], origin[name])

    selected = {gid: clone(gid) for gid in sorted(protected)}
    # The ordinary UTC reference must accept locl. Never give it the same
    # address as its protected registered sequence.
    default = clone(special) if first else None
    fd = top.FDSelect[remap[special]]
    private = top.FDArray[fd].Private
    for key, outline in sorted(drawings.items()):
        advance = widths.get(key, 1000)
        width = (
            None
            if private.defaultWidthX == advance
            else advance - private.nominalWidthX
        )
        pen = T2CharStringPen(width, None)
        bounds = BoundsPen(None)
        outline.replay(pen)
        outline.replay(bounds)
        x, y, right, top_y = map(round, bounds.bounds)
        if key in widths or key in macao()[0].values() or key in macao()[1].values():
            assert -130 <= x < right <= 1140 and -320 <= y < top_y <= 970, (
                key,
                bounds.bounds,
            )
        else:
            assert 0 <= x < right <= 1000 and -120 <= y < top_y <= 880, (
                key,
                bounds.bounds,
            )
        string = pen.getCharString(
            private=private, globalSubrs=font["CFF "].cff.GlobalSubrs
        )
        selected[key] = append(
            fd, string, (advance, x), (heights.get(key, 1000), 880 - top_y), 880
        )
    top.charset = order
    top.CIDCount = max(int(n[3:]) for n in order[1:]) + 1
    font.setGlyphOrder(order)
    font["maxp"].numGlyphs = len(order)
    return selected, default


def cmap(font, nominal, pairs):
    # HarfBuzz may retain aliases of explicitly requested glyphs. Restrict
    # nominal mappings to the owner part before adding the new format 14.
    tab = font["cmap"]
    tab.tables = [t for t in tab.tables if t.format != 14]
    for t in tab.tables:
        if t.isUnicode():
            if t.format not in (4, 12):
                raise ValueError(t.format)
            t.cmap = {
                c: name for c, name in nominal.items() if c < 65536 or t.format == 12
            }
    if pairs:
        uv = CmapSubtable.newSubtable(14)
        uv.platformID, uv.platEncID, uv.language = 0, 5, 0xFF
        uv.cmap, uv.uvsDict = {}, {}
        for (c, v), name in sorted(pairs.items()):
            assert c in nominal
            uv.uvsDict.setdefault(v, []).append((c, name))
        tab.tables.append(uv)


def layout(font, is_sc, utc, hooked, vertical):
    gsub = font["GSUB"].table
    features = gsub.FeatureList.FeatureRecord
    lookups = gsub.LookupList.Lookup

    def singles(index):
        sub = lookups[index].SubTable[0]
        return getattr(sub, "ExtSubTable", sub).mapping

    # All five upstream faces have a dedicated large single substitution
    # lookup for each non-default Han language. No small shared lookup is
    # changed. Check the actual source layout after subsetting.
    (hani,) = [r.Script for r in gsub.ScriptList.ScriptRecord if r.ScriptTag == "hani"]
    for item in hani.LangSysRecord:
        if (item.LangSysTag == "ZHS ") == is_sc:
            continue
        (index,) = [
            i
            for j in item.LangSys.FeatureIndex
            if features[j].FeatureTag == "locl"
            for i in features[j].Feature.LookupListIndex
            if len(singles(i)) > 100
        ]
        a, b = (hooked, utc) if is_sc else (utc, hooked)
        singles(index)[a] = b

    # All explicit punctuation variants use the same vertical result in
    # every language. Its protected target bypasses subsequent substitutions.
    (shared,) = {
        i for f in features if f.FeatureTag == "vrt2" for i in f.Feature.LookupListIndex
    }
    assert all(
        shared in f.Feature.LookupListIndex for f in features if f.FeatureTag == "vert"
    )
    singles(shared).update(vertical)


def name_face(font, family, weight, part, region):
    title = "Sans Mono" if family == "SansMono" else family
    title = f"CJKFont1 Unicode {title} {region} Part {part}"
    names(font, title, weight)
    tab = font["name"]
    for rec in list(tab.names):
        if rec.nameID in (1, 2) and weight not in ("Regular", "Bold"):
            text = title + " " + weight if rec.nameID == 1 else "Regular"
            tab.setName(text, rec.nameID, rec.platformID, rec.platEncID, rec.langID)
        if rec.nameID in (3, 5):
            text = (
                VERSION + ";" + tab.getDebugName(6)
                if rec.nameID == 3
                else "Version " + VERSION
            )
            tab.setName(text, rec.nameID, rec.platformID, rec.platEncID, rec.langID)
    font["head"].fontRevision = float(VERSION)
    font["head"].modified = STAMP


def encoded(tab, data):
    result = DefaultTable(tab)
    result.data = data
    return result


def pinned(path):
    masters = {
        r["collection"]: r["git_blob"]
        for r in rows(WORK / "glyphs/parametric/masters.tsv")
    }
    data = path.read_bytes()
    digest = sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
    if digest != masters[path.relative_to(ROOT).as_posix()]:
        raise ValueError(f"Unexpected source revision for {path}")
    return data


def make_core(path, out):
    data = pinned(path)
    fonts = source_fonts(data)
    family, weight = path.stem.replace("Noto", "").split("CJK-")
    assert weight in WEIGHTS[family]
    source = set(fonts[0].face.unicodes)
    assert all(set(f.face.unicodes) == source for f in fonts)
    forms, inventories = resolve(fonts, family)
    vertical = vertical_forms(fonts)

    with TTFont(path, fontNumber=2, lazy=True) as sc, TTFont(
        path, fontNumber=0, lazy=True
    ) as jp:
        drawings = artwork(sc, jp, family, WEIGHTS[family][weight])
        if family == "Sans":
            drawings.update(shapes(WEIGHTS[family][weight], pinned))
            drawings["hooked-top"] = hooked_top(fonts[0])
        with TTFont(path, fontNumber=4, lazy=True) as hk:
            additions, widths = references(
                family, WEIGHTS[family][weight], len(fonts) == 10, hk
            )
        drawings.update(additions)
        assert {g for g in drawings if not g.endswith(".mono")} == set(
            forms.values()
        ) | set(macao()[0].values()) | {
            g
            for g in inventories[0].values()
            if isinstance(g, str) and g not in {r["form"] for r in symbols().values()}
        }
    symbols_art, advances, heights = symbol_art(fonts, WEIGHTS[family][weight])
    shapes_used = {
        r[k]
        for r in symbols().values()
        for k in ("form", "vertical", "mono")
        if r[k] != "-"
        and not r[k].startswith("g0")
        and (k != "mono" or len(fonts) == 10)
    }
    assert symbols_art.keys() == shapes_used and drawings.keys().isdisjoint(shapes_used)
    widths.update(advances)
    drawings.update(symbols_art)
    bank_ids = sorted(
        {key for m in for_codes(source | set(forms)) for key in m.values()}
    )
    bank = compile_drawings(bank_ids, family, WEIGHTS[family][weight])
    dest = TTCollection()
    out.mkdir(exist_ok=True, parents=True)
    groups = partition(source, inventories[0], family)
    for part, group in enumerate(groups, 1):
        first = part == 1
        owned = group | set(forms) if first else group
        part_pairs = core_pairs(inventories, owned)
        targets = {g for m in part_pairs for g in m.values()}
        protected = {g for g in targets if isinstance(g, int)}
        if first:
            protected |= set(vertical.values()) | set(kx(family).values())
        # Use the same source FD for added contours in both CFF parts.
        special = inventories[0][EXT_H, 0xE0100]
        outlines = drawings.copy() if first else {}
        outlines.update(
            {
                g: StrokeDrawing(bank[g])
                for g in targets
                if isinstance(g, str) and g not in outlines
            }
        )
        remap, plans = shared_plans(fonts, group, protected | {special})
        original = [p.execute().blob.data for p in plans]
        shared = None
        for style, offset in [(family, 0)] + (
            [("SansMono", 5)] if len(fonts) == 10 else []
        ):
            for reg, face in zip(REGIONS, (0, 1, 2, 3, 4, 4, 4)):
                i = offset + face
                f = TTFont(
                    BytesIO(original[i]),
                    recalcBBoxes=False,
                    recalcTimestamp=False,
                    lazy=True,
                )
                if shared is None:
                    baseline = {tag: f.reader[tag] for tag in SHARED}
                    selected, utc = append_glyphs(
                        f,
                        remap,
                        protected,
                        outlines,
                        special,
                        widths,
                        heights,
                        first,
                    )
                    order = f.getGlyphOrder()
                    name_face(f, style, weight, part, reg)
                    shared = {tag: f.getTableData(tag) for tag in SHARED}
                    print(
                        f"{family} {weight} part {part}: {len(order)} glyphs",
                        flush=True,
                    )
                else:
                    assert all(f.reader[t] == baseline[t] for t in SHARED)
                    f.setGlyphOrder(order)
                    name_face(f, style, weight, part, reg)
                nominal = {
                    c: order[remap[fonts[i].get_nominal_glyph(c)]] for c in group
                }
                pairs = {key: selected[g] for key, g in part_pairs[i].items()}
                if first:
                    nominal.update({c: selected[g] for c, g in forms.items()})
                    if offset:
                        nominal.update(
                            {
                                c: selected[g + ".mono"]
                                for c, g in forms.items()
                                if g in widths
                            }
                        )
                    if reg == "MO":
                        nominal.update({c: selected[g] for c, g in macao()[0].items()})
                        pairs.update({p: selected[g] for p, g in macao()[1].items()})
                    if reg != "SC":
                        nominal[EXT_H] = utc
                    if reg == "KX":
                        nominal.update({c: selected[g] for c, g in kx(family).items()})
                    layout(
                        f,
                        reg == "SC",
                        utc,
                        selected[forms[EXT_H]],
                        {selected[a]: selected[b] for a, b in vertical.items()}
                        | {
                            selected[r["form"]]: selected[r["vertical"]]
                            for r in symbols().values()
                            if r["vertical"] != "-"
                        },
                    )
                cmap(f, nominal, pairs)
                f["OS/2"].recalcUnicodeRanges(f)
                # Freeze rebuilt tables before releasing the large CFF objects.
                for tag in ("cmap", "GSUB", "OS/2", "name"):
                    f[tag] = encoded(tag, f.getTableData(tag))
                for tag, blob in shared.items():
                    f[tag] = encoded(tag, blob)
                # Reopen the serialized face so that saving the collection
                # does not need the live glyph order or table dependencies.
                tmp = BytesIO()
                f.save(tmp, reorderTables=False)
                f.close()
                tmp.seek(0)
                dest.fonts.append(TTFont(tmp, lazy=True, recalcTimestamp=False))
    if family == "Sans" and len(fonts) == 10:
        if pad_collection(dest) != len(REGIONS):
            raise ValueError("Missing Sans Mono edition")
    target = out / f"CJKFont1Unicode{family}-{weight}.ttc"
    dest.save(target)
    dest.close()
    return target, family, weight, source | set(forms)


def make(path, out):
    target, family, weight, present = make_core(path, out)
    # Keep CFF and TrueType in separate collections. Some consumers assume
    # that all faces of a collection have the first face's outline format.
    from extension import extend

    with TTCollection(target, lazy=True, recalcTimestamp=False) as core:
        extension = extend(
            core, family, weight, WEIGHTS[family][weight], present, name_face
        )
        extension.save(out / f"CJKFont1Han{family}-{weight}.ttc")
        extension.close()
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("family", choices=("Sans", "Serif"))
    parser.add_argument("weight")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(make(collection(args.family, args.weight), args.output))
