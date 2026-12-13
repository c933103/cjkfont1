"""Small tests for positional lookup, source disagreement and assembly geometry."""

from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase, main
from unittest.mock import patch
from tempfile import TemporaryDirectory
import hashlib

from nesting import Descriptions, regional_secondary
from assembly import shift_mask, displacement, combine
from compose import GRID


class SourceTests(TestCase):
    def test_qualifiers(self):
        raw = "U+4EE4\t令\t⿱亽龴[G]\t⿱亼龴[TV]\t⿱亼⿱𠃌丨[JK]\nU+6797\t林\t⿰木木\n".encode()
        with TemporaryDirectory() as tmp, patch(
            "local_drawing.SECONDARY", hashlib.sha256(raw).hexdigest()
        ):
            p = Path(tmp) / "ids"
            p.write_bytes(raw)
            self.assertEqual(regional_secondary(p, "JP")[ord("令")], {"⿱亼⿱𠃌丨"})
            self.assertEqual(regional_secondary(p, "TC")[ord("令")], {"⿱亼龴"})
            self.assertFalse(regional_secondary(p, "HK")[ord("令")])
            self.assertEqual(regional_secondary(p, "HK")[ord("林")], {"⿰木木"})
            p.write_bytes(raw + b" ")
            with self.assertRaises(ValueError):
                regional_secondary(p, "JP")

    def test_order_and_conflict(self):
        cp = 0x2020D
        a, b = "⿰亻⿱夂女", "⿰亻⿱女夂"
        ds = Descriptions(({"JP": {cp: {a}}}, {cp: {a, b}}, {cp: {a}}), "JP")
        self.assertEqual(list(ds.branches(cp)), [(1, "⿱夂女", "亻")])
        ds.second[cp] = {b}
        self.assertFalse(ds.read(cp))
        ds.local[cp] = {a, b}
        self.assertFalse(ds.read(cp))
        ds.local.clear()
        self.assertFalse(ds.read(cp))
        ds.forms[cp] = {"⿱⿰木木心"}
        ds.second[cp] = ds.forms[cp]
        self.assertEqual(list(ds.branches(cp)), [(0, "⿰木木", "心")])

    def test_reject_wrong_edition(self):
        with self.assertRaises(ValueError):
            combine(
                SimpleNamespace(edition=("Sans", "HK")),
                [SimpleNamespace(edition=("Sans", "TC"))],
                [(0, 0)],
            )

    def test_repeated_tail(self):
        from families import MOUSE, anchors, apply
        from local_drawing import Native, LANG, shape, seams
        from segments import segment

        for style in ("Sans", "SansMono", "Serif"):
            native = Native(style, "SC")
            try:
                for char, other in (("䶆", "隹"), ("䶅", "各"), ("鼫", "石")):
                    cp = ord(char)
                    gid = shape(native.hb, cp, LANG["SC"])
                    form = "⿰鼠" + other
                    first, second = segment(native.ft, cp, gid, form, native.edition)
                    _, boxes, _ = seams(native.ft, gid, form)
                    landmarks = anchors(boxes, MOUSE)
                    self.assertEqual(len(landmarks), 3)
                    self.assertIsNone(anchors(boxes + [boxes[min(landmarks)]], MOUSE))
                    pool = {("⿰", 0, "鼠"): [first], ("⿰", 1, other): [second]}
                    apply(native, pool)
                    a, b = (set(items[0].contours) for items in pool.values())
                    self.assertTrue(landmarks <= a)
                    self.assertFalse(a & b)
                    self.assertEqual(a | b, set(range(len(boxes))))
                    self.assertEqual(
                        pool["⿰", 0, "鼠"][0].neighbour, pool["⿰", 1, other][0].box
                    )
            finally:
                native.font.close()

    def test_axes(self):
        self.assertEqual(displacement("⿰", 5), (5, 0))
        self.assertEqual(displacement("⿱", 5), (0, -5))
        self.assertEqual(shift_mask(1 << GRID, -GRID), 1)
        self.assertEqual(shift_mask(1, GRID), 1 << GRID)


if __name__ == "__main__":
    main()
