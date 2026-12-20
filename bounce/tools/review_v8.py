"""Measure hand direction and on-screen legibility at the actual reveal."""
import math
import re
from acting_v8 import ARM, limb, target_position, world
import shots


def expected(text):
    m = re.search(r"\b(both|two|right|left) (?:hands?|arms?)\b[^.!?]{0,35}\bpoint(?:ed|s|ing)?\b|\bpoint(?:ed|s|ing)?\b[^.!?]{0,35}\b(both|two|right|left) (?:hands?|arms?)\b",text,re.I)
    if m:
        side=m[1] or m[2]
        return {"two":"both"}.get(side.lower(),side.lower())


def defects(plan):
    for i,beat in enumerate(plan["beats"]):
        if beat.get("manual_direction"):
            continue
        text = beat["text"].lower()
        points = [a for a in beat.get("do",[]) if a["do"]=="point" or (a["do"]=="shadow" and a.get("motion","point")=="point")]
        side = expected(text)
        if side and not points and not re.search(r"\b(not|never|didn't|wouldn't)\b", text):
            yield f"b{i}.hands8", "stage the narrated hand with a point action"
        for a in points:
            authored = a.get("hand",a.get("side"))
            if side and authored and {"l":"left","r":"right"}.get(authored,authored)!=side:
                yield f"b{i}.hands8", f"narrated hand {side} differs from point action"
            dest = re.search(r"\bpoint(?:ed|s|ing)?(?: with (?:my|his|her|their) (?:left|right|both) (?:hand|hands|arm|arms))? (?:straight )?at (\w+)",text)
            if dest and a.get("target"):
                name = dest[1]
                if name == "me":
                    name = "noir"
                target = a["target"]
                cast = {"hero":"noir", **plan.get("cast",{})}
                if name in (cast.get(n,n) for n in beat["place"]) and cast.get(target,target)!=name:
                    yield f"b{i}.target8", f"narration points to {name}, plan targets {target}"
            if authored in ("left", "right", "both", "l", "r"):
                expected_side = side
                actual_side = {"l":"left", "r":"right"}.get(authored,authored)
                if expected_side and expected_side != actual_side:
                    yield f"b{i}.hands8", f"narrated hand {expected_side} differs from point action"


def measurable(frame, e):
    states = frame["actors"]
    actor = states[e["who"]]
    goal = target_position(e,states)
    cam = frame["cam"]
    if not actor["vis"] or e["target"] and not states[e["target"]]["vis"]:
        return False
    target = shots.project(cam,goal)
    def visible(pt):
        return pt[2]>.1 and .015<pt[0]<.985 and .04<pt[1]<.96
    if not visible(target):
        return False
    wrists = []
    for side in (ARM if e["hand"]=="both" else [e["hand"]]):
        a,b = [limb(actor,ARM[side],u) for u in (0,1)]
        x,y = shots.project(cam,a),shots.project(cam,b)
        if not visible(y) or math.dist(x[:2],y[:2])<.056:
            return False
        if e["target"]!=e["who"]:
            dot = sum((v-u)*(w-u) for u,v,w in zip(a,b,goal))
            if dot < .80*math.dist(a,b)*math.dist(a,goal):
                return False
            if math.dist(y[:2],target[:2])>=math.dist(x[:2],target[:2]):
                return False
            chest = shots.project(cam,world(actor,(0,0,.25)))
            if math.dist(y[:2],chest[:2]) < .055:
                return False
        elif math.dist(y, target) > 1.45:
            return False
        wrists.append(y[:2])
    return len(wrists)==1 or math.dist(*wrists)>.075


def inspect(data, beat):
    row = dict(beat=beat, points=[], issues=[])
    frames = data["frames"]
    for e in data["performance"]["points8"]:
        window = [f for f in frames if e["peak"]-.02 <= f["t"] < min(e["end"],e["peak"]+.46)
                  and not f.get("insert8")]
        longest = run = 0
        for f in window:
            run = run+1 if measurable(f,e) else 0
            longest = max(longest,run)
        row["points"].append(dict(who=e["who"],hand=e["hand"],target=e["target"],
                                  visible_frames=longest,samples=len(window)))
        if longest < max(3, math.ceil(.55*len(window))):
            row["issues"].append((f"b{beat}.point8",f"{e['who']} {e['hand']} point unclear at {e['peak']:.2f}s"))
    return row
