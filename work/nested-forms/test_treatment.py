from types import SimpleNamespace
from unittest import TestCase, main
import numpy as np
from treatment import learn, bits, clears, Evidence


def examples():
    a = np.zeros((48, 48), bool)
    a[2:8, 3:7] = True
    b = np.zeros_like(a)
    b[10:18, 5:12] = True
    return [(i, i + 100, i + 200, chr(0x4E00 + i), a, b) for i in range(6)]


class ContrastTests(TestCase):
    def test_recurrence(self):
        rows = examples()
        rule = learn("TC", rows)
        self.assertEqual(rule.score(bits(rows[0][4])), 1)
        self.assertEqual(rule.score(bits(rows[0][5])), 0)
        self.assertIsNone(learn("JP", rows[:-1]))
        self.assertIsNone(learn("JP", rows[:1] * 8))
        self.assertIsNone(learn("JP", [(a, b, c, "木", x, y) for a, b, c, _, x, y in rows]))
        self.assertIsNone(learn("JP", [(a, 7, c, d, x, y) for a, _, c, d, x, y in rows]))
        self.assertIsNone(learn("JP", [(*r[:4], r[4], r[4]) for r in rows]))
        self.assertIsNone(learn("KR", rows[:-1] + [(*rows[-1][:4], rows[-1][5], rows[-1][4])]))

    def test_hidden_gid(self):
        e = Evidence(None, {}, set(), {9})
        with self.assertRaises(ValueError):
            e.mask(9, (1, 2))

    def test_position(self):
        a, b = [SimpleNamespace(gid=i, contours=(0,)) for i in (3, 6)]
        engine = SimpleNamespace(masks=lambda gid, indices: [1 << (gid + 128)])
        self.assertTrue(clears(engine, [a, b], [(0, 0), (0, 0)]))
        self.assertFalse(clears(engine, [a, b], [(5, 0), (-5, 0)]))
        with self.assertRaises(ValueError):
            clears(engine, [a, b], [(1, 0), (0, 0)])


if __name__ == "__main__":
    main()
