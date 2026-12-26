"""Small offline regression test. Uses no episode assets, voice generation or renderer."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bounce" / "tools"))
import plan_story
import acting_v3
import video_defaults


def main():
    assert set(acting_v3.PERSONALITY) == set(video_defaults.OFFICIAL)
    beat = dict(place={"hero": [2, 0, 15], "polly": [-2, 0, -15]},
                life=[0, 0], set="school_hall")
    beats = [
        dict(beat, text='Polly said, "Sorry, Noir. I was wrong."', do=[]),
        dict(beat, text="I smiled right at her.",
             story_cues=[dict(who="hero", at=.1, face="grin", min_hold=.55)],
             do=[dict(who="hero", do="gesture", at=.103, gesture="double_take", face="shock")]),
    ]
    with TemporaryDirectory() as folder:
        path = Path(folder) / "plan.json"
        path.write_text(json.dumps(dict(beats=beats, acting_version=3)))
        plan = plan_story.Plan(folder, production=False)
        assert plan.v3 and plan.p["narrator"] == "noir"
        assert not plan.direction_issues, plan.direction_issues
        for index in range(len(beats)):
            data = plan_story.build_beat(plan, index).bake(24)
            assert not acting_v3.check_frames(data)
            assert len(data["performance"]["caption_rows"]) == len(data["frames"])
            if index == 0:
                assert "worried" in {f["actors"]["polly"]["face"] for f in data["frames"]}
            else:
                state = data["frames"][6]["actors"]["hero"]
                assert state["face"] == "grin"
                state["face"] = "shock"
                assert acting_v3.check_frames(data), "Lost smile went undetected"
        path.write_text(json.dumps(dict(beats=beats, acting_version=2)))
        assert not plan_story.Plan(folder, production=False).v3
    print("V3 defaults, cast, apology, protected smile, corruption detection, captions and V2 opt-out passed")


if __name__ == "__main__":
    main()
