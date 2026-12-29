"""Original, offline staging fixtures. The artificial clock never enters a production."""

from pathlib import Path
import json
import math
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "bounce/tools"), str(ROOT)]
import plan_story
import studio110 as studio
import output110
import review110
from PIL import Image


def beat(text, **props):
    return dict(
        text=text,
        set="baseplate",
        key_beat=True,
        place=dict(hero=[0, 0, 0], polly=[3.5, 0, 0]),
        do=[],
        life=[0, 0],
        **props,
    )


class Studio(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.clip = Path(tmp.name)

    def load(self, beats, clock=True, **fields):
        words = " ".join(b["text"] for b in beats).split()
        (self.clip / "plan.json").write_text(json.dumps(dict(beats=beats, **fields)))
        if clock:
            if clock == "stale":
                words[0] = "stale"
            (self.clip / "timings.json").write_text(
                json.dumps(
                    dict(
                        words=words,
                        times=[[i * 0.25, i * 0.25 + 0.22] for i in range(len(words))],
                        duration=len(words) * 0.25,
                    )
                )
            )
        return plan_story.load(self.clip)

    def test_clocks(self):
        b = beat("In this town I drew a key that changed everything.")
        for delivery, hz in (
            ("standard", 24),
            ("fluid", 30),
            ("smooth", 60),
            ("ultra", 60),
        ):
            fps, _, _, build = self.load([b], delivery=delivery)
            self.assertEqual(fps, hz)
            data = build(0).bake(fps)
            frames = data["frames"]
            first = next(
                i for i, f in enumerate(frames) if "drawing" in f.get("items110", {})
            )
            self.assertLessEqual(abs(first / fps - 1), 1 / fps)
            self.assertIn("drawing.key", frames[-1]["items110"])
            self.assertNotIn("drawing.key", frames[first]["items110"])
            evidence = data["performance"]["studio110"]["evidence"][0]
            self.assertTrue(evidence["samples"][1]["visible"])
            self.assertEqual(len(build.studio_report["opening"]), 3)
            self.assertGreater(
                len(
                    {
                        str(f["items110"]["drawing"]["tool"])
                        for f in frames
                        if f.get("items110", {}).get("drawing", {}).get("tool")
                    }
                ),
                4,
            )

    def test_no_guessed_clock(self):
        b = beat("In this town I drew a key that escaped.")
        for clock in (False, "stale"):
            _, _, _, build = self.load([b], clock=clock)
            self.assertFalse(build.studio_report["aligned"])
            self.assertFalse(build.studio_report["beats"][0]["events"])

    def test_handoff_resume(self):
        events = [
            dict(id="message", op=k, at=f"w{3 * i}", who="hero")
            for i, k in enumerate(("write", "strike", "take", "pass"))
        ]
        events[0]["text"] = "LOOK UP"
        events[-1]["to"] = "polly"
        a = beat(
            "In this town I wrote a note and gave it to Polly right away.",
            events110=events,
        )
        b = beat("Polly kept the secret until the bell rang.")
        fps, _, _, build = self.load([a, b])

        def resume():
            return build(1).bake(fps)["frames"][0]["items110"]["message"]

        prior = resume()
        first = build(0).bake(fps)
        self.assertEqual(resume(), prior)
        self.assertEqual(prior["owner"], "polly")
        self.assertTrue(prior["strike"])
        self.assertEqual(prior["text"], "LOOK UP")
        self.assertEqual(first["frames"][-1]["items110"]["message"]["owner"], "polly")
        self.assertFalse(any(len(f.get("items110", {})) > 1 for f in first["frames"]))

    def test_environment(self):
        events = [
            dict(op="wind", strength=-0.9, at="w0"),
            dict(op="transform", who="hero", form="tail", aim=[2, -3, 1], at="w1"),
            dict(op="follow", animal="dog", who="hero", at="w2"),
        ]
        rules = {
            "tint": {
                "trigger": "bell",
                "except": "twice",
                "limit": 1,
                "effects": [dict(op="palette", color="blue")],
            }
        }
        b = beat(
            'In this town the bell twice meant "bell" but bell rang again bell.',
            events110=events,
        )
        fps, _, _, build = self.load([b], rules110=rules)
        self.assertEqual(build.studio_report["rules_used"], {"tint": 1})
        self.assertEqual(build.studio_report["beats"][0]["events"][-1]["at"], "w9")
        f = build(0).bake(fps)["frames"][-1]
        self.assertEqual(f["weather110"], dict(wind=-0.9, palette="blue"))
        self.assertEqual(f["pet110"]["animal"], "dog")
        chain = f["actors"]["hero"]["chain110"]
        self.assertEqual(len(chain), 13)
        for a, b in zip(chain, chain[1:]):
            self.assertAlmostEqual(math.dist(a, b), 0.29)

    def test_simultaneous(self):
        import choreography110
        from unittest.mock import patch

        events = [
            dict(at="w1", op="transform", who=who, duration=0.5, t=0.25)
            for who in ("hero", "polly")
        ]
        frames = [
            dict(
                cam={"target": [0, 0, 0]},
                actors={
                    "hero": dict(loc=[0, 0, 0], vis=True),
                    "polly": dict(loc=[10, 0, 0], vis=True),
                },
                focus110=dict(pos=[0, 0, 0]),
            )
            for _ in range(24)
        ]
        cfg = dict(events=events, notes=[])
        with (
            patch.object(choreography110, "world", side_effect=lambda a, p: a["loc"]),
            patch.object(
                choreography110.shots,
                "project",
                side_effect=lambda cam, p: (0.5 + p[0], 0.5, 1),
            ),
        ):
            choreography110.review(frames, cfg, 24)
        self.assertEqual(
            [r["samples"][1]["visible"] for r in cfg["evidence"]], [True, False]
        )

    def test_probe_timeout(self):
        from unittest.mock import patch
        import subprocess
        import universal80

        row = dict(device=dict(renderer="GPU"), times=dict(simple=1))
        with (
            patch.object(universal80, "device_key", return_value="local"),
            patch.object(universal80, "environments", return_value=[("native", {})]),
            patch.object(
                universal80.R,
                "workload",
                side_effect=[subprocess.TimeoutExpired("blender", 15), row],
            ) as probe,
        ):
            chosen, _ = universal80.probe(self.clip, dict(effective=4))
        self.assertEqual(probe.call_args.args[3], "simple")
        self.assertEqual(chosen["samples110"], {"simple": 1})
        self.assertTrue(chosen["issues"])

    def test_language(self):
        for line in (
            "I never drew a key.",
            'I said "I drew a key."',
            "I almost drew a key.",
        ):
            self.assertFalse(studio.infer(beat(line)))
        self.assertEqual(
            studio.infer(beat("I tried to open the door."))[0]["op"], "attempt"
        )
        self.assertEqual(
            studio.duration(dict(parts=["but then instead " + "new " * 300]), 65), 109
        )
        self.assertEqual(studio.duration(dict(parts=["new " * 300]), 65), 65)

    def test_validation(self):
        for e in (
            dict(op="take", id=""),
            dict(op="pass", id="note", to="polly"),
            dict(op="transform", form="unknown"),
            dict(op="wind", strength=2),
        ):
            with self.assertRaises(ValueError):
                self.load(
                    [
                        beat(
                            "In this town I wore a badge.",
                            events110=[dict(e, at="w0", who="hero")],
                        )
                    ]
                )

    def test_crate(self):
        s = dict(items={})

        def run(op, **opts):
            studio.change(s, dict(op=op, id="vault", **opts))

        run("open", contains="key")
        run("damage")
        run("close")
        self.assertTrue(s["items"]["vault"]["damaged"])
        self.assertFalse(s["items"]["vault.inside"]["visible"])
        run("open")
        self.assertTrue(s["items"]["vault.inside"]["visible"])
        with self.assertRaises(ValueError):
            run("write", text="bad")

    def test_profile(self):
        cfg = dict(
            profile="WORKSTATION",
            backend="cpu",
            hardware=dict(available_mib=24000, disk_mib=120000),
        )
        self.assertEqual(output110.choose(cfg, 65, "ultra")["delivery"], "standard")
        cfg.update(backend="gpu")
        self.assertEqual(output110.choose(cfg, 65)["delivery"], "fluid")
        cfg["observations"] = 5
        self.assertEqual(output110.choose(cfg, 65)["delivery"], "smooth")
        self.assertEqual(output110.choose(cfg, 65, "ultra")["delivery"], "ultra")
        cfg["samples110"] = dict(action=0.6, crowd=3, closeup=0.4)
        self.assertEqual(output110.choose(cfg, 65)["delivery"], "fluid")
        cfg["samples110"] = {}
        self.assertEqual(output110.choose(cfg, 65)["delivery"], "standard")
        cfg["hardware"]["power"] = "battery"
        self.assertEqual(output110.choose(cfg, 65)["delivery"], "standard")
        plan = output110.estimate(
            dict(
                segments=[dict(frames=60, seconds=9)],
                estimated_seconds=9,
                budget_seconds=10,
            ),
            dict(delivery="ultra"),
            "final",
        )
        self.assertEqual(
            (
                plan["estimated_seconds"],
                plan["estimated_disk_mib"],
                plan["over_budget"],
            ),
            (16, 540, True),
        )

    def test_review(self):
        img = Image.linear_gradient("L").rotate(90)
        feature = dict(image=review110.signature(img), role="hook", beat=0)
        nearest = review110.compare(
            feature, [dict(feature, clip=str(i)) for i in range(5)]
        )
        self.assertEqual(len(nearest), 3)
        self.assertEqual(nearest[0]["score"], 100)
        rows = [
            dict(
                beat=1,
                role="hook",
                start=1,
                end=3,
                events=[dict(op="write", time=2)],
                cuts=[dict(at=0, style="push")],
            )
        ]
        (self.clip / "review110.json").write_text(json.dumps(dict(beats=rows)))
        linked = review110.link(self.clip, 1.5, 2.5)
        sample = dict(
            clip="pilot", views=5, largest_drops=[dict(direction=linked, drop_points=2)]
        )
        report = review110.summary({"pilot": sample}, 7)
        self.assertEqual(report["groups"][0]["cue"], "write")
        self.assertTrue(report["groups"][0]["sparse"])
        q = studio.queue(
            ["b1.picture.note", "b0.hook"],
            ["b0.camera"],
            [dict(text="start", key_beat=True), dict(text="end")],
        )
        self.assertEqual([x["category"] for x in q], ["hook", "picture", "camera"])


if __name__ == "__main__":
    unittest.main()
