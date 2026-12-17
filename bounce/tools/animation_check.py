"""Check animation plans and baked events without invoking Blender."""
import sys
import tempfile
from pathlib import Path
import plan_story as story
import expression
import performance

CLIPS = Path(__file__).resolve().parents[1]/"clips"

def check(clip, deep=False):
    plan = story.Plan(str(clip))
    n = 0
    for i, beat in enumerate(plan.p["beats"]):
        for action in beat.get("do",[]):
            if action["do"]=="gesture" and action["gesture"] not in performance.GESTURES:
                raise ValueError(f"{clip.name}/{i}: {action}")
            if action.get("face"):
                face = action["face"]
                avatar = plan.p["cast"].get(action["who"],action["who"])
                expression.validate(avatar,face)
        if deep:
            scene = story.build_beat(plan,i)
            data = scene.bake(story.FPS)
            for a in scene.actors:
                for start,end,side in a.blink_windows:
                    if not any(f["actors"][a.name].get("lid")==side and start<=j/story.FPS<end
                               for j,f in enumerate(data["frames"])):
                        raise ValueError(f"{clip.name}/{i}: missed blink {a.name} {start}")
            with tempfile.TemporaryDirectory() as tmp:
                expression.compile_layers(data,tmp)
        n += 1
    return n

if __name__=="__main__":
    names = [s for s in sys.argv[1:] if not s.startswith("--")]
    clips = [CLIPS/name for name in names] if names else sorted(p.parent for p in CLIPS.glob("*/plan.json"))
    total = sum(check(c,"--deep" in sys.argv) for c in clips)
    print(f"OK: {len(clips)} plans / {total} beats")
