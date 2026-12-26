"""Offline integration checks for the cinematic extension."""

import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "bounce" / "tools"), str(ROOT / "audio_tools")]
import cinematic
import foley
import hinges
import plan_story
import production_check
import spatial_cine
import studio_cine
import video_defaults


def beat(**kw):
    return {
        **dict(
            text="In this town, I suddenly discovered the secret at school today.",
            place={"hero": [0, 0, 0], "polly": [-3, 0, 0], "rex": [3, 0, 0], "finn": [6, 0, 0]},
            life=[0, 0],
            do=[],
            set="school_hall",
            key_beat=True,
            dialogue=[dict(who="hero", at=0, until=1.5)],
        ),
        **kw,
    }


class Tests(unittest.TestCase):
    def plan(self, beats, *, production=True, **opts):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        (root / "plan.json").write_text(json.dumps({"cinematic": True, "beats": beats, **opts}))
        return plan_story.Plan(str(root), production=production)

    def bake(self, b, **opts):
        return plan_story.build_beat(self.plan([b], **opts), 0).bake(24)

    def test_v16_v17_four_actors(self):
        src = beat()
        a = self.bake(src)
        b = self.bake(src, cinematic=False, acting_version=11, production=False)
        self.assertNotIn("cinematic", b["performance"])
        self.assertTrue(a["performance"]["v11"])
        for n in src["place"]:
            self.assertTrue(
                any(
                    f["actors"][n]["joints"] != g["actors"][n]["joints"]
                    for f, g in zip(a["frames"], b["frames"])
                )
            )
            self.assertTrue(all("pupil" in f["actors"][n] for f in a["frames"]))
        self.assertNotIn("jerk/hero", a["performance"]["cinematic"]["review"]["counts"])
        self.assertEqual(a["frames"], self.bake(src)["frames"])

    def test_v18_ground(self):
        a = self.bake(beat(place={"hero": [0, 0, 0]}, do=[dict(who="hero", do="walk", to=[0, 6], at=0)]))
        self.assertGreater(a["performance"]["cinematic"]["review"]["stance_samples"], 0)
        self.assertTrue(all(math.isfinite(v) for f in a["frames"] for v in f["actors"]["hero"]["loc"]))

    def test_v19_v20_shots(self):
        d = self.bake(beat(lighting="sunset", cinema_shot="rack"))
        cfg = d["performance"]["cinematic"]
        self.assertEqual(cfg["lighting"], "sunset")
        self.assertTrue(any("focus" in f["cam"] for f in d["frames"]))
        self.assertEqual(len(d["frames"]), len(d["performance"]["caption_rows"]))
        self.assertEqual(len(cinematic.PRESETS), 10)
        with self.assertRaises(ValueError):
            self.plan([beat(lighting="invalid")])

    def test_v21_v24_memory(self):
        prop = dict(
            prop="bell", persistent_id="desk", pos=[1, 2, 3], path=[[0, 1, 2, 0], [1, 3, 4, 5, 6]]
        )
        p = self.plan(
            [
                beat(props=[prop], direction_cue={"intent": "hide", "who": "polly", "affinity": 2}),
                beat(props=[dict(prop="bell", persistent_id="desk")], direction_cue={"who": "polly"}),
            ]
        )
        b = p.p["beats"][1]
        self.assertEqual(b["props"][0]["pos"], [3, 4, 6])
        self.assertEqual(b["_cine"]["memory"]["polly"][0], "blushing")
        self.assertEqual(b["_cine"]["affinity"], 2)
        e = dict(kind="door", at=0, duration=1, target=[-10.55, -8.6, 4.1])
        self.assertEqual(hinges.handle(e, 0), tuple(e["target"]))
        self.assertGreater(hinges.handle(e, 0.5)[1], e["target"][1])
        self.assertEqual(hinges.handle(e, 1), tuple(e["target"]))

    def test_v22_interaction(self):
        b = beat(interactions=[dict(kind="handshake", who="hero", other="rex", at="w2", duration=1.0)])
        d = self.bake(b)
        errors = [f["reach_error"] for f in d["frames"] if "reach_error" in f]
        self.assertTrue(errors)
        self.assertLess(max(errors), 0.1)
        cfg = d["performance"]["cinematic"]
        self.assertIn("interaction", [cut["style"] for cut in cfg["cuts"]])
        self.assertNotIn("contact_frame", cfg["review"]["counts"])
        self.assertLess(max(f["palm_gap"] for f in d["frames"] if "reach_error" in f), 0.1)
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            self.bake(beat(interactions=b["interactions"] * 2))

    def test_reach_and_unreachable(self):
        src = beat(
            interactions=[
                dict(kind="two_hands", who="hero", target=[0, 1.6, 3.35], at=0.5, duration=1.0),
                dict(kind="reach", who="hero", target=[14, 2, 2], at=2, duration=1.0),
            ]
        )
        d = self.bake(src)
        first = [f["reach_error"] for f in d["frames"] if "reach_error" in f and f["t"] < 1.5]
        self.assertLess(max(first), 0.24)
        self.assertGreater(d["performance"]["cinematic"]["review"]["counts"]["unreachable"], 0)

    def test_v23_stereo(self):
        cam = {"target": (0, 0, 0), "pos": (0, 5, 0)}
        values = spatial_cine.image(cam, (-2, 0, 0), "hall")
        self.assertGreater(values["pan"], 0)
        track = np.zeros((5000, 2))
        spatial_cine.add(track, 0, np.ones(40), 16000, values)
        self.assertGreater(track[1, 1], track[1, 0])
        self.assertGreater(abs(track[41:]).sum(), 0)
        spatial_cine.silence([track], [(0, 0.1)], 16000)
        self.assertTrue(np.all(track[725:850] == 0))
        self.assertEqual(spatial_cine.beds([[0, 1, "a", 2], [1, 2, "a", 2]]), [[0, 2, "a", 2]])
        d = self.bake(beat(silence=[["w1", "w2"]]))
        d["events"] = [dict(t=0.2, name="step", actor="hero")]
        self.assertIn("pan", foley.segment(d, 0, "school_hall")[0][0][4])

    def test_v25_dashboard(self):
        p = self.plan([beat()])
        root = Path(p.clip)
        studio_cine.storyboard(root)
        self.assertTrue((root / "storyboard_000.jpg").is_file())
        data = plan_story.build_beat(p, 0).bake(24)
        folder = root / "segs/0"
        studio_cine.atomic(folder / "bake.json", data)
        (folder / "frames").mkdir()
        f = folder / "frames/0001.png"
        Image.new("RGB", (9, 16)).save(f)
        self.assertTrue(studio_cine.complete(f.parent, 1, "9x16"))
        report = studio_cine.board(root, 1, root)
        self.assertEqual(report[0]["tiles"][0]["mean_pixel_change"], 0)
        self.assertTrue((root / "studio.html").is_file())
        f.write_bytes(b"broken")
        self.assertFalse(studio_cine.complete(f.parent, 1, "9x16"))

    def test_compatibility(self):
        self.assertEqual(video_defaults.resolve({})["acting_version"], 11)
        p = video_defaults.resolve({"cinematic": True})
        self.assertEqual(p["acting_version"], 11)
        self.assertNotIn("acting_version", dict(production_check.defects(p)))
        self.assertEqual(len(cinematic.features(p)), 10)
        with self.assertRaises(ValueError):
            cinematic.features({"cinematic": {"typo": True}})
        self.assertTrue(production_check.enforce({}, iter([("a", "error")])))
        self.assertNotIn("cinematic", self.bake(beat(manual_direction=True), production=False)["performance"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
