"""Exercise creation, plan loading and the actual animation bake in isolated folders."""
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import plan_story
import video_defaults as defaults

ROOT=Path(__file__).resolve().parents[2]
FIXTURE=ROOT/"bounce/clips/gesture_lab/explain.wav"

class Defaults(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.clip=Path(temp.name)/"episode"
        env=patch.dict(os.environ,{"TOWN_ANIM_STYLE":""})
        env.start()
        self.addCleanup(env.stop)

    def create(self,*args):
        slug = re.sub(r"[^a-z0-9]+","-",str(self.clip).lower()).strip("-")
        draft = ROOT/"upload-packages"/(slug+"-upload-package.md")
        if not draft.exists():
            self.addCleanup(draft.unlink,missing_ok=True)
        subprocess.run([sys.executable,str(ROOT/"make_video.py"),"new",str(self.clip),*args],
                       cwd=ROOT,check=True,capture_output=True)
        return json.loads((self.clip/"plan.json").read_text())

    def test_creation(self):
        self.assertEqual(self.create()["beats"],[])
        p=self.create("--text","Hello. Goodbye.")
        self.assertEqual(p["acting_version"],11)
        self.assertIs(p["cinematic"],True)
        self.assertEqual(p["story_version"],45)
        self.assertEqual(p["render_version"],55)
        self.assertEqual(p["world_version"],35)
        self.assertTrue(all(b["set"]=="auto" for b in p["beats"]))
        self.assertEqual(len(p["beats"]),2)
        for k,v in defaults.DEFAULTS.items():
            self.assertEqual(p[k],v)
        p.update(auto_idle=False,continuity=False)
        (self.clip/"plan.json").write_text(json.dumps(p))
        self.assertEqual(self.create("--text","Other."),p)

    def test_inference(self):
        self.assertEqual(defaults.style(defaults.resolve({},self.clip)),"expressive")
        self.assertEqual(defaults.style(defaults.resolve({},defaults.CLIPS/"letter_s_noir")),"legacy")
        self.assertEqual(defaults.resolve({"anim_style":"natural"},self.clip),{"anim_style":"natural"})
        with patch.dict(os.environ,{"TOWN_ANIM_STYLE":"legacy"}):
            self.assertEqual(plan_story.anim_style({}),"legacy")

    def test_hair_fit(self):
        p=self.create("--text","In this town.")
        p["cast"]={"kid":"rex","other":"finn","hero":"noir"}
        p["beats"][0].update(place={"kid":[0,0,0],"other":[3,2,0],"hero":[-4,0,0]},life=[0,0])
        (self.clip/"plan.json").write_text(json.dumps(p))
        scene=plan_story.build_beat(plan_story.Plan(str(self.clip)),0)
        self.assertEqual(scene.performance["hair_lift"],{"kid":.26,"other":.23})

    def test_bake(self):
        p=self.create("--text","Look over here now.")
        shutil.copyfile(FIXTURE,self.clip/"audio/vo.wav")
        # Simulate staging software replacing the entire starter plan.
        p={"cast":{"kid":"noir","friend":"polly"},"beats":p["beats"]}
        p["beats"][0].update(set="school_hall",life=[0,0],place={"kid":[0,0,0],"friend":[3,3,0]},
            do=[dict(who="kid",do="gesture",gesture="explain",face="talk",at=0),
                dict(who="kid",do="look_at",target="friend",at=.15),
                dict(who="kid",do="blink",at=.45),
                dict(who="kid",do="face",face="happy",at=1.1)])
        (self.clip/"plan.json").write_text(json.dumps(p))
        scene=plan_story.build_beat(plan_story.Plan(str(self.clip)),0)
        kid=next(a for a in scene.actors if a.name=="kid")
        self.assertTrue(kid.polish and kid.blink and kid.profile and kid.tracks and kid.phone_timings)
        data=scene.bake(24)
        self.assertEqual(data["performance"]["hair"],{"kid":.10,"friend":.10})
        self.assertTrue(any(f["actors"]["kid"].get("mouth")=="O" for f in data["frames"]))
        self.assertTrue(any(f["actors"]["kid"].get("half_lid") for f in data["frames"]))
        self.assertFalse(any("mouth" in f["actors"]["friend"] for f in data["frames"]))
        self.assertNotIn("mouth",data["frames"][-1]["actors"]["kid"])
        if os.getenv("TEST_DEFAULT_RENDER"):
            subprocess.run([sys.executable,str(ROOT/"bounce/run.py"),str(self.clip/"story.py"),
                            "--frames","9-9","--res","288x512","--samples","2","--sheet-only",
                            "--out",str(self.clip/"test")],cwd=ROOT,check=True,env=dict(os.environ,SEG="0"))
            self.assertTrue((self.clip/"test/frames/0009.png").is_file())

if __name__=="__main__":
    unittest.main()
