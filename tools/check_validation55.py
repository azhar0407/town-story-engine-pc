"""V55.2 failure cases. No network, personal settings, or live episode files."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "bounce/tools"), str(ROOT / "audio_tools")]
import plan_story
import audience45, frame_qc, production_check, render55 as R, story45, validation55, voice55
import world35
from world_catalog import LOCATIONS, WEATHER, OUTFITS, ITEMS
from world_motion import trajectory
from audio_tools import make_voice


class Validation(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.clip = Path(temp.name) / "episode"
        self.audio = self.clip / "audio"
        self.audio.mkdir(parents=True)

    def test_blank_exit(self):
        d = self.clip / "frames"
        d.mkdir()
        for i in range(24):
            Image.new("RGB", (54, 96), "black").save(d / f"{i + 1:04d}.png")
        p = subprocess.run(
            [sys.executable, str(ROOT / "bounce/tools/frame_qc.py"), str(self.clip)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(p.returncode, 1)
        self.assertIn("1 empty-frame problem", p.stdout)
        (d / "0010.png").unlink()
        with self.assertRaises(ValueError):
            frame_qc.require(self.clip)

    def test_between_samples(self):
        d = self.clip / "frames"
        d.mkdir()
        for i in range(1, 8):
            image = Image.new("RGB", (54, 96), "black")
            if i != 4:
                image.paste("white", (0, 0, 27, 96))
            image.save(d / f"{i:04d}.png")
        self.assertEqual(frame_qc.scan(self.clip), [[0.125, 0.125]])
        (d / "0004.png").write_bytes((d / "0001.png").read_bytes())
        frame_qc.require(self.clip, expected=7)

    def test_intervals(self):
        tm = dict(words=["first", "second"], duration=2, times=[[0, 1], [1, 2]])
        self.assertTrue(story45.valid_timing(tm, 2))
        for times in (
            [[0, 1.9], [0, 0.1]],
            [[0, 1], [0.9, 1.8]],
            [[0, 1], [1, 2.01]],
            [[0, 1], [1, 1]],
            [[0, 1], [True, 1.5]],
            [[0, 1], [1, float("nan")]],
        ):
            self.assertFalse(story45.valid_timing(dict(tm, times=times), 2))
            with self.assertRaises(ValueError):
                production_check.compare(dict(tm, times=times), [("first", 0), ("second", 1)])

    def test_missing_alignment(self):
        import narrate

        with patch.object(narrate, "aligner", return_value=lambda audio, words: [None, None]):
            with self.assertRaisesRegex(ValueError, "align every word"):
                voice55.measure([0] * 24000, ["in", "town"])

    def test_take_binding(self):
        script = self.clip / "script.txt"
        script.write_text("In this town.")
        R.atomic(self.clip / "plan.json", dict(beats=[]))
        raw = self.audio / "vo_raw.mp3"
        raw.write_bytes(b"old")
        with self.assertRaises(ValueError):
            voice55.verify(self.clip)

        def fake_edge(text, name, speed, temp):
            self.assertEqual(name, voice55.VOICE)
            path = Path(temp) / "generated.mp3"
            path.write_bytes(b"test bytes")
            return path

        with (
            patch.object(make_voice.settings, "load", return_value={"voice": {}}),
            patch.object(make_voice, "edge", side_effect=fake_edge),
        ):
            make_voice.make(self.clip)
        self.assertEqual(next((self.audio / "takes").glob("*.mp3")).read_bytes(), b"old")
        voice55.verify(self.clip)
        pcm = self.audio / "vo.wav"
        tm = self.clip / "timings.json"
        pcm.write_bytes(b"test pcm")
        tm.write_text("{}")
        R.atomic(voice55.receipt(self.clip), voice55.evidence(self.clip, True))
        voice55.verify(self.clip, True)
        for path in [raw, script, pcm, tm, voice55.receipt(self.clip)]:
            original = path.read_bytes()
            path.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                voice55.verify(self.clip, True)
            path.write_bytes(original)

    def test_preparation_with_mocked_provider(self):
        from regression_fixtures import speech

        script = self.clip / "script.txt"
        script.write_text("In this town I jump.")
        R.atomic(self.clip / "plan.json", dict(beats=[dict(text=script.read_text())]))

        def fake_edge(text, name, speed, temp):
            wav = Path(temp) / "sample.wav"
            speech(wav, text.encode())
            output = Path(temp) / "sample.mp3"
            subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), str(output)], check=True)
            return output

        with (
            patch.object(make_voice.settings, "load", return_value={"voice": {}}),
            patch.object(make_voice, "edge", side_effect=fake_edge),
        ):
            make_voice.make(self.clip)
        cmd = [sys.executable, str(ROOT / "bounce/tools/vo_prep.py"), str(self.clip), str(script), "65"]
        subprocess.run(cmd, check=True)
        voice55.verify(self.clip, True)
        self.assertTrue(story45.valid_timing(R.read(self.clip / "timings.json"), 5))
        script.write_text("In this town I eat.")
        self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)

    def test_zero_missing_views(self):
        csv = self.clip / "stats.csv"
        for views in ("0", "", "100"):
            rows = ["video_id,slot,duration,genre,stayed,apv,views"]
            for slot in audience45.experiment():
                score = 80 if slot["group"] == "A" else 60
                rows.append(
                    f"{slot['slot']},{slot['slot']},{slot['target_seconds']},{slot['genre']},{score},70,{views}"
                )
            csv.write_text("\n".join(rows))
            report = audience45.learn(self.clip, csv, window_days=7)
            self.assertEqual(report["experiment_complete"], views == "100")
            if views == "100":
                self.assertEqual(report["recommend"]["group"], "A")
            else:
                self.assertEqual(report["recommend"], {})
                self.assertEqual(report["excluded_views"], 12)

    def test_receipts(self):
        source = "source"
        path = self.clip / "out.mp4"
        path.write_bytes(b"test")
        qc = dict(status="passed", errors=[], frames=24, width=1080, height=1920, sha256=R.sha(path))
        R.atomic(self.clip / "final_qc.json", qc)
        validation55.Audit(self.clip, "preview", source).complete(qc)
        with self.assertRaises(ValueError):
            validation55.verify_delivery(self.clip, source)
        validation55.Audit(self.clip, "final", source).complete(qc)
        validation55.verify_delivery(self.clip, source)
        with self.assertRaises(ValueError):
            validation55.verify_delivery(self.clip, "changed")
        path.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            validation55.verify_delivery(self.clip, source)
        failed = validation55.Audit(self.clip, "preview", source)
        failed.interrupted()
        self.assertFalse(validation55.approved_preview(self.clip, source))

    def test_duration_sweep(self):
        # Synthetic clocks exercise indexing only. Never persist them as production inputs.
        for seconds in (30, 55, 65, 75, 90, 120, 150):
            beats = [dict(text="I ran.") for i in range(seconds)]
            tm = dict(
                duration=seconds,
                words=["I", "ran."] * seconds,
                times=[[i / 2, (i + 1) / 2] for i in range(2 * seconds)],
            )
            rows = story45.outline(beats, tm)
            self.assertEqual(rows[-1]["end"], seconds)
            self.assertEqual(sum(round(24 * (r["end"] - r["start"])) for r in rows), 24 * seconds)

    def test_world_combinations(self):
        # Planning matrix covering every location/weather pair and rotating clothes.
        for i, loc in enumerate(LOCATIONS):
            beats = [
                dict(
                    text="In this town I smile.",
                    set=loc,
                    weather=w,
                    life=[0, 0],
                    key_beat=True,
                    place={"hero": [0, 0, 0]},
                    do=[],
                    outfit=OUTFITS[(i + j) % len(OUTFITS)],
                    _t0=2 * j,
                    _t1=2 * j + 2,
                )
                for j, w in enumerate(WEATHER)
            ]
            from types import SimpleNamespace

            plan = SimpleNamespace(p=dict(beats=beats, cast={"hero": "noir"}), clip=str(self.clip))
            world35.prepare(plan, plan_story._at)
            self.assertEqual([b["_world"]["weather"] for b in beats], list(WEATHER))
            for b in beats:
                self.assertEqual(b["_world"]["outfits"]["hero"], b["outfit"])
                self.assertEqual(b["_world"]["location"], loc)

    def test_physics_mass_range(self):
        checked = 0
        for name, item in ITEMS.items():
            for op in set(item["interactions"]) & {"throw", "roll", "drop", "flutter", "bounce"}:
                checked += 1
                path = list(
                    trajectory(op, [0, 0, 0, 0, 0], [2, 0, 0], 1, item["mass"], max(item["size"]) / 2)
                )
                self.assertAlmostEqual(path[-1][1], 2, msg=name)
                self.assertTrue(all(p[4] >= 0 for p in path), name)
        self.assertGreaterEqual(checked, 1070)


if __name__ == "__main__":
    unittest.main(verbosity=2)
