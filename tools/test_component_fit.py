"""Positive and negative controls for component relationships in both composition directions."""

import unittest
import numpy as np
from check_component_fit import Topology, check


def stem(x, y, width, height):
    return [(x, y), (x + width, y), (x + width, y + height), (x, y + height)]


class ComponentFit(unittest.TestCase):
    def setUp(self):
        self.side = Topology([3, 7, 11], [1] * 12)
        self.left = np.asarray(
            stem(60, 100, 25, 560) + stem(215, 200, 25, 390) + stem(370, 155, 25, 450), dtype=float
        )
        self.right = self.left + [445, 45]

    def check_pair(self, first, second, axis="⿰"):
        native = (self.left, self.right)
        if axis == "⿱":
            # Rotate to obtain a top/bottom reference with the same geometry.
            rotate = np.array([[0, -1], [1, 0]])
            native = tuple(x @ rotate for x in native)
            first, second = first @ rotate, second @ rotate
        goals = [self.side.measure(x)[0] for x in native]
        return check([self.side] * 2, native, (first, second), goals, goals, axis)

    def test_native_components(self):
        for axis in ("⿰", "⿱"):
            self.assertFalse(self.check_pair(self.left, self.right, axis))

    def test_heavier_middle_stroke_with_identical_outer_box(self):
        heavy = self.left.copy()
        heavy[[5, 6], 0] += 36
        self.assertEqual(
            self.side.measure(heavy)[0].tolist(), self.side.measure(self.left)[0].tolist()
        )
        result = self.check_pair(heavy, self.right)
        for key in ("first_stroke_weight", "relative_stroke_weight", "first_local_outline"):
            self.assertIn(key, result)

    def test_stretched_component(self):
        centre = (self.left[:, 0].min() + self.left[:, 0].max()) / 2
        wide = self.left.copy()
        wide[:, 0] = centre + 1.25 * (wide[:, 0] - centre)
        self.assertIn("first_width", self.check_pair(wide, self.right))
        self.assertIn("first_height", self.check_pair(wide, self.right, "⿱"))

    def test_shift_changes_gap_and_alignment(self):
        moved = self.right + [48, 50]
        for axis in ("⿰", "⿱"):
            problems = self.check_pair(self.left, moved, axis)
            for key in ("inter_component_gap", "pair_x", "pair_y", "second_placement"):
                self.assertIn(key, problems)

    def test_contact(self):
        for axis in ("⿰", "⿱"):
            self.assertIn("intersecting_ink", self.check_pair(self.left, self.right - 135, axis))

    def test_local_loss_with_unchanged_total_ink(self):
        distorted = self.left.copy()
        distorted[[5, 6], 0] += 10
        # Move equal areas in opposite directions inside the same bounding box.
        distorted[[4, 7], 0] += 10
        self.assertIn("first_local_outline", self.check_pair(distorted, self.right))


if __name__ == "__main__":
    unittest.main()
