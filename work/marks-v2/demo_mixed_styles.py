"""Render mixed weight, size and slant with the shared paragraph layout."""
from math import radians, tan
from pathlib import Path
import sys

import uharfbuzz as hb

from demo_layout_marks import faces, render
from layout_marks import Run

CASES = ((16, 12), (12, 0), (24, 0), (24, 12))
PAIRS = (("＿\ufe00", "＿\ufe01", "name"), ("《\ufe00", "》\ufe00", "primary"),
         ("〈\ufe00", "〉\ufe00", "secondary"))


def sample(regular, middle, pair, size=16, bare=False):
    op, cl, kind = pair
    if bare:
        op, cl = op[0], cl[0]
    text = "司馬遷" if kind == "name" else "三國志"
    return [Run(op + text[0], regular), Run(text[1], middle, size / 16),
            Run(text[2] + cl, regular)]


def slanted(regular, angle):
    font = hb.Font(regular.face)
    font.synthetic_slant = tan(radians(angle))
    return font


def weight_proof(regular, bold):
    name, title = [sample(regular, bold, pair) for pair in PAIRS[:2]]

    def draw(runs, x, y, size, **options):
        return render(runs, x, y, size, highlight=False, **options)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="556" viewBox="0 0 1000 556">
<title>CJKFont1 Sans HK — a weight change inside a name and title</title>
<rect width="1000" height="556" fill="#fafaf7"/>
<style>text{{font-family:Arial,sans-serif;fill:#142942;font-size:16px}}
.head{{font-weight:bold;font-size:32px}} .label{{font-size:14px;font-weight:bold;letter-spacing:1.3px;fill:#007b73}}
.dim{{fill:#526579;font-size:16px}} .big{{font-size:19px;font-weight:bold}}</style>
<text x="36" y="40" class="label">CJKFONT1    /    SANS HK    /    MARKS V2</text>
<text x="36" y="86" class="head">Regular → Bold → Regular</text>
<text x="36" y="121" class="dim">Each character is shaped separately at the same size. Only the middle character changes weight.</text>
<path d="M36 147 H964 M36 475 H964" stroke="#bfccce"/>
<text x="192" y="187" class="label">FONT ONLY</text>
<text x="562" y="187" class="label">WITH LAYOUT</text>
<text x="792" y="187" class="label">VERTICAL LAYOUT</text>
<text x="36" y="259" class="big">Name</text>
<text x="36" y="390" class="big">Title</text>
{draw(name,192,281,60,native=True)}
{draw(name,562,281,60)}
{draw(title,192,411,60,native=True)}
{draw(title,562,411,60)}
{draw(name,927,229,56,vertical=True)}
{draw(title,824,229,56,vertical=True)}
<text x="192" y="456" class="dim">5 em with visible delimiters</text>
<text x="562" y="456" class="dim">3 em per marked span</text>
<text x="36" y="518" class="dim">Both marks keep a 0.032 em stroke. The wave continues through the weight changes without restarting.</text>
</svg>"""


def style_proof(regular):
    def render_case(index, kind, x, y, em, vertical=False):
        size, angle = CASES[index]
        runs = sample(regular, slanted(regular, angle), PAIRS[kind], size)
        return render(runs, x, y, em, vertical=vertical, highlight=False)

    svg = """<svg xmlns="http://www.w3.org/2000/svg" width="1040" height="828" viewBox="0 0 1040 828">
<title>CJKFont1 Sans HK — mixed size and slant in name and title marks</title>
<rect width="1040" height="828" fill="#fafaf7"/>
<style>text{font-family:Arial,sans-serif;fill:#142942;font-size:16px}
.head{font-weight:bold;font-size:31px} .label{font-size:14px;font-weight:bold;letter-spacing:1.25px;fill:#007b73}
.dim{fill:#526579;font-size:16px} .big{font-size:18px;font-weight:bold}</style>
<text x="36" y="40" class="label">CJKFONT1    /    SANS HK    /    LAYOUT EXPERIMENT</text>
<text x="36" y="84" class="head">One continuous mark through a change of style</text>
<text x="36" y="119" class="dim">Only the middle glyph changes. The surrounding text is 16 px. Samples are enlarged for comparison.</text>
<path d="M36 146 H1004 M36 748 H1004 M738 166 V725" stroke="#bfccce"/>
<text x="36" y="187" class="label">MIDDLE GLYPH</text>
<text x="257" y="187" class="label">NAME</text>
<text x="504" y="187" class="label">TITLE</text>
<text x="778" y="187" class="label">VERTICAL TEXT</text>"""
    labels = ("12° synthetic slant", "Smaller", "Larger", "Larger with 12° slant")
    for i, heading in enumerate(labels):
        y = 275 + 138 * i
        description = f"16 / {CASES[i][0]} / 16 px"
        svg += f'<text x="36" y="{y-22}" class="big">{heading}</text>'
        svg += f'<text x="36" y="{y+6}" class="dim">{description}</text>'
        svg += render_case(i, 0, 257, y, 54) + render_case(i, 1, 504, y, 54)
    for i, y in ((2, 226), (3, 492)):
        svg += render_case(i, 0, 955, y, 52, True) + render_case(i, 1, 835, y, 52, True)
        svg += f'<text x="778" y="{y+214}" class="dim">{labels[i]}</text>'
    return (svg + '<text x="36" y="789" class="dim">The line or wave shifts outward as a unit '
            'to clear the widest or lowest ink. Its stroke stays at 0.032 of the base em.</text></svg>')


if __name__ == "__main__":
    regular_root, bold_root, out = map(Path, sys.argv[1:])
    regular = next(faces(regular_root, "HK", False))
    bold = next(faces(bold_root, "HK", False, "Bold"))
    out.mkdir(parents=True, exist_ok=True)
    (out / "mixed-weight.svg").write_text(weight_proof(regular, bold), encoding="utf-8")
    (out / "size-and-slant.svg").write_text(style_proof(regular), encoding="utf-8")
