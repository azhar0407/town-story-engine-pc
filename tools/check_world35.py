"""Offline regression tests for the mandatory World Expansion pipeline."""

import json
from pathlib import Path
import random
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bounce/tools"))
import plan_story
import propinfo
import setinfo
import world35
from world_catalog import ITEMS, LOCATIONS, LAYOUTS, OUTFITS, WEATHER
from world_motion import CHANNELS, trajectory


def beat(text="In this town I always went to school after breakfast.", **kw):
    return dict(
        dict(place={"hero": [0, 0, 0]}, text=text, do=[], set="auto", life=[0, 0], key_beat=True), **kw
    )


class World(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def plan(self, *beats, name="clip", **options):
        clip = self.root / name
        clip.mkdir(exist_ok=True)
        (clip / "plan.json").write_text(json.dumps(dict(options, beats=beats)))
        return plan_story.Plan(str(clip))

    def test_assets(self):
        self.assertEqual(sum("base160" not in v for v in LOCATIONS.values()),60)
        self.assertEqual(len(LOCATIONS),280)
        self.assertGreaterEqual(len(setinfo.SETS), 80)
        self.assertEqual(sum("base160" not in v for v in ITEMS.values()),540)
        self.assertEqual(len(ITEMS),3040)
        self.assertGreaterEqual(len(propinfo.HAND), 150)
        self.assertGreaterEqual(len(propinfo.WEAR), 80)
        self.assertGreaterEqual(sum(len(v) for v in CHANNELS.values()), 100)
        for name, spec in ITEMS.items():
            self.assertTrue(all(v > 0 for v in spec["size"]))
            self.assertGreater(spec["mass"], 0)
            self.assertTrue(spec["interactions"])
            if spec["wear"]:
                self.assertIn(propinfo.wear_point(name)[0], ("Torso", "Head", "Left Arm", "Right Arm"))
        for name, info in LOCATIONS.items():
            self.assertIn(name, setinfo.SETS)
            self.assertEqual(propinfo.place_on(name, "world_table"), (0, -8, 3))
            self.assertEqual(propinfo.seat(name, "world_chair")["h"], 1.5)
            self.assertTrue((ROOT / "assets/sfx" / (info["ambience"] + ".wav")).exists())

    def test_literal(self):
        p = self.plan(
            beat("In this town I opened a gift in the library."),
            beat("Then I waited at the bus stop in heavy rain."),
            beat("My gift was gone by sunset.", set="cafe"),
        )
        self.assertEqual([x[3] for x in p.segments()], ["library", "bus_stop", "cafe"])
        b = p.p["beats"][0]
        self.assertEqual(b["props"][0]["events"][0]["op"], "open")
        self.assertEqual(b["interactions"][0]["who"], "hero")
        self.assertEqual(p.p["beats"][1]["_world"]["weather"], "heavy_rain")
        data = plan_story.build_beat(p, 0).bake(24)
        self.assertEqual(data["performance"]["world35"]["versions"], list(range(26, 36)))
        self.assertEqual(data["performance"]["cinematic"]["contacts"][0]["kind"], "reach")
        self.assertEqual(len(data["props"]), 1)
        self.assertEqual(
            world35.evidence(json.loads((Path(p.clip) / "plan.json").read_text()), p.clip)["beats"][0][
                "set"
            ],
            "library",
        )

    def test_no_invented_action(self):
        p = self.plan(
            beat("In this town I never opened the gift."), beat("I never visited the beach.", set="cafe")
        )
        self.assertFalse(p.p["beats"][0].get("prop_actions"))
        self.assertEqual(p.p["beats"][1]["set"], "cafe")

    def test_pin_and_record(self):
        p = self.plan(beat(), name="one")
        self.assertEqual(world35.history(p.clip), [])
        world35.record(p.clip, p.world_report)
        world35.record(p.clip, p.world_report)
        q = self.plan(beat(), name="two")
        self.assertEqual(q.world_report["episodes_compared"], 1)
        self.assertNotEqual(p.segments()[0][3], q.segments()[0][3])
        world35.record(q.clip, q.world_report)
        self.assertEqual(p.world_report, self.plan(beat(), name="one").world_report)
        self.assertEqual(q.world_report["novelty_percent"]["opening"], 100)

    def test_variation(self):
        p = self.plan(beat(set="library"), beat(set="cafe"), beat(set="library"))
        for key in ("seed", "windows", "paint", "details", "layout"):
            self.assertEqual(p.world_report["beats"][0][key], p.world_report["beats"][2][key])
        variants = set()
        for seed in range(3000):
            rng = random.Random(world35.crc32(b"classroom", seed))
            variants.add(
                (
                    rng.choice(LAYOUTS[:7]),
                    rng.choice(world35.PALETTE),
                    rng.randint(2, 6),
                    rng.randrange(2),
                )
            )
        self.assertGreater(len(variants), 500)

    def test_state(self):
        def bag(first=False):
            return dict(prop="school_bag", persistent_id="A", **({"pos": [0, 1, 0]} if first else {}))

        def act(action, t, **kw):
            return dict(target="school_bag", action=action, at=t, **kw)

        p = self.plan(
            beat(
                set="cafe",
                props=[bag(True)],
                prop_actions=[act("unzip", 0), act("add", "w4", item="diary")],
            ),
            beat(set="library", props=[bag()], prop_actions=[act("remove", 0, item="diary")]),
        )
        q = p.p["beats"][1]["props"][0]
        self.assertTrue(q["initial"]["open"])
        self.assertEqual(q["initial"]["item"], "diary")
        self.assertIsNone(q["events"][0]["state"]["item"])
        self.assertEqual(q["pos"], [0, 1, 0])

    def test_bad_actions(self):
        for events in (
            [("lock", 0), ("open", 1)],
            [("open", 0), ("close", 0.2)],
            [("eat", 0)],
            [("open", "w25")],
        ):
            with self.assertRaises(ValueError):
                self.plan(
                    beat(
                        set="cafe",
                        props=[dict(prop="front_door", pos=[0, 0, 0])],
                        prop_actions=[dict(target="front_door", at=t, action=a) for a, t in events],
                    )
                )

    def test_trajectories(self):
        for action in ("throw", "bounce", "drop", "flutter", "roll", "fall"):
            path = list(trajectory(action, [0, 0, 0, 0, 0], [3, 0, 0], 1, 1, 0.5))
            self.assertAlmostEqual(path[-1][1], 3)
            self.assertAlmostEqual(path[-1][4], 0)
            self.assertTrue(all(k[4] >= 0 for k in path))
            if action in ("throw", "bounce"):
                self.assertGreater(max(k[4] for k in path), 1)

    def test_visibility_and_camera(self):
        p = self.plan(beat(set="library", outfit="graduation", wear={"hero": ["graduation_watch"]}))
        with self.assertRaisesRegex(ValueError,"catalog"):
            plan_story.build_beat(p,0)
        p = self.plan(beat(set="library", outfit="graduation", wear={"hero":["speed_dial"]}))
        data = plan_story.build_beat(p, 0).bake(24)
        self.assertEqual(data["performance"]["world35"]["outfits"]["hero"], "graduation")
        self.assertTrue(data["worn"]["hero"])
        self.assertEqual(data["performance"]["cinematic"]["cuts"][0]["style"], "establish")

    def test_vehicle(self):
        p = self.plan(
            beat(
                set="parking",
                props=[dict(prop="taxi", pos=[0, 1, 0])],
                prop_actions=[
                    dict(target="taxi", action=a, at=t, **kw)
                    for a, t, kw in [
                        ("board", 0, dict(who="hero")),
                        ("drive", 1, dict(to=[4, 1, 0])),
                        ("stop", 2, {}),
                        ("exit", 3, dict(who="hero")),
                    ]
                ],
            )
        )
        data = plan_story.build_beat(p, 0).bake(24)
        self.assertGreater(data["frames"][55]["actors"]["hero"]["loc"][0], 3)

    def test_history_window_and_literal_override(self):
        # Fixture rows only. No local episode data needed.
        for i in range(40):
            prior = dict(opening=["cafe"], locations=["cafe"], props=["coffee"], layouts=["rows"])
            world35.record(self.root / f"previous_{i}", dict(patterns=prior))
        p = self.plan(beat(set="cafe", props=[dict(prop="coffee", on="world_table")]))
        self.assertEqual(p.world_report["episodes_compared"], 40)
        self.assertEqual(p.world_report["novelty_percent"]["opening"], 0)
        self.assertIn("coffee", p.world_report["patterns"]["props"])
        self.assertNotIn("coffee", p.world_report["beats"][0]["details"])
        self.assertTrue(p.world_report["review"])
        self.assertEqual(p.world_report["beats"][0]["location"], "cafe")

    def test_weather(self):
        for w in WEATHER:
            p = self.plan(beat(set="beach", weather=w))
            self.assertIn(p.world_report["beats"][0]["outfits"]["hero"], OUTFITS)
        with self.assertRaises(ValueError):
            self.plan(beat(set="bridge", weather="off"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
