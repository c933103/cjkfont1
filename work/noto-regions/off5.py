"""Keep all original glyph IDs and add 24-bit localization for the new characters."""

from copy import copy, deepcopy
import struct, sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables as ot
import uharfbuzz as hb
from artwork import HERE, REGIONS
from fonts import naming, name_base
from masters import LANG, shape

sys.path.insert(0, str(HERE.parent / "regular/release"))
from build_off5 import Outlines, export


class Single24(ot.SingleSubst):
    def __init__(self, mapping):
        self.mapping = mapping

    def compile(self, writer, font):
        mapping = sorted(self.mapping.items())
        n = len(mapping)
        offset = 9 + 3 * n
        data = struct.pack(">H", 4) + offset.to_bytes(4, "big") + n.to_bytes(3, "big")
        data += b"".join(gid.to_bytes(3, "big") for _, gid in mapping)
        data += (
            struct.pack(">H", 3)
            + n.to_bytes(3, "big")
            + b"".join(gid.to_bytes(3, "big") for gid, _ in mapping)
        )
        writer.writeData(data)


def localized_gsub(font, maps):
    table = font["GSUB"].table
    tags = ("JAN ", "KOR ", "ZHS ", "ZHT ", "ZHH ")
    lookups = {}
    for tag, r in zip(tags, REGIONS):
        if not maps[r]:
            continue
        ext = ot.ExtensionSubst()
        ext.Format = 1
        ext.ExtensionLookupType = 1
        ext.ExtSubTable = Single24(maps[r])
        lookup = ot.Lookup()
        lookup.LookupType = 7
        lookup.LookupFlag = 0
        lookup.SubTable = [ext]
        lookup.SubTableCount = 1
        lookups[tag] = len(table.LookupList.Lookup)
        table.LookupList.Lookup.append(lookup)
    table.LookupList.LookupCount = len(table.LookupList.Lookup)
    records = table.FeatureList.FeatureRecord
    cache = {}
    for sr in table.ScriptList.ScriptRecord:
        for language in sr.Script.LangSysRecord:
            tag = language.LangSysTag
            if tag not in lookups:
                continue
            lang = language.LangSys
            indices = lang.FeatureIndex
            old = next((i for i in indices if records[i].FeatureTag == "locl"), None)
            key = tag, old
            if key not in cache:
                new = ot.FeatureRecord()
                new.FeatureTag = "locl"
                feature = deepcopy(records[old].Feature) if old is not None else ot.Feature()
                if old is None:
                    feature.FeatureParams = None
                    feature.LookupListIndex = []
                feature.LookupListIndex.append(lookups[tag])
                feature.LookupCount = len(feature.LookupListIndex)
                new.Feature = feature
                cache[key] = len(records)
                records.append(new)
            lang.FeatureIndex = [cache[key] if i == old else i for i in indices]
            if old is None:
                lang.FeatureIndex.append(cache[key])
            lang.FeatureCount = len(lang.FeatureIndex)
    order = sorted(range(len(records)), key=lambda i: records[i].FeatureTag)
    remap = {old: new for new, old in enumerate(order)}
    table.FeatureList.FeatureRecord = [records[i] for i in order]
    table.FeatureList.FeatureCount = len(records)
    for sr in table.ScriptList.ScriptRecord:
        for lang in [sr.Script.DefaultLangSys] + [l.LangSys for l in sr.Script.LangSysRecord]:
            if lang is not None:
                lang.FeatureIndex = sorted(remap[i] for i in lang.FeatureIndex)
                if lang.ReqFeatureIndex != 0xFFFF:
                    lang.ReqFeatureIndex = remap[lang.ReqFeatureIndex]
    return font["GSUB"].compile(font)


def native_outlines(source, index):
    shaper = hb.Font(hb.Face(source.read_bytes(), index))
    outlines = Outlines()
    with TTFont(source, fontNumber=index) as f:
        h, v = f["hmtx"], f["vmtx"]
        for gid, n in enumerate(f.getGlyphOrder()):
            outlines.append(shaper, gid, h[n][0], v[n][0], shaper.get_glyph_v_origin(gid)[1])
        fingerprints = {t: f.reader[t] for t in ("CFF ", "hmtx", "vmtx", "VORG")}
    return outlines, fingerprints


def build(source, index, style, region, weight, baseline, extension, path):
    original, signatures = baseline
    shaper = hb.Font(hb.Face(extension))
    with TTFont(source, fontNumber=index, recalcTimestamp=False) as base:
        assert all(base.reader[t] == data for t, data in signatures.items())
        native = set(base.getBestCmap())
        extra = list(sorted(shaper.face.unicodes))
        assert not native.intersection(extra)
        n = len(base.getGlyphOrder())
        outlines = deepcopy(original)
        mapping = {}
        alts = {r: {} for r in REGIONS}
        gids = [shaper.get_nominal_glyph(cp) for cp in extra]
        assert len(gids) == len(set(gids))
        for i, gid in enumerate(gids):
            mapping[gid] = n + i
        for cp, orig in zip(extra, gids):
            for r in REGIONS:
                other = shape(shaper, cp, LANG[r])
                if other != orig:
                    if other not in mapping:
                        mapping[other] = n + len(mapping)
                    alts[r][mapping[orig]] = mapping[other]
        for gid in mapping:
            outlines.append(
                shaper,
                gid,
                shaper.get_glyph_h_advance(gid),
                -shaper.get_glyph_v_advance(gid),
                shaper.get_glyph_v_origin(gid)[1],
            )
        gsub = localized_gsub(base, alts)
        # The legacy exporter accepts prepared name and GSUB data for these regional editions.
        # Only metadata changes here. All source layout and embedded Noto glyph programs
        # used for nominal and alternate input retain their original indices.
        family = name_base(style, region) + " OFF5"
        naming(base, family, weight)
        label = base["name"].compile(base)
        export(path, base, base, outlines, n, extra, 0, name_table=label, gsub_table=gsub)
        final = hb.Font(hb.Face(path.read_bytes()))
        assert set(final.face.unicodes) == native | set(extra)
        old = hb.Font(hb.Face(source.read_bytes(), index))
        for selector in old.face.variation_selectors:
            for cp in old.face.variation_unicodes(selector):
                assert old.get_variation_glyph(cp, selector) == final.get_variation_glyph(
                    cp, selector
                )
        for cp in map(ord, "骨青靑述曜水直令口"):
            for lang in LANG.values():
                for vertical in (False, True):
                    assert shape(old, cp, lang, vertical) == shape(final, cp, lang, vertical)
        for cp, oldgid in zip(extra, gids):
            basegid = mapping[oldgid]
            assert final.get_nominal_glyph(cp) == basegid
            assert final.get_glyph_extents(basegid).width > 0
            for r in REGIONS:
                wanted = alts[r].get(basegid, basegid)
                assert (
                    shape(final, cp, LANG[r]) == wanted
                    and shape(final, cp, LANG[r], True) == wanted
                ), (cp, r, wanted, shape(final, cp, LANG[r]))
    return len(mapping)
