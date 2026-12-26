"""Offline checks for the procedural swatches. Run with python -B verify.py."""

import unittest

import numpy as np
from PIL import Image

from generate import DEST, SPANS, generate, normals


def check_edges(pixels):
    """Compare wrap differences to interior differences, separately per channel.

    Many tile edges cross the paving's mortar. Comparing against average interior
    contrast would reject valid grout, while identical opposite pixels blur it.
    """
    for axis in (0, 1):
        differences = np.abs(pixels - np.roll(pixels, 1, axis)).mean(axis=1 - axis)
        limit = np.percentile(differences[1:], 99, axis=0) * 1.25 + 0.5
        if np.any(differences[0] > limit):
            raise AssertionError(f"axis {axis}, seam {differences[0]} exceeds {limit}")


class SwatchTests(unittest.TestCase):
    def load(self, name):
        with Image.open(DEST / name) as file:
            self.assertEqual((file.format, file.mode, file.size), ("PNG", "RGB", (1024, 1024)))
            return np.asarray(file).astype(np.float64)

    def test_edge_detector_rejects_discontinuity(self):
        for axis in (0, 1):
            image = np.zeros((256, 256, 3))
            np.swapaxes(image, axis, 0)[0, :, 1] = 185
            with self.assertRaises(AssertionError):
                check_edges(image)

    def test_tangent_directions(self):
        y, x = np.indices((5, 5))
        # A hill rising rightwards and downwards has a normal facing left and up.
        np.testing.assert_array_equal(normals(x + y, 1)[2, 2], [54, 54, 201])
        # The differential at the boundary must see the neighbouring tile.
        self.assertGreater(normals(y, 1)[0, 0, 1], 127)

    def test_maps(self):
        colors = {"Limewash": [190, 185, 169], "Sage": [82, 107, 96],
                  "Paving": [96, 93, 85], "Zinc": [170, 174, 173]}
        roughness = {"Limewash": 0.80, "Sage": 0.41, "Paving": 0.48, "Zinc": 0.44}
        for subject in colors:
            with self.subTest(subject=subject):
                bc, normal, orm = (self.load(f"T_{subject}_{suffix}.png")
                                   for suffix in ("BC", "N", "ORM"))
                for image in (bc, normal, orm):
                    check_edges(image)
                np.testing.assert_allclose(bc.mean(axis=(0, 1)), colors[subject], atol=4)
                self.assertGreater(bc.std(axis=(0, 1)).min(), 4)
                vector = normal / 127.5 - 1
                lengths = np.linalg.norm(vector, axis=-1)
                self.assertLess(np.max(np.abs(lengths - 1)), np.sqrt(3) / 255)
                self.assertGreater(vector[..., 2].min(), 0)
                self.assertGreater(vector[..., :2].std(), 0.01)
                ao, rough, metal = np.moveaxis(orm / 255, 2, 0)
                self.assertGreater(ao.mean(), 0.90)
                self.assertLess(ao.min(), 0.97)
                self.assertAlmostEqual(rough.mean(), roughness[subject], delta=0.04)
                self.assertGreater(rough.std(), 0.03)
                if subject == "Zinc":
                    self.assertTrue(0.9 < metal.mean() < 1 and metal.min() == 0)
                else:
                    self.assertEqual(metal.max(), 0)
                print(f"{subject:8}   repeat {SPANS[subject] / 10:3.0f} cm   "
                      f"mean RGB {bc.mean(axis=(0, 1)).round(1)}   "
                      f"mean ORM {(orm.mean(axis=(0, 1)) / 255).round(3)}")

    def test_joint_pitch(self):
        ao = self.load("T_Paving_ORM.png")[..., 0]
        for axis in (0, 1):
            profile = ao.mean(axis=axis)
            low = profile < 214
            joints = np.flatnonzero(low & ~np.roll(low, 1))
            pitches = np.diff(joints, append=joints[0] + len(profile))
            self.assertEqual(len(joints), 10)
            np.testing.assert_allclose(pitches, 1024 / 10, atol=2)

    def test_regeneration(self):
        count = 0
        for name, generated in generate():
            with self.subTest(file=name):
                np.testing.assert_array_equal(generated, self.load(name))
            count += 1
        self.assertEqual(count, 12)


if __name__ == "__main__":
    unittest.main(verbosity=2)
