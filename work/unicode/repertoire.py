"""Resolve versioned Unicode links to original Noto glyphs or editable form IDs."""

from collections import defaultdict
import csv
from functools import cache
import json
from pathlib import Path
import sys

import uharfbuzz as hb

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "work"
MAP = WORK / "mappings/unicode"
sys.path.insert(0, str(ROOT / "tools"))
from unicode_targets import points

REGIONS = ("JP", "KR", "SC", "TC", "HK", "KX", "MO")
LANGUAGES = ("ja", "ko", "zh-Hans", "zh-Hant", "zh-HK", "und")
PUNCT = {0x3001, 0x3002, 0xFF01, 0xFF0C, 0xFF0E, 0xFF1A, 0xFF1B, 0xFF1F}
EXT_H = 0x31350


def rows(path):
    with path.open(encoding="utf-8") as source:
        yield from csv.DictReader(source, delimiter="\t")


def expand(fields):
    return {c for field in fields.split() for c in points(field)}


@cache
def target(group):
    return {
        c
        for r in rows(WORK / "reports/targets-18.0.0.tsv")
        if r["group"] == group
        for c in expand(r["inclusive_hex_ranges"])
    }


@cache
def ivd():
    result = defaultdict(set)
    for r in rows(WORK / "reports/ivd-targets.tsv"):
        for c in expand(r["inclusive_base_ranges"]):
            result[r["collection"]].add((c, int(r["selector"], 16)))
    assert len(set.union(*result.values())) == 29642
    return dict(result)


@cache
def kx(family):
    column = int(family == "Serif")
    original = json.loads((WORK / "regular/regional.json").read_text(encoding="utf-8"))
    selected = {ord(c): v[column] for c, v in original["kx"].items()}
    for r in rows(WORK / "coverage/kx-witnesses.tsv"):
        selected[ord(r["character"])] = int(r[family.lower() + "_cid"][3:])
    return selected


def uvs(font):
    face = font.face
    return {
        (c, v): font.get_variation_glyph(c, v)
        for v in face.variation_selectors
        for c in face.variation_unicodes(v)
    }


def link(result, key, value):
    if not value or key in result:
        raise ValueError(f"Missing drawing or conflicting mapping for {key!r}")
    result[key] = value


@cache
def macao():
    defaults, variants = {}, {}
    records = list(rows(MAP / "mscs.tsv"))
    assert [int(r["SN"]) for r in records] == list(range(1, 444))
    for r in records:
        if r["form"] == "-":
            continue
        if r["scalar"] != "-":
            link(defaults, int(r["scalar"], 16), r["form"])
        if r["selector"] != "-":
            key = int(r["base"], 16), int(r["selector"], 16)
            link(variants, key, r["form"])
    assert len(defaults) == 348 and len(variants) == 158
    assert {key for key in variants if key[1] >= 0xE0100} == ivd()["MSARG"]
    return defaults, variants


@cache
def symbols():
    return {
        (int(r["base"], 16), int(r["selector"], 16)): r
        for r in rows(MAP / "symbols.tsv")
    }


@cache
def corrections():
    return {
        (int(r["base"], 16), int(r["selector"], 16)): (
            r["chosen"] if r["chosen"].startswith("g0") else int(r["chosen"], 16)
        )
        for r in rows(MAP / "jis-chart.tsv")
        if r["chosen"] != r["donor"]
    }


@cache
def sans_overrides():
    return {
        (int(r["base"], 16), int(r["selector"], 16)): r["Sans_override"]
        for r in rows(MAP / "jis-chart.tsv")
        if r["Sans_override"] != "-"
    }


def resolve(fonts, family):
    # Resolve default UVS entries in their *own* face first. None in one
    # format 14 table is not a portable reference to a regional drawing.
    original = [uvs(f) for f in fonts]
    jp = original[0]
    pairs = {}
    for inventory in original:
        for p, gid in inventory.items():
            if p[1] >= 0xE0100 and p not in pairs:
                link(pairs, p, gid)
            elif p[1] >= 0xE0100 and pairs[p] != gid:
                raise ValueError(f"IVD sources disagree on {p}")
    assert set(pairs) == (ivd()["Adobe-Japan1"] | ivd()["KRName"]) - {
        (EXT_H, 0xE0100),
        (0x6CE8, 0xE0102),
    }
    link(pairs, (EXT_H, 0xE0100), jp[0x793A, 0xE0100])
    forms = {}
    for r in rows(MAP / "forms.tsv"):
        c = int(r["base"], 16)
        if r["selector"] == "-":
            link(forms, c, r["form"])
        else:
            link(pairs, (c, int(r["selector"], 16)), r["form"])
    if family == "Sans":
        for r in rows(MAP / "sans.tsv"):
            link(forms, int(r["base"], 16), r["form"])
    for r in rows(MAP / "mj.tsv"):
        c, v, old = (int(r[k], 16) for k in ("base", "selector", "donor"))
        assert (c, v) in ivd()["Moji_Joho"]
        assert ((c, v) in ivd()["Hanyo-Denshi"]) == (r["HD"] != "-")
        if r["evidence"][0].isdigit():
            assert jp[c, old] == fonts[0].get_nominal_glyph(c)
        if isinstance(corrections().get((c, v)), str):
            continue
        if family == "Sans" and (c, v) in sans_overrides():
            link(pairs, (c, v), sans_overrides()[c, v])
        else:
            link(pairs, (c, v), jp[c, corrections().get((c, v), old)])
    for r in rows(MAP / "hk.tsv"):
        link(forms, int(r["base"], 16), r["form"])
    defaults, variants = macao()
    for c, form in defaults.items():
        if c not in forms and not fonts[0].get_nominal_glyph(c):
            link(forms, c, form)
    for key, form in variants.items():
        if key[1] >= 0xE0100:
            link(pairs, key, form)
    assert set(pairs) <= set.union(*ivd().values())
    assert set(forms) <= target("text") - set(fonts[0].face.unicodes)
    compat = {
        (int(r["base"], 16), int(r["selector"], 16)): int(r["scalar"], 16)
        for r in rows(MAP / "compat.tsv")
    }
    by_face = []
    for font, retained in zip(fonts, original):
        result = pairs.copy()
        for key, gid in retained.items():
            if key[1] < 0xE0100:
                assert key in compat or key[0] in PUNCT
                link(result, key, gid)
        # Standardized pairs name an exact compatibility character. Use
        # this face's own drawing, never a normalized unified character.
        for key, cp in compat.items():
            gid = font.get_nominal_glyph(cp)
            if gid and key not in result and font.get_nominal_glyph(key[0]):
                link(result, key, gid)
        for key, form in variants.items():
            if key[1] < 0xE0100 and key not in result:
                assert forms[compat[key]] == form
                link(result, key, form)
        for p, r in symbols().items():
            if r["form"].startswith("g0"):
                continue
            key = r["mono"] if len(by_face) >= 5 and r["mono"] != "-" else r["form"]
            link(result, p, key)
        assert retained.items() <= result.items()
        assert all(c in forms or font.get_nominal_glyph(c) for c, v in result)
        if by_face:
            assert result.keys() == by_face[0].keys()
        by_face.append(result)
    return forms, by_face


def partition(source, pairs, family):
    core = expand((MAP / "iicore.txt").read_text())
    assert len(core) == 9810 and core <= source
    # Reserve Part 1 for the original standardized bases and regional
    # anchors. Other IVS follow their base into Parts 2–4.
    owners = (
        {c for c, v in pairs if v < 0xE0100}
        | set(macao()[0])
        | {c for c, v in macao()[1]}
    ) & source
    # Keep every unmodified non-Han run, including Hangul, in one part.
    main = (source - target("Han")) | core | owners | set(kx(family))
    # Keep the named compatibility characters with their canonical bases.
    main |= {c for c in source if 0xF900 <= c <= 0xFAFF or 0x2F800 <= c <= 0x2FA1F}
    assert main <= source
    return main, source - main


def source_fonts(data):
    blob = hb.Blob(data)
    fonts = [hb.Font(hb.Face(blob, i)) for i in range(hb.Face(blob).count)]
    assert len(fonts) in (5, 10)
    return fonts
