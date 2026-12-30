"""Catalog receipts, cast, classroom, district and preview regressions."""

import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "bounce/tools"), str(ROOT)]
import plan_story
import city160 as city
import catalog160 as catalog
import world_catalog
import propinfo
import setinfo
import collection160
from PIL import Image


class City(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def bake(self, location="cedar_mall_mall", plan=None, **beat):
        b = dict(
            text="In this town I wait by the door.",
            key_beat=True,
            set=location,
            place={"hero": [0, 0, 0]},
            do=[],
        )
        b.update(beat)
        (self.root / "plan.json").write_text(json.dumps(dict(plan or {}, beats=[b])))
        return plan_story.build_beat(plan_story.Plan(self.root), 0).bake(24)

    def test_all_offline(self):
        items, looks = catalog.library()
        self.assertEqual(len(items), 134)
        for key, d in looks.items():
            spec = json.loads((ROOT / f"avatars_classic/{key}.json").read_bytes())
            self.assertNotIn("outfit", spec)
            self.assertEqual(
                catalog.record(spec, catalog.BASE / key, items), catalog.verify(key)
            )
            self.assertEqual(items[d["shirt"]][0], 11)
            self.assertEqual(items[d["pants"]][0], 12)
        self.assertTrue(set(plan_story.OFFICIAL) <= set(looks))
        self.assertNotIn("rosa", looks)

    def test_no_generated_look(self):
        for key in ("../noir", "rosa", "made_up"):
            with self.assertRaises(ValueError):
                catalog.bind("noir", key)
        with self.assertRaisesRegex(ValueError, "catalog"):
            self.bake(wear={"hero": ["graduation_watch"]})

    def test_changed_receipt(self):
        d = self.bake(life=[0, 0], catalog_looks={"hero": "dex"})
        row = city.audit(d, 0)
        self.assertEqual(row["cast"]["hero"], catalog.bind("noir", "dex"))
        row["cast"]["hero"]["shirt"] = 12
        with self.assertRaises(ValueError):
            city.audit(d, 0)
        with patch.object(catalog, "_hash", return_value="tampered"):
            with self.assertRaises(ValueError):
                catalog.verify("noir")

    def test_creator_validation(self):
        data = dict(
            AssetId=90,
            AssetTypeId=11,
            Creator=dict(CreatorType="Group", CreatorTargetId=31),
            Name="shirt",
        )
        with patch.object(collection160, "get", return_value=data):
            self.assertEqual(collection160.metadata(90, {11})[2], 31)
            with self.assertRaises(ValueError):
                collection160.metadata(90, {12})
            with self.assertRaises(ValueError):
                collection160.metadata(91, {11})
        self.assertTrue(collection160.search("hoodie", True))

    def test_resident_count(self):
        residents = city.registry()
        self.assertEqual(len(residents), 250)
        identities = set()
        for r in residents.values():
            row = catalog.bind(r["head"], r["look"])
            identities.add(
                (tuple(sorted(row["accessories"])), row["shirt"], row["pants"])
            )
            self.assertNotIn(r["head"], plan_story.OFFICIAL)
        self.assertEqual(len(identities), 250)

    def test_persistence_and_limits(self):
        d = self.bake(residents=["resident_003"], life=[12, 4])
        row = city.audit(d, 0)
        self.assertTrue(0 < len(row["residents"]) <= 6)
        self.assertIn("resident_003", row["residents"])
        self.assertEqual(
            row, city.audit(self.bake(residents=["resident_003"], life=[12, 4]), 0)
        )
        self.assertFalse(city.audit(self.bake(life=[0, 0]), 0)["residents"])
        self.assertEqual(city.DENSITY["WORKSTATION"], (25, 60))

    def test_fixed_desks(self):
        d = self.bake("classroom", layout="rows", life=[0, 2])
        self.assertEqual(len(city.audit(d, 0)["residents"]), 2)
        self.assertTrue(
            all(
                job.startswith("school")
                for job in city.audit(d, 0)["residents"].values()
            )
        )

    def test_wardrobe(self):
        plan = dict(
            wardrobe={"hero": {"winter": "red", "default": "jax"}}, season="winter"
        )
        d = self.bake("library", plan, life=[0, 0])
        self.assertEqual(city.audit(d, 0)["cast"]["hero"]["look"], "red")
        data = self.bake("beach", weather="heavy_rain", life=[0, 0])
        self.assertEqual(city.audit(data, 0)["cast"]["hero"]["look"], "dad_rain")

    def test_public_branches_inherit_activity(self):
        for key, spec in world_catalog.LOCATIONS.items():
            base = spec.get("base160")
            if base and setinfo.SETS[base]["lanes"]:
                self.assertTrue(setinfo.SETS[key]["lanes"], key)
        data = self.bake("cedar_nature_beach", life=[4, 2])
        self.assertGreater(len(city.audit(data, 0)["residents"]), 0)

    def test_world(self):
        self.assertEqual(len(setinfo.SETS), 300)
        self.assertEqual(len(set(propinfo.PROPS) - set(propinfo.WEAR)), 3023)
        for v in world_catalog.ITEMS.values():
            if "style160" in v:
                src = world_catalog.ITEMS[v["base160"]]
                self.assertEqual(v["interactions"], src["interactions"])
                self.assertEqual(v["size"], src["size"])

    def test_samples(self):
        d = self.bake(life=[0, 0])
        for j in (0, len(d["frames"]) // 2, len(d["frames"]) - 1):
            Image.new("RGB", (144, 256)).save(self.root / f"{j + 1:04d}.png")
        row = city.audit(d, 0)
        city.inspect_pixels(d, self.root, row)
        self.assertTrue(row["warnings"])
        stale = copy.deepcopy(d)
        del stale["performance"]["city160"]
        with self.assertRaises(ValueError):
            city.audit(stale, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
