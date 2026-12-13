"""Exercise shortening strips, motion direction and detection of near contact."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from fit import corridor
from assembly import combine
from clearance import separate
from compose import GRID


def box(width, height):
    return (
        [(10, 10), (10 + width, 10), (10 + width, 10 + height), (10, 10 + height)],
        [3],
        [1] * 4,
    )


class Geometry(unittest.TestCase):
    def test_parallel_only(self):
        a, b = box(220, 45), box(240, 80)
        self.assertEqual(corridor((a, b), 0)[0], 6)
        self.assertEqual(corridor((a, b), 1)[0], 0)
        self.assertEqual(corridor((box(45, 220), box(80, 240)), 1)[0], 6)
        b[0][1] = (250, 11)
        self.assertEqual(corridor((a, b), 0)[0], 0)
        b = box(240, 80)
        a[2][1] = b[2][1] = 0
        self.assertEqual(corridor((a, b), 0)[0], 0)

    def test_gap_and_sweep(self):
        a = (
            [(10, 0), (50, 0), (50, 80), (10, 80), (130, 0), (175, 0), (175, 80), (130, 80)],
            [3, 7],
            [1] * 8,
        )
        self.assertEqual(corridor((a, a), 0), (5, 90))
        shifted = ([(x + 70, y) for x, y in a[0]], a[1], a[2])
        self.assertEqual(corridor((a, shifted), 0), (0, 0))

    @patch("assembly.shape", return_value=3)
    def test_inner_edges_move(self, unused):
        for axis, vertical in [("⿰", 0), ("⿱", 1)]:
            for side in (0, 1):
                source = box(45, 240) if vertical else box(240, 45)
                native = SimpleNamespace(
                    edition=("Sans", "JP"),
                    hb=None,
                    layers=(100, 900),
                    coordinates=lambda gid, w: source,
                )
                part = SimpleNamespace(
                    edition=native.edition,
                    gid=3,
                    cp=0x4E00,
                    ids=axis + "一二",
                    side=side,
                    contours=[0],
                )
                a, b = combine(native, [part], [(0, 0)], [(740 if vertical else 120, 20)])
                for g in (a, b):
                    self.assertEqual(
                        (g.xMax - g.xMin, g.yMax - g.yMin), (45, 220) if vertical else (220, 45)
                    )
                    self.assertEqual(
                        (
                            (g.yMax if side == 0 else g.yMin)
                            if vertical
                            else (g.xMin if side == 0 else g.xMax)
                        ),
                        (250 if side == 0 else 10) if vertical else (10 if side == 0 else 250),
                    )

    def test_touch(self):
        self.assertFalse(separate([1, 1 << (GRID + 1)]))
        self.assertFalse(separate([1, 1 << 10, 1]))
        self.assertTrue(separate([1, 1 << 2, 1 << (GRID * 2)]))


if __name__ == "__main__":
    unittest.main()
