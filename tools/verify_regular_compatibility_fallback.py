"""Test the project's named companion font strategy with HK Serif and Pango.

Run on Linux with Python, fontTools, PyGObject, PangoCairo and fontconfig:
    python3 tools/verify_regular_compatibility_fallback.py CJKFont1SerifHK-Regular.otf

Creates two temporary test fonts and an isolated fontconfig configuration. Reads the
font actually selected for each glyph run in one layout, including both transitions
from the supplement back to the base font.
"""

import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

BASE = "CJKFont1 HK Base Test"
SUPPLEMENT = "CJKFont1 HK Supplement Test"
RARE = {ord("𫬷"), ord("𭉝")}


def make_faces(source, directory):
    for family in (BASE, SUPPLEMENT):
        with TTFont(source) as font:
            if family == SUPPLEMENT:
                selection = subset.Subsetter()
                selection.populate(unicodes=RARE)
                selection.subset(font)
            else:
                for table in font["cmap"].tables:
                    if table.isUnicode() and table.format != 14:
                        for cp in RARE:
                            table.cmap.pop(cp, None)
            compact = family.replace(" ", "")
            names = {1: family, 3: compact, 4: family, 6: compact, 16: family}
            for entry in font["name"].names:
                if entry.nameID in names:
                    entry.string = names[entry.nameID].encode(entry.getEncoding())
            font.save(directory / (compact + ".otf"))


def check_layout():
    # Import after setting FONTCONFIG_FILE so only the two test fonts take part.
    import gi
    gi.require_version("Pango", "1.0")
    gi.require_version("PangoCairo", "1.0")
    from gi.repository import Pango, PangoCairo

    context = PangoCairo.FontMap.get_default().create_context()
    layout = Pango.Layout.new(context)
    layout.set_font_description(Pango.FontDescription.from_string(f"{BASE},{SUPPLEMENT} 20"))
    sample = "香𫬷港𭉝青"
    encoded = sample.encode()
    layout.set_text(sample, -1)
    assert layout.get_unknown_glyphs_count() == 0
    actual = []
    iterator = layout.get_iter()
    while True:
        run = iterator.get_run_readonly()
        if run:
            item = run.item
            segment = encoded[item.offset:item.offset + item.length].decode()
            family = item.analysis.font.describe().get_family()
            print(segment, family)
            actual.extend((ch, family) for ch in segment)
        if not iterator.next_run():
            break
    expected = [(ch, SUPPLEMENT if ord(ch) in RARE else BASE) for ch in sample]
    assert actual == expected, (actual, expected)
    print("Passed with Pango", Pango.version_string())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hk_serif_otf", type=Path)
    source = parser.parse_args().hk_serif_otf
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        fonts = root / "fonts"
        fonts.mkdir()
        make_faces(source, fonts)
        config = root / "fonts.conf"
        config.write_text(f'<fontconfig><dir>{escape(str(fonts))}</dir>'
                          f'<cachedir>{escape(str(root / "cache"))}</cachedir></fontconfig>')
        os.environ["FONTCONFIG_FILE"] = str(config)
        check_layout()


if __name__ == "__main__":
    main()
