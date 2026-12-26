"""Offline V8 checks for defaults, literal pointing, screen review and legacy clips."""
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"bounce/tools"),str(ROOT/"bounce/core")]
import plan_story
import review_v8
import video_defaults
import visual_review


class V8(unittest.TestCase):
    def test_defaults_and_archive_versions(self):
        self.assertEqual(video_defaults.resolve({})["acting_version"],11)
        self.assertEqual(video_defaults.resolve({},video_defaults.CLIPS/"secret_hands")["acting_version"],7)
        self.assertEqual(video_defaults.resolve({},video_defaults.CLIPS/"im_fine")["acting_version"],6)

    def test_literal_point_diagnostics(self):
        plan={"cast":{"hero":"noir"},"beats":[
            {"text":"In this town, I pointed with my left hand at Polly.","place":{"hero":[0,0,0],"polly":[1,0,0]},
             "do":[{"do":"point","who":"hero","target":"polly","hand":"right"}]},
            {"text":"Then I pointed with both hands at Finn.","place":{"hero":[0,0,0],"finn":[1,0,0]},"do":[]},
        ]}
        found=list(review_v8.defects(plan))
        self.assertTrue(any(k=="b0.hands8" for k,_ in found))
        self.assertTrue(any(k=="b1.hands8" for k,_ in found))

    def test_bake_and_review_with_automatic_camera(self):
        beat={"text":"In this town, I pointed at Polly.","set":"school_hall","life":[0,0],
              "place":{"hero":[-2,0,0],"polly":[2,0,180]},
              "do":[{"do":"point","who":"hero","target":"polly","hand":"right","peak_at":"w5"}]}
        with TemporaryDirectory() as temp:
            clip=Path(temp)
            (clip/"plan.json").write_text(json.dumps({"cast":{"hero":"noir"},"beats":[beat],"acting_version":8}))
            plan=plan_story.Plan(str(clip), production=False)
            self.assertEqual(plan.p["acting_version"],8)
            self.assertTrue(plan.p["beats"][0].get("_v8"))
            data=plan_story.build_beat(plan,0).bake(24)
            self.assertTrue(data["performance"].get("v8"))
            self.assertTrue(data["performance"].get("automatic8"))
            self.assertTrue(data["performance"].get("coverage_v6"))
            report=visual_review.Review()
            report.add(data,0)
            row=report.report()["v8"][0]
            self.assertEqual(len(row["points"]),1)
            self.assertIn("visible_frames",row["points"][0])


if __name__=="__main__":
    unittest.main(verbosity=2)
