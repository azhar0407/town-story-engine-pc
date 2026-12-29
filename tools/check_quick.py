"""QUICK export must keep preview shading without skipping delivery checks."""

import runpy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "bounce/tools"), str(ROOT)]
import dispatch55
import make_video
import production_check
import render55 as R


class BeforeDraw(Exception):
    pass


class Quick(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.clip = Path(temp.name) / "quick"
        self.clip.mkdir()
        self.h = dict(identity="local", effective=2, power=None, blender="4.3")

    def cli(self, command, *options):
        with (
            patch.object(
                sys, "argv", ["make_video.py", command, str(self.clip), *options]
            ),
            patch.object(make_video, "_render") as run,
        ):
            make_video.main()
            return run.call_args.args[1]

    def test_commands(self):
        for stage, size in [("preview", "540x960"), ("final", "1080x1920")]:
            for flags in (
                [],
                ["--samples", "1", "--quality", "preview", "--jobs", "2"],
            ):
                args = self.cli(stage, "--mode", "quick", *flags)
                self.assertNotIn("--adaptive", args)
                for k, v in [
                    ("--res", size),
                    ("--quality", "preview"),
                    ("--samples", "1"),
                    ("--jobs", "2"),
                ]:
                    self.assertEqual(args[args.index(k) + 1], v)

    def test_preserve_format_for_post(self):
        R.atomic(self.clip / "plan.json", dict(delivery="ultra", beats=[]))
        for stage in ("post", "final"):
            args = self.cli(stage)
            self.assertEqual(args[args.index("--res") + 1], "1440x2560")

    def test_optional(self):
        args = self.cli("final", "--adaptive")
        self.assertIn("--adaptive", args)
        self.assertEqual(args[args.index("--quality") + 1], "final")
        self.assertEqual(args[args.index("--samples") + 1], "6")

    def test_no_calibration(self):
        with (
            patch.object(R, "hardware", return_value=self.h),
            patch.object(R, "workload", side_effect=AssertionError),
        ):
            cfg = R.quick_profile(self.clip)
            plan = R.estimate(
                dict(beats=[{}, dict(place=dict.fromkeys("abcdefgh"))]),
                [20, 30],
                cfg,
                [],
            )
            self.assertEqual(cfg["jobs"], 2)
            self.assertEqual([r["planned_samples"] for r in plan["segments"]], [1, 1])
            self.assertIsNone(plan["estimated_seconds"])
            row = dict(
                quality="final", key=cfg["key"], jobs=2, spf=2, qc="passed", segments=[]
            )
            self.assertEqual(
                R.quick_plan([50], cfg, [row], "final")["estimated_seconds"], 100
            )
            self.assertIsNone(
                R.quick_plan([50], cfg, [row], "preview")["estimated_seconds"]
            )

    def test_final_and_resume(self):
        # Isolate preflight on a temporary synthetic fixture and stop before any renderer runs.
        (self.clip / "story.py").write_text(make_video.STUB)
        R.atomic(
            self.clip / "plan.json",
            dict(
                beats=[
                    dict(
                        text="In this town.",
                        set="bedroom",
                        key_beat=True,
                        place={"hero": [0, 0, 0]},
                        life=[0, 0],
                        do=[],
                    )
                ]
            ),
        )
        R.atomic(
            self.clip / "timings.json",
            dict(
                words=["In", "this", "town."],
                times=[[0, 0.15], [0.15, 0.3], [0.3, 0.5]],
                duration=0.5,
            ),
        )
        R.atomic(
            self.clip / "check55.json",
            dict(problems=0, source="fixture", revision=R.REVISION),
        )
        args = self.cli("final","--mode","quick")
        script = ROOT / "bounce/tools/story_render.py"
        with (
            patch.object(sys, "argv", [str(script), str(self.clip), *args]),
            patch.object(sys, "path", sys.path.copy()),
            patch.object(production_check, "fingerprint", return_value="fixture"),
            patch.object(production_check, "audit", return_value=[]) as preflight,
            patch.object(R, "hardware", return_value=self.h),
            patch.object(R, "prepare", side_effect=AssertionError),
            patch.object(R, "assets", return_value="fixture"),
            patch("atexit.register"),
            patch.object(dispatch55, "dispatch", side_effect=BeforeDraw) as draw,
        ):
            with self.assertRaises(BeforeDraw):
                runpy.run_path(str(script), run_name="__main__")
            self.assertTrue(preflight.call_args.args[2])
            stamp = draw.call_args.args[4][0]
            self.assertEqual(
                (stamp["quality"], stamp["res"], stamp["samples"], stamp["fps"]),
                ("preview", "1080x1920", 1, 24),
            )
            self.assertEqual(draw.call_args.args[1]["jobs"], 2)
        self.assertEqual(self.cli("resume"), args + ["--dof", "0"])
        self.assertEqual(R.read(self.clip / "production_audit.json")["stage"], "final")


if __name__ == "__main__":
    unittest.main(verbosity=2)
