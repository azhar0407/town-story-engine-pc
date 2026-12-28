"""V80 regression matrix. Hardware reports are simulated, FFmpeg is real."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "bounce/tools"), str(ROOT)]
import make_video, production_check, segment_cache
from audio_tools import make_voice
from bounce.tools import (
    dispatch55 as D,
    io80,
    production80 as P,
    render55 as R,
    universal80 as U,
    validation55 as V,
    voice55,
)


class Universal(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.h = dict(
            identity="abc",
            power="ac",
            effective=16,
            available_mib=32000,
            ram_mib=64000,
            blender="4.3",
            virtual=None,
            adapters="",
            gpus=[],
            device="desktop",
            disk_mib=7000,
            cpu_temp=None,
        )

    def config(self, renderer, **opts):
        row = dict(device=dict(renderer=renderer), route="native", seconds=1, issues=[])
        with (
            patch.object(R, "hardware", return_value=self.h),
            patch.object(U, "probe", return_value=(row, {})),
        ):
            return U.profile(self.folder, **opts)

    def test_matrix(self):
        for name, tier in [
            ("Intel Iris Xe", "INTEGRATED"),
            ("Apple M3", "INTEGRATED"),
            ("Radeon Graphics", "INTEGRATED"),
            ("NVIDIA GTX 1050", "ENTRY"),
            ("RTX 3060", "MID"),
            ("RTX 4080", "HIGH"),
            ("RTX 4090", "WORKSTATION"),
            ("llvmpipe", "QUICK"),
        ]:
            with self.subTest(name=name):
                self.assertEqual(self.config(name)["profile"], tier)
        self.h.update(
            virtual="cloud", gpus=[dict(name="NVIDIA A10", total=24000, free=22000)]
        )
        cfg = self.config("NVIDIA A10")
        self.assertEqual((cfg["host"], cfg["jobs"], cfg["final"]), ("virtual", 6, 12))
        self.assertEqual(self.config("llvmpipe")["profile"], "QUICK")
        self.h.update(power="battery", os="Windows")
        self.assertEqual(self.config("Intel Iris Xe")["final"], 1)
        self.assertEqual(self.config("NVIDIA A10")["jobs"], 1)
        self.h.update(power="ac", available_mib=2400)
        self.assertEqual(self.config("NVIDIA A10")["profile"], "LOW")

    def test_sampling_and_vm(self):
        plan = dict(beats=[dict(), dict(key_beat=True)])
        for stage in ("preview", "final"):
            cfg = self.config("llvmpipe")
            result = R.estimate(plan, [5, 10], cfg, [], stage)
            self.assertEqual(
                (result["render_quality"], result["jobs"], result["fps"]),
                ("preview", 2, 24),
            )
            self.assertEqual([x["planned_samples"] for x in result["segments"]], [1, 1])
        cfg = self.config("RTX 4090")
        rows = R.estimate(plan, [5, 10], cfg, [])["segments"]
        self.assertGreater(rows[1]["planned_samples"], rows[0]["planned_samples"])
        self.h["effective"] = 1
        self.assertEqual(self.config("llvmpipe")["jobs"], 1)

    def test_history(self):
        cfg = self.config("RTX 4090")
        for n, s in [(1, 3), (2, 2)]:
            R.record(
                self.folder,
                dict(
                    key=cfg["key"],
                    quality="final",
                    qc="passed",
                    segments=[],
                    jobs=n,
                    spf=s,
                    time=1,
                ),
            )
        self.assertEqual(self.config("RTX 4090")["jobs"], 2)
        R.atomic(self.folder / "failures55.json", [dict(key=cfg["key"], time=2**32)])
        self.assertEqual(self.config("RTX 4090")["jobs"], 1)
        self.h.update(identity="other")
        self.assertNotEqual(self.config("RTX 4090")["key"], cfg["key"])
        self.assertEqual(self.config("RTX 4090")["observations"], 0)

    def test_recovery(self):
        data = dict(device=dict(renderer="llvmpipe"), times=dict(simple=1))
        with (
            patch.object(
                U,
                "environments",
                return_value=[("native", {}), ("mesa", {"LIBGL_ALWAYS_SOFTWARE": "1"})],
            ),
            patch.object(
                R,
                "workload",
                side_effect=[
                    RuntimeError("driver"),
                    data,
                    RuntimeError(),
                    RuntimeError(),
                    RuntimeError(),
                ],
            ) as probe,
        ):
            row, env = U.probe(self.folder, self.h)
            self.assertEqual(row["route"], "mesa")
            self.assertEqual(env["LIBGL_ALWAYS_SOFTWARE"], "1")
            U.probe(self.folder, self.h, reuse=True)
            self.assertEqual(probe.call_count, 2)
            self.assertTrue(U.probe(self.folder, self.h)[0]["conservative"])
            with self.assertRaises(U.RendererFailure):
                U.probe(self.folder, self.h, skip=["native"])
        with (
            patch.object(U, "environments", return_value=[]),
            patch.object(R, "assets", return_value="rig"),
        ):
            R.atomic(
                self.folder / "cycles80.json",
                dict(key=U.device_key(self.h), assets="rig", passed=True),
            )
            self.assertEqual(U.probe(self.folder, self.h)[0]["route"], "cycles")
            self.h["identity"] = "new"
            with self.assertRaises(U.RendererFailure):
                U.probe(self.folder, self.h)

    def test_pressure_and_storage(self):
        cfg = self.config("llvmpipe")
        self.assertEqual(D.pressure(dict(self.h, battery=True), cfg), 1)
        self.assertEqual(D.pressure(dict(self.h, cpu_temp=93), cfg), 0)
        with self.assertRaises(RuntimeError):
            D.pressure(dict(self.h, disk_mib=10), cfg)
        for name in ("out.mp4", ".encode80-old.tmp.mp4"):
            (self.folder / name).touch()
        io80.reclaim(self.folder)
        self.assertFalse((self.folder / ".encode80-old.tmp.mp4").exists())
        self.assertTrue((self.folder / "out.mp4").is_file())
        self.assertTrue(io80.storage(self.folder, 10**12, True)["warning"])

    def test_encoder(self):
        self.assertEqual(
            [
                k
                for k, _ in io80.candidates(
                    dict(os="Darwin", adapters="NVIDIA Intel AMD")
                )
            ],
            ["h264_videotoolbox", "h264_nvenc", "h264_qsv", "h264_amf", "libx264"],
        )
        out = self.folder / "out.mp4"
        Image.new("RGB", (64, 64), "red").save(self.folder / "0001.png")
        with patch.object(
            io80, "candidates", return_value=[("missing_encoder", []), ("libx264", [])]
        ):
            result = io80.encode(self.folder, out, 24, self.h)
        self.assertEqual(result, dict(encoder="libx264", failed=["missing_encoder"]))
        saved = out.read_bytes()
        (self.folder / "0001.png").write_bytes(b"broken")
        with self.assertRaises(RuntimeError):
            io80.encode(self.folder, out, 24, {}, True)
        self.assertEqual(saved, out.read_bytes())

    def test_cli(self):
        for stage, res in [
            ("preview", "540x960"),
            ("final", "1080x1920"),
            ("resume", "1080x1920"),
        ]:
            R.atomic(
                self.folder / "run55.json",
                dict(
                    mode="auto",
                    adaptive=False,
                    quality="final",
                    jobs=1,
                    requested_jobs=4,
                    samples=1,
                    dof=0,
                    music_mood=None,
                    no_caption_highlight=False,
                ),
            )
            with (
                patch.object(make_video, "_render") as run,
                patch.object(sys, "argv", ["make_video.py", stage, str(self.folder)]),
            ):
                make_video.main()
                args = run.call_args.args[1]
                self.assertIn("auto", args)
                self.assertIn(res, args)
                self.assertNotIn("--samples", args)
                if stage == "resume":
                    self.assertIn("4", args)

    def test_portable(self):
        def key(mount, content):
            p = self.folder / mount / "episode" / "story.py"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content)
            return segment_cache.fingerprint({}, [[]], 0, [p])

        self.assertEqual(key("one", "hi"), key("two", "hi"))
        self.assertNotEqual(key("one", "hi"), key("two", "bye"))

    def test_qc(self):
        audit = V.Audit(self.folder, "final", "s")
        audit.mark("storage", dict(warning=True))
        audit.finish("blocked", reason="voice")
        levels = R.read(audit.path)["qc_levels"]
        self.assertEqual(levels["critical"], ["voice"])
        self.assertTrue(levels["warning"])

    def test_voice(self):
        R.atomic(self.folder / "plan.json", {})
        (self.folder / "script.txt").write_text("Words.")

        def write(*args):
            dest = Path(args[-1]) / "vo_raw.mp3"
            dest.write_bytes(b"fixture")
            return dest

        with (
            patch.object(
                make_voice,
                "edge",
                side_effect=[TimeoutError(), write("x", self.folder)],
            ),
            patch("time.sleep"),
        ):
            make_voice.make(self.folder)
        voice55.verify(self.folder)
        with (
            patch.object(make_voice, "edge", side_effect=TimeoutError()) as edge,
            patch("time.sleep"),
        ):
            with self.assertRaises(RuntimeError):
                make_voice.make(self.folder)
            self.assertEqual(edge.call_count, 3)
        voice55.verify(self.folder)

    def test_produce(self):
        clip = self.folder / "ep"
        calls = []

        def stage(cmd, **kw):
            calls.append(cmd[2])
            if cmd[2] == "new":
                R.atomic(clip / "plan.json", dict(beats=[{}]))
                (self.folder / "upload-packages").mkdir()
                (self.folder / "upload-packages/ep-upload-package.md").touch()
            elif cmd[2] == "check":
                R.atomic(
                    clip / "check55.json",
                    dict(source="s", revision=R.REVISION, problems=0),
                )
            elif cmd[2] == "preview":
                R.atomic(
                    clip / "preview55.json",
                    dict(
                        source="s",
                        revision=R.REVISION,
                        status="passed",
                        frames=1,
                        blank_frames=0,
                        sha256="p",
                    ),
                )

        with (
            patch.object(P, "dependencies"),
            patch.object(P, "ROOT", self.folder),
            patch.object(make_video, "CLIPS", str(self.folder)),
            patch.object(sys, "argv", ["make_video.py", "produce", "ep"]),
            patch.object(P.subprocess, "run", side_effect=stage),
            patch.object(R, "hardware"),
            patch.object(production_check, "fingerprint", return_value="s"),
            patch.object(voice55, "verify", side_effect=[ValueError(), None, None]),
            patch.object(
                V,
                "verify_delivery",
                side_effect=[
                    ValueError(),
                    ValueError(),
                    dict(sha256="ok"),
                    dict(sha256="ok"),
                    dict(sha256="ok"),
                ],
            ),
        ):
            make_video.main()
            self.assertEqual(calls, ["new", "voice", "story", "check", "preview"])
            self.assertEqual(R.read(clip / "production80.json")["stage"], "inspection")
            R.atomic(clip / "inspection.json", dict(source="s", beats=["checked"]))
            make_video.main()
            self.assertEqual(calls[5:], ["story", "final", "audit"])
            make_video.main()
            self.assertEqual(calls[8:], ["story", "audit"])


if __name__ == "__main__":
    unittest.main()
