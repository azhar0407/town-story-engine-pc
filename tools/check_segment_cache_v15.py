"""Focused V15 segment fingerprint invalidation checks."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bounce" / "tools"))
from segment_cache import fingerprint


class SegmentFingerprintV15(unittest.TestCase):
    def test_only_affected_segment_and_following_continuity_change(self):
        plan = {"continuity": True, "beats": [{"text": "one"}, {"text": "two"}, {"text": "three"}]}
        segments = [(f"b{i}", float(i), float(i + 1), "base", None) for i in range(3)]
        before = [fingerprint(plan, segments, i) for i in range(3)]
        changed = {**plan, "beats": [plan["beats"][0], {"text": "changed"}, plan["beats"][2]]}
        after = [fingerprint(changed, segments, i) for i in range(3)]
        self.assertEqual(before[0], after[0])
        self.assertNotEqual(before[1], after[1])
        self.assertNotEqual(before[2], after[2])

    def test_external_render_input_invalidates_each_relevant_segment(self):
        plan = {"continuity": False, "beats": [{"text": "one"}, {"text": "two"}]}
        segments = [(f"b{i}", float(i), float(i + 1), "base", None) for i in range(2)]
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "engine.py"
            source.write_text("v1", encoding="utf8")
            before = fingerprint(plan, segments, 0, [source])
            source.write_text("v2", encoding="utf8")
            self.assertNotEqual(before, fingerprint(plan, segments, 0, [source]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
