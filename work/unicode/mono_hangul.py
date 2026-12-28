"""Fit the inherited 920-unit Hangul blocks to Sans Mono's 1,000-unit grid."""

from argparse import ArgumentParser
from copy import copy
from hashlib import sha256
from pathlib import Path

from fontTools.cffLib.transforms import desubroutinizeCharString
from fontTools.ttLib import TTCollection
from fontTools.ttLib.tables.DefaultTable import DefaultTable

PAD = 40
HALFWIDTH = range(0xFFA0, 0xFFDD)
METRICS = ("CFF ", "hmtx", "vmtx", "VORG", "hhea", "vhea", "maxp")


def translate(string, dx, advance):
    # The pinned Sans CFF has horizontal hints, vertical hints (sometimes
    # implicit before hintmask), then an initial relative move. All subsequent
    # coordinates are deltas. Shift the hint origin as well as the path.
    desubroutinizeCharString(string)
    p = list(string.program)
    ops = [(i, v) for i, v in enumerate(p) if isinstance(v, str)]
    first, op = ops[0]
    if first % 2 != (advance == 0):
        raise ValueError("Unexpected Hangul width operand")
    if op == "endchar":
        return False  # Empty fillers still need the correct advance.
    (stem, hint), (move, kind) = ops[1:3]
    if not (
        op in ("hstem", "hstemhm")
        and hint in ("vstem", "vstemhm", "hintmask")
        and stem > first + 1
        and kind in ("rmoveto", "hmoveto")
    ):
        raise ValueError(f"Review Hangul charstring prefix: {ops[:3]}")
    p[first + 1] += dx
    p[move - (2 if kind == "rmoveto" else 1)] += dx
    string.setProgram(p)
    return True


def fit(font):
    order = list(font.getGlyphOrder())
    top = font["CFF "].cff.topDictIndex[0]
    strings = top.CharStrings
    h, v, origin = font["hmtx"], font["vmtx"], font["VORG"]
    cmap = font.getBestCmap()
    fd = top.FDSelect[font.getGlyphID(cmap[0xAC00])]
    private = top.FDArray[fd].Private
    if font["head"].unitsPerEm != 1000 or private.defaultWidthX != 920:
        raise ValueError("Expected unpadded Noto Sans CJK Hangul")
    group = [n for i, n in enumerate(order) if top.FDSelect[i] == fd]
    overlays = {n for n in group if h[n][0] == 0}
    if len(overlays) != 737 or len(group) - len(overlays) != 12742:
        raise ValueError("Review changed Hangul font dictionary")

    # The source maps 52 halfwidth characters to the same glyphs as ordinary
    # jamo. Preserve their original widths and paths with explicit CFF widths.
    aliases = {c: cmap[c] for c in HALFWIDTH if c in cmap}
    originals = set(aliases.values())
    if (
        len(aliases) != 52
        or len(originals) != 52
        or not originals <= set(group) - overlays
    ):
        raise ValueError("Review halfwidth Hangul aliases")
    used = set(order)
    free = (f"cid{i:05d}" for i in range(1, 65536) if f"cid{i:05d}" not in used)
    if len(order) + len(originals) > 65535:
        raise ValueError("Part 1 glyph capacity exceeded")
    clones = {}
    for old in sorted(originals):
        name = clones[old] = next(free)
        string = copy(strings[old])
        desubroutinizeCharString(string)
        string.setProgram([920 - private.nominalWidthX, *string.program])
        strings.charStrings[name] = len(order)
        strings.charStringsIndex.append(string)
        top.FDSelect.append(fd)
        order.append(name)
        h[name], v[name], origin[name] = h[old], v[old], origin[old]

    for name in group:
        advance, left = h[name]
        if advance not in (0, 920):
            raise ValueError(f"Unexpected advance for {name}")
        # The leading glyph now advances 80 more. Its zero-width followers
        # therefore need -40 relative to the pen to move +40 on the page.
        dx = PAD if advance else -PAD
        ink = translate(strings[name], dx, advance)
        h[name] = (1000 if advance else 0, left + dx if ink else left)
    private.defaultWidthX = 1000
    top.charset = order
    top.CIDCount = max(int(n[3:]) for n in order[1:]) + 1
    font.setGlyphOrder(order)
    font["maxp"].numGlyphs = len(order)
    return order, {c: clones[n] for c, n in aliases.items()}, overlays


def vertical(font, overlays):
    # Vertical shaping already subtracts half of the new horizontal advance
    # for the base. Compensate the overlay shift without moving the column.
    table = font["GPOS"].table
    indices = {
        i
        for r in table.FeatureList.FeatureRecord
        if r.FeatureTag == "vert"
        for i in r.Feature.LookupListIndex
    }
    matches = [
        s
        for i in indices
        for s in table.LookupList.Lookup[i].SubTable
        if hasattr(s, "Value") and set(s.Coverage.glyphs) == overlays
    ]
    if len(matches) != 1 or matches[0].Value.XPlacement != 460:
        raise ValueError("Review vertical jamo positioning")
    matches[0].Value.XPlacement += PAD


def pad_collection(collection):
    """Transform only serialized Part 1 Mono faces. Reuse identical table data."""
    cache = {}
    count = 0
    for font in collection.fonts:
        family = font["name"].getDebugName(1)
        if " Sans Mono " not in family or not family.endswith(" Part 1"):
            continue
        count += 1
        font.recalcBBoxes = font.recalcTimestamp = False
        key = tuple(sha256(font.reader[t]).digest() for t in METRICS)
        if key not in cache:
            order, aliases, overlays = fit(font)
            raw = {tag: font.getTableData(tag) for tag in METRICS}
            cache[key] = order, aliases, overlays, raw
        order, aliases, overlays, raw = cache[key]
        # Decode each regional cmap before replacing the glyph order.
        cmap = font["cmap"]
        font.setGlyphOrder(order)
        for sub in cmap.tables:
            if sub.isUnicode() and sub.format in (4, 12):
                sub.cmap.update(aliases)
        vertical(font, overlays)
        # Freeze all edited tables. Keep unrelated tables byte-for-byte.
        data = {
            **raw,
            "cmap": font.getTableData("cmap"),
            "GPOS": font.getTableData("GPOS"),
        }
        font.tables.clear()
        for tag, blob in data.items():
            font[tag] = DefaultTable(tag)
            font[tag].data = blob
    if not count:
        raise ValueError("No CJKFont1 Unicode Sans Mono Part 1 faces")
    return count


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    if args.source.resolve() == args.target.resolve():
        parser.error("Choose a separate output collection")
    with TTCollection(
        args.source, lazy=True, recalcTimestamp=False, recalcBBoxes=False
    ) as fonts:
        count = pad_collection(fonts)
        fonts.save(args.target)
        print(args.target, count, "Sans Mono editions")
