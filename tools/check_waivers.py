"""Waiver validation checks: exact active codes, valid reasons, measured V9 cannot waive."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bounce" / "tools"))
from production_check import enforce


class WaiverChecks(unittest.TestCase):
    def test_valid_exact_waiver_suppresses_eligible_issue(self):
        issue = ("b2.camera", "manual camera")
        self.assertEqual(enforce({"waivers": {issue[0]: "Required insert shows deadline."}}, [issue]), [])

    def test_unused_malformed_and_short_waivers_are_errors(self):
        issues = [("b2.camera", "manual camera")]
        plan = {"waivers": {"b8.camera": "stale reason long enough", "b2.camera": "short"}}
        result = enforce(plan, issues)
        self.assertEqual(len(result), 3)
        self.assertTrue(any("current PRODUCTION finding" in x for x in result))
        self.assertTrue(any("at least 15" in x for x in result))

    def test_measured_v9_issue_never_suppressed(self):
        issue = ("b2.visibility9.event1", "action out of view")
        result = enforce({"waivers": {issue[0]: "Long reason but measured result."}}, [issue])
        self.assertEqual(result, ["b2.visibility9.event1: action out of view"])

    def test_non_object_waivers_fail_closed(self):
        result = enforce({"waivers": ["b2.camera"]}, [("b2.camera", "manual camera")])
        self.assertEqual(len(result), 2)
        self.assertTrue(any("must be an object" in x for x in result))


if __name__ == "__main__":
    unittest.main(verbosity=2)
