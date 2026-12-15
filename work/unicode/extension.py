"""Build two shared TrueType outline banks for the remaining Unicode 18 Han."""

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

from repertoire import MAP, WORK, REGIONS, target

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
    ids = sorted({form for c in missing for form in records()[c]})
    glyphs = compile_drawings(ids, family, axis)
    editions = len(dest.fonts) // 2
    extra = TTCollection()
    for part, codes in enumerate([missing & EXT_B, missing - EXT_B], 3):
        order, forms, regions = assignments(codes)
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
                    {c: order[g] for c, g in regions[locale].items()}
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
