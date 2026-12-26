"""Focused V11 listener staggering and V10 inheritance checks."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "bounce/tools"), str(ROOT / "bounce/core"),
                str(ROOT / "bounce/moves"), str(ROOT / "bounce/camera"),
                str(ROOT / "bounce/render")]
import acting_v11
import plan_story


class ActingV11(unittest.TestCase):
    def build(self, version=11, **options):
        beat = dict(text="In this town, my friends listened to the strange news today.",
                    place={"hero": [0, 0, 0], "rex": [2, 0, 0], "polly": [-2, 0, 0]},
                    life=[0, 0], do=[], set="school_hall",
                    dialogue=[dict(who="hero", at=0, until=1.5)])
        beat.update(options)
        with TemporaryDirectory() as root:
            plan = dict(acting_version=version,
                        cast={"hero": "noir", "rex": "rex", "polly": "polly"},
                        beats=[beat])
            (Path(root) / "plan.json").write_text(json.dumps(plan))
            staged = plan_story.Plan(root, production=False)
            return staged, plan_story.build_beat(staged, 0)

    def test_character_latency_and_exclusions(self):
        listeners = acting_v11.direct(
            {"_fixed9": ["rex"]}, ["hero", "rex", "polly"],
            [(0, 1.5, "hero")], 2, {"hero": "noir", "rex": "rex", "polly": "polly"})
        self.assertEqual([x[0] for x in listeners], ["polly"])
        short = acting_v11.direct({}, ["hero", "rex"], [(0, .2, "hero")], 1,
                                  {"hero": "noir", "rex": "rex"})
        self.assertEqual(short, [])

    def test_v11_layers_over_v9_and_v10(self):
        plan, scene = self.build()
        beat = plan.p["beats"][0]
        self.assertTrue(plan.v10 and plan.v11)
        self.assertIn("v10", scene.performance)
        self.assertTrue(scene.performance.get("v11"))
        self.assertTrue(beat["_listen11"])
        frames = scene.bake(24)["frames"]
        actor = "polly"
        start = beat["_listen11"][0][2]
        before = min(frames, key=lambda f: abs(f["t"] - max(0, start - .08)))
        during = min(frames, key=lambda f: abs(f["t"] - (start + .08)))
        self.assertNotEqual(before["actors"][actor]["joints"], during["actors"][actor]["joints"])

    def test_v10_camera_inherited_without_v11_motion(self):
        plan, scene = self.build(10)
        self.assertTrue(plan.v10)
        self.assertFalse(plan.v11)
        self.assertIn("camera10", scene.performance)
        self.assertNotIn("v11", scene.performance)


if __name__ == "__main__":
    unittest.main(verbosity=2)
