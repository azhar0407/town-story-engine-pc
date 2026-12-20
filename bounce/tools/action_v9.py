"""Action windows, prop ownership and independent, articulated world shadows."""
import math
import re

import numpy as np

import anim
import contact
from acting_v8 import ARM, limb, smooth, world

TRAVEL = {"run", "walk", "scurry", "carry"}
CONTACT = {"hand_over", "grab_sleeve", "grab_shoulder", "cap_pull"}
SOLVED = CONTACT | {"shadow"}
MOTIONS = {"point", "stretch", "stay", "slump", "wave", "grab"}
NEGATED = re.compile(r"\b(?:never|not|didn't|don't|won't|wouldn't|couldn't|doesn't|stopped|refused to)(?: even)? \w* $")
NEGATED = re.compile(r"\\b(?:never|not|didn't|don't|won't|wouldn't|couldn't|doesn't|stopped|refused to)(?: even)? \\w* $")
SHADOW_POINT = re.compile(r"\bshadow (?:also |then |suddenly )?point(?:s|ed|ing)?\b", re.I)


def kind(a):
    v = a["do"]
    if v in ("gesture", "react"):
        return a.get("gesture", v)
    return "hand_over" if v == "give" else v


def prepare(b, at, pronouns=None):
    pronouns = pronouns or {}
    text = b["text"]
    lower = text.lower().replace("’","'")
    words = re.findall(r"\b[\w']+\b",lower)
    shadow_match = re.search(r"\bshadow(?:'s shoulders)?\s+(point(?:s|ed|ing)?|stretch(?:es|ed|ing)?|sagged|slumped|waved|stayed|grabbed)\b",lower)
    if shadow_match and NEGATED.search(lower[:shadow_match.start(1)]):
        shadow_match = None
    owner = None
    if shadow_match:
        prefix = lower[:shadow_match.start()]
        named = re.search(r"\b(rex|finn|polly|zoe|noir)(?:'s)?\s+shadow\b",prefix)
        if named:
            owner = named[1]
        else:
            owner = pronouns.get("her" if re.search(r"\bher\b",prefix) else "his" if re.search(r"\bhis\b",prefix) else "my")
        if owner and owner not in b.get("place",{}):
            owner = None
        motion_word = shadow_match[1]
        motion = ("point" if motion_word.startswith("point") else
                  "stretch" if motion_word.startswith("stretch") else
                  "slump" if motion_word in ("sagged","slumped") else
                  "wave" if motion_word.startswith("waved") else
                  "stay" if motion_word.startswith("stayed") else "grab")
        current = [a for a in b.get("do",[]) if a.get("who")==owner]
        match = next((a for a in current if
                      a["do"]=="point" or a.get("gesture") in (motion,"slump" if motion=="slump" else "")),None)
        dest = None
        if motion=="point":
            words_after = lower[shadow_match.end():]
            target_word = re.search(r"\b(?:straight |right back )?(?:at|to) (polly|rex|finn|zoe|noir|me|him|her)\b",words_after)
            dest = target_word[1] if target_word else None
            dest = pronouns.get(dest,dest)
            aliases = {"noir":next((n for n,v in b.get("place",{}).items() if v=="noir"),"hero"),
                       "me":next((n for n,v in b.get("place",{}).items() if v=="noir"),"hero")}
            dest = aliases.get(dest,dest)
        elif motion=="grab":
            dest = next((n for n in b.get("place",{}) if n!=owner and b.get("cast",{}).get(n,n)=="noir"),None)
            dest = dest or next((n for n in b.get("place",{}) if n!=owner and n=="hero"),None)
        if match and motion in ("point","slump"):
            match.update(do="shadow",motion=motion)
            if dest:
                match["target"]=dest
        elif owner:
            verb_i = len(re.findall(r"\b[\w']+\b",lower[:shadow_match.start(1)]))
            action = dict(who=owner,do="shadow",motion=motion,at=f"w{max(0,verb_i)}",
                          duration=float(b.get("shadow_action_duration",1.35)))
            if dest:
                action["target"]=dest
            b.setdefault("do",[]).append(action)
    cap = re.search(r"\b(?:pull(?:s|ed|ing)?|tugg?ed|adjust(?:s|ed|ing)?) (?:my|his|her|their) (?:cap|hat)\b",lower)
    if cap and not NEGATED.search(lower[:cap.start()]):
        who = (next((n for n,v in b.get("cast",{}).items() if v=="noir"),None) if re.search(r"\bmy\b",cap[0])
               else pronouns.get("his" if "his" in cap[0] else "her" if "her" in cap[0] else "their"))
        who = who if who in b.get("place",{}) else next((n for n in b.get("place",{}) if b.get("cast",{}).get(n,n)=="noir"),"hero")
        if who and not any(a.get("who")==who and a["do"]=="cap_pull" for a in b.get("do",[])):
            word_i = len(re.findall(r"\b[\w']+\b",lower[:cap.start()]))
            b.setdefault("do",[]).append(dict(who=who,do="cap_pull",peak_at=f"w{word_i+1}",duration=.9))
    for a in b.get("do", []):
        if a["do"] == "point" and SHADOW_POINT.search(b["text"]) and not a.get("physical"):
            a.update(do="shadow", motion="point")
        k = kind(a)
        if k not in SOLVED or b.get("manual_direction"):
            continue
        target = a.get("target") or a.get("to")
        motion = a.get("motion", "point")
        if k == "shadow" and motion not in MOTIONS:
            raise ValueError("unknown shadow motion " + str(motion))
        paired = k in CONTACT - {"cap_pull"} or (k == "shadow" and motion == "grab")
        if paired or target:
            if not isinstance(target, str) or target not in b["place"] or target == a["who"]:
                raise ValueError(f"{k} requires a different, staged target")
        if k == "shadow" and motion == "point" and not target and not a.get("xy"):
            raise ValueError("shadow point requires a target or world xy")
        requested = float(a.get("duration", a.get("dur", 1.35)))
        beat_length = b["_t1"]-b["_t0"]
        start = at(b,a.get("at",0),b["_t0"])
        word_peak = isinstance(a.get("at"),str) and re.fullmatch(r"w\\d+",a["at"])
        has_peak = "peak_at" in a or word_peak
        peak = at(b,a.get("peak_at",a.get("at")),b["_t0"]) if has_peak else None
        if has_peak and peak is not None:
            length = min(requested,beat_length, max(0.,peak)/.46,
                         max(0.,beat_length-peak)/.54)
        else:
            length = min(requested,beat_length-start)
        if length < .55:
            b.setdefault("_v9_window_errors",[]).append(
                f"{a.get('who')} {k} has only {max(0,length):.2f}s before this beat ends")
            a["_invalid9"] = True
            a["_solve9"] = True
            continue
        timing_error = 0.
        if has_peak:
            start = max(0.,min(peak-.46*length,beat_length-length))
            timing_error = start+.46*length-peak
        else:
            start = min(start,beat_length-length)
        a.update(_solve9=True,_length9=length,_peak9=(peak if peak is not None else start+.46*length),
                 _peak_error9=timing_error,at=round(start,4),duration=round(length,4))


def events(b, originals, clock, duration):
    result = []
    for a in originals:
        k = kind(a)
        if a.get("_invalid9") or (not a.get("_solve9") and k not in TRAVEL):
            continue
        t = clock(a)
        n = a["who"]
        target = a.get("target") or a.get("to")
        goal = a.get("xy")
        if k in TRAVEL:
            goal, target = target, None
            # Reserve the shot through the next authored action. The bake uses
            # the walk track's measured arrival, including acceleration.
            length = duration-t
        else:
            length = a["_length9"]
        peak = a.get("_peak9",clock({"at":a["peak_at"]}) if "peak_at" in a else t+.46*length)
        end = t+length
        item = a.get("item", "cookie" if a["do"]=="give" else "phone")
        until = clock({"at":a["until"]}) if "until" in a else duration
        result.append(dict(kind=k, actor=n, other=target, start=t, peak=peak, end=end,
                           until=until, id=f"v9_{len(result)}", item=item, xy=goal,
                           motion=a.get("motion","point"), hand=a.get("hand", "auto"), timing_error=a.get("_peak_error9",0.),
                           floor=float(a.get("floor", 0.)), length=length))
    return sorted(result, key=lambda e:e["start"])


def nearest(s, goal):
    return min((-1,1), key=lambda side: math.dist(contact.point(s,side),goal))


def solve(frame, e, weight, sides):
    t = frame["t"]
    a = frame["actors"][e["actor"]]
    other = frame["actors"].get(e["other"])
    k, key = e["kind"], e["id"]
    if not other:
        # Local brim follows the actual animated head, including a small dip.
        a["joints"]["Head"][0] -= .13*weight
        offset = anim.mat_vec(anim.joint_matrix("Head",a["joints"]["Head"]), (0, .92, .82))
        goal = np.array(world(a, tuple(i+j for i,j in zip(anim.PARTS["Head"][0],offset))))
        side = -1 if e["hand"]=="left" else 1
    else:
        if key not in sides:
            sides[key] = nearest(a,other["loc"]), nearest(other,a["loc"])
        side, receiver = sides[key]
        p, q = contact.point(a,side), contact.point(other,receiver)
        axis = (q-p)/max(.01,math.dist(q,p))
        if k == "hand_over":
            forward = np.array([-axis[1],axis[0],0.])
            if forward[1] < 0:
                forward *= -1
            span = max(0., math.dist(p,q)*.5-.38)
            reach = math.sqrt(max(.04,1.69**2-span**2))
            mid = (p+q)*.5+forward*(reach*.96)-np.array([0,0,.28*reach])
            goal = mid-.38*axis
            dest = mid+.38*axis
            right = contact.reach(other,receiver,dest,weight,max_nfev=70,stiffness=.012,x_scale="jac")
        else:
            part = "Right Arm" if receiver==1 else "Left Arm"
            goal = np.array(limb(other,part,.33 if k=="grab_sleeve" else .08))
    hand = contact.reach(a,side,goal,weight,max_nfev=70,stiffness=.012,x_scale="jac")
    if k == "hand_over":
        if t>=e["end"]:
            right = contact.reach(other,receiver,dest,1,max_nfev=70,stiffness=.012,x_scale="jac")
            pos = right
            error = math.dist(right,dest)
        else:
            u = smooth((t-e["peak"]+.17)/.34)
            pos = hand*(1-u)+right*u
            error = max(math.dist(hand,goal),math.dist(right,dest))
        frame.setdefault("contact_props",{})[key] = pos.tolist()
    else:
        pos, error = hand, math.dist(hand,goal)
    frame.setdefault("contacts9",{})[key] = dict(pos=pos.tolist(), error=round(error,4),
                                                 owner=e["actor"] if t<e["peak"] else e["other"])


def shadow(frame, e, weight, anchors):
    """Six blocks, independent silhouette on the set floor. One rig per owner."""
    s = frame["actors"][e["actor"]]
    name = e["actor"]
    motion = e["motion"]
    xy = s["loc"][:2]
    anchors.setdefault(e["id"],xy)
    if motion == "stay":
        xy = anchors[e["id"]]
    z = e["floor"]+.028
    def pt(x,y):
        return (xy[0]+x, xy[1]+y, z)
    span = 1+.6*weight if motion=="stretch" else 1
    lean = .8*weight if motion=="slump" else 0
    hip, neck = pt(0,1.65*span), pt(lean,3.05*span-.55*lean)
    parts = [(pt(d*.54,.04),pt(d*.46,1.8*span),.81) for d in (-1,1)]
    parts += [(hip,neck,1.84),(neck,pt(lean,neck[1]-xy[1]+.92),1.48)]
    target = frame["actors"].get(e["other"])
    goal = target["loc"] if target else e["xy"]
    side = {"left":-1,"right":1}.get(e["hand"],1 if not goal or goal[0]>=xy[0] else -1)
    for d in (-1,1):
        start = (neck[0]+d*.95, neck[1]-.24, z)
        rest = (start[0]+d*.48,start[1]-1.42,z)
        end = rest
        if d==side or e["hand"]=="both":
            if motion in ("point","grab"):
                tip = (goal[0],goal[1],z)
                if motion=="grab":
                    limb_name = "Left Arm" if nearest(target,s["loc"])==-1 else "Right Arm"
                    tip = limb(target,limb_name,.32)
                fraction = 1 if motion=="grab" else min(1,2.65/max(.01,math.dist(start,tip)))
                end = tuple(x+(a+(b-a)*fraction-x)*weight for x,a,b in zip(rest,start,tip))
            elif motion=="wave":
                angle = .65*math.sin(14*(frame["t"]-e["start"]))
                end = (rest[0]+d*weight*(.55+angle),rest[1]+2.75*weight,z)
            frame.setdefault("shadow_tips9",{}).setdefault(e["id"],[]).append(end)
        parts.append((start,end,.68))
    frame.setdefault("shadows9",{})[name] = parts


def animate(frame, actions, sides, anchors, contact_places):
    t = frame["t"]
    for e in actions:
        if e["kind"] not in CONTACT or not e["other"] or t<e["start"]:
            continue
        finish = e["until"] if e["kind"]=="hand_over" else e["end"]+.24
        if t>finish:
            continue
        key=e["id"]
        if key not in contact_places:
            contact_places[key]={n:(np.array(frame["actors"][n]["loc"][:2]),frame["actors"][n]["yaw"])
                                 for n in (e["actor"],e["other"])}
        base=contact_places[key]
        a,b=(frame["actors"][n] for n in (e["actor"],e["other"]))
        delta=np.array(base[e["other"]][0])-np.array(base[e["actor"]][0])
        gap=np.linalg.norm(delta)
        u=smooth((t-e["start"])/max(.22,e["peak"]-e["start"]))
        if e["kind"]!="hand_over" and t>e["end"]:
            u*=smooth((finish-t)/.24)
        if gap>1.85:
            move=min((gap-1.72)*.5,2.2)*u
            direction=delta/gap
            a["loc"]=(float(base[e["actor"]][0][0]+direction[0]*move),
                      float(base[e["actor"]][0][1]+direction[1]*move),float(a["loc"][2]))
            b["loc"]=(float(base[e["other"]][0][0]-direction[0]*move),
                      float(base[e["other"]][0][1]-direction[1]*move),float(b["loc"][2]))
        for actor,vector in ((a,delta),(b,-delta)):
            goal_yaw=math.atan2(-vector[0],vector[1])
            old_yaw=base[actor["name"]][1] if "name" in actor else actor["yaw"]
            actor["yaw"]=old_yaw+u*((goal_yaw-old_yaw+math.pi)%(2*math.pi)-math.pi)
    t = frame["t"]
    active = {}
    for e in actions:
        k = e["kind"]
        start, end = e["start"], e["end"]
        if k == "shadow":
            if t>=start and t<e["until"]:
                active[e["actor"]] = e
            continue
        if k not in CONTACT or t<start or t>= (e["until"] if k=="hand_over" else end):
            continue
        duration = e["length"]
        w = smooth((t-start)/(.34*duration))*smooth((end-t)/(.23*duration))
        solve(frame,e,w,sides)
    for e in active.values():
        w = smooth((t-e["start"])/(.42*e["length"]))
        if e["motion"] not in ("stay","stretch"):
            w *= smooth((e["end"]-t)/(.22*e["length"]))
        shadow(frame,e,w,anchors)
