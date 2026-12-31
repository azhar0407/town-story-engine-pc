"""Offline story development tests. All channel figures and clocks are synthetic test fixtures."""

from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "bounce" / "tools")]
import make_video
import plan_story
import audience45 as audience
import story45 as story
import production_check
import video_defaults
import propinfo
import setinfo


class StoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.clips = self.root / "clips"
        self.clip = self.clips / "episode"
        self.clip.mkdir(parents=True)
        u = self.root / "upload-packages"
        u.mkdir()
        (u / "TEMPLATE.md").write_bytes((ROOT / "upload-packages" / "TEMPLATE.md").read_bytes())

    def cli(self, *args):
        with (
            patch.object(make_video, "CLIPS", str(self.clips)),
            patch.object(make_video, "ROOT", str(self.root)),
            patch.object(sys, "argv", ["make_video.py", *args]),
            redirect_stdout(StringIO()),
        ):
            return make_video.main()

    def read(self, path):
        return json.loads((self.clip / path).read_bytes())

    def test_cards(self):
        cards = [*story.cards(), *story.combinations()]
        self.assertGreaterEqual(len(cards), 30)
        self.assertEqual(len(cards), len({c["card"] for c in cards}))
        self.assertEqual({c["genre"] for c in cards}, set(audience.GENRES) - {"auto"})
        self.assertEqual({c["ending"] for c in cards}, set(story.ENDINGS))
        self.assertEqual({c["twist"] for c in cards}, set(story.TWISTS))
        for c in cards:
            self.assertIn(c["prop"], propinfo.PROPS)
            self.assertIn(c["location"], setinfo.SETS)
            self.assertEqual(len(c["parts"]), 9)
            for hook in story.hook_choices(c["parts"][0], c["cold"], [], {}):
                parts, _ = story.materialize(c, hook, 65)
                self.assertNotIn("{", " ".join(parts))
                beats = story.stage(dict(c, sections=parts))
                self.assertFalse(list(video_defaults.cast_issues(dict(beats=beats))))
                self.assertTrue(beats[0]["text"].startswith("In this town,"))
                self.assertEqual(" ".join(parts).split(), " ".join(b["text"] for b in beats).split())

    def test_short_default(self):
        self.cli("new", "episode", "--generate")
        p = self.read("plan.json")
        self.assertEqual(p["shorts_profile"], "short")
        self.assertEqual(p["retention_version"], 190)
        review = self.read("retention190.json")
        self.assertEqual(review["target"], 40)
        self.assertIsNone(review["payoff_start"])
        self.assertEqual(review["versions"], list(range(161, 191)))
        package = (self.root/"upload-packages"/"episode-upload-package.md").read_text(encoding="utf8")
        for title in review["candidates"]:
            self.assertIn(title["text"], package)
            self.assertTrue(title["mobile"])
        self.cli("new","episode")
        self.assertEqual(self.read("plan.json"),p)

    def test_generated(self):
        self.cli("new", "episode", "--generate", "--genre", "romance")
        p = self.read("plan.json")
        r = self.read("story_report.json")
        self.assertTrue(r["generated"])
        self.assertEqual(r["genre"], "romance")
        self.assertEqual(len(r["ideas"]), 30)
        self.assertEqual(len(r["hooks"]), 3)
        self.assertEqual([b["story_role"] for b in p["beats"]], [b["role"] for b in r["sections"]])
        self.assertTrue(all("hero" in b["place"] for b in p["beats"]))
        self.assertIsNone(r["actual_seconds"])
        self.assertIsNone(r["scores"]["originality"])
        self.assertEqual(set(r["versions"]), set(range(36, 46)))
        self.assertTrue((self.root / "upload-packages/episode-upload-package.md").exists())
        original = (self.clip / "script.txt").read_bytes()
        with self.assertRaises(SystemExit):
            self.cli("new", "episode", "--generate")
        self.assertEqual(original, (self.clip / "script.txt").read_bytes())
        self.assertEqual(audience.load(self.clip), [])

    def test_manual_script(self):
        text = 'In this town, I cannot fly. Then then I fly. Polly whispered, "I never said that."'
        self.cli("new", "episode", "--text", text)
        self.cli("story", "episode")
        r = self.read("story_report.json")
        self.assertIn("rule", [n["code"] for n in r["review"]])
        self.assertIn("I never said that.", r["revision"])
        self.assertNotIn("Then then", r["revision"])
        self.assertEqual((self.clip / "script.txt").read_text(), text)
        self.assertFalse(r["generated"])
        self.assertEqual(r["target_seconds"], 65)
        self.assertIsNone(r["scores"]["pacing"])
        self.assertEqual(len(r["scores"]), 9)

    def test_blank_then_written(self):
        self.cli("new", "episode", "--slot", "1")
        script = self.clip / "script.txt"
        script.write_text("In this town, I saw the moon.\nI ran away.")
        before = script.read_bytes()
        with self.assertRaises(SystemExit):
            self.cli("new", "episode", "--text", "Another story.")
        self.cli("story", "episode")
        self.assertEqual(self.read("story_report.json")["words"], 10)
        with patch.object(make_video, "make_voice"), patch.object(make_video, "subprocess"):
            self.cli("voice", "episode")
        self.assertTrue(self.read("plan.json")["beats"])
        self.assertEqual(self.read("story_report.json")["genre"], "mystery")
        self.assertEqual(script.read_bytes(), before)

    def test_import_and_retention(self):
        self.cli("new", "episode", "--text", "In this town, I lost my voice. I heard my voice again.")
        p = self.read("plan.json")
        text = " ".join(b["text"] for b in p["beats"])
        tm = dict(words=text.split(), times=[[i, i + 1] for i in range(12)], duration=12)
        audience.atomic(self.clip / "timings.json", tm)
        self.cli("import-stories", "--folders", str(self.clip))
        table = self.root / "analytics.csv"
        table.write_text("video_id,clip,views\nx,episode,100")
        graph = self.root / "curve.csv"
        graph.write_text("video_id,seconds,retention\nx,0,100\nx,7,93\nx,12,30")
        self.cli("learn", str(table), "--retention", str(graph))
        result = json.loads((audience.root(self.clip) / "audience45.json").read_bytes())
        self.assertEqual(result["items"]["x"]["largest_drops"][0]["section"], "ending")

    def test_pilot_quality(self):
        table = self.root / "analytics.csv"
        data = ["video_id,duration,stayed,apv,genre,slot,views"]
        for row in audience.experiment():
            n = row["slot"]
            score = 85 if row["group"] == "A" else 60
            data.append(f"id{n},{row['target_seconds']},{score},80,{row['genre']},{n},100")
        table.write_text("\n".join(data))
        result = audience.learn(self.clips, table, window_days=7)
        self.assertTrue(result["experiment_complete"])
        self.assertEqual(result["recommend"]["group"], "A")
        table.write_text("\n".join(data).replace("id1,40,", "id1,100,"))
        result = audience.learn(self.clips, table, window_days=7)
        self.assertFalse(result["experiment_complete"])
        self.assertNotIn("group", result["recommend"])

    def test_required(self):
        for v in (None, False, 44, {}, 46):
            with self.assertRaisesRegex(ValueError, "story_version"):
                video_defaults.production_plan(dict(story_version=v), self.clip)
            self.assertTrue(
                production_check.enforce(
                    dict(waivers=dict(story_version="skip now")), [("story_version", "old")]
                )
            )
        self.assertEqual(video_defaults.production_plan({}, self.clip)["story_version"], 45)

    def test_aligned_bake(self):
        text = "In this town I lost my watch."
        self.cli("new", "episode", "--text", text)
        p = self.read("plan.json")
        p["beats"] = [
            dict(text=text, place={"hero": [0, 0, 0]}, set="bedroom", life=[0, 0], key_beat=True, do=[])
        ]
        tm = dict(
            words=text.split(),
            times=[[i * 0.5, (i + 1) * 0.5] for i in range(len(text.split()))],
            duration=3.5,
        )
        audience.atomic(self.clip / "plan.json", p)
        audience.atomic(self.clip / "timings.json", tm)
        plan = plan_story.Plan(str(self.clip))
        data = plan_story.build_beat(plan, 0).bake(24)
        row = data["performance"]["story45"]
        self.assertEqual(row["versions"], list(range(36, 46)))
        self.assertEqual(row["end"], 3.5)
        self.assertEqual(plan.story_report["first_three_seconds"], "In this town I lost my")
        self.assertIn("world35", data["performance"])
        tm["words"][0] = "wrong"
        self.assertIsNone(story.analysis(self.clip, p, tm)["actual_seconds"])

    def test_duration(self):
        for g, (a, b) in audience.GENRES.items():
            self.assertTrue(a <= story.target_for(g) <= b)
        self.assertEqual(story.target_for("auto", recommend=dict(band="B")), 60)
        self.assertEqual(story.speed_for(140, 50), 1.06)
        self.assertEqual(story.speed_for(40, 80), 1)
        for n in [0, -2, 151, float("nan")]:
            with self.assertRaises(ValueError):
                story.target_for("auto", target=n)
        self.cli("new", "episode", "--generate", "--genre", "horror")
        with patch.object(make_video, "make_voice"), patch.object(make_video, "subprocess") as run:
            self.cli("voice", "episode", "--target", "62")
            self.assertEqual(float(run.run.call_args.args[0][-1]), 62)
        self.assertEqual(self.read("story_report.json")["target_seconds"], 62)

    def test_experiment(self):
        self.cli("experiment")
        slots = json.loads((self.clips / "production_history/experiment45.json").read_bytes())
        selected = set()
        for group in "ABCD":
            self.assertEqual(
                sorted(v["genre"] for v in slots if v["group"] == group),
                ["adventure", "drama", "mystery"],
            )
        for item in slots:
            n = item["slot"]
            draft = story.describe(self.clip, slot=n)
            selected.add(draft["selected"]["card"])
            self.assertEqual(item["genre"], draft["selected"]["genre"])
            self.assertEqual(item["target_seconds"], draft["selected"]["target"])
            a, b = item["range_seconds"]
            self.assertTrue(
                a <= len(draft["script"].split()) / 2.85 <= b, (n, len(draft["script"].split()))
            )
        self.assertEqual(len(selected), 12)

    def test_windows(self):
        self.assertEqual(
            story.motif("Finn trades a bag to save Polly"), story.motif("Zoe trades a chair to save Rex")
        )
        for field, limit in story.WINDOWS.items():
            sample = {field: "same"}
            row = dict(sample, clip="old")
            self.assertIn(field, story.compare(sample, [dict(clip="x")] * (limit - 1) + [row])[1])
            self.assertNotIn(field, story.compare(sample, [dict(clip="x")] * limit + [row])[1])

    def test_learning(self):
        self.cli("new", "episode", "--generate")
        report = self.read("story_report.json")
        audience.record(self.clip, report)
        next_clip = self.clips / "second"
        second = story.describe(next_clip)
        self.assertNotEqual(second["selected"]["card"], report["signature"]["card"])
        self.assertEqual(self.read("story_snapshot.json")["history"], [])
        self.assertEqual(len(audience.load(next_clip)), 1)
        self.cli("import-stories", "--folders", str(self.clip))
        self.assertEqual(len(audience.load(next_clip)), 1)

    def test_csv(self):
        stats = self.root / "table.csv"
        header = "Content,Duration,Views,Stayed to watch (%),Average view duration,Average percentage viewed (%),Likes,Comments added,Shares,Subscribers gained,Genre,Hook,Ending\n"
        data = [f"a{i},0:45,1000,80%,0:40,105%,5,2,10,1,mystery,rule,loop" for i in range(3)]
        data += [f"b{i},2:00,1500,60%,1:00,50%,7,1,2,2,drama,question,dilemma" for i in range(3)]
        stats.write_text(header + "\n".join(data))
        graph = self.root / "curve.csv"
        graph.write_text(
            "video_id,elapsed_video_time_ratio,audience_retention\na0,0,100\na0,0.2,65\na0,1,45"
        )
        self.cli("learn", str(stats), "--retention", str(graph), "--window-days", "7")
        p = audience.root(self.clip) / "audience45.json"
        out = json.loads(p.read_bytes())
        a = out["items"]["a0"]
        self.assertEqual(a["largest_drops"][0]["end"], 9)
        self.assertEqual(a["avd"], 40)
        self.assertEqual(a["swiped"], 20)
        self.assertEqual(a["apv"], 105)
        self.assertEqual(a["shares_per_1000"], 10)
        self.assertEqual(out["recommend"], dict(genre="mystery", hook="rule", ending="loop", band="A"))
        self.assertEqual(audience.learn(self.clips, stats)["recommend"], {})
        before = p.read_bytes()
        stats.write_text(header + data[0] + "\n" + data[0])
        with self.assertRaises(ValueError):
            audience.learn(self.clips, stats)
        self.assertEqual(before, p.read_bytes())

    def test_localized_and_mapping(self):
        table = self.root / "id.csv"
        table.write_text(
            "Konten;Penayangan;Tetap menonton (%);Persentase rata-rata ditonton (%)\nx;0;54,5;90,8\n"
        )
        link = self.root / "map.csv"
        link.write_text("video_id,clip\nx,episode\n")
        self.cli("new", "episode", "--generate")
        audience.record(self.clip, self.read("story_report.json"))
        result = audience.learn(self.clips, table, mapping=link, window_days=7)
        self.assertEqual(result["matched"], 1)
        self.assertEqual(result["recommend"], {})
        item = json.loads((audience.root(self.clip) / "audience45.json").read_bytes())["items"]["x"]
        self.assertEqual(item["apv"], 90.8)
        self.assertNotIn("shares_per_1000", item)


if __name__ == "__main__":
    unittest.main(verbosity=2)
