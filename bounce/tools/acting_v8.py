"""Word-driven staging and rigid-limb IK for the official block rigs."""
import math
import re

import anim
import shots
from acting_v4 import STATIC, CONTACT, TRAVEL
from acting_v5 import pulse, protect
from acting_v6 import eye_point, clamp

ARM = {"left": "Left Arm", "right": "Right Arm"}
OPPOSITE = {"left": "right", "right": "left"}
RAD = math.pi/180


def smooth(x):
    x = clamp(x)
    return x*x*(3-2*x)


def prepare(plan, at):
    for b in plan["beats"]:
        if b.get("manual_direction"):
            continue
        b["_v8"] = True
        b["_hero8"] = next((n for n in b.get("place", {}) if plan["cast"].get(n,n)=="noir"),"hero")
        b["_audio8"] = plan.get("auto_foley", True) and b.get("auto_foley", True)
        text = b["text"].lower()
        for a in b.get("do", []):
            if a["do"] != "point":
                continue
            who = a["who"]
            target = a.get("target")
            if target and target not in b["place"]:
                raise ValueError(f"missing pointing target {target}")
            if not target and not a.get("xy"):
                others = [n for n in b.get("place", {}) if n != who]
                if len(others) == 1:
                    target = others[0]
            if not target and not a.get("xy"):
                continue  # legacy free point
            peak = a.get("peak_at")
            if peak is None and "at" not in a:
                index = next((i for i,w in enumerate(text.split()) if w.startswith("point")), None)
                if index is not None:
                    peak = f"w{index}"
            if peak is not None:
                a["at"] = max(0, at(b, peak, b["_t0"])-.21)
            side = a.get("hand", a.get("side"))
            if not side:
                match = re.search(r"\b(left|right|both) (?:hands?|arms?)\b", text)
                side = match[1] if match else "auto"
            side = {"l":"left", "r":"right"}.get(side, side)
            if side not in ("left","right","both","auto"):
                raise ValueError("point hand must be left, right, both or auto")
            if not target and len(a["xy"]) not in (2,3):
                raise ValueError("point xy needs world x,y and optional z")
            a["_aim8"] = dict(who=who, target=target, xy=a.get("xy"), hand=side,
                              resist=bool(a.get("resist") or re.search(r"held .* back|tried to stop|fought my", text)),
                              hold=float(a.get("hold", .84)), peak=peak)
    # Point targets use torso-space IK. Per-frame review checks projected wrists
    # so a valid world-space pose cannot silently pass while hidden off-screen.


def direct(b, cuts, lines, time, duration):
    aims = b["_points8"] = []
    for a in b["do"]:
        if not a.get("_aim8"):
            continue
        aim = dict(a["_aim8"])
        start = time(a)
        peak = time(dict(at=aim["peak"])) if aim["peak"] is not None else start+.21
        aim.update(start=start, peak=peak, end=min(duration, peak+aim["hold"]))
        n = aim["who"]
        if aim["hand"] == "auto":
            x = (b["place"][aim["target"]] if aim["target"] else aim["xy"])[0]
            aim["hand"] = "right" if x >= b["place"][n][0] else "left"
        aims.append(aim)
    # Reserve arms for an authored point, preserving dialogue and deliberate actions.
    pointing = {e["who"] for e in aims}
    b["do"][:] = [a for a in b["do"] if not (a.get("_generated7") and a["do"] == "gesture"
                                             and a["who"] in pointing)]
    for c in list(b["_protected"]):
        if c.get("exact_hold") or not c.get("important"):
            continue
        lead = {"shock":"surprised","sad":"worried","blushing":"nervous",
                "joy":"happy","terror":"surprised","angry":"sus"}.get(c["face"])
        if lead and c["at"] >= .22:
            protect(b, c["who"], c["at"]-.21, lead, .20, duration)
    b["_camera8"] = bool(cuts)
    if not cuts:
        return
    if aims:
        from camera_v8 import coverage
        coverage(b, cuts, lines, time, duration, aims)
    elif not b.get("props") and not b.get("signs") and not b.get("frames"):
        # Keep the listener in the opening of key dialogue, even on a short beat.
        names = list(b.get("place", {}))
        hero = b["_hero8"]
        if b.get("key_beat") and len(names)==2 and hero in names and all(
                hero not in (s["on"] if isinstance(s.get("on"),list) else [s.get("on")]) for s in cuts):
            cuts[0].pop("over", None)
            cuts[0].update(on=names, size=.6, height="chest", az=0, world_az=True, amount=.04)
        if b["_comic7"] and len(cuts)>1 and not lines:
            cuts[-1].update(move="push",amount=.13)
    b["_coverage"] = cuts


def local(state, v):
    t = anim.euler_matrix(state["joints"]["Torso"])
    return anim.mat_vec(anim.mat_mul(anim.euler_matrix((0,0,state["yaw"])),t),v)


def world(state, v):
    x,y,z = local(state,v)
    a,b,c = state["loc"]
    return (a+x,b+y,c+(z+3)*state["squash"])


def limb(state, part, end):
    pivot, half, center = anim.PARTS[part]
    matrix = anim.joint_matrix(part, state["joints"][part])
    offset = anim.mat_vec(matrix,(center[0],center[1],center[2]+half[2]*(1-2*end)))
    return world(state,tuple(a+b for a,b in zip(pivot, offset)))


def approach(a,b,weight):
    return a+weight*((b-a+math.pi)%(2*math.pi)-math.pi)


def aim_arm(s, side, goal, weight, lane=0):
    """Solve the long axis in torso coordinates, accounting for the offset block pivot."""
    part = ARM[side]
    origin = world(s, anim.PARTS[part][0])
    delta = [a-b for a,b in zip(goal,origin)]
    delta[2] /= s["squash"]
    x,y,z = (sum(i*j for i,j in zip(delta,local(s,basis)))
             for basis in ((1,0,0),(0,1,0),(0,0,1)))
    # The arm centre is displaced half a stud sideways from the joint.
    radius = max(.51, math.hypot(x,y))
    yaw = math.atan2(-x,y)+math.asin((.5 if side=="right" else -.5)/radius)
    swing = math.atan2(math.sqrt(radius*radius-.25),-z)+lane
    joint = s["joints"][part]
    for k, target in enumerate((swing,0,yaw)):
        joint[k] = approach(joint[k],target,weight)


def target_position(e, states):
    if e["target"]:
        target = states[e["target"]]
        return world(target,(0, .67 if e["target"]==e["who"] else 0, .33))
    return tuple((list(e["xy"])+[3.3])[:3])


def plant(s, foot, anchor):
    # Correct only the translation introduced by the new performance layer.
    current = limb(s,foot,1)
    x,y,z = s["loc"]
    s["loc"] = (x+clamp(anchor[0]-current[0],-.32,.32),
                y+clamp(anchor[1]-current[1],-.32,.32), z)
    s["loc"] = (*s["loc"][:2], -anim.lowest_point(s["joints"]))


def body(s, t, mood, pair, side, amount):
    torso = s["joints"]["Torso"]
    anxious = mood in ("worried","nervous","sad","blushing")
    lean = -1 if mood in ("shock","terror","surprised") else 1
    tilt = amount*side*(3 if anxious else 1.8)*RAD
    torso[0] -= amount*lean*(5 if anxious else 2.5)*RAD
    torso[1] += tilt
    for leg in ("Left Leg","Right Leg"):
        s["joints"][leg][1] -= tilt
        s["joints"][leg][0] += amount*lean*2*RAD
    if pair:
        torso[2] += side*amount*4*RAD


def gaze(s, goal, elapsed, weight):
    eye = eye_point(s)
    x,y,z = (b-a for a,b in zip(eye, goal))
    torso,head = (s["joints"][k] for k in ("Torso","Head"))
    yaw = approach(0,math.atan2(-x,y)-s["yaw"]-torso[2],1)
    pitch = math.atan2(z,max(.1,math.hypot(x,y)))-torso[0]
    follow = smooth((elapsed-.075)/.18)*weight
    head[2] = approach(head[2],clamp(yaw,-.68,.68),follow)
    head[0] = approach(head[0],clamp(pitch,-.46,.46),follow)
    if weight > .1:
        s["eyes"] = (round(clamp((yaw-head[2])/.32,-1,1)),round(clamp((pitch-head[0])/.22,-1,1)))


def perform(scene,actors,b,at):
    perf = scene.performance
    aims = b["_points8"]
    duration = scene.duration
    perf.update(v8=True,points8=aims, automatic8=b["_camera8"], accents8=[])
    blocked = set(b["_locked"])
    for a in b["do"]:
        if a["do"] in STATIC|CONTACT|TRAVEL|{"teleport","slide","ride","hop"}:
            blocked.add(a.get("who"))
            if isinstance(a.get("target"),str):
                blocked.add(a["target"])
    blocked.update(n for n,a in actors.items() if getattr(a,"held",[]))
    text = b["text"].lower()
    focus = b.get("focus")
    if not focus and re.search(r"(?:looked|stared|glanced) (?:down )?at (?:my|her|his|their) hands?",text):
        role = next((c["who"] for c in b["_protected"] if c.get("important")), b["_hero8"])
        focus = {"who":role,"hand":"right"}
    fx = b.get("face_fx")
    if not fx:
        m = re.search(r"\b(\w+) (went pale|turned red|started sweating|blushed)\b",text)
        if m:
            who = next((n for n,a in actors.items() if a.avatar==m[1] or n==m[1]
                        or (m[1]=="i" and n==b["_hero8"])),None)
            if who:
                fx = dict(who=who,kind={"went pale":"pale","started sweating":"sweat"}.get(m[2],"blush"),
                          at="w%d"%len(text[:m.start(2)].split()))
    for e in aims:
        if e["who"] in blocked:
            raise ValueError("Separate a targeted point from locked, held or travelling actions")
        if b["_audio8"]:
            perf["accents8"].append([e["peak"],"point"])
            if not any(abs(e["peak"]-at(a.get("at",0)))<.25 for a in b["do"] if a["do"]=="sfx"):
                scene.effect(e["peak"],"sfx",name="whoosh",gain=.22,automatic=True)
    if b["_comic7"] and b["_audio8"]:
        perf["accents8"].append([perf["lines"][-1][0] if perf["lines"] else .1,"comic"])
    original = scene.finish_frame
    anchors = {}
    orbits = {}
    def finish(frame,t,fps):
        if not t:
            anchors.clear()
            orbits.clear()
        original(frame,t,fps)
        states = frame["actors"]
        envelope = smooth(t/.24)*smooth((duration-t)/.28)
        for n in actors:
            if n in blocked:
                continue
            s = states[n]
            side = 1 if s["loc"][0]>0 else -1
            foot = "Left Leg" if side>0 else "Right Leg"
            anchors.setdefault(n,limb(s,foot,1))
            mood = s.get("expression") or s["face"]
            paired = n in b["_pair"]
            body(s,t,mood,paired,side,envelope)
            if paired and len(b["_pair"])==2:
                other = b["_pair"][1-b["_pair"].index(n)]
                if math.dist(s["loc"],states[other]["loc"])>4.1:
                    # Lean toward a partner or recoil without sliding the support foot.
                    s["joints"]["Torso"][1] -= side*RAD*envelope*(-4 if mood=="sad" else 4)
            if not s.get("mouth") and mood in ("happy","blushing","nervous","worried"):
                s["smile"] = clamp(s.get("smile",0)+.065*pulse(t,.12,.48),-1,1)
            if n not in {e["who"] for e in aims} and abs(s["loc"][2]) < .24 and abs(s["squash"]-1)<.07:
                plant(s,foot,anchors[n])
        for e in aims:
            start,end = e["start"],e["end"]
            if not start-.16 <= t <= end+.23:
                continue
            s = states[e["who"]]
            goal = target_position(e,states)
            strength = smooth((t-start)/max(.035,e["peak"]-start))*smooth((end+.22-t)/.22)
            if e["target"] != e["who"]:
                dx,dy = goal[0]-s["loc"][0],goal[1]-s["loc"][1]
                torso = s["joints"]["Torso"]
                turn = approach(0,math.atan2(-dx,dy)-s["yaw"],1)
                angle = (clamp(turn*.68,-1.06,1.06)-torso[2])*strength
                if e["resist"]:
                    angle -= math.sin(26*(t-start))*.14*strength
                # Counter-rotate the supporting leg, then restore its contact point.
                foot = "Left Leg" if s["loc"][0]>0 else "Right Leg"
                torso[2] += angle
                s["joints"][foot][2] -= angle
                plant(s, foot, anchors[e["who"]])
            gaze(s,goal,t-start+.16,smooth((t-start+.16)/.08)*smooth((end+.22-t)/.22))
            if e["target"] != e["who"]:
                head = s["joints"]["Head"]
                # Let the eyes complete the turn while preserving a three-quarter view.
                head[2] = approach(head[2], -.58*torso[2], strength)
            hands = list(ARM) if e["hand"]=="both" else [e["hand"]]
            for hand in hands:
                lane = (1 if hand=="left" else -1)*.27 if len(hands)>1 else (-.14 if e["target"]==e["who"] else 0)
                aim_arm(s,hand,goal,strength,lane)
            if e["resist"] and len(hands)==1:
                wrist = limb(s,ARM[hands[0]],.72)
                wrist = (wrist[0],wrist[1],wrist[2]-.76)
                aim_arm(s,OPPOSITE[hands[0]],wrist,strength*smooth((t-start-.11)/.2))
        if focus and focus["who"] in actors:
            s = states[focus["who"]]
            goal = (focus["xyz"] if "xyz" in focus else eye_point(states[focus["target"]])
                    if "target" in focus else limb(states[focus.get("owner",focus["who"])],
                                                   ARM[focus.get("hand","right")],.87))
            elapsed = t-at(focus.get("at",0))
            gaze(s,goal,elapsed,smooth(elapsed/.07)*smooth((duration-t)/.16))
        if fx and fx["who"] in actors:
            u = t-at(fx.get("at",0))
            if u>=0:
                states[fx["who"]]["fx8"] = [fx["kind"],smooth(u/.16)]
        if b["_camera8"]:
            from camera_v8 import move
            move(frame,aims,b["_comic7"],duration,orbits)
    scene.finish_frame = finish
