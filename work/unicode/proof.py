"""Render a specimen from real shaped glyphs in the finished Regular collections."""

from argparse import ArgumentParser
from functools import cache
from pathlib import Path
import freetype as ft
from PIL import Image, ImageDraw, ImageFont
import uharfbuzz as hb

from verify import shape

INK = "#112F40"
TEAL = "#006D6B"
NOTE = "#525F6C"
RULE = "#C2D3D4"


def specimen(folder, dest):
    sheet = Image.new("RGB", (1460, 1740), "#FFFEFA")
    d = ImageDraw.Draw(sheet)

    @cache
    def font(px, style):
        return ImageFont.truetype("DejaVuSans" + style + ".ttf", px)

    def text(x, y, content, px=20, col=INK, style="", anchor="lm"):
        d.text((x, y), content, col, font(px, style), anchor=anchor)

    def title(y, n, heading, note):
        d.line((54, y - 35, 1406, y - 35), RULE, 2)
        text(54, y, n, 24, TEAL, "-Bold")
        text(118, y, heading, 27, INK, "-Bold")
        text(1405, y, note, 19, NOTE, "", "rm")

    @cache
    def collection(family, bank):
        path = folder / f"CJKFont1{bank}{family}-Regular.ttc"
        blob = hb.Blob(path.read_bytes())
        return path, blob, hb.Face(blob).count // 2

    @cache
    def face(family, part):
        path, blob, count = collection(family, "Unicode" if part < 2 else "Han")
        index = 2 + count * (part % 2)
        return hb.Font(hb.Face(blob, index)), ft.Face(str(path), index=index)

    def glyph(x, y, seq, px=82, family="Sans", language="zh-Hans", color=INK):
        if isinstance(seq, int):
            seq = [seq]
        for part in range(4):
            f, renderer = face(family, part)
            if f.get_nominal_glyph(seq[0]):
                break
        (gid,) = shape(f, list(seq), language, "ltr")
        if not gid or (len(seq) == 2 and gid != f.get_variation_glyph(*seq)):
            raise ValueError(seq)
        renderer.set_pixel_sizes(0, px)
        renderer.load_glyph(gid, ft.FT_LOAD_NO_HINTING | ft.FT_LOAD_RENDER)
        b = renderer.glyph.bitmap
        mask = Image.frombytes("L", (b.width, b.rows), bytes(b.buffer))
        left = round(x - px / 2) + renderer.glyph.bitmap_left
        top = round(y + px * 0.38) - renderer.glyph.bitmap_top
        sheet.paste(color, (left, top, left + b.width, top + b.rows), mask)

    text(54, 61, "CJKFont1   /   Unicode", 44, INK, "-Bold")
    text(1405, 57, "0.113     •     Regular     /     SC face", 23, TEAL, "", "rm")
    title(
        152,
        "01",
        "Basic CJK and Extension A",
        "26 new Sans drawings above the existing Serif forms",
    )
    cps = [*range(0x4DB6, 0x4DC0), *range(0x9FF0, 0xA000)]
    for i, cp in enumerate(cps):
        x, y = 106 + i % 13 * 104, 234 + i // 13 * 215
        glyph(x, y, cp, 86)
        glyph(x, y + 79, cp, 62, "Serif", color=TEAL)
        text(x, y + 135, f"{cp:X}", 18, NOTE, "Mono", "mm")
    title(
        661,
        "02",
        "Regional defaults and selectors",
        "Each pair uses the same base character",
    )
    variants = [
        (0x31350, None),
        (0x31350, 0xE0100),
        (0x6CE8, 0xE0100),
        (0x6CE8, 0xE0102),
        (0x8FBB, 0xE0102),
        (0x8FBB, 0xE0103),
        (0x845B, 0xE0102),
        (0x845B, 0xE0103),
    ]
    for i, (c, s) in enumerate(variants):
        x = 138 + 169 * i
        seq = [c, s] if s else [c]
        glyph(x, 760, seq, 116)
        glyph(x, 880, seq, 104, "Serif", color=TEAL)
        text(x, 963, f"{c:X} " + (f"{s:X}" if s else "SC"), 19, NOTE, "Mono", "mm")
        if i in (1, 3, 5):
            d.line((x + 85, 704, x + 85, 979), RULE, 1)
    title(1046, "03", "Description operators, strokes and symbols", "Sans and Serif")
    for i, c in enumerate(
        [
            0x2FFC,
            0x2FFD,
            0x2FFE,
            0x2FFF,
            0x31EF,
            0x31E4,
            0x31E5,
            0x31BC,
            0x31BD,
            0x31BE,
            0x31BF,
            0x4DFD,
            0x1D342,
            0x1D36F,
            0x1D378,
        ]
    ):
        x = 100 + 90 * i
        glyph(x, 1124, c, 72)
        glyph(x, 1205, c, 72, "Serif", color=TEAL)
        text(x, 1271, f"{c:X}", 18, NOTE, "Mono", "mm")
    title(1341, "04", "New registered pairs", "Hanyo-Denshi, Moji_Joho and CAAPH")
    for i, (c, v) in enumerate(
        [
            (0x3402, 3),
            (0x3402, 4),
            (0x3404, 0),
            (0x3404, 1),
            (0x3404, 2),
            (0x4E2D, 3),
            (0x4E2D, 4),
            (0x20000, 0),
            (0x20000, 1),
            (0x20000, 2),
        ]
    ):
        x = 120 + 135 * i
        seq = [c, 0xE0100 + v]
        glyph(x, 1434, seq, 96)
        glyph(x, 1542, seq, 92, "Serif", color=TEAL)
        text(x, 1620, f"{c:X} {seq[1]:X}", 17, NOTE, "Mono", "mm")
        if i in (1, 4, 6):
            d.line((x + 68, 1384, x + 68, 1635), RULE, 1)
    d.line((54, 1660, 1406, 1660), RULE, 2)
    text(54, 1694, "CJKFont1 Unicode Sans", 20, INK, "-Bold")
    text(373, 1694, "CJKFont1 Unicode Serif", 20, TEAL, "-Bold")
    text(
        1405,
        1694,
        "HarfBuzz   /   FreeType     •     U+ values in hexadecimal",
        18,
        NOTE,
        "",
        "rm",
    )
    sheet.save(dest, optimize=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    specimen(args.directory, args.output)
