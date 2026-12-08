"""Write the four proof sheets directly from the compiled CFF outlines."""
import argparse
from functools import lru_cache
from pathlib import Path

from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas

from build import HERE, RECIPES, source

INK = "#152A2C"
MUTED = "#526A6B"
TEAL = "#006B65"
RULE = "#CCDBD8"
W, H = 812, 620


@lru_cache(maxsize=16)
def glyphset(font):
    return font.getGlyphSet()


def glyph(canvas, font, ch, x, y, size, color=INK):
    name = font.getBestCmap()[ord(ch)]
    drawing = RecordingPen()
    glyphset(font)[name].draw(drawing)
    canvas.saveState()
    canvas.translate(x, y)
    canvas.scale(size / 1000, size / 1000)
    path = canvas.beginPath()
    for op, pts in drawing.value:
        if op == "closePath":
            path.close()
        else:
            getattr(path, op)(*(v for point in pts for v in point))
    canvas.setFillColor(HexColor(color))
    canvas.drawPath(path, fill=1, stroke=0, fillMode=1)
    canvas.restoreState()


def label(canvas, x, y, text, size=11, bold=False, color=INK):
    canvas.setFillColor(HexColor(color))
    canvas.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    canvas.drawString(x, y, text)


def line(canvas, x1, x2, y):
    canvas.setStrokeColor(HexColor(RULE))
    canvas.line(x1, y, x2, y)


def title(canvas, name, subtitle):
    label(canvas, 36, 568, name, 32, True)
    label(canvas, 37, 543, subtitle, 12, color=MUTED)
    line(canvas, 36, 776, 528)


def run(font_dir, pdf):
    canvas = Canvas(str(pdf), pagesize=(W, H), pageCompression=1, invariant=1)
    canvas.setTitle("CJKFont1 | Regular glyph proofs, 0.101")
    canvas.setAuthor("CJKFont1")
    hk = TTFont(font_dir / "CJKFont1SerifHK-Regular.otf")
    title(canvas, "Hong Kong Serif", "18 additions to the Regular face in the cloned Noto Serif CJK collection.")
    label(canvas, 37, 491, "Hong Kong characters", 16, True, TEAL)
    for i, ch in enumerate("𫬷𭉝"):
        x = 38 + i * 158
        glyph(canvas, hk, ch, x, 356, 132)
        label(canvas, x + 4, 325, f"U+{ord(ch):05X}", 12)
    label(canvas, 367, 425, "The two mouth components have different heights.", 13)
    label(canvas, 367, 401, "The right-hand forms come from the same HK Serif", 12, color=MUTED)
    label(canvas, 367, 383, "face. The source characters are U+9A0E and U+6B8A.", 12, color=MUTED)
    label(canvas, 37, 283, "Description characters and strokes", 16, True, TEAL)
    for i, ch in enumerate("⿼⿽⿾⿿㇯㇤㇥"):
        x = 38 + 105 * i
        glyph(canvas, hk, ch, x, 206, 70)
        label(canvas, x + 6, 183, f"U+{ord(ch):04X}", 10)
    label(canvas, 37, 144, "Phonetic letters and spacing modifier", 16, True, TEAL)
    for i, ch in enumerate("ŋɐɔɛɪɵʃʊˆ"):
        x = 42 + i * 79
        glyph(canvas, hk, ch, x, 73, 57)
        label(canvas, x, 39, f"U+{ord(ch):04X}", 10)
    canvas.showPage()

    title(canvas, "Kangxi Sans and Serif", "The Watanabe corrected edition supplies the historical reference. Each pair uses the same Unicode input.")
    sans0, serif0 = source("Sans"), source("Serif")
    sans = TTFont(font_dir / "CJKFont1SansKX-Regular.otf")
    serif = TTFont(font_dir / "CJKFont1SerifKX-Regular.otf")
    for top, group, chars in ((489, "Seven changed defaults", "青靖靘靚靜靕靗"),
                              (252, "Eight retained defaults", "靑⾭骨⾻黃⿈黑⿊")):
        label(canvas, 37, top, group, 16, True, TEAL)
        for j, (name, font) in enumerate((("Source Sans HK", sans0), ("KX Sans", sans),
                                          ("Source Serif HK", serif0), ("KX Serif", serif))):
            y = top - 43 - 40 * j
            label(canvas, 39, y + 7, name, 11, bold=j % 2 == 1, color=INK if j % 2 else MUTED)
            for i, ch in enumerate(chars):
                glyph(canvas, font, ch, 190 + i * 71, y, 36, INK if j % 2 else MUTED)
        for i, ch in enumerate(chars):
            label(canvas, 189 + i * 71, top - 187, f"{ord(ch):04X}", 9)
    label(canvas, 37, 36, "Witness pages 3132-3134, 3280, 3433 and 3439. CIDs and page assignments are recorded in regional.json.", 10, color=MUTED)
    canvas.showPage()

    kai = TTFont(font_dir / "CJKFont1KaiHK-Study.otf")
    title(canvas, "Regular Kai | Hong Kong", "61 drawings. Short brushes, hooks, enclosures and compressed components are visible at the same em size.")
    chars = "".join(s.split("|")[0] for s in (HERE / "kai-strokes.txt").read_text(encoding="utf-8").splitlines()
                    if s and not s.startswith("#")) + "骨青靑"
    for i, ch in enumerate(chars):
        x = 38 + i % 11 * 68
        y = 466 - i // 11 * 79
        glyph(canvas, kai, ch, x, y, 56)
        label(canvas, x + 8, y - 20, f"{ord(ch):04X}", 8, color=MUTED)
    canvas.showPage()

    title(canvas, "Regular Kai | regional forms", "The three columns in each set show U+9AA8, U+9752 and U+9751 in that order.")
    for i, region in enumerate(("JP", "KR", "SC", "TC", "HK", "KX")):
        x, y = 37 + i % 3 * 253, 468 - i // 3 * 220
        label(canvas, x, y + 16, region, 18, True, TEAL)
        font = TTFont(font_dir / f"CJKFont1Kai{region}-Study.otf")
        label(canvas, x + 47, y + 17, f"{len(font.getBestCmap())} characters in study", 10, color=MUTED)
        ref = source("Serif", i) if i < 5 else serif
        for j, ch in enumerate("骨青靑"):
            glyph(canvas, font, ch, x + j * 70, y - 61, 63)
            glyph(canvas, ref, ch, x + j * 70, y - 132, 60, MUTED)
    label(canvas, 37, 44, "Upper row: Kai. Lower row: cloned regional Serif reference or the reviewed KX Serif selection.", 11, color=MUTED)
    canvas.showPage()
    canvas.save()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("font_dir", type=Path)
    parser.add_argument("pdf", type=Path)
    args = parser.parse_args()
    run(args.font_dir, args.pdf)
