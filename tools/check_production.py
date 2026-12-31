"""Offline production policy tests. All fixtures are temporary."""
import json
import sys
import unittest
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
from types import SimpleNamespace
from tempfile import TemporaryDirectory
from unittest.mock import patch

import cv2
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"bounce/tools"))
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import make_video
import plan_story
import production_check as qc
import render55
import visual_review


def lighting220():
    return dict(versions=list(range(191,221)),budget="quick",view="AgX",materials=dict(examined=5),
                shadows=True,checked=True)


class Policy(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.beat = dict(text="In this town I always smile.",key_beat=True,
                         place={"hero":[0,0,0]},set="school_hall",do=[])
        self.plan = dict(beats=[self.beat])
        self.stats = dict(coverage=1,median=.02,late=0)
        (self.root/"plan.json").write_text(json.dumps(self.plan))

    def codes(self):
        return dict(qc.defects(self.plan))

    def test_cli(self):
        self.beat.update(text="In this town I jump.",life=[1,0],
                         do=[dict(who="hero",do="jump",height=1.3,at=.03,lock_time=True)])
        (self.root/"plan.json").write_text(json.dumps(self.plan))
        (self.root/"story.py").write_text(make_video.STUB)
        output = StringIO()
        with patch.object(make_video,"clip_dir",return_value=str(self.root)), \
             patch.object(qc,"alignment",return_value=self.stats),redirect_stdout(output):
            make_video.cmd_check(SimpleNamespace(name="fixture"))
        self.assertIn("\n0 problem(s)",output.getvalue())
        self.assertIn("V10 REVIEW",output.getvalue())

    def test_package(self):
        folder = self.root/"upload-packages"
        folder.mkdir()
        (folder/"TEMPLATE.md").write_bytes((Path(make_video.ROOT)/"upload-packages/TEMPLATE.md").read_bytes())
        with patch.object(make_video,"ROOT",str(self.root)),patch.object(
                make_video,"clip_dir",return_value=str(self.root/"new")),redirect_stdout(StringIO()):
            make_video.cmd_new(SimpleNamespace(name="new",text=self.beat["text"]))
        package = (folder/"new-upload-package.md").read_text()
        for value in ("in This Town","Backup title","Description","Tags","Pinned comment",
                      "Upload settings",self.beat["text"]):
            self.assertIn(value,package)

    def test_latest_is_mandatory(self):
        import cinematic
        from video_defaults import production_plan
        current = production_plan(self.plan, self.root)
        self.assertEqual(current["acting_version"], 11)
        self.assertEqual(cinematic.features(current), set(cinematic.FEATURES))
        stage = plan_story.Plan(self.root)
        baked = plan_story.build_beat(stage,0).bake(24)
        evidence = baked["performance"]["cinematic"]
        self.assertEqual(evidence["acting_version"], 11)
        self.assertEqual(set(evidence["features"]), set(cinematic.FEATURES))
        self.assertEqual(evidence["review"]["frames"], len(baked["frames"]))
        for override in [dict(visual_version=False),dict(time_of_day=24),dict(color_profile="other"),dict(retention_version=189),dict(city_version=159),dict(studio_version=109),dict(delivery="typo"),dict(render_version=54),dict(render_version=False),dict(story_version=44),dict(story_version=False),dict(world_version=34),dict(world_version=False),dict(acting_version=10),dict(cinematic=False),dict(cinematic=None),
                         dict(cinematic={"typo":True}),dict(direction="old"),dict(anim_style="legacy"),
                         *[dict(cinematic={key:False}) for key in cinematic.FEATURES]]:
            with self.subTest(override=override):
                plan = dict(self.plan, **override)
                with self.assertRaisesRegex(ValueError,"PRODUCTION"):
                    production_plan(plan,self.root)
                plan["waivers"]={k:"Attempted waiver for production." for k,_ in qc.defects(plan)}
                self.assertTrue(qc.enforce(plan,qc.defects(plan)))
        with patch.dict("os.environ",TOWN_ANIM_STYLE="natural"):
            with self.assertRaisesRegex(ValueError,"anim_style"):
                production_plan(self.plan,self.root)
        self.beat["manual_direction"]=True
        (self.root/"plan.json").write_text(json.dumps(self.plan))
        with self.assertRaisesRegex(ValueError,"manual_direction"):
            plan_story.Plan(self.root)

    def test_downgrade_stops_before_render(self):
        import subprocess
        plan = dict(self.plan, cinematic={"audio":False})
        (self.root/"plan.json").write_text(json.dumps(plan))
        renderer = Path(make_video.B)/"tools/story_render.py"
        for options in [[],["--quality","final"],["--only-post"]]:
            result = subprocess.run([sys.executable,str(renderer),str(self.root),*options],
                                    capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn("PRODUCTION cinematic",result.stderr)
            self.assertFalse((self.root/"segs").exists())

    def test_policy(self):
        for key,value in (("continuity",False),("expression_continuity",False),
                          ("auto_foley",False),("visual_review",False),("frame_validation",False),
                          ("dynamic_gaze",False),("acting_version",5)):
            self.plan[key] = value
            self.assertIn(key,self.codes())
            self.assertTrue(qc.enforce(self.plan,qc.defects(self.plan)))
            del self.plan[key]
        self.beat.update(life=[0,0],manual_direction=True,shots=[{"on":"hero"}])
        self.assertTrue({"b0.life","b0.manual_direction","b0.shots"}<=self.codes().keys())
        self.assertTrue(qc.legacy(qc.CLIPS/"say_name_behind"))
        self.assertTrue(qc.legacy(qc.CLIPS/"heartbeat_crush"))
        self.assertFalse(qc.legacy(self.root/"say_name_behind"))
        self.assertFalse(qc.enforce({"waivers":{"b0.shots":"Special insert to show the clock."}},
                                    [("b0.shots","custom")]))

    def test_evidence(self):
        for neg in ("did not run","never ran","no longer running"):
            self.beat.update(text="In this town Polly "+neg,do=[dict(who="polly",do="run")])
            self.assertIn("b0.negation.run",self.codes())
        self.beat.update(text="In this town two Rexes teleported with fries by the library ladder.",
                         do=[dict(who="rex",do=v,item="sandwich") for v in ("hide","show","pop")])
        for key in ("teleport","fries","count.rex","ladder","set"):
            self.assertIn("b0."+key,self.codes())
        self.beat.update(text="In this town Polly smiled and flew then landed and caught my hand.")
        for key in ("hand","fly","land","story_cues"):
            self.assertIn("b0."+key,self.codes())
        self.beat.update(text="In this town Polly held my hat and we ran in circles.",
                         story_cues=[dict(who="polly",face="happy",min_hold=.25)])
        for key in ("held.hat","hold0","travel"):
            self.assertIn("b0."+key,self.codes())

    def test_metrics(self):
        result = dict(shots=3,seconds=6,warnings=["beat 2: four similar camera compositions"],
                      arm_percent={"noir":45.4},noir_visible=[0],
                      v5=dict(events=[dict(kind="teleport",variant=i,beat=i,error_s=.21)
                                      for i in range(3)],holds=[dict(beat=0,readable_s=.3)]))
        qc.metrics(result,self.plan)
        stats = result["production_metrics"]
        self.assertEqual(stats["teleport_variants"],[0,1,2])
        self.assertEqual(stats["noir_visible"],[0])
        self.assertEqual(len(stats["repeated"]),1)
        for pattern in ("peak","important hold","arm activity","shot duration"):
            self.assertTrue(any(pattern in x for x in result["warnings"]))

    def test_alignment(self):
        words = ["word"+str(i) for i in range(491)]
        reference = list(zip(words,range(len(words))))
        for delay,count in ((.70,312),(2.15,60),(.25,491)):
            offsets = [i+(delay if i>=491-count else 0) for i in range(491)]
            stats = qc.compare(dict(words=words,duration=500,times=[[x,x+.2] for x in offsets]),reference)
            with patch.object(qc,"alignment",return_value=stats):
                self.assertTrue(any("alignment" in e for e in qc.audit(self.root,self.plan)))
        with patch.object(qc,"alignment",side_effect=FileNotFoundError):
            self.assertTrue(qc.audit(self.root,self.plan))

    def test_stale_bake_is_rejected(self):
        import cinematic
        folder = self.root/"segs/0"
        folder.mkdir(parents=True)
        data = plan_story.build_beat(plan_story.Plan(self.root),0).bake(24)
        cfg = data["performance"]["cinematic"]
        for bad in [{},dict(cfg,acting_version=10),dict(cfg,features=list(cinematic.FEATURES[:-1])),
                    dict(cfg,review={"frames":0})]:
            data["performance"]["cinematic"]=bad
            (folder/"bake.json").write_text(json.dumps(data))
            with patch.object(visual_review.Review,"add"), self.assertRaisesRegex(ValueError,"missing current cinematic bake"):
                visual_review.rendered(self.root,[0],production=True)

    def test_manual_pixels(self):
        folder = self.root/"segs/0/frames"
        folder.mkdir(parents=True)
        frames = [dict(t=i/24,actors={},cam={},cut=1) for i in range(4)]
        import cinematic
        cfg=dict(acting_version=11,features=list(cinematic.FEATURES),review=dict(frames=4,counts={}))
        data = dict(actors={},performance=dict(cinematic=cfg,world35=dict(versions=list(range(26,36))),story45=dict(versions=list(range(36,46)),beat=0)),fps=24,frames=frames)
        (folder.parent/"bake.json").write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,"V80 evidence"):
            visual_review.rendered(self.root,[0],production=True)
        (folder.parent/"render_stamp.json").write_text(json.dumps(dict(visual220=dict(budget="quick"),surface220=lighting220(),versions=list(range(46,81)),actual_samples=2,revision=render55.REVISION,png_sha={"1":"fixture"})))
        with self.assertRaisesRegex(ValueError,"V110 evidence"):
            visual_review.rendered(self.root,[0],production=True)
        data["performance"]["studio110"]=dict(versions=list(range(81,111)),beat=0,frames=4,start=0,
            events=[],notes=[],evidence=[],role="hook")
        data["performance"]["city160"]=dict(versions=list(range(111,161)),cast={},residents={})
        cfg["cuts"]=[]
        (folder.parent/"bake.json").write_text(json.dumps(data))
        im = np.random.default_rng(1).integers(0,255,(256,144,3),dtype=np.uint8)
        self.assertFalse(qc.blocked(im,[]))
        im[80:180,20:120] = 66
        self.assertTrue(qc.blocked(im,[(.5,.5,1,.12,0)]))
        self.assertFalse(qc.blocked(im,[]))
        self.beat["manual_direction"]=True
        (self.root/"plan.json").write_text(json.dumps(self.plan))
        for color in ((0,0,225),(0,172,238),(102,102,102)):
            for i in range(4):
                image = im.copy()
                image[:210] = color
                self.assertTrue(cv2.imwrite(str(folder/f"{i+1:04d}.png"),image))
            with self.assertRaisesRegex(ValueError,"b0.camera"):
                visual_review.rendered(self.root,[0],production=True)
        with self.assertRaisesRegex(ValueError,"incomplete timeline"):
            visual_review.rendered(self.root,[0],production=True,expected=[5])

    def test_clean(self):
        with patch.object(qc,"alignment",return_value=self.stats):
            self.assertEqual(qc.audit(self.root,self.plan),[])
            self.assertTrue(qc.audit(self.root,self.plan,True))
            signature = qc.fingerprint(self.root)
            (self.root/"visual_review.json").write_text(json.dumps(dict(source=signature,checked_beats=1)))
            (self.root/"inspection.json").write_text(json.dumps(dict(source=signature,beats=["Noir visible"])))
            self.assertIn("run a fresh V25 preview covering every beat",qc.audit(self.root,self.plan,True))
            (self.root/"visual_review.json").write_text(json.dumps(dict(source=signature,checked_beats=1,v25=[dict(beat=0)],v45=[dict(beat=0)],v110=[dict(beat=0)],v160=[dict(beat=0,versions=list(range(111,161)),cast={},samples=[])],v220=[dict(beat=0,**lighting220())],v55=[dict(beat=0,revision=render55.REVISION)])))
            self.assertTrue(qc.audit(self.root,self.plan,True))
            (self.root/"city160.json").write_text(json.dumps([dict(beat=0,versions=list(range(111,161)),cast={},samples=[])]))
            (self.root/"preview55.json").write_text(json.dumps(dict(source=signature,revision=render55.REVISION,
                status="passed",blank_frames=0,frames=24,sha256="test")))
            self.assertFalse(qc.audit(self.root,self.plan,True))
            (self.root/"timings.json").write_text("{}")
            self.assertTrue(qc.audit(self.root,self.plan,True))
        p = plan_story.Plan(self.root)
        self.assertTrue(p.v6)
        a = plan_story.build_beat(p,0).bake(24)
        review = visual_review.Review()
        review.add(a,0)
        result = review.report()
        qc.metrics(result,self.plan)
        self.assertEqual(result["v6"]["errors"],[])
        print("V10 REVIEW",result["warnings"])


if __name__=="__main__":
    unittest.main(verbosity=2)
