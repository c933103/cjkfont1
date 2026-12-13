from types import SimpleNamespace
import unittest
import numpy as np
from joins import signature
from draw import fitted, blend


def template():
    return tuple(
        SimpleNamespace(
            coordinates=[(0, 0), (10 + w, 0), (100, 10), (0, 50)],
            xMin=0,
            xMax=120,
            flags=[1] * 4,
            endPtsOfContours=[3],
        )
        for w in (0, 6)
    )


class Tests(unittest.TestCase):
    def test_weight(self):
        x = template()
        p = fitted(x, (15, 135), 0)
        self.assertEqual(p[0, :, 0].tolist(), [15, 27, 135, 15])
        np.testing.assert_array_equal(
            p[1] - p[0], np.array(x[1].coordinates) - np.array(x[0].coordinates)
        )
        self.assertIsNone(fitted(x, (0, 140), 0))

    def test_correspondence(self):
        a, b = template(), template()
        self.assertIsNotNone(blend(a, [a, b], 0))
        b[1].flags[1] = 0
        self.assertIsNone(blend(a, [a, b], 0))

    def test_touch(self):
        im = np.zeros((48, 48), np.uint8)
        im[6:12, 2:-2] = 255
        im[16:40, 22:27] = 255
        self.assertEqual(signature(im)[0], (2, 0))
        im[10:20, 22:27] = 255
        self.assertEqual(signature(im)[0], (1, 0))


if __name__ == "__main__":
    unittest.main()
