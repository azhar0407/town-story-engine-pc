"""V191–V220 software, cache, planning and temporal regression tests."""

import json
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "bounce/tools")]
import plan_story
import video_defaults
import screen220
import visual220 as V
import dispatch55
import render55


class Visual(unittest.TestCase):
    def test_defaults(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            beat = dict(
                text="In this town, liars shrink.",
                set="classroom",
                key_beat=True,
                place={"hero": [0, 0, 0]},
                do=[],
                time_of_day=17,
            )
            plan = dict(beats=[beat], color_profile="agx_high", time_of_day=6)
            (folder / "plan.json").write_text(json.dumps(plan))
            raw = video_defaults.production_plan(plan, folder)
            self.assertEqual(raw["visual_version"], 220)
            fps, _, _, build = plan_story.load(folder)
            baked = build(0).bake(fps)
            self.assertEqual(
                baked["performance"]["visual220"],
                dict(version=220, color="agx_high", hour=17),
            )
            for x in (None, False, -1, 24, float("nan")):
                with self.assertRaises(ValueError):
                    V.validate(dict(raw, time_of_day=x))
            for change in [dict(visual_version=False), dict(color_profile="off")]:
                with self.assertRaises(ValueError):
                    V.validate(dict(raw, **change))

    def test_categories(self):
        for k in V.LIBRARY:
            self.assertEqual(V.category(k), k)
        for n in [
            "Sky",
            "WallSign",
            "NeonMetal",
            "Billboard",
            "cloth_decal",
            "screen_glass",
            "unknown",
        ]:
            self.assertIsNone(V.category(n))
        self.assertEqual(V.category("OakDesk.001"), "timber")
        self.assertEqual(V.category("HallFloor"), "tile")

    def test_profiles(self):
        cfg = dict(
            hardware=dict(available_mib=14000),
            profile="HIGH",
            device=dict(renderer="GeForce RTX"),
        )
        self.assertEqual(V.budget(cfg), "high")
        for k in ("QUICK", "LOW", "ECO", "UNKNOWN"):
            self.assertEqual(V.budget(dict(cfg, profile=k)), "quick")
        for k in ("MID", "PERFORMANCE"):
            self.assertEqual(V.budget(dict(cfg, profile=k)), "medium")
        for k in ("ENTRY", "INTEGRATED"):
            self.assertEqual(V.budget(dict(cfg, profile=k)), "low")
        for over in [
            dict(backend="cpu"),
            dict(route="cycles"),
            dict(device=dict(renderer="llvmpipe")),
            dict(hardware=dict(available_mib=3200)),
            dict(hardware=dict(available_mib=7500, power="battery")),
        ]:
            self.assertEqual(V.budget(dict(cfg, **over)), "quick")
        self.assertEqual(V.budget(dict(cfg, probe_seconds=11)), "low")
        self.assertEqual(V.budget(dict(cfg, budget_seconds=120)), "medium")
        self.assertEqual(
            V.budget(
                dict(cfg, hardware=dict(available_mib=7200, gpus=[dict(free=800)]))
            ),
            "low",
        )

    def test_atmosphere(self):
        for level in V.BUDGETS:
            p = V.settings(level, "day", "heavy_rain", "night", {})
            self.assertTrue(p["wet"] and p["dark"])
            self.assertEqual(p["planar"], level == "high")
            self.assertEqual(p["volume"], level == "high")
            self.assertEqual(p["sss"], level in ("medium", "high"))
            inside = V.settings(level, "room", "heavy_rain", "night", dict(hour=11))
            self.assertFalse(inside["wet"] or inside["volume"] or inside["dark"])
            self.assertTrue(inside["indoor"])

    def test_evidence(self):
        record = dict(
            budget="low",
            versions=V.VERSIONS,
            checked=True,
            shadows=True,
            view="Standard",
            materials={"examined": 5},
        )
        self.assertTrue(V.evidence(record, "low"))
        self.assertFalse(V.evidence(record, "high"))
        self.assertFalse(V.evidence(dict(record, versions=V.VERSIONS[:-1]), "low"))
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict("os.environ", {"OCIO": str(Path(tmp) / "cfg")}),
        ):
            p = Path(tmp) / "cfg"
            p.write_text("first")
            key = V.identity("quick")
            p.write_text("second")
            self.assertNotEqual(key, V.identity("quick"))
            row = dict(
                visual220=V.identity("low"), surface220=record, surface_hash220="wrong"
            )
            self.assertFalse(dispatch55.intact(Path(tmp), row, 1, False))
            self.assertNotEqual(row["surface_hash220"], render55.digest(record))

    def test_flicker(self):
        def run(cut=1, burst=False):
            s = screen220.Monitor()
            for i, v in enumerate([40, 98, 39], 1):
                s.observe(
                    np.full((256, 144, 3), v, dtype=np.uint8),
                    0,
                    dict(cut=cut if i == 3 else 1, burst110=burst and i == 2),
                    i,
                    None,
                )
            return s.finish(24)

        self.assertEqual(run()["flicker"]["frames"], [2])
        self.assertFalse(run(2)["flicker"]["frames"])
        self.assertFalse(run(burst=True)["flicker"]["frames"])

    def test_visibility(self):
        s = screen220.Monitor()
        for i in range(6):
            im = np.full((256, 144, 3), 255, np.uint8)
            im[60:100, 40:100] = 10
            s.observe(im, 0, dict(cut=1), i + 1, (0.5, 0.31, 6, 0.06, 0))
        r = s.finish(24)
        self.assertEqual(r["dark_hero"]["count"], 6)
        self.assertEqual(r["highlight_frames"], 6)
        self.assertGreaterEqual(len(r["review"]), 2)


if __name__ == "__main__":
    unittest.main()
