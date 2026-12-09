"""Export and verify hand-designed, monochrome native strikes with matching outlines."""

import argparse
import struct
import sys
from tempfile import TemporaryDirectory
from pathlib import Path

import freetype
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.DefaultTable import DefaultTable
from multipart import HERE, collect, names, partition

sys.path.insert(0, str(HERE.parent / "regular/release"))
from build_off5 import convert

STAMP = 3805891200


def packed(rows):
    size = len(rows)
    width = (size + 7) // 8
    return b"".join(
        (
            int(row.replace(".", "0").replace("#", "1"), 2) << (width * 8 - size)
        ).to_bytes(width, "big")
        for row in rows
    )


def export(size, region, grids, part, folder):
    ascent = size - 1
    family = f"CJKFont1 Pixel {size} {region} Study"
    if part is not None:
        family += f" Part {part}"
    stem = family.replace(" ", "")
    bdf = [
        "STARTFONT 2.1",
        f"FONT -CJKFont1-{family}-Medium-R-Normal--{size}-{size * 10}-72-72-C-{size * 10}-ISO10646-1",
        f"SIZE {size} 72 72",
        f"FONTBOUNDINGBOX {size} {size} 0 -1",
        "STARTPROPERTIES 9",
        f'FAMILY_NAME "{family}"',
        'WEIGHT_NAME "Regular"',
        f"PIXEL_SIZE {size}",
        f"POINT_SIZE {size * 10}",
        f"FONT_ASCENT {ascent}",
        "FONT_DESCENT 1",
        'CHARSET_REGISTRY "ISO10646"',
        'CHARSET_ENCODING "1"',
        'SPACING "C"',
        "ENDPROPERTIES",
        f"CHARS {len(grids)}",
    ]
    for cp, grid in grids.items():
        bdf += [
            f"STARTCHAR u{cp:05X}",
            f"ENCODING {cp}",
            "SWIDTH 1000 0",
            f"DWIDTH {size} 0",
            f"BBX {size} {size} 0 -1",
            "BITMAP",
        ]
        bdf.extend(
            packed(grid).hex().upper()[i : i + 2 * ((size + 7) // 8)]
            for i in range(0, len(packed(grid)) * 2, 2 * ((size + 7) // 8))
        )
        bdf.append("ENDCHAR")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / (stem + ".bdf")).write_text("\n".join(bdf + ["ENDFONT", ""]))
    cmap = {cp: f"u{cp:05X}" for cp in grids}
    all_grids = {
        ".notdef": ["." * size] * size,
        **{cmap[c]: g for c, g in grids.items()},
    }
    fb = FontBuilder(size * 64, isTTF=True)
    fb.setupGlyphOrder(list(all_grids))
    fb.setupCharacterMap(cmap)
    outlines = {}
    images = bytearray()
    offsets = [0]
    for name, grid in all_grids.items():
        pen = TTGlyphPen(None)
        for y, row in enumerate(grid):
            for x, pixel in enumerate(row):
                if pixel == "#":
                    x0, y0 = x * 64, (ascent - y - 1) * 64
                    pen.moveTo((x0, y0))
                    pen.lineTo((x0, y0 + 64))
                    pen.lineTo((x0 + 64, y0 + 64))
                    pen.lineTo((x0 + 64, y0))
                    pen.closePath()
        outlines[name] = pen.glyph()
        images += struct.pack(">BBbbB", size, size, 0, ascent, size) + packed(grid)
        offsets.append(len(images))
    fb.setupGlyf(outlines)
    fb.setupHorizontalMetrics(
        {name: (size * 64, getattr(g, "xMin", 0)) for name, g in outlines.items()}
    )
    fb.setupHorizontalHeader(ascent=ascent * 64, descent=-64)
    fb.setupVerticalMetrics(
        {
            name: (size * 64, ascent * 64 - getattr(g, "yMax", 0))
            for name, g in outlines.items()
        }
    )
    fb.setupVerticalHeader(ascent=ascent * 64, descent=-64)
    fb.setupNameTable(
        dict(
            familyName=family,
            styleName="Regular",
            fullName=family,
            psName=stem,
            uniqueFontIdentifier="0.101;" + stem,
            version="Version 0.101",
        )
    )
    fb.setupOS2(
        sTypoAscender=ascent * 64,
        sTypoDescender=-64,
        usWinAscent=ascent * 64,
        usWinDescent=64,
    )
    fb.setupPost()
    fb.setupMaxp()
    fb.font.recalcTimestamp = False
    fb.font["head"].created = fb.font["head"].modified = STAMP
    last = len(all_grids) - 1
    index = struct.pack(">HHI", 1, 1, 4) + struct.pack(
        ">" + str(len(offsets)) + "I", *offsets
    )
    metrics = struct.pack(
        ">bbBbbbbbbbbb", ascent, -1, size, 1, 0, 0, 0, 0, ascent, -1, 0, 0
    )
    strike = (
        struct.pack(">4I", 56, 8 + len(index), 1, 0)
        + metrics
        + bytes(12)
        + struct.pack(">HHBBBb", 0, last, size, size, 1, 1)
    )
    for tag, raw in (
        ("EBDT", struct.pack(">I", 0x20000) + images),
        (
            "EBLC",
            struct.pack(">II", 0x20000, 1)
            + strike
            + struct.pack(">HHI", 0, last, 8)
            + index,
        ),
    ):
        table = DefaultTable(tag)
        table.data = raw
        fb.font[tag] = table
    ttf = folder / (stem + ".ttf")
    fb.save(ttf)
    # Produce CFF compatibility outlines from the same hand-edited squares.
    # Keep separate grid families because changing grid size changes the drawing.
    otf = folder / (stem + ".otf")
    cff = FontBuilder(size * 64, isTTF=False)
    cff.setupGlyphOrder(list(all_grids))
    cff.setupCharacterMap(cmap)
    for tag in ("OS/2", "name", "hhea", "hmtx", "vhea", "vmtx", "post"):
        cff.font[tag] = fb.font[tag]
    curves = {}
    glyphs = fb.font.getGlyphSet()
    for name in all_grids:
        pen = T2CharStringPen(size * 64, None)
        glyphs[name].draw(pen)
        curves[name] = pen.getCharString()
    cff.setupCFF(
        stem,
        {"FullName": family, "FamilyName": family, "Weight": "Regular"},
        curves,
        {},
    )
    cff.setupVerticalOrigins({}, defaultVerticalOrigin=ascent * 64)
    cff.setupMaxp()
    cff.font.recalcTimestamp = False
    cff.font["head"].created = cff.font["head"].modified = STAMP
    cff.save(otf)
    for file in [ttf, folder / (stem + ".bdf")]:
        face = freetype.Face(str(file))
        assert [x.y_ppem // 64 for x in face.available_sizes] == [size], file
        face.select_size(0)
        for cp, grid in grids.items():
            assert face.get_char_index(cp) > 0
            face.load_char(cp, freetype.FT_LOAD_SBITS_ONLY)
            glyph = face.glyph
            bitmap = glyph.bitmap
            assert (
                glyph.format == freetype.FT_GLYPH_FORMAT_BITMAP
                and bitmap.pixel_mode == freetype.FT_PIXEL_MODE_MONO
            )
            assert (
                bitmap.width,
                bitmap.rows,
                glyph.bitmap_left,
                glyph.bitmap_top,
                glyph.advance.x,
            ) == (size, size, 0, ascent, size * 64)
            real = bytes(bitmap.buffer)
            for i, row in enumerate(grid):
                assert all(
                    bool(real[i * bitmap.pitch + x // 8] & (128 >> (x % 8)))
                    == (p == "#")
                    for x, p in enumerate(row)
                ), (file, cp, i)
    print(f"{family}: verified BDF and EBDT pixels", flush=True)


def main(folder, grid_dir=HERE / "grids"):
    for path in sorted(grid_dir.glob("*.txt")):
        region, number = path.stem.split("-")
        size = int(number)
        grids = {}
        for group in path.read_text().strip().split("\n\n"):
            char, *grid = group.splitlines()
            assert len(grid) == size and all(
                len(r) == size and set(r) <= set(".#") for r in grid
            )
            grids[ord(char)] = grid
        with TemporaryDirectory() as tmp:
            export(size, region, grids, None, Path(tmp))
            base = next(Path(tmp).glob("*.otf"))
            dest = folder / "OFF5" / (base.stem + "-OFF5.ttf")
            dest.parent.mkdir(parents=True, exist_ok=True)
            convert(base, dest)
            import uharfbuzz as hb

            hb_face = hb.Face(dest.read_bytes())
            assert set(hb_face.unicodes) == set(grids)
            ft = hb.Font(hb_face)
            for cp in grids:
                assert ft.get_glyph_extents(ft.get_nominal_glyph(cp)).width > 0
        leaf = folder / f"{size}px" / region
        for part, cps in partition(set(grids)):
            export(size, region, {cp: grids[cp] for cp in sorted(cps)}, part, leaf)
    for size in sorted({p.parent.name for p in folder.glob("*px/*") if p.is_dir()}):
        files = sorted((folder / size).glob("*/*.otf"))
        for file in files:
            with TTFont(file, recalcTimestamp=False) as font:
                family = font["name"].getDebugName(1).replace(" Part ", " Subset Part ")
                names(font, family)
                dest = (
                    folder
                    / "SubsetOTF"
                    / size
                    / file.parent.name
                    / (family.replace(" ", "") + ".otf")
                )
                dest.parent.mkdir(exist_ok=True, parents=True)
                font.save(dest)
        collect(files, folder / "OTC" / (size + "-Regular.ttc"))
    files = sorted(folder.glob("*px/*/*.otf"))
    collect(files, folder / "SuperOTC" / "Pixel-AllAvailableFaces.ttc")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    main(parser.parse_args().out)
