"""Resolve new selector sources and build shared TrueType banks for additional Han."""

from copy import copy, deepcopy
import csv
from functools import cache
import lzma
from struct import pack, unpack_from
import subprocess

from fontTools.fontBuilder import FontBuilder
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.otlLib.builder import buildLookup, buildSingleSubstSubtable
from fontTools.ttLib import TTCollection
from fontTools.ttLib.tables.DefaultTable import DefaultTable

from repertoire import corrections, symbols, MAP, WORK, REGIONS, target, rows, ivd, link

SOURCES = WORK / "glyphs/extended"
EXT_B = set(range(0x20000, 0x2A6E0))
TAGS = ("JAN", "KOR", "ZHS", "ZHT", "ZHH")


@cache
def records():
    with lzma.open(MAP / "han.tsv.xz", "rt") as source:
        return {
            int(row["base"], 16): tuple(
                row[r] if row[r] != "-" else row["default"] for r in REGIONS[:5]
            )
            + (row["default"],)
            for row in csv.DictReader(source, delimiter="\t")
        }


@cache
def additions():
    """Explicit selector targets for JP/KR/SC/TC/HK. KX and MO inherit HK."""
    result = [{} for _ in range(5)]
    for r in rows(MAP / "ivs-gaps.tsv"):
        p = int(r["base"], 16), int(r["selector"], 16)
        if r["action"] != "add":
            continue
        assert (
            p in ivd()["Moji_Joho"] or p in ivd()["Hanyo-Denshi"] or p in ivd()["CAAPH"]
        )
        for dest in result:
            link(dest, p, r["form"])
    for p, form in corrections().items():
        if isinstance(form, str):
            for dest in result:
                link(dest, p, form)
    for r in rows(MAP / "review.tsv"):
        p = int(r["base"], 16), int(r["selector"], 16)
        assert p in ivd()["Moji_Joho"] or p in ivd()["Hanyo-Denshi"]
        for dest in result:
            link(dest, p, r["form"])
    for p, r in symbols().items():
        if r["form"].startswith("g0"):
            for dest in result:
                link(dest, p, r["form"])
    # The compatibility characters for the remaining SVS have editable
    # drawings in the Han bank. Select the same regional source used by
    # the named scalar and give the selector an independent address.
    compat = {
        (int(r["base"], 16), int(r["selector"], 16)): int(r["scalar"], 16)
        for r in rows(MAP / "compat.tsv")
    }
    for r in rows(MAP / "svs-gaps.tsv"):
        if r["action"] != "add":
            continue
        p = int(r["base"], 16), int(r["selector"], 16)
        cp = int(r["scalar"], 16)
        assert compat[p] == cp
        for locale, dest in enumerate(result):
            link(dest, p, records()[cp][locale])
    return result


def for_codes(codes):
    return [
        {p: g for p, g in inventory.items() if p[0] in codes}
        for inventory in additions()
    ]


def core_pairs(inventories, codes):
    extra = for_codes(codes)
    resolved = []
    for i, inventory in enumerate(inventories):
        selected = {p: g for p, g in inventory.items() if p[0] in codes}
        assert selected.keys().isdisjoint(extra[i % 5])
        resolved.append(selected | extra[i % 5])
    return resolved


def protected_targets(codes, order, forms):
    # GSUB only knows the ordinary glyph addresses assigned above.
    # Reuse a protected address between selectors for the same drawing.
    links = for_codes(codes)
    slots = {}
    for key in sorted({key for mapping in links for key in mapping.values()}):
        slots[key] = len(order)
        forms.append(key)
        order.append(f"h{len(order)}")
    if len(order) > 65535:
        raise ValueError("TrueType part capacity exceeded")
    return [{p: slots[key] for p, key in mapping.items()} for mapping in links]


def assignments(codes):
    # Keep separate addresses for two characters sharing a drawing. This
    # lets locl choose a different regional form for either of them.
    order = [".notdef"]
    forms = []
    by_region = [{} for _ in range(6)]
    for c in sorted(codes):
        seen = {}
        for face, form in zip(by_region, records()[c]):
            if form not in seen:
                seen[form] = len(order)
                forms.append(form)
                order.append(f"h{len(order)}")
            face[c] = seen[form]
    assert len(order) <= 65535
    return order, forms, by_region


def compile_drawings(ids, family, weight):
    data = lzma.decompress((SOURCES / "strokes.tsv.xz").read_bytes())
    more = lzma.decompress((SOURCES / "variants.tsv.xz").read_bytes())
    data += more.split(b"\n", 1)[1]
    data += (SOURCES / "review.tsv").read_bytes().split(b"\n", 1)[1]
    data += (SOURCES / "adjustments.tsv").read_bytes().split(b"\n", 1)[1]
    result = subprocess.run(
        ["node", str(SOURCES / "strokes.cjs"), family, str(weight)],
        input=(" ".join(ids) + "\n").encode() + data,
        stdout=subprocess.PIPE,
        check=True,
    )
    return unpack_drawings(ids, result.stdout)


def unpack_drawings(ids, data):
    glyphs = {}
    offset = 0
    for key in ids:
        (size,) = unpack_from(">I", data, offset)
        offset += 4
        glyphs[key] = memoryview(data)[offset : offset + size]
        offset += size
    assert offset == len(data)
    return glyphs


def binary(font, tag, data):
    table = font[tag] = DefaultTable(tag)
    table.data = data


def outline_tables(order, forms, glyphs, source):
    fb = FontBuilder(1000, isTTF=True)
    f = fb.font
    f.recalcBBoxes = f.recalcTimestamp = False
    fb.setupGlyphOrder(order)
    fb.setupPost(keepGlyphNames=False)
    f["head"] = deepcopy(source["head"])
    f["head"].indexToLocFormat = 1
    f["head"].flags = 3
    f["head"].glyphDataFormat = 0
    f["maxp"].maxZones = 1
    coords, hm, vm, offsets = bytearray(), bytearray(), bytearray(), [0, 0]
    hm.extend(pack(">Hh", 1000, 0))
    vm.extend(pack(">Hh", 1000, 0))
    bounds = []
    max_contours = max_points = 0
    for key in forms:
        glyph = glyphs[key]
        count, x, y, right, top = unpack_from(">hhhhh", glyph)
        assert count > 0 and 0 <= x < right <= 1000 and -120 <= y < top <= 880, key
        bounds.append((x, y, right, top))
        points = unpack_from(">H", glyph, 8 + 2 * count)[0] + 1
        max_contours, max_points = max(max_contours, count), max(max_points, points)
        hm.extend(pack(">Hh", 1000, x))
        vm.extend(pack(">Hh", 1000, 880 - top))
        coords.extend(glyph)
        offsets.append(len(coords))
    f["maxp"].maxContours, f["maxp"].maxPoints = max_contours, max_points
    xs, ys, rights, tops = zip(*bounds)
    head = f["head"]
    head.xMin, head.yMin, head.xMax, head.yMax = (
        min(xs),
        min(ys),
        max(rights),
        max(tops),
    )
    h = f["hhea"] = deepcopy(source["hhea"])
    h.advanceWidthMax = 1000
    h.minLeftSideBearing, h.minRightSideBearing = 0, 1000 - head.xMax
    h.xMaxExtent, h.numberOfHMetrics = head.xMax, len(order)
    v = f["vhea"] = deepcopy(source["vhea"])
    v.advanceHeightMax = 1000
    v.minTopSideBearing, v.minBottomSideBearing = 0, 120 + head.yMin
    v.yMaxExtent, v.numberOfVMetrics = 880 - head.yMin, len(order)
    binary(f, "glyf", bytes(coords))
    binary(f, "loca", pack(f">{len(offsets)}I", *offsets))
    binary(f, "hmtx", bytes(hm))
    binary(f, "vmtx", bytes(vm))
    return f


def localized(font, order, by_region):
    # A language switch selects from every possible nominal address. A
    # single shared GSUB works in every face, including language-neutral KX.
    lookups = []
    features = []
    for tag, region in zip(TAGS, by_region):
        changes = {
            order[other[c]]: order[gid]
            for c, gid in region.items()
            for other in by_region
            if other[c] != gid
        }
        if not changes:
            continue
        # Use feaLib for language systems and extension lookups for the large
        # generated mappings, split so every coverage offset fits in 16 bits.
        features.append(f"language {tag} exclude_dflt; sub h1 by h{2+len(lookups)};")
        items = sorted(changes.items(), key=lambda p: font.getGlyphID(p[0]))
        subtables = [
            buildSingleSubstSubtable(dict(items[i : i + 6000]))
            for i in range(0, len(items), 6000)
        ]
        lookups.append(buildLookup(subtables, table="GSUB", extension=True))
    if features:
        addOpenTypeFeaturesFromString(
            font,
            "languagesystem DFLT dflt; languagesystem hani dflt; feature locl { script hani; "
            + " ".join(features)
            + " } locl;",
        )
        table = font["GSUB"].table.LookupList
        assert len(table.Lookup) == len(lookups)
        table.Lookup = lookups
        binary(font, "GSUB", font.getTableData("GSUB"))


def extend(dest, family, weight, axis, present, name_face):
    missing = target("Han") - present
    assert len(missing) in (72560, 72617) and missing <= records().keys()
    ids = sorted(
        {form for c in missing for form in records()[c]}
        | {g for mapping in for_codes(missing) for g in mapping.values()}
    )
    glyphs = compile_drawings(ids, family, axis)
    editions = len(dest.fonts) // 2
    extra = TTCollection()
    for part, codes in enumerate([missing & EXT_B, missing - EXT_B], 3):
        order, forms, regions = assignments(codes)
        selected = protected_targets(codes, order, forms)
        print(f"{family} {weight} part {part}: {len(order)} glyphs", flush=True)
        base = outline_tables(order, forms, glyphs, dest.fonts[0])
        localized(base, order, regions)
        encoded = {}
        for i in range(editions):
            reg = REGIONS[i % len(REGIONS)]
            locale = min(i % len(REGIONS), 4)
            source = dest.fonts[i]
            face = copy(base)
            face.tables = base.tables.copy()
            face["head"] = deepcopy(base["head"])
            face["name"] = deepcopy(source["name"])
            name_face(
                face, family if i < len(REGIONS) else "SansMono", weight, part, reg
            )
            if locale not in encoded:
                builder = FontBuilder(font=face)
                builder.setupCharacterMap(
                    {c: order[g] for c, g in regions[locale].items()},
                    uvs=[
                        (c, v, order[g])
                        for (c, v), g in sorted(selected[locale].items())
                    ],
                )
                metrics = face["OS/2"] = deepcopy(source["OS/2"])
                metrics.xAvgCharWidth = 1000
                metrics.usFirstCharIndex = min(min(codes), 65535)
                metrics.usLastCharIndex = 65535
                metrics.usMaxContext = 1
                metrics.ulCodePageRange1 = metrics.ulCodePageRange2 = 0
                metrics.recalcUnicodeRanges(face)
                encoded[locale] = {t: face.getTableData(t) for t in ("cmap", "OS/2")}
            for tag, data in encoded[locale].items():
                binary(face, tag, data)
            extra.fonts.append(face)
    return extra
