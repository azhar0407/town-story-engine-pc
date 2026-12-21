"""Focused V12 final-frame overexposure warning check."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "bounce/tools"), str(ROOT / "bounce/core"),
                str(ROOT / "bounce/moves"), str(ROOT / "bounce/camera")]
import numpy as np
from final_qc import overexposed


class CinematicV12(unittest.TestCase):
    def test_detects_broad_white_clipping_only(self):
        clipped = np.full((32, 32, 3), 255, dtype=np.uint8)
        detailed = np.tile(np.arange(32, dtype=np.uint8)[:, None, None] * 8, (1, 32, 3))
        self.assertTrue(overexposed(clipped))
        self.assertFalse(overexposed(detailed))
        self.assertFalse(overexposed(np.empty((0, 0, 3), dtype=np.uint8)))


if __name__ == "__main__":
    unittest.main(verbosity=2)
