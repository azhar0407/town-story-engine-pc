"""Offline V9 integration checks for staging, action review and the final MP4 gate."""
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"bounce/tools"),str(ROOT/"bounce/core"),str(ROOT/"bounce/moves"),str(ROOT/"bounce/camera")]
import action_v9
import plan_story
import review_v9
import video_defaults
from final_qc import inspect as final_inspect


class ActingV9(unittest.TestCase):
    def test_imperative_and_raised_hand(self):
        from production_check import defects
        beat = dict(text='Then he held his hand up. "Walking feet, Sam!"', place={"hero":[0,0,0]})
        plan = dict(beats=[beat])
        self.assertNotIn("b0.hand", dict(defects(plan)))
        self.assertNotIn("b0.action9.walk", dict(review_v9.defects(plan)))
        beat["text"] += " I held his hand. I walked."
        self.assertIn("b0.hand", dict(defects(plan)))
        self.assertIn("b0.action9.walk", dict(review_v9.defects(plan)))

    def test_default_archive_and_explicit_compatibility(self):
        self.assertEqual(video_defaults.resolve({})["acting_version"],11)
        self.assertEqual(video_defaults.resolve({},video_defaults.CLIPS/"shadow_tells_truth")["acting_version"],8)
        self.assertEqual(video_defaults.resolve({"acting_version":8})["acting_version"],8)

    def fixture(self):
        beats = [
            dict(text="In this town, Rex ran straight past me.",set="school_hall",life=[0,0],
                 place={"hero":[-2,0,0],"rex":[0,0,0]},
                 do=[dict(who="rex",do="run",to=[2,0],duration=1.1)]),
            dict(text="In this town, I gave Polly my homework.",set="school_hall",life=[0,0],
                 place={"hero":[-1,0,0],"polly":[1,0,0]},
                 do=[dict(who="hero",do="give",to="polly",item="homework",at=.3,duration=.85)]),
            dict(text="In this town, Finn grabbed my sleeve.",set="school_hall",life=[0,0],
                 place={"hero":[-2,0,0],"finn":[2,0,0]},
                 do=[dict(who="finn",do="gesture",gesture="grab_sleeve",target="hero",at=.3,duration=.85)]),
            dict(text="In this town, my shadow pointed at Polly.",set="school_hall",life=[0,0],
                 place={"hero":[-1,0,0],"polly":[1,0,0]},
                 do=[dict(who="hero",do="shadow",motion="point",target="polly",at=.2,duration=.9)]),
            dict(text="In this town, I pulled my cap low.",set="school_hall",life=[0,0],
                 place={"hero":[-2,0,0]},do=[]),
            dict(text="In this town, I stayed beside Polly.",set="school_hall",life=[0,0],
                 place={"hero":[-1,0,0],"polly":[1,0,0]},do=[]),
        ]
        return dict(cast={"hero":"noir","polly":"polly","rex":"rex","finn":"finn"},
                    romance=True,beats=beats,acting_version=9)

    def test_physical_shadow_camera_and_ending(self):
        with TemporaryDirectory() as temp:
            root=Path(temp)
            plan_data=self.fixture()
            (root/"plan.json").write_text(json.dumps(plan_data))
            plan=plan_story.Plan(str(root), production=False)
            self.assertTrue(plan.v9)
            from visual_review import Review
            for i in range(len(plan.p["beats"])):
                beat=plan.p["beats"][i]
                data=plan_story.build_beat(plan,i).bake(24)
                review=review_v9.inspect(data,i)
                self.assertEqual(review["issues"],[],(i,review))
                self.assertTrue(data["performance"]["v9"])
                if i in (1,2):
                    contact=data["performance"]["actions9"][0]
                    peaks=[f["contacts9"][contact["id"]]["error"] for f in data["frames"]
                           if contact["id"] in f.get("contacts9",{}) and abs(f["t"]-contact["peak"])<.1]
                    self.assertTrue(peaks and min(peaks)<.27)
                    if i==1:
                        held=[f for f in data["frames"] if f["t"]>contact["end"]+.1 and
                              f["t"]<contact["until"]-.1 and contact["id"] in f.get("contact_props",{})]
                        self.assertTrue(held)
                        self.assertTrue(all(f["contacts9"][contact["id"]]["owner"]=="polly" for f in held))
                if i==3:
                    self.assertTrue(any(f.get("shadows9") for f in data["frames"]))
                if i==4:
                    self.assertTrue(any(e["kind"]=="cap_pull" for e in data["performance"]["actions9"]))
                if i==5:
                    self.assertEqual(data["performance"]["ending9"],["hero","polly"])

    def test_literal_mismatch_and_waiver_resistance(self):
        plan=dict(cast={"hero":"noir","rex":"rex"},
                  beats=[dict(text="In this town, Rex ran away.",place={"hero":[0,0,0],"rex":[1,0,0]},do=[])])
        codes={code for code,_ in review_v9.defects(plan)}
        self.assertIn("b0.action9.run",codes)
        plan["waivers"]={"b0.visibility9.v9_0":"We already checked this carefully by hand."}
        from production_check import enforce
        self.assertTrue(enforce(plan,[("b0.visibility9.v9_0","action or target out of view")]))
        negated=dict(cast={"hero":"noir","polly":"polly"},beats=[
            dict(text="In this town, my shadow never pointed at Polly.",place={"hero":[0,0,0],"polly":[1,0,0]},
                 do=[dict(who="hero",do="shadow",motion="point",target="polly")]),
            dict(text="In this town, I never pulled my cap down.",place={"hero":[0,0,0]},
                 do=[dict(who="hero",do="cap_pull")])])
        codes=[code for code,_ in review_v9.defects(negated)]
        self.assertEqual(sum(code.endswith(".negation") for code in codes),2)

    def test_short_contact_is_reported_and_omitted(self):
        with TemporaryDirectory() as temp:
            root=Path(temp)
            data=self.fixture()
            data["beats"]=[dict(text="In this town, I gave Polly homework.",set="school_hall",life=[0,0],
                place={"hero":[-1,0,0],"polly":[1,0,0]},
                do=[dict(who="hero",do="give",to="polly",item="homework",at=.1,duration=.85)])]
            (root/"plan.json").write_text(json.dumps(data))
            words=data["beats"][0]["text"].replace(".","").split()
            (root/"timings.json").write_text(json.dumps(dict(words=words,
                times=[[i*.05,i*.05+.04] for i in range(len(words))],duration=.4)))
            plan=plan_story.Plan(str(root), production=False)
            baked=plan_story.build_beat(plan,0).bake(24)
            self.assertEqual(baked["performance"]["actions9"],[])
            row=review_v9.inspect(baked,0)
            self.assertTrue(any(code.endswith(".window9") for code,_ in row["issues"]))

    def test_finished_mp4_qc(self):
        with TemporaryDirectory() as temp:
            root=Path(temp)
            segment=root/"segs"/"0"
            frames=segment/"frames"
            frames.mkdir(parents=True)
            segment_data=dict(fps=3,actors={},performance={},
                              frames=[dict(t=i/3,cam={},actors={}) for i in range(3)])
            (segment/"bake.json").write_text(json.dumps(segment_data))
            (root/"plan.json").write_text(json.dumps(dict(beats=[{}])))
            video=root/"out.mp4"
            subprocess.run(["ffmpeg","-v","error","-y","-f","lavfi","-i",
                 "testsrc2=size=1080x1920:rate=3:duration=1","-f","lavfi","-i",
                 "anullsrc=r=48000:cl=stereo","-t","1","-c:v","libx264","-pix_fmt",
                 "yuv420p","-c:a","aac","-shortest",str(video)],
                 stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
            with self.assertRaisesRegex(ValueError,"silent audio track"):
                final_inspect(root)
            audible=root/"audible.mp4"
            subprocess.run(["ffmpeg","-v","error","-y","-i",str(video),"-f","lavfi","-i",
                "sine=frequency=1000:sample_rate=48000:duration=1,volume=7dB",
                "-map","0:v","-map","1:a","-c:v","copy","-c:a","aac",str(audible)],check=True)
            report=final_inspect(root,audible)
            self.assertEqual(report["status"],"passed")
            self.assertEqual(report["frames"],3)


if __name__=="__main__":
    unittest.main(verbosity=2)
