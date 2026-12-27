"""Patch regressions. No network, Blender process, or existing episodes required."""

import json
import re
import sys
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch, Mock

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "bounce/tools"), str(ROOT)]
import plan_story
import video_defaults
import expression
import render55 as R
import dispatch55 as D
import production_check as policy
import audience45
import story45
import world35
import make_video
import motion_review55


class Stabilization(unittest.TestCase):
    def setUp(self):
        sandbox = TemporaryDirectory()
        self.addCleanup(sandbox.cleanup)
        self.root = Path(sandbox.name)
        self.clip = self.root / "episode"
        self.clip.mkdir()

    def test_bad_cli(self):
        (self.clip / "story.py").write_text(make_video.STUB)
        R.atomic(
            self.clip / "plan.json",
            dict(
                beats=[
                    dict(
                        text="In this town, I stopped.",
                        set="bedroom",
                        key_beat=True,
                        do=[],
                        place={"hero": [0, 0, 0]},
                    )
                ]
            ),
        )
        with (
            patch.object(policy, "alignment", side_effect=FileNotFoundError),
            redirect_stdout(StringIO()),
        ):
            with self.assertRaises(SystemExit) as exc:
                make_video.cmd_check(SimpleNamespace(name=str(self.clip)))
        self.assertEqual(exc.exception.code, 1)

    def test_phases(self):
        reasons = {
            "b0.shots": "Inspect the exact time on a clock.",
            "b2.camera": "The shot must frame the message.",
        }
        plan = dict(waivers=reasons)
        self.assertFalse(policy.enforce(plan, [("b0.shots", "manual")], partial=True))
        self.assertFalse(policy.enforce(plan, [("b2.camera", "insert")], active_codes={"b0.shots"}))
        self.assertTrue(policy.enforce(plan, [], active_codes={"b0.shots"}))
        self.assertTrue(
            policy.enforce(
                dict(waivers={"alignment": reasons["b0.shots"]}),
                [("alignment", "no proof")],
                partial=True,
            )
        )

    def test_climax_history(self):
        beats = [
            dict(text="In this town I run", set=s, story_role=r, key_beat=True)
            for s, r in zip(
                ("park", "library", "cafe", "living_room"), ("hook", "climax", "twist", "ending")
            )
        ]
        pat = world35.patterns(beats)
        self.assertEqual(pat["climax"], ["library"])
        for i in range(51):
            world35.record(self.root / str(i), dict(patterns=dict(pat, opening=[str(i)])))
        prior = world35.history(self.clip)
        self.assertEqual(len(prior), 40)
        self.assertEqual(prior[-1]["opening"], ["11"])
        self.assertEqual(world35.patterns([dict(b, story_role="") for b in beats])["climax"], ["cafe"])

    def test_archive_locations(self):
        beats = [dict(text="In this town.", set="auto", story_role="climax")]
        R.atomic(self.clip / "plan.json", dict(beats=beats))
        story45.import_history([self.clip], self.root)
        self.assertFalse(world35.history(self.root / "next"))
        R.atomic(self.clip / "world_report.json", dict(beats=[dict(location="library")]))
        story45.import_history([self.clip], self.root)
        self.assertEqual(world35.history(self.root / "next")[0]["climax"], ["library"])

    def test_slots(self):
        path = self.root / "analytics.csv"
        for genre, paired, window, ok in [
            (False, False, 7, False),
            (False, True, 7, False),
            (True, False, 7, False),
            (True, True, None, False),
            (True, True, 7, True),
        ]:
            rows = [
                "video_id,slot,duration,views"
                + (",genre" if genre else "")
                + (",stayed,apv" if paired else "")
            ]
            for s in audience45.experiment():
                rows.append(
                    f"id{s['slot']},{s['slot']},{s['target_seconds']},80"
                    + ("," + s["genre"] if genre else "")
                    + (",80,97" if paired else "")
                )
            path.write_text("\n".join(rows))
            data = audience45.learn(self.root, path, window_days=window)
            self.assertEqual(data["experiment_complete"], ok)
            self.assertEqual(data["slots_filled"], 12)
            self.assertEqual(data["slots_validated"], 12 if genre else 0)
            self.assertNotIn("group", data["recommend"])

    def test_cast_expressions(self):
        self.assertEqual(len(video_defaults.OFFICIAL), 10)
        faces = list(expression.ALIASES) + [
            p.stem for p in (expression.ROOT / "generated/faces").glob("*.png")
        ]
        self.assertGreaterEqual(len(faces), 41)
        for name in video_defaults.OFFICIAL:
            for face in faces:
                expression.validate(name, face)

    def test_actual_attribution(self):
        for line, role in [
            ('Rex whispered, "Try again."', "rex"),
            ('"Look," Polly said.', "polly"),
            ('A note said, "Stop."', "hero"),
            ('Miss Hart asked, "Why?"', "miss_hart"),
        ]:
            q = re.search('"[^"]+"', line)
            self.assertEqual(story45.speaker(line, q), role)

    def test_timing(self):
        tm = dict(duration=2, words=["one", "two"], times=[[0, 0.6], [0.7, 1.7]])
        self.assertTrue(story45.valid_timing(tm, 2))
        for times in [[[1, 1.4], [0, 1]], [[0, 1], [1, 4]], [[0, 1], [1, float("nan")]], [[0, 1]]]:
            self.assertFalse(story45.valid_timing(dict(tm, times=times), 2))

    def test_slide_and_pose(self):
        pose = {
            p: [0, 0, 0] for p in ("Head", "Torso", "Left Leg", "Right Leg", "Left Arm", "Right Arm")
        }

        def actor(x):
            return dict(vis=True, yaw=0, squash=1, loc=[x, 0, 0], joints=pose)

        data = dict(
            actors={"hero": "noir"},
            fps=24,
            frames=[dict(actors={"hero": actor(0.15 * i)}) for i in range(10)],
        )
        notes = []
        prior = dict(hero=dict(actor(0), joints=dict(pose, Head=[0, 0, 2])))
        result, _ = motion_review55.observe(data, 0, prior, notes)
        self.assertIn("hero", result["possible_slide"])
        self.assertIn("hero", result["pose_change"])
        for f in data["frames"]:
            f["actors"]["hero"] = actor(0)
        notes = []
        motion_review55.observe(data, 0, {}, notes)
        self.assertEqual(notes, [])

    def test_resume_cap(self):
        R.atomic(
            self.clip / "run55.json",
            dict(
                quality="final", jobs=2, samples=8, dof=-1, music_mood=None, no_caption_highlight=False
            ),
        )
        for arg, expected in [([], 2), (["--jobs", "1"], 1), (["--jobs", "5"], 2)]:
            with (
                patch.object(sys, "argv", ["make_video.py", "resume", str(self.clip), *arg]),
                patch.object(make_video, "_render") as launch,
            ):
                make_video.main()
                args = launch.call_args.args[1]
                self.assertEqual(args[args.index("--jobs") + 1], str(expected))
                self.assertEqual(args[args.index("--dof") + 1], "-1")
        R.atomic(self.clip / "monitor55.json", dict(status="completed"))
        with (
            patch.object(sys, "argv", ["make_video.py", "resume", str(self.clip), "--if-interrupted"]),
            patch.object(make_video, "_render") as launch,
        ):
            make_video.main()
            launch.assert_not_called()

    def test_lock_and_history(self):
        lock = self.root / "lock"
        with R.exclusive(lock):
            with self.assertRaises(RuntimeError):
                R.exclusive(lock)
        with R.exclusive(lock):
            R.record(self.root, dict(key="a"))
        R.failure(
            self.root, self.clip, dict(key="a", jobs=2), dict(status="rendering", retries=["failed"])
        )
        self.assertEqual(R.read(self.root / "failures55.json")[0]["jobs"], 2)
        self.assertEqual(
            R.history(self.root), R.read(self.root / "devices55" / (R.digest("a") + ".json"))
        )

    def test_repair(self):
        out = self.clip / "segs/0"
        out.mkdir(parents=True)
        bake = dict(frames=[{}] * 5, fps=24, effects=[dict(kind="flash", t=0, half=3, peak=0.6)])
        R.atomic(out / "bake.json", bake)
        row = dict(beat=0, frames=5)
        stamp = dict(res="12x24", quality="final", dof=0, samples=6, fps=24)
        w = Mock(peak=12, cfg={})

        def draw(where, args):
            frames = (
                range(1, 6)
                if "--indices55" not in args
                else map(int, args[args.index("--indices55") + 1].split(","))
            )
            for j in frames:
                Image.new("RGB", (12, 24), "blue").save(args[1] / f"{j:04d}.png")

        w.render.side_effect = draw
        with patch.object(D.subprocess, "run", return_value=Mock(returncode=0)) as bake_fn:
            first = D.render_one(w, self.clip, row, stamp, False)
            self.assertEqual(first["reference"]["indices"], [1, 3, 5])
            hashes = R.read(out / "render_stamp.json")["png_sha"]
            good = out / "frames/0001.png"
            before = good.stat().st_mtime_ns
            (out / "frames/0002.png").write_bytes(b"bad")
            Image.new("RGB", (12, 24), "green").save(out / "frames/0003.png")
            w.render.side_effect = RuntimeError("interrupted")
            with self.assertRaises(RuntimeError):
                D.render_one(w, self.clip, row, stamp, False)
            self.assertEqual(good.stat().st_mtime_ns, before)
            w.render.side_effect = draw
            result = D.render_one(w, self.clip, row, stamp, False)
            self.assertEqual(result["repaired_frames"], [2, 3])
            self.assertEqual(good.stat().st_mtime_ns, before)
            self.assertEqual(hashes, R.read(out / "render_stamp.json")["png_sha"])
            self.assertEqual(bake_fn.call_count, 1)
            R.atomic(out / "bake.json", dict(bake, fps=10))
            self.assertFalse(D.verified(out, 5, R.read(out / "render_stamp.json"), True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
