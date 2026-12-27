"""Draw a spacing specimen from 0.113 Sans Regular glyph contours."""
import argparse
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen

from spacing_probe import ARCHIVES, MARKS, faces, shape


def proof(folder, output):
    name = "CJKFont1-0.113-Sans-Regular-conventional.zip"
    fonts = {key[2]: font for font, key in faces(folder / name, ARCHIVES[name]) if key[0] == "Sans"}
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"'
        ' viewBox="0 0 930 884" width="930" height="884" font-family="DejaVu Sans, sans-serif">',
        '<title>Regional punctuation and Korean word spaces in CJKFont1 Sans Regular</title>',
        '<rect width="930" height="884" fill="#fff"/>',
    ]
    paths = {}

    def label(x, y, text, size=16, weight=400, color="#152944"):
        lines.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                     f'font-weight="{weight}">{text}</text>')

    def draw(font, gid, x, y, size):
        pen = SVGPathPen(None, ntos=lambda n: f"{n:g}")
        font.draw_glyph_with_pen(gid, pen)
        path = pen.getCommands()
        if not path:
            return
        if path not in paths:
            paths[path] = f"g{len(paths)}"
            lines.append(f'<defs><path id="{paths[path]}" d="{path}"/></defs>')
        lines.append(f'<use xlink:href="#{paths[path]}" fill="#10253c" '
                     f'transform="translate({x:g} {y:g}) scale({size/1000:g} {-size/1000:g})"/>')

    def box(x, y, width, height, space=False):
        color = "#ffca7a" if space else "#f3f7fc"
        lines.append(f'<rect x="{x:g}" y="{y:g}" width="{width:g}" height="{height}" '
                     f'fill="{color}" stroke="#aebfd1"/>')

    label(32, 43, "Where the mark sits inside one em", 27, 700)
    label(32, 73, "CJKFont1 0.113 preview 2  /  Sans Regular  /  Conventional  /  1,000 units per em")
    label(32, 119, "Face and language", 16, 700)
    label(266, 119, "Han", 16, 700)
    for x, direction in [(355, "Horizontal"), (645, "Vertical")]:
        label(x, 119, direction, 16, 700)
        for i, mark in enumerate(MARKS):
            label(x + 65 * i + 8, 145, f"{ord(mark):04X}", 15)
    samples = [("KR", "ko", ""), ("KR", "ko", "\ufe01"), ("KR", "lzh-KR", ""),
               ("JP", "ja", ""), ("SC", "zh-CN", ""), ("HK", "zh-HK", "")]
    for j, (region, lang, selector) in enumerate(samples):
        y = 159 + 65 * j
        font = fonts[region]
        label(32, y + 36, f"{region}   {lang}" + ("   + FE01" if selector else ""), 19)
        for start, direction in [(355, "ltr"), (645, "ttb")]:
            for i, mark in enumerate(MARKS):
                ids, pos = shape(font, "漢" + mark + selector + "字", "Hani", lang, direction)
                if i == 0 and direction == "ltr":
                    box(255, y, 58, 58)
                    draw(font, ids[0], 255 + pos[0].x_offset * .058, y + (880 - pos[0].y_offset) * .058, 58)
                x = start + i * 65
                box(x, y, 58, 58)
                ox, oy = (0, 880) if direction == "ltr" else (500, 0)
                draw(font, ids[1], x + (ox + pos[1].x_offset) * .058, y + (oy - pos[1].y_offset) * .058, 58)
    label(32, 577, "FE01 centres the four marks and leaves the Korean Han form in place.", 17)
    label(32, 627, "Five characters and a word boundary", 24, 700)
    label(32, 656, "Orange shows an explicit U+0020 space (280 units). Boxes follow the actual advances.")
    for i, (tag, region, lang, script, text) in enumerate([
        ("KR   Hangul", "KR", "ko", "Hang", "대학 도서관"),
        ("KR   Hanja", "KR", "ko", "Hani", "大學 圖書館"),
        ("TC   Chinese", "TC", "zh-TW", "Hani", "大學圖書館"),
    ]):
        y = 680 + i * 62
        label(32, y + 34, tag, 18)
        x = 255
        font = fonts[region]
        ids, pos = shape(font, text, script, lang)
        for char, gid, p in zip(text, ids, pos, strict=True):
            box(x, y, p.x_advance * .052, 52, char == " ")
            draw(font, gid, x + .052 * p.x_offset, y + .052 * (880 - p.y_offset), 52)
            x += p.x_advance * .052
        label(646, y + 34, f"{sum(p.x_advance for p in pos):,} units", 19, 700)
    output.write_text("\n".join(lines + ["</svg>", ""]), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    proof(args.archives, args.output)
