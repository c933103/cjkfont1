"""Offline controls for provisional mark assignments."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTCollection

from audit_mark_codes import cmap_codes, cmap_mappings, font_codes, reservation
from future_conflicts import MARKS_START, mark_mapping


def face(cp):
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder([".notdef", "test"])
    fb.setupCharacterMap({cp: "test"})
    fb.setupGlyf({name: TTGlyphPen(None).glyph() for name in fb.font.getGlyphOrder()})
    fb.setupHorizontalMetrics({name: (1000, 0) for name in fb.font.getGlyphOrder()})
    fb.setupHorizontalHeader()
    fb.setupNameTable({"familyName": "Test", "styleName": "Regular"})
    fb.setupOS2()
    fb.setupPost()
    return fb.font


class MarkCodes(unittest.TestCase):
    def test_mapping_and_proposal(self):
        current = mark_mapping({})
        self.assertEqual(list(current.values()), list(range(0x103D68, 0x103D70)))
        self.assertEqual(current["title.initial"], 0x103D6C)
        for cp in current.values():
            owners = {cp: {"existing"}}
            with self.assertRaisesRegex(ValueError, f"{cp:X} .*existing"):
                mark_mapping(owners)
            self.assertEqual(owners, {cp: {"existing"}})
            self.assertEqual(mark_mapping(owners, 0x103D70).keys(), current.keys())
        self.assertEqual(mark_mapping({}), current)

    def test_reserved_and_invalid_blocks(self):
        owners = {cp: {"reserved"} for cp in reservation("103D6F..103D74")}
        with self.assertRaisesRegex(ValueError, "reserved"):
            mark_mapping(owners)
        for start in (0x4E00, 0xF8F9, 0xFFFF7, 0x10FFF7):
            with self.assertRaises(ValueError):
                mark_mapping({}, start)

    def test_collection_and_single_face(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "local.ttc"
            fonts = TTCollection()
            fonts.fonts = [face(0x4E00), face(MARKS_START + 2)]
            fonts.save(path)
            self.assertEqual(set(font_codes(path)), {0x4E00, MARKS_START + 2})
            single = path.with_suffix(".ttf")
            fonts.fonts[1].save(single)
            self.assertEqual(set(font_codes(single)), {MARKS_START + 2})

    def test_cmap(self):
        data = ("1 begincidrange\n<00103d67> <00103d69> 1\nendcidrange\n"
                "1 begincidchar\n<00103d6f> 9\nendcidchar")
        self.assertEqual(list(cmap_codes(data)), [0x103D67, 0x103D68, 0x103D69, 0x103D6F])
        self.assertEqual(list(cmap_mappings(data)), [
            (0x103D67, 1), (0x103D68, 2), (0x103D69, 3), (0x103D6F, 9)])
        for bad in ("", data + "\nusecmap", data.replace("1 begin", "2 begin")):
            with self.assertRaises(ValueError):
                list(cmap_codes(bad))


if __name__ == "__main__":
    unittest.main()
