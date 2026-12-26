"""Exercise V6 on isolated plans, including wrong frame data and manual controls."""
from copy import deepcopy
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"bounce/tools"))
import plan_story as ps
import acting_v3
import expression
import video_defaults
import visual_review


def main():
    for clip in ("blush_flight", "say_name_behind"):
        assert video_defaults.resolve({},video_defaults.CLIPS/clip)["acting_version"] == 5
    for version in range(2,7):
        assert video_defaults.resolve(dict(acting_version=version))["acting_version"] == version

    base = dict(place={"hero":[2.5,0,14],"polly":[-2.5,0,-14]},life=[0,0],set="school_hall")
    shapes = ["REST","A","O","M","P","F","E","U","V","B"]
    beats = [
        dict(base,text="In this town my feet slowly leave the ground.",
             do=[dict(who="hero",do="fly",at=.02,h=3)]),
        dict(base,text="Polly smiled and told me I could do it.",
             flying={"hero":3}, story_cues=[dict(who="polly",at=0,face="happy",min_hold=1.8)],
             do=[dict(who="polly",do="speak",at=.2,duration=1.5,
                      visemes=[[j*.15,(j+1)*.15,v] for j,v in enumerate(shapes)])]),
        dict(base,text="I finally landed beside her without a scratch.",
             flying={"hero":3},do=[dict(who="hero",do="land",peak_at="w3",dur=.7)]),
        dict(base,text="I kept a completely straight face for once.",
             story_cues=[dict(who="hero",at=.1,face="deadpan",min_hold=.86)],
             shots=[dict(on="hero",size="close",at=0),dict(on="polly",size="close",at=1.5)]),
    ]
    for j in range(5):
        beats.append(dict(base,text="I could hardly believe my own eyes.",
                     do=[dict(who="hero",do="gesture",gesture="head_scratch",
                              face="thinking",at=.3,duration=.8,lock_gesture=j==4)]))
    beats.extend([
        dict(base,text="I suddenly flew right back up again.",auto_foley=False,
             do=[dict(who="hero",do="fly",at=.4,dur=.75,lock_time=True,h=2)]),
        dict(base,text="Rex turned pink. Up he went.",
             place={"hero":[2.5,0,14],"rex":[-2.5,0,-14]},
             do=[dict(who="rex",do="fly",h=3,at=.2)]),
        dict(base,text="She covered her mouth. I started laughing.",
             do=[dict(who="polly",do="gesture",gesture="cover_face",face="shock",at=.05),
                 dict(who="hero",do="laugh",at=1.3),
                 dict(who="hero",do="gesture",gesture="head_scratch",face="joy",at=1.35)]),
        dict(base,text="We decided to take a break.",manual_direction=True,do=[]),
    ])
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        path = root/"plan.json"
        source = json.dumps(dict(beats=beats,romance=True,acting_version=6))
        path.write_text(source)
        plan = ps.Plan(tmp, production=False)
        assert plan.v6 and plan.p["narrator"]=="noir"
        staged = plan.p["beats"]
        assert staged[3]["shots"] == beats[3]["shots"]
        chosen = [next(a["gesture"] for a in b["do"] if a.get("who")=="hero" and
                       a["do"]=="gesture" and a.get("at")==.3) for b in staged[4:9]]
        assert len(set(chosen))>=3 and chosen[-1]=="head_scratch", chosen
        review = visual_review.Review()
        samples = []
        for i in range(len(beats)):
            scene = ps.build_beat(plan,i)
            data = scene.bake(24)
            samples.append(data)
            if i == len(beats)-1:
                assert not data["performance"].get("v6")
                continue
            assert not acting_v3.check_frames(data), acting_v3.check_frames(data)
            if i in (1,3):
                expression.compile_layers(data,tmp)
                assert not acting_v3.check_frames(data)
            review.add(data,i)
        rise = samples[0]["performance"]["flights"][0]
        assert rise["style"]=="slow" and rise["end"]-rise["start"]>=1.35
        assert samples[0]["frames"][11]["actors"]["hero"]["loc"][2] < 1.4
        faces = [f["actors"]["polly"] for f in samples[1]["frames"]]
        assert set(shapes) <= {s.get("mouth") for s in faces}
        assert all(s["smile"]>.35 for s in faces if s.get("mouth"))
        assert any(s.get("eye_target")=="hero" and s["eyes"][1]>0 and
                   s["joints"]["Head"][0]>.10 for s in faces)
        assert any(f["actors"]["hero"].get("expression")=="deadpan" for f in samples[3]["frames"])
        pinned = samples[9]["performance"]["flights"][0]
        assert abs(pinned["start"]-.4)<.04 and abs(pinned["end"]-pinned["start"]-.75)<.001
        assert not any(e.get("automatic") for e in samples[9]["effects"])
        change = staged[10]["_colour_changes"]["rex"]
        assert samples[10]["frames"][1]["actors"]["rex"]["face"]=="smug"
        assert samples[10]["frames"][round((change+.1)*24)]["actors"]["rex"]["face"]=="blushing"
        assert samples[10]["performance"]["flights"][0]["start"] >= change+.14
        gestures = [a for a in staged[11]["do"] if a["do"]=="gesture"]
        assert any(a["who"]=="polly" and a["gesture"]=="whisper" for a in gestures)
        assert not any(a["who"]=="hero" and a.get("at")==1.35 for a in gestures)
        result = review.report()["v6"]
        assert not result["errors"],result["errors"]
        assert abs(result["flights"][1]["error_s"])<=.15
        assert result["samples"]["speaker_readable"]>0 and result["automatic_shots"]["pairs"]>0
        assert len(result["effects"])>=2
        assert path.read_text()==source

        damaged = deepcopy(samples[1])
        for f in damaged["frames"]:
            f["actors"]["polly"].update(smile=0,vis=False)
        damaged["effects"].append(dict(kind="sfx",automatic=True,name="cloth",gain=2,t=0))
        failed = visual_review.Review()
        failed.add(damaged,1)
        for f in samples[2]["frames"]:
            f["actors"]["hero"]["loc"]=(2.5,0,3)
        failed.add(samples[2],2)
        report = failed.report()
        assert any("lost smile" in x for x in report["v6"]["errors"])
        assert any("invalid automatic sound" in x for x in report["v6"]["errors"])
        assert any("unreadable" in x for x in report["warnings"])
        assert any("flight target" in x for x in report["warnings"])

        # The assembly path must save evidence and refuse incomplete or corrupted output.
        segment = root/"segs"/"0"
        segment.mkdir(parents=True)
        (segment/"bake.json").write_text(json.dumps(damaged))
        try:
            with redirect_stdout(StringIO()):
                visual_review.rendered(root,[0])
        except ValueError as exc:
            assert "V6 export check" in str(exc)
        else:
            raise AssertionError("incomplete V6 output passed the export check")
        saved = json.loads((root/"visual_review.json").read_text())
        assert any("incomplete frame" in e for e in saved["v6"]["errors"])
    print("V6 defaults, speech, gaze, holds, timing, gesture rotation, coverage, sound and QC passed")


if __name__=="__main__":
    main()
