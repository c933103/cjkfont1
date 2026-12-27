"""End-to-end tests with four preview builds, in release or Actions layout."""
from itertools import product
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

from font_parts import Preview, Style
from layout_marks import layout
from name_title_marks import REGIONS
from render_marks import render
from test_layout_marks import PAIRS


def check_parts(preview, family, weight, vertical, pair):
    op, cl, kind = pair
    text = op + "李\U000e0100㐀𠀀𰀀白" + cl
    styles = [Style(text, family, weight)]
    runs = preview.runs(styles)
    assert [r.font.face.get_name(1)[-1] for r in runs] == list("12341")
    assert all(r.font.face.get_name(2) == weight for r in runs)
    assert all(f" {family} {preview.region} " in r.font.face.get_name(1) for r in runs)
    para = layout(runs, region=preview.region, marked=preview.marked, vertical=vertical)
    assert para.source == text and len(para.placements) == 5
    frag, = para.fragments
    assert (frag.start, frag.end, frag.span.kind) == (0, 5, kind)
    first = para.placements[0].cluster
    assert (first.start, first.end) == (2, 4)
    assert first.glyphs[0].gid == runs[0].font.get_variation_glyph(ord("李"), 0xe0100)
    root = ET.fromstring(render(preview, styles, vertical=vertical))
    assert len(root.findall(".//{*}use")) == 5
    path, = root.findall(".//{*}path[@data-mark]")
    assert path.get("data-mark") == kind and path.get("data-range") == f"0 {len(text)}"
    assert root.findtext("{*}title") == text


def check_styles(preview, vertical):
    # Delimiter VS, IVS and SVS each cross an input style boundary.
    styles = [Style("＿"), Style("\ufe00李", family="Serif", size=1.5),
              Style("\U000e0100不", weight="Bold", slant=12),
              Style("\ufe00𠀀", family="Serif", weight="Bold", size=.75),
              Style("＿\ufe01\r\n《史記》")]
    runs = preview.runs(styles)
    assert [r.text for r in runs[:4]] == ["＿\ufe00", "李\U000e0100", "不\ufe00", "𠀀"]
    para = layout(runs, region=preview.region, marked=preview.marked,
                  width=2.625, tracking=.125, vertical=vertical)
    assert para.placements[1].cluster.glyphs[0].gid == runs[2].font.get_variation_glyph(ord("不"), 0xfe00)
    names = [m for m in para.fragments if m.span.kind == "name"]
    assert [(f.start, f.end, f.first, f.last) for f in names] == [
        (0, 2.625, True, False), (0, .75, False, True)]
    assert len(para.spans) == 1 + int(preview.marked)
    root = ET.fromstring(render(preview, styles, vertical=vertical, width=2.625, tracking=.125))
    assert root.findtext("{*}title") == para.source
    meta = json.loads(root.findtext("{*}metadata"))
    assert [Style(**s) for s in meta["styles"]] == styles
    assert meta["region"] == preview.region and meta["vertical"] == vertical
    assert len(root.findall(".//{*}path[@data-mark]")) == len(para.fragments)


def check_errors(root):
    preview = Preview(root, "HK")
    for text, code in (("甲\U0010ffff", "U+10FFFF"), ("甲李\U000e01ef", "U+E01EF")):
        try:
            render(preview, [Style(text)])
        except ValueError as exc:
            assert "offset 1" in str(exc) and code in str(exc)
        else:
            raise AssertionError("missing coverage went unreported")
    source = "<path/> & 甲甲甲"
    doc = ET.fromstring(render(preview, [Style(source)]))
    assert doc.findtext("{*}title") == source
    assert len(doc.findall(".//{*}use")) == len(source.replace(" ", ""))
    assert len(doc.findall("{*}defs/{*}path")) < len(source)
    try:
        Preview(root, "JP")
    except ValueError:
        pass
    else:
        raise AssertionError("ineligible edition accepted")


def main(root):
    cases = combined = 0
    for region, marked in product(REGIONS, (False, True)):
        preview = Preview(root, region, marked)
        for family, weight, vertical, pair in product(
                ("Sans", "Serif"), ("Regular", "Bold"), (False, True), PAIRS):
            check_parts(preview, family, weight, vertical, pair)
            cases += 1
        for vertical in (False, True):
            check_styles(preview, vertical)
            combined += 1
        print("PASS", region, "marked" if marked else "conventional")
    check_errors(root)
    print("PASS", cases, "multipart renders,", combined, "mixed cases, coverage and XML guards")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
