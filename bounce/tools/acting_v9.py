"""Plan-level acting continuity and final pose pass for Town Story V9."""
from collections import Counter, defaultdict, deque
import math
import re

import action_v9 as action
import camera_v9
from acting_v4 import STATIC, CONTACT, TRAVEL
from acting_v5 import protect
from acting_v8 import approach, eye_point, gaze, limb, plant, smooth

REST = {"lean_forward","awkward_pause","freeze","double_take","slump"}
CONTEXT = (
    (r"\b(?:sorry|apolog\w+|embarrass\w+|secret|crush|blush\w*)\b",
     ("awkward_pause","head_scratch","peek"), ("nervous","blushing","worried")),
    (r"\b(?:why|how|what|really|confused)\b", ("chin_touch","shrug","lean_forward"), ("thinking","confused")),
    (r"\b(?:suddenly|caught|gasp\w+|shocked|scream\w*)\b", ("gasp","flinch","double_take"), ("surprised","shock")),
    (r"\b(?:lost|cried|alone|sad|missed)\b", ("slump","awkward_pause"), ("sad","worried")),
    (r"\b(?:won|cheer\w*|smil\w+|laughed)\b", ("fist_pump","excited_bounce","lean_forward"), ("happy","joy")),
)
SETTLE = {"shock":"worried","terror":"worried","surprised":"thinking","blushing":"nervous",
          "angry":"determined","joy":"happy","sad":"worried","confused":"thinking"}


def prepare(plan, at):
    last = {"his":None,"her":None}
    masculine = {"rex","finn","principal_cole","mayor_grant","noir"}
    feminine = {"polly","zoe","miss_hart","mom","grandma_rose"}
    for b in plan["beats"]:
        text = b["text"].lower().replace("’","'")
        staged = b.get("place",{})
        for name in masculine & staged.keys():
            if re.search(r"\b"+re.escape(plan.get("cast",{}).get(name,name).replace("_"," "))+r"\b",text):
                last["his"]=name
        for name in feminine & staged.keys():
            if re.search(r"\b"+re.escape(plan.get("cast",{}).get(name,name).replace("_"," "))+r"\b",text):
                last["her"]=name
        pronouns={"his":last["his"],"her":last["her"],
                  "my":next((n for n,v in plan.get("cast",{}).items() if v=="noir"),"hero"),
                  "me":next((n for n,v in plan.get("cast",{}).items() if v=="noir"),"hero")}
        if not b.get("manual_direction"):
            action.prepare(b,at,pronouns)


def pinned(a):
    return any(a.get(k) for k in ("keep","important","lock_gesture","_solve9")) or "peak_at" in a


class Director:
    def __init__(self,settings):
        self.settings = settings
        self.faces = defaultdict(lambda: deque(maxlen=3))
        self.recent = defaultdict(lambda: deque(maxlen=4))
        self.seconds, self.active = Counter(), Counter()
        self.camera = []

    def direct(self,b,i,names,original,shots,lines,time,duration,choices):
        events = b["_actions9"] = action.events(b, original, time, duration)
        reserved = {n for e in events for n in (e["actor"], e["other"]) if n}
        fixed = set(b["_locked"]) | reserved
        fixed.update(a.get("who") for a in b["do"] if a.get("_invalid9"))
        fixed.update(a.get("target") or a.get("to") for a in b["do"] if a.get("_invalid9"))
        for a in original:
            if a["do"] in STATIC|CONTACT|TRAVEL|{"point","teleport","slide","grab_pull","look","look_at"}:
                fixed.add(a.get("who"))
                if isinstance(a.get("target"),str):
                    fixed.add(a["target"])
        b["_fixed9"] = sorted(fixed-{None})
        b["_carry9"] = []
        if i and self.settings.get("continuity",True):
            prior = self.settings["beats"][i-1]
            if prior.get("set")==b.get("set") and "_fixed9" in prior:
                b["_carry9"] = [n for n in names if n not in fixed and n not in prior["_fixed9"]
                                and n in prior.get("place",{}) and n in b.get("place",{})
                                and math.dist(prior["place"][n][:2],b["place"][n][:2])<.45
                                and abs(prior["place"][n][2]-b["place"][n][2])<24]
        b["_pair9"] = list(b.get("_pair") or [])
        polly = next((n for n in names if self.settings["cast"].get(n,n)=="polly"),None)
        if polly and b["_hero8"] in names and (self.settings.get("romance") or re.search(
                r"\b(?:crush|love|blush\w*|beside|together|date|like[sd]? me)\b", b["text"], re.I)):
            b["_pair9"] = [b["_hero8"],polly]
        context = next(((moves,faces) for pattern,moves,faces in CONTEXT if re.search(pattern,b["text"],re.I)),None)
        for n in names:
            self.seconds[n] += duration
        beats = b["_moves9"] = []
        for a in sorted(list(b["do"]),key=time):
            n = a.get("who")
            if not n or a["do"]!="gesture":
                continue
            start = time(a)
            length = min(duration-start,a.get("duration",a.get("dur",1.05)))
            generated = a.get("_generated7") and not pinned(a)
            if generated and n in reserved:
                if a.get("face"):
                    a.update(do="face")
                    a.pop("gesture",None)
                else:
                    b["do"].remove(a)
                continue
            if generated and n not in fixed:
                actor = next((who for x,y,who in lines if x<=start<y),names[0])
                pool = context[0] if context else choices.get(a.get("face"),(a["gesture"],))
                if n!=actor:
                    pool = ("lean_forward","double_take","awkward_pause","chin_touch")
                if a["gesture"] not in ("whisper","write","hand_over","grab_shoulder"):
                    ratio = (self.active[n]+.5*length)/max(.5,self.seconds[n])
                    a["gesture"] = min(pool,key=lambda g: (
                        (ratio>.40 and g not in REST) or (ratio<.32 and g in REST), self.recent[n].count(g),
                        g in b.get("_world",{}).get("recent_gestures",[])))
                a["intensity"] = min(1.05 if n==actor else .74,a.get("intensity",1.))
                if context and a.get("face") and a["face"] in context[1]:
                    a["face"] = min(context[1],key=self.faces[n].count)
            self.recent[n].append(a["gesture"])
            if a.get("face"):
                self.faces[n].append(a["face"])
            if a["gesture"] not in REST:
                self.active[n] += max(0,length)*.74
            if n not in fixed and not pinned(a) and length>.15:
                beats.append((n,start,start+length))
        # Preserve exact cue windows. Anticipation and recovery only fill gaps.
        for c in list(b["_protected"]):
            if c.get("important") and not c.get("exact_hold") and c["face"] in SETTLE:
                protect(b,c["who"],c["end"],SETTLE[c["face"]],.48,duration)
        responses = b["_listen9"] = []
        for x,y,speaker in lines:
            for j,n in enumerate(names):
                if n==speaker or n in fixed:
                    continue
                t = x+.12+.055*((i+j)%3)
                if y-t<.18:
                    continue
                responses.append((n,speaker,t,min(duration,y+.14)))
                if context and not any(a.get("who")==n and a.get("face") for a in original):
                    face = min(context[1],key=self.faces[n].count)
                    protect(b,n,t,face,.78,duration)
                    self.faces[n].append(face)
        camera_v9.sequence(b,i,i==len(self.settings["beats"])-1,shots,lines,duration,self.camera)


def window(t,x,y,fade):
    return smooth((t-x)/fade)*smooth((y-t)/fade)


def perform(scene,actors,b,at,previous,fps):
    perf = scene.performance
    events = b["_actions9"]
    for e in events:
        if e["kind"] in action.TRAVEL:
            arrival = next((end for n,t,end in perf.get("arrivals9",[])
                            if n==e["actor"] and abs(e["start"]-t)<.045),None)
            if arrival is not None:
                e.update(end=min(scene.duration,arrival),peak=min(scene.duration-.025,(e["start"]+arrival)/2))
    perf.update(v9=True,actions9=events,staging_errors9=b.get("_v9_window_errors",[]),carry9=b["_carry9"],listeners9=b["_listen9"],
                ending9=b.get("_ending9",[]), pair9=b["_pair9"])
    old = previous.bake(fps)["frames"][-1]["actors"] if previous else {}
    fixed = set(b["_fixed9"]) | {n for n,a in actors.items() if getattr(a,"held",None)}
    original = scene.finish_frame
    last, sides, anchors, contact_places = {}, {}, {}, {}
    def finish(frame,t,fps):
        if not t:
            last.clear()
            sides.clear()
            anchors.clear()
            contact_places.clear()
        original(frame,t,fps)
        states = frame["actors"]
        for j,n in enumerate(actors):
            s = states[n]
            if n in fixed or not s["vis"]:
                continue
            joints = s["joints"]
            phase = (t+b["_t0"])*2.35+1.7*j
            amount = window(t,0,scene.duration,.23)
            support = -1 if j%2 else 1
            foot = "Right Leg" if support==1 else "Left Leg"
            anchor = limb(s,foot,1)
            tilt = (.033*math.sin(phase)+.022*support)*amount
            joints["Torso"][1] += tilt
            joints[foot][1] -= tilt*.75
            joints["Head"][1] -= tilt*.45
            joints["Left Arm"][0] += .045*math.sin(phase-.25)*amount
            joints["Right Arm"][0] -= .032*math.sin(phase+.31)*amount
            blend = 0.
            for who,start,end in b["_moves9"]:
                if n!=who or not start-.18<=t<=end+.26:
                    continue
                pre = window(t,start-.18,start+.08,.11)
                trail = window(t,end-.12,end+.26,.17)
                joints["Torso"][0] += (.067*pre-.042*trail)*amount
                joints["Head"][0] += (.043*trail-.025*pre)*amount
                blend = max(blend,pre,trail)
            for who,other,x,y in b["_listen9"]:
                if n==who and x<=t<y:
                    w = window(t,x,y,.16)
                    gaze(s,eye_point(states[other]),t-x,w*.84)
                    joints["Head"][0] -= .084*window(t,x+.07,x+.47,.17)*w
            if n in b["_pair9"] and len(b["_pair9"])==2 and not b.get("focus"):
                partner = b["_pair9"][1-b["_pair9"].index(n)]
                w = window(t,.07+.13*(actors[n].avatar=="polly"),scene.duration,.28)
                # A staggered glance, a shy break, then renewed contact.
                shy = window(t,.52*scene.duration,.81*scene.duration,.16) if actors[n].avatar=="polly" else 0
                gaze(s,eye_point(states[partner]),t,w*(.68-.62*shy))
                joints["Head"][0] -= .13*shy
                joints["Head"][1] += .056*support*w
                joints["Torso"][0] -= .048*w
                if shy>.65:
                    s["eyes"] = (0,-1)
            for part in ("Left Arm","Right Arm","Head","Torso"):
                cur = joints[part]
                if n in old and t<.24 and old[n]["vis"]:
                    cur[:] = [approach(a,v,smooth(t/.24)) for a,v in zip(old[n]["joints"][part],cur)]
                if blend and (n,part) in last and part.endswith("Arm"):
                    cur[:] = [approach(v,a,blend*math.exp(-25/fps)) for a,v in zip(last[n,part],cur)]
                last[n,part] = list(cur)
            if abs(s["loc"][2])<.2 and abs(s["squash"]-1)<.06:
                plant(s,foot,anchor)
        action.animate(frame,events,sides,anchors,contact_places)
    scene.finish_frame = finish
