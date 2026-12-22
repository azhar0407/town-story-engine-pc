"""V11 audit regression: inherit V8/V9 checks without audio/model dependencies."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "bounce" / part) for part in ("tools", "camera", "core", "moves")]
import production_check


class V11Audit(unittest.TestCase):
    def test_v11_runs_inherited_v8_and_v9_defects(self):
        calls = []
        plan = {"acting_version": 11, "key_beat": True, "beats": [{"text": "In this town, hello.", "key_beat": True, "place": {"hero": [0, 0, 0]}}]}
        with patch.object(production_check, "legacy", return_value=False), \
             patch.object(production_check, "resolve", return_value={"acting_version": 11}), \
             patch("picture_check.check_plan", return_value=[]), \
             patch.object(production_check, "alignment", return_value={"coverage": 1, "median": 0, "late": 0}), \
             patch("review_v8.defects", side_effect=lambda p: calls.append("v8") or []), \
             patch("review_v9.defects", side_effect=lambda p: calls.append("v9") or []):
            result = production_check.audit(ROOT / "unused", plan)
        self.assertEqual(calls, ["v8", "v9"])
        self.assertEqual(result, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
