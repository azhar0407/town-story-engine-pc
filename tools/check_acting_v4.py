"""Offline V4 regression tests. No renderer or voice service needed."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"bounce"/"tools"))
import plan_story as ps
import acting_v3
import expression
import visual_review
import video_defaults


def main():
    base = dict(place={"hero":[2.35,0,16],"polly":[-2.35,0,-16]},
                life=[0,0],set="school_hall")
    beats = [
        dict(base,text="My crush stepped closer and I looked away.",do=[
            dict(who="hero",do="gesture",gesture="peek",face="blushing",at=.08,duration=.75)]),
        dict(base,text="Polly said, \"Please tell me the truth.\" I nodded.",
             dialogue=[dict(who="polly",at="w2",until="w7")],do=[]),
        dict(base,text="Finally we knew the truth about us.",do=[],key_beat=True,climax=True),
        dict(base,text="I smiled right at her.",do=[],
             story_cues=[dict(who="hero",at=.1,face="grin",min_hold=.6)]),
        dict(base,text="We went home.",manual_direction=True,do=[])]
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"plan.json"
        path.write_text(json.dumps(dict(beats=beats,romance=True,acting_version=4)))
        plan = ps.Plan(tmp, production=False)
        assert plan.v4 and plan.p["narrator"]=="noir"
        assert not plan.direction_issues,plan.direction_issues
        staged = plan.p["beats"]
        assert staged[0]["_pair"]==["hero","polly"]
        assert staged[1]["shots"][-1]["on"]=="hero",staged[1]["shots"]
        assert any(c["face"]=="shock" for c in staged[2]["_protected"])
        review = visual_review.Review()
        for i in range(len(beats)):
            data = ps.build_beat(plan,i).bake(24)
            if i==4:
                assert not data["performance"].get("v4")
                continue
            assert not acting_v3.check_frames(data)
            review.add(data,i)
            frames = data["frames"]
            if i==0:
                assert len({f["actors"]["hero"]["loc"][0] for f in frames})>5
            if i==3:
                assert frames[6]["actors"]["hero"]["face"]=="grin"
                assert any(f["actors"]["hero"].get("micro") for f in frames)
                expression.compile_layers(data,tmp)
                assert any((Path(tmp)/"materials").glob("*.png"))
        assert not any("speaking frames" in note for note in review.notes),review.notes
        review.bases["polly"].clear()
        review.bases["polly"].update({"sus":36,"neutral":64})
        assert any("36.0%" in note for note in review.report()["warnings"])
        folder = Path(tmp)/"frames"
        folder.mkdir()
        for k in range(48):
            Image.new("RGB",(90,160),"gray").save(folder/f"{k:04}.png")
        review.pixels(folder,0,24,48,{j:(.5,.5,1,.1,0) for j in range(48)})
        for term in ("static picture","low-contrast","low-detail"):
            assert any(term in note for note in review.notes)
        for v in (2,3):
            assert video_defaults.resolve(dict(acting_version=v))["acting_version"]==v
    print("V4 staging, listener, climax, manual override, micro textures, motion and QC passed")


if __name__=="__main__":
    main()
