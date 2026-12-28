"""Draw the Korean spacing proof from the 0.113 preview and fresh Unicode TTCs."""

from argparse import ArgumentParser
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
import uharfbuzz as hb

from verify_mono import shape


def kr(folder, weight):
    data = hb.Blob.from_file_path(str(folder / f"CJKFont1UnicodeSans-{weight}.ttc"))
    font = hb.Font(hb.Face(data, 8))
    assert font.face.get_name(1) == "CJKFont1 Unicode Sans Mono KR Part 1"
    return font


def proof(previous, current):
    old = kr(previous, "Regular")
    regular, bold = (kr(current, w) for w in ("Regular", "Bold"))
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="930" height="518" viewBox="0 0 930 518">',
        "<title>CJKFont1 Sans Mono KR — Hangul spacing</title>",
        "<desc>At 500 units per column, 대학 도서관 and 大學 圖書館 both occupy eleven columns. The previous Hangul run occupied 10.2 columns.</desc>",
        '<rect width="930" height="518" fill="#fcfbf7"/>',
        '<g font-family="DejaVu Sans, sans-serif" fill="#172c3d">',
        '<text x="32" y="42" font-size="24" font-weight="bold">Sans Mono KR</text>',
        '<text x="895" y="41" font-size="17" text-anchor="end">One column = 500 units</text>',
        '<rect x="420" y="183" width="40" height="291" fill="#d7eee9"/>',
    ]
    for i in range(12):
        x = 260 + 40 * i
        color = "#40877d" if i in (0, 11) else "#d9dcd9"
        out.append(f'<path d="M{x} 78V474" stroke="{color}"/>')
    for y in (78, 183, 280, 377, 474):
        out.append(f'<path d="M260 {y}H700" stroke="#d9dcd9"/>')
    for j, (label, text, font) in enumerate(
        [
            ("0.113 preview 2", "대학 도서관", old),
            ("Regular", "대학 도서관", regular),
            ("Bold", "대학 도서관", bold),
            ("Regular · Hanja", "大學 圖書館", regular),
        ]
    ):
        y = 134 + 97 * j
        color = "#76594a" if j == 0 else "#172c3d"
        out.append(
            f'<text x="32" y="{y+5}" font-size="20" fill="{color}">{label}</text>'
        )
        out.append(
            f'<g transform="translate(260 {y+30}) scale(.08 -.08)" fill="{color}">'
        )
        advance = 0
        for gid, x, _, dx, dy in shape(font, text, "ltr"):
            assert gid
            pen = SVGPathPen(None, ntos=lambda v: f"{v:g}")
            font.draw_glyph_with_pen(gid, pen)
            if pen.getCommands():
                out.append(
                    f'<path transform="translate({advance+dx} {dy})" d="{pen.getCommands()}"/>'
                )
            advance += x
        assert advance == (5100 if j == 0 else 5500)
        out.append("</g>")
        out.append(
            f'<text x="892" y="{y+5}" font-size="19" text-anchor="end" fill="{color}">{advance:,} units</text>'
        )
    out.append(
        '<text x="260" y="503" font-size="16" fill="#17685e">Shaded column = one typed word space</text>'
    )
    out.append("</g></svg>")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("previous", type=Path)
    cli.add_argument("current", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    args.output.write_text(proof(args.previous, args.current), encoding="utf-8")
