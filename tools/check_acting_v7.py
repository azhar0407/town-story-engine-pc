"""Exercise V7 defaults, negative checks and V6 compatibility without rendering."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"bounce/tools"))
import plan_story as ps
import acting_v7 as acting
import review_v7 as qc
import video_defaults as defaults
import visual_review


class Acting(unittest.TestCase):
    def test_profiles(self):
        self.assertEqual(set(acting.RHYTHM), set(defaults.OFFICIAL))
        self.assertEqual(len(set(acting.RHYTHM.values())), 10)
        self.assertEqual(defaults.resolve({})["acting_version"], 11)
        self.assertEqual(defaults.resolve({}, defaults.CLIPS/"im_fine")["acting_version"], 6)
        director = acting.Direction()
        self.assertEqual(director.choose({"text": "Why?"}, "peek", ["shrug"], None, {}), "chin_touch")

    def test_camera(self):
        director = acting.Direction()
        beat = dict(text="I like you, idiot.", do=[], _pair=["hero", "polly"], _protected=[])
        cuts = [dict(at=i, on="hero", size="close", az=12) for i in range(3)]
        director.stage(beat, cuts, lambda a: a["at"], 3, 1, [])
        self.assertTrue(beat["_comic7"])
        self.assertEqual(len({c["az"] for c in cuts}), 3)
        self.assertTrue(all(c["move"] == "push" for c in cuts))

    def test_pixels(self):
        im = np.zeros((160, 90, 3), dtype=np.uint8)
        region = (.5, .5, 4, .15, 0)
        self.assertFalse(qc.hair_risk(im, region))
        im[50:90] = [40, 30, 200]
        self.assertTrue(qc.hair_risk(im, region))
        pixels = qc.Pixels()
        for j in range(12):
            pixels.add(im, j, 1)
        report = dict(v7=[dict(moving=0, compared=20)], seconds=2, shots=2, warnings=[])
        qc.regression(report, pixels)
        self.assertTrue(any("change" in w for w in report["warnings"]))
        self.assertTrue(any("motion" in w for w in report["warnings"]))

    def test_bake(self):
        stage = dict(place={"hero":[2.5,0,14],"polly":[-2.5,0,-14]}, life=[0,0], set="school_hall")
        beats = [
            dict(stage, text="In this town we suddenly fly above the ground.",
                 do=[dict(who="hero",do="fly",at=.05,h=3)]),
            dict(stage, text="She stared at me.", flying={"hero":3},
                 story_cues=[dict(who="polly", at=0, face="deadpan", min_hold=.8)], do=[]),
            dict(stage, text="Then I landed beside her.", flying={"hero":3},
                 do=[dict(who="hero", do="land", peak_at="w2")]),
            dict(stage, text="I paused.", shots=[dict(at=0,on="hero",size="close")], do=[]),
        ]
        with TemporaryDirectory() as temp:
            path = Path(temp)/"plan.json"
            path.write_text(json.dumps(dict(beats=beats, romance=True, acting_version=7)))
            plan = ps.Plan(temp, production=False)
            self.assertTrue(plan.v7)
            self.assertEqual(plan.p["beats"][3]["shots"], beats[3]["shots"])
            data = [ps.build_beat(plan,i).bake(24) for i in range(4)]
            review = visual_review.Review()
            for i, segment in enumerate(data):
                review.add(segment, i)
            result = review.report()
            self.assertFalse(result["v6"]["errors"])
            self.assertFalse(result["v7"][0]["issues"])
            self.assertEqual(len(result["v7"]), 4)
            self.assertTrue(qc.inspect(data[0], [{} for _ in data[0]["frames"]], 0, [])["issues"])
            path.write_text(json.dumps(dict(beats=beats, romance=True, acting_version=6)))
            old = ps.Plan(temp, production=False)
            for i in (0, 2):
                sample = ps.build_beat(old, i).bake(24)
                self.assertNotIn("v7", sample["performance"])
                self.assertEqual(len(sample["frames"]), len(data[i]["frames"]))
                self.assertNotEqual([f["actors"]["hero"]["joints"] for f in sample["frames"]],
                                    [f["actors"]["hero"]["joints"] for f in data[i]["frames"]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
