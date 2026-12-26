"""Render the actual Sans Regular preview as paths, with and without layout."""
from math import ceil, pi, sin
from pathlib import Path
import sys

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen

from layout_marks import AMPLITUDE, STROKE, Run, layout


INK = "#142942"
TEAL = "#007b73"


def faces(root, region, marked, weight="Regular"):
    folder = root / ("name-title-mark" if marked else "conventional")
    family = "CJKFont1 Unicode Sans " + region + (" Name and Title Mark" if marked else "")
    for kind, part in (("Unicode", 1), ("Han", 3)):
        path, = folder.glob(f"CJKFont1{kind}Sans-{weight}*.ttc")
        blob = hb.Blob.from_file_path(str(path))
        for i in range(hb.Face(blob).count):
            face = hb.Face(blob, i)
            if face.get_name(1) == f"{family} Part {part}":
                if face.get_name(2) != weight:
                    raise ValueError(f"unexpected style in {path}")
                yield hb.Font(face)
                break
        else:
            raise ValueError(f"missing {family} part {part}")


def mark_path(fragment, vertical):
    """Use Marks v2 geometry in em. Trim only true span ends, never run seams."""
    f = fragment
    trim = min(.07, (f.end - f.start) / 4)
    start = f.start + trim * f.first
    end = f.end - trim * f.last
    wave = f.span.kind != "name"
    steps = max(1, ceil((end - start) * 32)) if wave else 1
    points = []
    for i in range(steps + 1):
        pos = start + (end - start) * i / steps
        depth = f.depth - (AMPLITUDE * sin(4 * pi * (pos - f.start)) if wave else 0)
        x, y = (-depth, pos) if vertical else (pos, depth)
        points.append(f"{x:.5f},{y:.5f}")
    return "M" + " L".join(points)


def render(runs, x, y, em, *, vertical=False, native=False, highlight=True, region="HK", **options):
    # In native mode keep the exact same font runs, but skip paragraph parsing
    # and isolation, leaving the preview's OpenType lookups in sole control.
    result = layout(runs, region=None if native else region, vertical=vertical, **options)
    pitch = 1.65 * max(1, max((r.size for r in runs), default=1))
    paths = [f'<g transform="translate({x} {y}) scale({em})">']
    for c, line, pos in result.placements:
        font, size = runs[c.run].font, runs[c.run].size
        sx, sy = font.scale
        color = TEAL if highlight and font != runs[0].font else INK
        left, top = (-pitch * line, pos) if vertical else (pos, pitch * line)
        for gid, dx, dy in c.glyphs:
            pen = SVGPathPen(None)
            font.draw_glyph_with_pen(gid, pen)
            paths.append(f'<path transform="translate({left+dx} {top+dy}) scale({size/sx} {-size/sy})" '
                         f'fill="{color}" d="{pen.getCommands()}"/>')
    for frag in result.fragments:
        offset = (-pitch * frag.line, 0) if vertical else (0, pitch * frag.line)
        paths.append(f'<path transform="translate({offset[0]} {offset[1]})" '
                     f'stroke="{INK}" stroke-width="{STROKE}" fill="none" '
                     f'd="{mark_path(frag, vertical)}"/>')
    return "".join(paths) + "</g>"


def specimen(root):
    main, fallback = faces(root, "HK", False)
    name = [Run("＿\ufe00李", main), Run("白＿\ufe01", main)]
    multipart = [Run("＿\ufe00李", main), Run("𠀀", fallback), Run("白＿\ufe01", main)]
    nested = [Run("《\ufe00史記", main), Run("〈\ufe00李斯", main), Run("列傳〉\ufe00》\ufe00", main)]
    vertical = [Run("《\ufe00史", main), Run("𠀀", fallback), Run("記》\ufe00", main)]
    wrapped = [Run("＿\ufe00司馬", main), Run("遷＿\ufe01", main)]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="746" viewBox="0 0 1000 746">
<title>CJKFont1 Marks v2 — cross-run layout proof</title>
<rect width="100%" height="100%" fill="#fafaf7"/>
<style>text{{font-family:Arial,sans-serif;fill:{INK};font-size:16px}}
.head{{font-weight:700;font-size:31px}} .label{{font-size:14px;font-weight:bold;letter-spacing:1.4px;fill:{TEAL}}}
.dim{{fill:#526579;font-size:15px}} .big{{font-size:19px;font-weight:bold}}</style>
<text x="38" y="44" class="label">CJKFONT1   /   SANS REGULAR   /   HK</text>
<text x="38" y="89" class="head">One mark across separate shaping runs</text>
<text x="38" y="122" class="dim">Marks v2 preview · Conventional default with explicit selectors · Teal glyphs come from Part 3 (U+20000).</text>
<path d="M38 148 H962 M38 433 H962 M38 677 H962" stroke="#bfccce"/>
<text x="313" y="183" class="label">FONT ONLY</text>
<text x="693" y="183" class="label">WITH LAYOUT</text>
<text x="38" y="235" class="big">Two runs</text>
<text x="38" y="260" class="dim">Same face, split in the middle</text>
{render(name,313,262,50,native=True)}
{render(name,693,262,50)}
<text x="313" y="297" class="dim">4 em · delimiters visible</text>
<text x="693" y="297" class="dim">2 em · joined underline</text>
<text x="38" y="356" class="big">Three runs</text>
<text x="38" y="381" class="dim">Part 1 → Part 3 → Part 1</text>
{render(multipart,313,383,50,native=True)}
{render(multipart,693,383,50)}
<text x="313" y="416" class="dim">5 em · delimiters visible</text>
<text x="693" y="416" class="dim">3 em · joined underline</text>
<text x="38" y="476" class="label">NESTED TITLES</text>
<text x="448" y="476" class="label">SOFT WRAP</text>
<text x="741" y="476" class="label">VERTICAL TITLE</text>
{render(nested,38,565,51)}
{render(wrapped,448,539,42,width=2.15,tracking=.1)}
{render(vertical,811,493,45,vertical=True)}
<text x="38" y="651" class="dim">Separate primary and secondary waves</text>
<text x="448" y="651" class="dim">2.15 em width · 0.1 em tracking</text>
<text x="741" y="651" class="dim">Wave on the left</text>
<text x="38" y="714" class="dim">Glyph outlines and positions from HarfBuzz. The prototype paints each mark after line layout.</text>
</svg>"""


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(specimen(Path(sys.argv[1])), encoding="utf-8")
