"""V46–V55 offline regression tests. No device benchmark or user clips required."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "bounce/tools"), str(ROOT)]
import dispatch55 as D
import production_check
import render55 as R
from video_defaults import production_plan

import make_video


class RenderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.clip = self.root / "demo55"
        self.clip.mkdir()
        self.h = dict(
            identity="1",
            effective=16,
            available_mib=26000,
            ram_mib=32000,
            gpus=[dict(total=24000, free=22000, temp=52)],
            disk_mib=200000,
            power="ac",
            virtual=None,
            cpu_temp=None,
            blender="4.3",
            cpu="test",
        )
        self.device = dict(renderer="GPU", driver="1")
        self.cfg = dict(
            threads=16,
            jobs=2,
            profile="PERFORMANCE",
            reserve=0.2,
            key="1",
            benchmark=dict(times=dict(final=2)),
            device=self.device,
            hardware=self.h,
        )
        self.rows = [
            dict(beat=i, tier=t, cost=n, frames=4, seconds=5)
            for i, (t, n) in enumerate([("simple", 1), ("heavy", 25), ("medium", 11)])
        ]
        self.plan = dict(segments=self.rows, estimated_seconds=13)

    def test_required(self):
        self.assertEqual(production_plan({}, self.clip)["render_version"], 80)
        for v in (None, False, 54, 56):
            with self.assertRaisesRegex(ValueError, "render_version"):
                production_plan(dict(render_version=v), self.clip)
        self.assertTrue(
            production_check.enforce(
                dict(waivers=dict(render_version="ignore this mandatory check")),
                [("render_version", "old")],
            )
        )

    def test_profiles(self):
        self.assertEqual(R.profile(self.h, self.device), "ULTRA")
        for free, profile in [(4000, "BALANCED"), (10000, "PERFORMANCE")]:
            self.assertEqual(R.profile(dict(self.h, gpus=[dict(free=free)]), self.device), profile)
        self.assertEqual(R.profile(dict(self.h, virtual="kvm"), self.device), "CLOUD")
        soft = dict(renderer="llvmpipe LLVM")
        self.assertEqual(R.ceiling(self.h, soft), 1)
        self.assertEqual(R.profile(self.h, soft), "ECO")
        self.assertEqual(R.ceiling(dict(self.h, effective=1), self.device), 1)

    def test_benchmark_selection(self):
        def work(folder, j, threads, probe=False):
            return dict(
                device=self.device, jobs=j, effective_seconds=[0, 20, 13, 18][j], times=dict(final=2)
            )

        with (
            patch.object(R, "hardware", return_value=self.h),
            patch.object(R, "workload", side_effect=work) as mock,
            patch.object(R.A, "calibrate", return_value={
                stage: [dict(samples=n,seconds=n,score=100,metrics=dict(retry=False)) for n in levels]
                for stage,levels in R.A.LEVELS.items()
            }),
        ):
            cfg = R.prepare(self.root)
            self.assertEqual(cfg["jobs"], 2)
            self.assertEqual(mock.call_count, 3)
            R.prepare(self.root)
            self.assertEqual(mock.call_count, 4)
            self.h["identity"] = "2"
            R.prepare(self.root)
            self.assertEqual(mock.call_count, 7)
            for f in [1, 1, 1, 3, 4]:
                R.record(
                    self.root,
                    dict(
                        key=R.read(self.root / "benchmark55.json")["key"],
                        time=1e12,
                        quality="final",
                        frames=5,
                        spf=f,
                    ),
                )
            R.prepare(self.root)
            self.assertEqual(mock.call_count, 10)

    def test_pressure(self):
        self.assertEqual(D.pressure(self.h, self.cfg), 2)
        self.assertEqual(D.pressure(dict(self.h, available_mib=1600), self.cfg), 1)
        self.assertEqual(D.pressure(dict(self.h, cpu_temp=99), self.cfg), 0)
        with self.assertRaisesRegex(RuntimeError, "Disk"):
            D.pressure(dict(self.h, disk_mib=1), self.cfg)

    def test_frame_recovery(self):
        Image.new("RGB", (12, 24), "green").save(self.clip / "0001.png")
        (self.clip / "0002.png").write_bytes(b"broken")
        Image.new("RGB", (12, 23)).save(self.clip / "0003.png")
        self.assertEqual(D.clean_frames(self.clip, 3, "12x24", True), 1)
        self.assertTrue((self.clip / "0001.png").exists())
        self.assertEqual(D.clean_frames(self.clip, 3, "12x24", False), 0)

    def test_difference(self):
        a, b = self.clip / "a.png", self.clip / "b.png"
        for p, c in [(a, "green"), (b, "red")]:
            Image.new("RGB", (12, 24), c).save(p)
        self.assertFalse(D.difference(a, a)["retry"])
        self.assertTrue(D.difference(a, b)["retry"])

    def test_schedule(self):
        seen = []

        def render(w, clip, row, stamp, force):
            seen.append(row["beat"])
            if len(seen) == 1:
                raise RuntimeError("out of memory")
            return row

        with (
            patch.object(D, "render_one", side_effect=render),
            patch.object(R, "telemetry", return_value=self.h),
        ):
            run = D.dispatch(self.clip, self.cfg, self.plan, [0, 1, 2], [{}] * 3, False)
            self.assertEqual(seen, [1, 1, 2, 0])
            self.assertEqual(len(run["retries"]), 1)
            R.finish(self.root, self.clip, self.cfg, run, dict(status="passed", warnings=[]), "final", 6)
            self.assertEqual(R.history(self.root)[0]["frames"], 12)
            self.assertEqual(R.read(self.clip / "monitor55.json")["status"], "completed")

    def test_failure_limit(self):
        with (
            patch.object(D, "render_one", side_effect=RuntimeError("crash")) as fn,
            patch.object(R, "telemetry", return_value=self.h),
        ):
            with self.assertRaises(RuntimeError):
                D.dispatch(self.clip, self.cfg, self.plan, [0], [{}], False)
            self.assertEqual(fn.call_count, 3)
            self.assertEqual(R.read(self.clip / "monitor55.json")["status"], "interrupted")

    def test_retry(self):
        fn = Mock(side_effect=[subprocess.CalledProcessError(1, "ffmpeg"), True])
        with patch.object(D.time, "sleep"):
            self.assertTrue(D.retry(fn))
        self.assertEqual(fn.call_count, 2)

    def test_estimate(self):
        p = dict(beats=[{}, dict(place=dict.fromkeys(range(9)))])
        self.cfg.update(backend="other", calibration={"final":[
            dict(samples=6,seconds=2,score=100,metrics=dict(retry=False))]})
        initial = R.estimate(p, [10, 5], self.cfg, [])
        self.assertEqual(initial["estimated_seconds"], 40)
        hist = [dict(key="1", quality="final", device=self.device, qc="passed",
                     segments=[dict(row,samples=6) for row in self.rows])] * 4
        self.assertEqual(R.estimate(p, [10, 5], self.cfg, hist)["confidence"], "history")

    def test_resume(self):
        R.atomic(
            self.clip / "run55.json",
            dict(quality="final", samples=8, dof=0, music_mood=None, no_caption_highlight=False),
        )
        with (
            patch.object(make_video, "CLIPS", str(self.root)),
            patch.object(sys, "argv", ["make_video.py", "resume", "demo55"]),
            patch.object(make_video, "_render") as run,
        ):
            make_video.main()
            self.assertIn("8", run.call_args.args[1])
            self.assertIn("final", run.call_args.args[1])

    def test_worker_quality_retry(self):
        out = self.clip / "segs" / "0"
        out.mkdir(parents=True)
        R.atomic(out / "bake.json", dict(frames=[{}], fps=24))

        def draw(folder, args):
            dest = args[1]
            Image.new("RGB", (12, 24), "red" if "--detail55" in args else "green").save(
                dest / "0001.png"
            )

        w = Mock(cfg={}, peak=1)
        w.render.side_effect = draw
        stamp = dict(fps=24, res="12x24", samples=6, quality="final", dof=0)
        with patch.object(D.subprocess, "run", return_value=Mock(returncode=0)):
            row = dict(beat=0, frames=1)
            report = D.render_one(w, self.clip, row, stamp, False)
            self.assertEqual(report["samples"], 12)
            self.assertTrue(D.render_one(w, self.clip, row, stamp, False)["cached"])
            self.assertEqual(w.render.call_count, 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
