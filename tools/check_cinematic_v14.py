"""Focused V14 first-three-second motion measurement checks."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "bounce/tools"), str(ROOT / "bounce/core"),
                str(ROOT / "bounce/moves"), str(ROOT / "bounce/camera")]
import cv2
import numpy as np
from final_qc import opening_motion


class RetentionV14(unittest.TestCase):
    def test_measures_visible_motion_and_short_openings(self):
        still = np.zeros((24, 24, 3), dtype=np.uint8)
        shifted = still.copy()
        cv2.rectangle(shifted, (0, 0), (11, 23), (255, 255, 255), -1)
        self.assertEqual(opening_motion([still, still, still]), 0.0)
        self.assertGreater(opening_motion([still, shifted]), 0.0)
        self.assertIsNone(opening_motion([still]))
        self.assertIsNone(opening_motion([]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
