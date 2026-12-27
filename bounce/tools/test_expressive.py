"""Regression tests. No Blender or live clip writes."""
import json
import unittest
from pathlib import Path
import plan_story as story
import anim
import performance as perf
import expression

import tempfile, regression_fixtures

def setUpModule():
    global CLIPS
    temp = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(temp.cleanup)
    CLIPS = Path(temp.name)
    regression_fixtures.labs(CLIPS)

class Acting(unittest.TestCase):
    def test_priority(self):
        a=anim.Actor("rex")
        a.face(0,"worried")
        a.face(0,"angry")
        self.assertEqual(a.face_at(0),"angry")
        a.blink=False
        a.face(.2,"terror")
        perf.blink(a,{"do":"blink"},.45)
        self.assertEqual([a.blink_at(t) for t in (.4,.5,.6)],[False,True,False])

    def test_rex(self):
        p=story.Plan(str(CLIPS/"never_blink"), production=False)
        for index in (0,4,6,14,20,27):
            data=story.build_beat(p,index).bake(24)
            beat=p.p["beats"][index]
            expected=[d for d in beat["do"] if d["do"]=="blink"]
            who=expected[0]["who"]
            states=[f["actors"][who] for f in data["frames"]]
            starts=[i for i,s in enumerate(states) if s.get("lid") and (i==0 or not states[i-1].get("lid"))]
            self.assertEqual(len(starts),6 if index==27 else 1)
            for frame,action in zip(starts,expected):
                t=story._at(beat,action["at"],round(beat["_t0"]*24)/24)
                self.assertLessEqual(abs(frame/24-t),1/24)

    def test_continuity(self):
        p=story.Plan(str(CLIPS/"expressive_lab"), production=False)
        p.p["beats"][0]["do"]=[dict(who="noir",do="face",face="joy",at=.1)]
        p.p["beats"][1]["place"]={"noir":[0,0,0]}
        p.p["beats"][1]["do"]=[dict(who="noir",do="face",face="terror",at=1)]
        p._time_beats()
        self.assertEqual(p.p["beats"][1]["_inherit_face"]["noir"],"joy")
        self.assertEqual(p.p["beats"][2]["_inherit_face"]["noir"],"terror")

    def test_gestures(self):
        p=story.Plan(str(CLIPS/"expressive_lab"), production=False)
        for kind in perf.GESTURES:
            d=dict(who="noir",do="gesture",at=.05,gesture=kind)
            if kind in ("hand_over","grab_shoulder"):
                d["target"]="polly"
            p.p["beats"][0]["do"]=[d]
            scene=story.build_beat(p,0)
            data=scene.bake(12)
            self.assertGreater(len(data["frames"]),0,kind)
            json.dumps(data,allow_nan=False)

    def test_sound_and_gaze(self):
        p=story.Plan(str(CLIPS/"expressive_lab"), production=False)
        data=story.build_beat(p,1).bake(24)
        self.assertTrue({"REST","A","E"}<={f["actors"]["polly"].get("mouth") for f in data["frames"]})
        data=story.build_beat(p,3).bake(24)
        turns=[s["gaze"][0] for f in data["frames"] for s in [f["actors"]["noir"]] if s.get("gaze")]
        self.assertLess(min(turns),-20)
        self.assertGreater(max(turns),20)

    def test_expressions(self):
        for name in expression.ALIASES:
            expression.validate("noir",name)
        with self.assertRaises(ValueError):
            expression.validate("noir","missing_eyes_test")

    def test_gesture_lab(self):
        plan=story.Plan(str(CLIPS/"gesture_lab"), production=False)
        beats=plan.p["beats"]
        self.assertEqual([b["text"] for b in beats],list(perf.GESTURES))
        self.assertEqual(len({a["face"] for b in beats for a in b["do"] if "face" in a}),41)
        for i in (23,24,25,26):
            frames=story.build_beat(plan,i).bake(24)["frames"]
            self.assertEqual(len(frames),beats[i]["frame_count"])
            if i==23:
                self.assertAlmostEqual(frames[18]["contact_props"]["0"][2],2.85,places=3)
            if i==25:
                import math
                pts=[f["contact_props"]["0"] for f in frames if f.get("contact_props")]
                self.assertGreater(pts[-1][0]-pts[0][0],2)
                self.assertLess(max(math.dist(a,b) for a,b in zip(pts,pts[1:])),.85)

    def test_phones(self):
        for text in ("look over here",None):
            a=anim.Actor("polly")
            perf.speak(a,{"auto_phonemes":True,"transcript":text,"audio":"explain.wav"},
                       0,str(CLIPS/"gesture_lab"),0)
            self.assertGreater(len(a.phone_timings),3)
            self.assertIn("O",{v for _,_,v in a.speech})
            self.assertTrue(all(x<=y for x,y,v in a.phone_timings))

if __name__=="__main__":
    unittest.main()
