from types import SimpleNamespace
import unittest
import numpy as np
from neighbours import profile
from guard import consensus, guard, valid


def piece(i, n=2):
    return SimpleNamespace(cp=i, gid=i, ids=str(i), contours=tuple(range(n)), islands=1, holes=0)


class Test(unittest.TestCase):
    def test_faces(self):
        m = np.zeros((32, 32), dtype="uint8")
        m[2, 4] = 1
        ink = int.from_bytes(np.packbits(m).tobytes(), "little")
        for axis, i, j, x in [
            ("⿰", 0, 1, 4),
            ("⿰", 1, 1, 27),
            ("⿱", 0, 2, 2),
            ("⿱", 1, 2, 29),
        ]:
            p = profile(ink, axis, i)
            self.assertEqual((p[j], p[j + 16]), (x, 1))

    def test_drop_both_halves(self):
        a, b = ("⿰", 0, "木"), ("⿰", 1, "寸")
        pool = {a: [piece(i, 4) for i in range(7)] + [piece(7, 8)], b: [piece(7)]}
        self.assertFalse(guard(None, pool, consensus(pool, set()))[b])
        self.assertNotIn(a, consensus(pool, {0, 1, 2}))

    def test_repeat(self):
        p = piece(0)
        self.assertFalse(consensus({"r": [p] * 10}, set()))
        self.assertFalse(valid(("⿰", 1, "川"), p, {}))
        self.assertFalse(valid(("⿰", 0, "亻"), piece(9, 6), {}))


if __name__ == "__main__":
    unittest.main()
