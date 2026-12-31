"""Deterministic, offline V161–190 checks. Use only synthetic measurements."""

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "bounce/tools")]
import plan_story
import production_check
import audience45 as audience
import shorts190 as short
import story45
import studio110
import screen190
import numpy as np


class Retention(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.clip = self.root / "episode"
        self.clip.mkdir()
        self.table = self.root / "overview.csv"
        self.curve = self.root / "points.csv"
        self.archive = self.root / "production_history" / "performance190.json"
        self.table.write_text(
            "Video,Duration,Views,Engaged views,Stayed to watch (%),Average percentage viewed (%)\nx,40,200,90,63,108\n"
        )

    def test_axes(self):
        for axis, x in [
            ("elapsedVideoTimeRatio", "0.25"),
            ("position (%)", "25"),
            ("seconds", "10"),
            ("elapsed ratio", "25%"),
        ]:
            self.curve.write_text(f"{axis},audienceWatchRatio\n0,1.48\n{x},1.05\n")
            audience.learn(self.root, self.table, self.curve, window_days=1)
            row = json.loads(self.archive.read_text())["windows"]["1"]["x"]
            self.assertEqual(row["retention"], [[0, 148], [10, 105]])
            self.assertFalse(row["largest_drops"])
            self.assertEqual((row["swiped"], row["apv"]), (37, 108))
            self.assertNotIn("avd", row)
        self.curve.write_text("elapsed ratio,retention\n2,75\n")
        with self.assertRaises(ValueError):
            audience.learn(self.root, self.table, self.curve)

    def test_curve(self):
        self.curve.write_text(
            "Seconds,Audience retention (%)\n0,140\n1,97\n2,74\n3,80\n"
        )
        audience.learn(self.root, self.table, self.curve)
        audience.learn(self.root, self.table)
        record = json.loads(self.archive.read_text())["windows"]["unknown"]["x"][
            "curve190"
        ]
        self.assertEqual([r["loss"] for r in record["risks"]], [23])
        self.assertEqual(record["spikes"][0]["delta"], 6)

    def test_cohorts(self):
        def learn(days, count):
            data = "Video,Duration,Views,Engaged views,Swiped away,APV,Trial\n"
            for i in range(6):
                data += f"{i},{40 if i < 3 else 60},{1300 if i % 3 else 900},{count},32,{80 if i < 3 else 92},{'a' if i < 3 else 'b'}\n"
            self.table.write_text(data)
            return audience.learn(self.root, self.table, window_days=days)[
                "performance190"
            ]

        self.assertFalse(learn(None, 100)["recommend"])
        self.assertFalse(learn(1, 13)["recommend"])
        self.assertEqual(learn(1, 100)["source_days"], 1)
        self.assertEqual(
            short.profile(
                True, "auto", None, None, "auto", audience.snapshot(self.clip)
            ),
            ("adaptive", 58),
        )
        self.assertEqual(learn(7, 100)["source_days"], 7)
        w = learn(7, 100)["windows"]
        self.assertEqual(w["7"]["videos"], 6)
        self.assertTrue(w["7"]["trials"]["a"]["view_goal"])
        self.assertIsNone(w["7"]["trials"]["b"]["view_goal"])
        self.assertIsNone(w["1"]["trials"]["a"]["view_goal"])
        self.assertEqual(
            audience.snapshot(self.clip)["audience"]["performance190"]["source_days"], 1
        )

    def test_matched_baseline(self):
        self.table.write_text(
            "video_id,views,engaged,trial\na,10,8,\nb,40,32,\nc,30,25,\nd,200,100,trial1\n"
        )
        audience.learn(self.root, self.table, window_days=1)
        audience.learn(self.root, self.table)
        data = json.loads(self.archive.read_text())["windows"]
        self.assertEqual(data["1"]["d"]["views_vs_reference"], 170)
        self.assertIsNone(data["unknown"]["d"]["views_vs_reference"])

    def test_auto(self):
        self.assertEqual(
            short.profile(True, "auto", None, None, "auto", {}), ("short", 40)
        )
        for gen, genre, slot, target in [
            (False, "auto", None, None),
            (True, "auto", 1, None),
            (True, "auto", None, 71),
            (True, "drama", None, None),
        ]:
            self.assertEqual(
                short.profile(gen, genre, slot, target, "auto", {}),
                ("standard", target),
            )
        self.assertTrue(
            all(t["mobile"] for t in short.titles("In this town, I smiled 😁", {}))
        )
        self.assertIn(
            story45.describe(self.clip, target=40, short=True)["selected"]["card"],
            short.STORIES,
        )

    def test_cards(self):
        for card in short.cards():
            key = card["card"]
            with self.subTest(card=key):
                parts = ["In this town, " + card["parts"][0], *card["parts"][1:]]
                meta = dict(card, sections=parts, target=40)
                beats = story45.stage(meta)
                studio110.stage(beats)
                plan = dict(beats=beats, story=meta, shorts_profile="short")
                words = " ".join(parts).split()
                self.assertEqual(list(production_check.defects(plan)), [])
                self.assertTrue(90 <= len(words) <= 110, len(words))
                tm = dict(
                    words=words,
                    times=[[i * 0.39, i * 0.39 + 0.36] for i in range(len(words))],
                    duration=len(words) * 0.39,
                )
                for name, obj in [("plan", plan), ("timings", tm)]:
                    (self.clip / (name + ".json")).write_text(json.dumps(obj))
                r = story45.analysis(self.clip, plan, tm)["retention190"]
                self.assertTrue(all(t["mobile"] for t in r["candidates"]))
                self.assertTrue(any(b.get("payoff190") for b in beats))
                self.assertLess(r["payoff_start"], 30)
                self.assertLessEqual(r["rule_sentence_end"], 2)
                fps, _, _, build = plan_story.load(self.clip)
                frame = build(0).bake(fps)["frames"][0]
                initial = frame["actors"]["hero"]
                self.assertEqual(frame["focus110"]["opening"], short.STORIES[key][4])
                self.assertEqual(initial["form110"], short.STORIES[key][4])
                import visual_review

                self.assertTrue(
                    visual_review.readable("hero", dict(visual_review.heads(frame)))
                )
                for i, b in enumerate(beats[1:], 1):
                    if b.get("events110") or b.get("do"):
                        build(i).bake(fps)

    def test_loop(self):
        frame = np.zeros((256, 144, 3), np.uint8)
        samples = np.zeros(3600, dtype="<f4")
        samples[0] = 0.5
        with patch.object(screen190.subprocess, "run") as proc:
            proc.return_value.stdout = samples.tobytes()
            proc.return_value.returncode = 0
            result = screen190.check("video", [frame], 255 - frame, 24, {})
        self.assertEqual(result["visual_mae"], 255)
        self.assertEqual(result["audio"]["boundary_step"], 0.5)
        self.assertEqual(len(result["review"]), 3)


if __name__ == "__main__":
    unittest.main()
