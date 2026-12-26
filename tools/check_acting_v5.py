"""Offline V5 integration checks on staged camera and pose samples at 24 fps."""
from copy import deepcopy
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"bounce"/"tools"))
import plan_story as ps
import acting_v3
import acting_v5
import video_defaults
import visual_review


def main():
    base = dict(place={"hero":[4,0,16],"polly":[-4,0,-16]},
                life=[0,0],set="school_hall")
    beats = [
        dict(base,text="Rex watched me from across the hallway.",
             place={"hero":[4,0,16],"rex":[-4,0,-16]}),
        dict(base,text="Rex went quiet. Polly turned pink and looked away."),
        dict(base,text="This time my feet left the ground in an instant.",
             do=[dict(who="hero",do="jump",height=1.1,at=.1)]),
        dict(base,text="Polly wasn't smiling when she looked at me.",
             story_cues=[dict(who="polly",at=.1,face="sad",min_hold=.32)]),
        dict(base,text="I slowly stepped closer to her and waited.",
             do=[dict(who="hero",do="approach",target="polly",distance=1.8,at=.2)]),
        dict(base,text="I backed away when the bell rang.",
             do=[dict(who="hero",do="retreat",target="polly",distance=1,at=.25)]),
    ]
    for _ in range(3):
        beats.append(dict(base,text="Then she appeared next to me again.",
                          do=[dict(who="polly",do="teleport",target="hero",peak_at="w2",distance=3)]))
    beats.extend([
        dict(base,text="Polly said, \"Rex went quiet.\" I nodded.",
             dialogue=[dict(who="polly",at="w2",until="w5")],punchline=True,
             do=[dict(who="hero",do="gesture",gesture="peek",at=.05,duration=.7)]),
        dict(base,text="We both looked at the classroom door.",
             story_cues=[dict(who="hero",at=.15,face="grin",min_hold=.32,exact_hold=True)]),
        dict(base,text="We walked home together.",manual_direction=True,do=[]),
    ])
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"plan.json"
        source = json.dumps(dict(beats=beats,romance=True,acting_version=5))
        path.write_text(source)
        plan = ps.Plan(tmp, production=False)
        assert plan.v5 and plan.p["narrator"]=="noir"
        assert not plan.direction_issues,plan.direction_issues
        assert set(acting_v5.STYLE)==set(video_defaults.OFFICIAL)
        staged = plan.p["beats"]
        assert "rex" in staged[1]["place"] and "rex" not in staged[9]["place"]
        assert staged[9]["_punch"][2]=="polly" and staged[9]["_pair"]==["hero","polly"]
        assert staged[3]["_protected"][0]["end"]>=1.1
        assert staged[10]["_protected"][0]["end"]<.5
        assert any(s.get("move")=="push" and s["on"]=="polly" for s in staged[3]["shots"])
        review = visual_review.Review()
        samples = []
        for i in range(len(beats)):
            data = ps.build_beat(plan,i).bake(24)
            samples.append(data)
            if i==11:
                assert not data["performance"].get("v5")
                continue
            assert not acting_v3.check_frames(data)
            review.add(data,i)
        assert path.read_text()==source
        assert any(f["actors"]["rex"]["face"]=="shock" and
                   visual_review.readable("rex",dict(visual_review.heads(f))) for f in samples[1]["frames"])
        report = review.report()
        events = report["v5"]["events"]
        jumps = [e for e in events if e["kind"]=="jump"]
        assert len(jumps)==1 and abs(jumps[0]["error_s"])<=.05
        apex = max(samples[2]["frames"],key=lambda f:f["actors"]["hero"]["loc"][2])
        assert apex["actors"]["hero"]["face"]=="shock"
        assert any(h["actor"]=="polly" and h["face"]=="sad" and h["readable_s"]>=.7
                   for h in report["v5"]["holds"])
        moves = [e for e in events if "distance_change" in e]
        assert moves[0]["distance_change"]<-1.6 and moves[1]["distance_change"]>.8, moves
        pops = [e for e in moves if e["kind"]=="teleport"]
        assert [e["variant"] for e in pops]==[0,1,2]
        assert all(abs(e["error_s"])<=.05 and e["shared_frames"]>=6 for e in pops)
        assert len({max(f["actors"]["polly"]["loc"][2] for f in s["frames"])
                    for s in samples[6:9]})==3
        assert 0<report["v5"]["arm_above_30"]<report["v5"]["arm_samples"]
        assert sum(row["samples"] for row in report["v5"]["arms_by_actor"].values())==report["v5"]["arm_samples"]
        assert not report["warnings"],report["warnings"]

        # Corrupt only in-memory samples and verify diagnostics on the actual motion.
        broken = deepcopy(samples[6])
        event = next(e for e in broken["performance"]["events_v5"] if e["kind"]=="teleport")
        event.update(away=True,peak=0)
        bad = visual_review.Review()
        for i in range(3):
            bad.add(broken,i)
        for message in ("wrong or negligible", "misses word", "repeats teleport"):
            assert any(message in note for note in bad.notes),bad.notes
        missed = deepcopy(samples[1])
        for frame in missed["frames"]:
            frame["actors"]["rex"]["vis"]=False
        bad.add(missed,3)
        assert any("misses named reaction of rex" in note for note in bad.notes)
        # Respect authored timing, movement and emotion. Resolve consecutive actions
        # from the previous destination even if their source order is reversed.
        overrides = [
            dict(base,text="I jumped but Rex went quiet.",offscreen=["rex"],
                 do=[dict(who="hero",do="jump",at=.67,lock_time=True)]),
            dict(base,text="I stepped closer then turned to the left.",
                 do=[dict(who="hero",do="walk",to=[3,1],at=.25,lock_path=True)]),
            dict(base,text="I walked toward her and backed away again.",
                 do=[dict(who="hero",do="retreat",target="polly",distance=1,at=1.6),
                     dict(who="hero",do="approach",target="polly",distance=2,at=.1)]),
            dict(base,text="I felt sad about the whole thing.",
                 do=[dict(who="hero",do="react",emotion="sad",at=.13)])]
        path.write_text(json.dumps(dict(beats=overrides,acting_version=5)))
        staged = ps.Plan(tmp, production=False).p["beats"]
        assert not staged[0]["_reactions"] and not staged[0]["_notes"]
        assert next(a["at"] for a in staged[0]["do"] if a["do"]=="jump")==.67
        assert next(a["to"] for a in staged[1]["do"] if a["do"]=="walk")==[3,1]
        assert [a["to"] for a in staged[2]["do"] if a["do"]=="walk"]==[[2,0],[3,0]]
        assert next(a["face"] for a in staged[3]["do"] if a["do"]=="react")=="sad"
        for v in (2,3,4):
            assert video_defaults.resolve(dict(acting_version=v))["acting_version"]==v
        assert video_defaults.resolve({},video_defaults.CLIPS/"lie_closer")["acting_version"]==4
    print("V5 defaults, timing, held expressions, travel, variations, coverage and QC passed")


if __name__=="__main__":
    main()
