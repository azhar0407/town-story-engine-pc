"""V56–V65 regression suite. Real PNG comparisons, isolated machine profiles."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bounce/tools"))
import adaptive65 as A
import dispatch55 as D
import render55 as R
import video_defaults as V


class Adaptive(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.device = dict(renderer="llvmpipe")
        self.cfg = dict(
            key="x",
            device=self.device,
            jobs=1,
            backend="cpu",
            threads=2,
            reserve=0.32,
            calibration={
                stage: [
                    dict(samples=n, seconds=i + 1, score=q, metrics=dict(retry=False))
                    for i, (n, q) in enumerate(zip(levels, scores))
                ]
                for stage, levels, scores in [
                    ("preview", A.LEVELS["preview"], (90, 93, 96, 100)),
                    ("final", A.LEVELS["final"], (97, 98, 99, 100)),
                ]
            },
        )
        self.plan = dict(
            beats=[
                dict(set="park"),
                dict(place=dict.fromkeys("abcd")),
                dict(place=dict.fromkeys("abcdefgh")),
            ]
        )

    def plan_for(self, records=(), **opts):
        return R.estimate(self.plan, [10, 10, 10], self.cfg, records, **opts)

    def samples(self, **opts):
        return [s["planned_samples"] for s in self.plan_for(**opts)["segments"]]

    def history(self, **kw):
        entry = dict(
            quality="final",
            qc="passed",
            device=self.device,
            key="x",
            segments=[
                dict(
                    tier="simple",
                    location="park",
                    samples=12,
                    planned_samples=6,
                    frames=10,
                    seconds=31,
                )
            ],
        )
        entry.update(kw)
        return [entry]

    def test_upgrade(self):
        self.assertEqual(R.VERSIONS, list(range(46, 81)))
        self.assertEqual(
            V.production_plan(dict(render_version=55), self.root)["render_version"], 80
        )
        self.assertEqual(V.production_plan({}, self.root)["render_version"], 80)

    def test_measure_pixels(self):
        for stage, levels in A.LEVELS.items():
            R.atomic(
                self.root / f"{stage}.json",
                dict(device=self.device, times={stage: {str(n): n for n in levels}}),
            )
            for n in levels:
                im = Image.new("RGB", (40, 80), "black")
                ImageDraw.Draw(im).rectangle(
                    (0, 0, 20, 80), fill="white" if n > levels[0] else "red"
                )
                im.save(self.root / f"{stage}-{n}.png")
        with patch.dict(A.SIZES, preview=(40, 80), final=(40, 80)):
            data = A.evaluate(self.root, self.device, R.read)
            self.assertEqual(data["final"][-1]["score"], 100)
            self.assertLess(data["final"][0]["score"], 97)
            self.assertTrue(data["preview"][0]["metrics"]["retry"])
            with self.assertRaises(RuntimeError):
                A.evaluate(self.root, {}, R.read)
            Image.new("RGB", (40, 80)).save(self.root / "preview-1.png")
            with self.assertRaises(ValueError):
                A.evaluate(self.root, self.device, R.read)

    def test_cache(self):
        with (
            patch.object(R, "benchmark_scene", return_value="bake"),
            patch.object(R.settings, "blender_exe", return_value="blender"),
            patch.object(A.subprocess, "run") as run,
            patch.object(A, "evaluate", return_value=self.cfg["calibration"]),
        ):
            run.return_value.returncode = 0
            for epoch, force, count in [
                (1, False, 2),
                (1, False, 2),
                (2, False, 4),
                (2, True, 6),
            ]:
                A.calibrate(R, self.root, self.cfg, epoch, force)
                self.assertEqual(run.call_count, count)
            self.assertEqual(
                [x.args[0][-1] for x in run.call_args_list[:2]], ["preview", "final"]
            )
            path = self.root / "samples65.json"
            R.atomic(path, dict(R.read(path), data={}))
            A.calibrate(R, self.root, self.cfg, 2, False)
            self.assertEqual(run.call_count, 8)
            run.return_value.returncode = 1
            run.return_value.stdout = run.return_value.stderr = b"failed"
            with self.assertRaises(RuntimeError):
                A.calibrate(R, self.root, self.cfg, 3, False)

    def test_cpu(self):
        h = dict(effective=8, available_mib=18000, power="ac", gpus=[])
        self.assertEqual(
            A.kind(self.device["renderer"], R.software(self.device)), "cpu"
        )
        self.assertEqual(R.ceiling(h, self.device), 1)
        self.assertEqual(A.limits(h, "cpu")[:2], (1, 7))
        self.assertEqual(A.environment("cpu", 7)["LP_NUM_THREADS"], "7")
        self.assertEqual(A.limits(dict(h, effective=1), "cpu")[1], 1)

    def test_shared(self):
        for name in (
            "Intel(R) UHD Graphics 620",
            "Intel Iris Xe Graphics",
            "Apple M3",
            "AMD Radeon 780M Graphics",
        ):
            self.assertEqual(A.kind(name, False), "integrated")
        self.assertEqual(A.kind("Intel Arc A770", False), "other")
        h = dict(effective=8, available_mib=7800, power="ac", gpus=[])
        self.assertEqual(R.ceiling(h, dict(renderer="Apple M1")), 1)
        self.assertEqual(A.limits(dict(h, available_mib=24000), "integrated")[0], 2)

    def test_per_scene(self):
        self.assertEqual(self.samples(), [6, 8, 12])
        self.assertEqual(self.samples(stage="preview"), [1, 2, 4])
        self.assertEqual(self.samples(minimum=9), [12, 12, 12])
        self.assertEqual(self.samples(minimum=20), [20] * 3)
        self.cfg["calibration"]["final"][2]["seconds"] = 0.1
        self.assertEqual(self.samples(), [12] * 3)
        self.cfg["calibration"]["final"][2]["metrics"]["retry"] = True
        self.assertEqual(self.samples(), [6, 8, 16])

    def test_time(self):
        self.assertEqual(self.samples(budget=1), self.samples())
        self.assertTrue(self.plan_for(budget=1)["over_budget"])
        self.assertEqual(self.samples(budget=120), [6, 8, 16])
        self.assertEqual(self.samples(budget=180), [16] * 3)
        self.assertFalse(self.plan_for(stage="preview", budget=1)["over_budget"])
        for b in (0, -1, True, float("nan"), float("inf"), "10"):
            with self.assertRaises(ValueError):
                self.plan_for(budget=b)

    def test_cpu_estimate_anchor(self):
        self.cfg["benchmark"] = dict(times=dict(final=13))
        self.assertEqual(self.plan_for()["segments"][0]["seconds"], 130)
        self.assertEqual(self.plan_for(stage="preview")["segments"][0]["seconds"], 90)
        self.cfg["backend"] = "integrated"
        self.assertEqual(self.plan_for()["segments"][0]["seconds"], 10)

    def test_budget_survives_resume(self):
        import make_video

        folder = self.root / "sample"
        R.atomic(
            folder / "run55.json",
            dict(
                quality="final",
                jobs=1,
                samples=6,
                dof=0,
                music_mood=None,
                no_caption_highlight=False,
                budget=600,
            ),
        )
        for args, expected in [
            (["resume", "sample"], 600),
            (["resume", "sample", "--budget-seconds", "900"], 900),
            (["final", "sample", "--budget-seconds", "300"], 300),
        ]:
            with (
                patch.object(make_video, "CLIPS", str(self.root)),
                patch.object(sys, "argv", ["make_video.py", *args]),
                patch.object(make_video, "_render") as call,
            ):
                make_video.main()
                extra = call.call_args.args[1]
                self.assertEqual(
                    float(extra[extra.index("--budget-seconds") + 1]), expected
                )

    def test_resources(self):
        h = dict(cpu_temp=50, ram_mib=8192, available_mib=3700, disk_mib=10000, gpus=[])
        cfg = dict(self.cfg, backend="integrated", jobs=2)
        self.assertEqual(D.pressure(h, cfg), 1)
        self.assertEqual(D.pressure(dict(h, available_mib=6000), cfg), 2)
        self.assertEqual(D.pressure(dict(h, available_mib=800), cfg), 0)
        self.assertEqual(D.pressure(dict(h, available_mib=6000, cpu_temp=88), cfg), 1)
        self.assertEqual(
            D.pressure(
                dict(h, available_mib=6000, gpus=[dict(temp=40, usage=98, free=None)]),
                cfg,
            ),
            1,
        )

    def test_learning(self):
        self.assertEqual(self.samples(records=self.history())[0], 8)
        for kw in [
            dict(device={}),
            dict(key="z"),
            dict(quality="preview"),
            dict(qc="failed"),
            dict(retries=[1]),
        ]:
            self.assertEqual(self.samples(records=self.history(**kw))[0], 6)
        hist = self.history()
        s = hist[0]["segments"][0]
        for field in ("cached", "repaired_frames"):
            s[field] = True
            self.assertEqual(self.samples(records=hist)[0], 6)
            s.pop(field)
        s.update(samples=6, seconds=8)
        self.assertEqual(self.plan_for(records=hist)["segments"][0]["seconds"], 8)


if __name__ == "__main__":
    unittest.main(verbosity=2)
