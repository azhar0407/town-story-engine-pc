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
import visual_review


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

    def test_manual_pixels(self):
        folder = self.root/"segs/0/frames"
        folder.mkdir(parents=True)
        frames = [dict(t=i/24,actors={},cam={},cut=1) for i in range(4)]
        data = dict(actors={},performance={},fps=24,frames=frames)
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
