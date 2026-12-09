"""Regression fixtures for correctly fitted glyphs with the wrong identifying features."""

import unittest
from check_glyph_identity import diagnostic, structure_contract


class IdentityControls(unittest.TestCase):
    def test_wrong_identity_same_bitmap(self):
        earth = (".#..", "###.", ".#..", "####")
        self.assertEqual(diagnostic(earth, "土", "right")[0][1:], ("lower longer", "lower longer"))
        self.assertNotEqual(*diagnostic(earth, "士", "right")[0][1:])

    def test_missing_middle_bar(self):
        mouth = ("#####", "#...#", "#...#", "#...#", "#####")
        self.assertNotEqual(*diagnostic(mouth, "日", "right")[0][1:])

    def test_donor_operand_and_position(self):
        entries = {1: {"⿰口土"}, 2: {"⿰口木"}, 3: {"⿰木土"}, 4: {"⿰土木"}}
        row = dict(target="1", axis="⿰", components="口土", first="2", second="3")
        self.assertFalse(structure_contract(row, entries))
        self.assertTrue(structure_contract(dict(row, second="4"), entries))
        self.assertTrue(structure_contract(dict(row, components="土口"), entries))


if __name__ == "__main__":
    unittest.main()
