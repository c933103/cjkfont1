"""Draw a regional specimen using only exported glyphs. No system fallback."""

from argparse import ArgumentParser
from functools import cache
from pathlib import Path

import freetype as ft
from PIL import Image, ImageDraw, ImageFont
import uharfbuzz as hb

from repertoire import REGIONS
from verify import shape

INK = "#122D3A"
TEAL = "#006F6A"
GRAY = "#425D6B"
LINE = "#BACDCF"


def specimen(folder, output):
    paper = Image.new("RGB", (1580, 1570), "#FFFEFB")
    d = ImageDraw.Draw(paper)

    @cache
    def collection(family, companion):
        path = folder / f"CJKFont1{companion}{family}-Regular.ttc"
        blob = hb.Blob(path.read_bytes())
        return path, blob, hb.Face(blob).count // 2

    @cache
    def face(family, region, part):
        path, blob, step = collection(family, "Unicode" if part < 2 else "Han")
        idx = step * (part % 2) + REGIONS.index(region)
        return hb.Font(hb.Face(blob, idx)), ft.Face(str(path), index=idx)

    def glyph(x, y, cp, family="Sans", region="HK", selector=None, size=98):
        for part in range(4):
            font, renderer = face(family, region, part)
            if font.get_nominal_glyph(cp):
                break
        seq = [cp, selector] if selector else [cp]
        (gid,) = shape(font, seq, "und", "ltr")
        assert gid
        renderer.set_pixel_sizes(0, size)
        renderer.load_glyph(gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_RENDER)
        b = renderer.glyph.bitmap
        mask = Image.frombytes("L", (b.width, b.rows), bytes(b.buffer))
        left = round(x - renderer.glyph.advance.x / 128) + renderer.glyph.bitmap_left
        top = round(y + size * 0.38) - renderer.glyph.bitmap_top
        paper.paste(
            INK if family == "Sans" else TEAL,
            (left, top, left + b.width, top + b.rows),
            mask,
        )

    def text(x, y, s, size=21, color=GRAY, anchor="mm", style=""):
        font = ImageFont.truetype("DejaVuSans" + style + ".ttf", size)
        d.text((x, y), s, font=font, fill=color, anchor=anchor)

    def section(y, title, note):
        d.line((56, y - 37, 1524, y - 37), LINE, 2)
        text(56, y, title, 29, INK, "lm", "-Bold")
        text(1524, y, note, 21, GRAY, "rm")

    text(56, 65, "CJKFont1   /   Han coverage", 46, INK, "lm", "-Bold")
    text(
        1524, 65, "0.112     •     Regular     /     exported outlines", 23, TEAL, "rm"
    )
    section(162, "01    Hong Kong", "HKSCS amendments and phonetic letters")
    for i, c in enumerate(
        [
            0x5C83,
            0x2BB37,
            0x2D25D,
            0x35E9,
            0x22ACF,
            0x270F0,
            0x14B,
            0x250,
            0x254,
            0x25B,
            0x26A,
            0x275,
            0x283,
            0x28A,
            0x2C6,
        ]
    ):
        x = 121 + i * 128 if i < 6 else 880 + (i - 6) * 75
        for j, f in enumerate(("Sans", "Serif")):
            glyph(x, 260 + j * 101, c, f, size=92 if i < 6 else 83)
        text(x, 439, f"{c:04X}", 19, style="Mono")
    section(
        523, "02    Macao", "MSARG selectors   /   shared Hei_MSCS reference master"
    )
    for i, (c, v) in enumerate(
        [
            (0x36C7, 0),
            (0x36C7, 1),
            (0x36C7, 2),
            (0x53D8, 0),
            (0x53D8, 1),
            (0x26489, 2),
            (0x26489, 3),
            (0x2CF7A, 0),
            (0x2CF7A, 1),
        ]
    ):
        x = 143 + i * 162
        glyph(x, 634, c, region="MO", selector=0xE0100 + v, size=118)
        text(x, 732, f"{c:04X}", 21, style="Mono")
        text(x, 763, f"{0xE0100+v:X}", 20, TEAL, style="Mono")
    section(
        849,
        "03    Extension B",
        "U+200A0 by regional default, followed by selected characters",
    )
    for i, (c, r) in enumerate(
        [(0x200A0, r) for r in ("JP", "KR", "SC", "TC")]
        + [(c, "HK") for c in (0x20000, 0x20AEF, 0x24B62, 0x27B62, 0x2A6D7, 0x2A6DF)]
    ):
        x = 133 + i * 146
        for j, f in enumerate(("Sans", "Serif")):
            glyph(x, 956 + j * 112, c, f, r, size=103)
        text(x, 1160, r if i < 4 else f"{c:X}", 21, style="Mono")
    section(
        1241,
        "04    Extensions C–J",
        "First character of each extension in code point order",
    )
    for i, c in enumerate(
        (0x2A700, 0x2B740, 0x2B820, 0x2CEB0, 0x2EBF0, 0x30000, 0x31350, 0x323B0)
    ):
        x = 149 + i * 183
        glyph(x, 1355, c, size=122)
        text(x, 1453, f"{c:X}", 22, style="Mono")
    d.line((56, 1500, 1524, 1500), LINE, 2)
    text(56, 1534, "Sans", 22, INK, "lm", "-Bold")
    text(169, 1534, "Serif", 22, TEAL, "lm", "-Bold")
    text(
        1524,
        1534,
        "HarfBuzz   /   FreeType     •     U+ values in hexadecimal",
        19,
        GRAY,
        "rm",
    )
    paper.save(output, optimize=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    specimen(args.folder, args.output)
