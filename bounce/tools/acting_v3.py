"""Story cues, performance continuity and frame-level direction for new episodes."""
import math
from collections import deque

# Preferred gestures, characteristic head pitch, reaction latency and flight rhythm.
PERSONALITY = {
    "noir": (("double_take","head_scratch","flinch"), 1, .13, 1.14),
    "polly": (("awkward_pause","peek","hide"), 4, .22, .86),
    "rex": (("interrupt","eye_roll","shrug"), -6, .10, 1.02),
    "finn": (("flinch","freeze","gasp"), 3, .08, 1.32),
    "zoe": (("chin_touch","lean_forward","explain"), 1, .24, .91),
    "miss_hart": (("explain","raise_hand","disagree"), 2, .19, .84),
    "principal_cole": (("freeze","disagree","fist_clench"), -3, .26, .75),
    "mom": (("lean_forward","explain","gasp"), 3, .17, .88),
    "grandma_rose": (("chin_touch","explain","shrug"), 5, .31, .68),
    "mayor_grant": (("raise_hand","explain","interrupt"), -4, .20, .80),
}


class Acting:
    def __init__(self, settings):
        self.cast = settings["cast"]
        self.last = {}
        self.recent = deque(maxlen=12)
        self.previous = {}

    def direct(self, b, names, locked, original, windows, time, duration, i, shots, choices):
        actions = b["do"]
        issues = []
        scripted = {id(a) for a in original}
        avatar = lambda n: self.cast.get(n,n)
        roles = {avatar(n): n for n in names}
        roles["i"] = roles.get("noir")
        if len(names)==2 and roles["i"]:
            partner = next(n for n in names if n!=roles["i"])
            roles["she" if avatar(partner) in ("polly","zoe","miss_hart","mom","grandma_rose") else "he"] = partner
        words = [w.lower().strip(".,!?\"“”':;") for w in b["text"].split()]
        candidates = []
        def cue(n, start, face, priority, hold=.46):
            if n in names and n not in locked:
                candidates.append((priority, n, max(0,start), face, hold))

        for a in original:
            if a.get("face") and (a["do"]=="face" or a.get("important")):
                cue(a["who"], time(a), a["face"], 4 if a.get("important") else 3,
                    float(a.get("min_hold",.42)))
        for mark in b.get("story_cues",[]):
            if mark["who"] not in names or mark["who"] in locked:
                issues.append(f"beat {i}: unavailable story cue actor {mark['who']}")
            cue(mark["who"],time(mark),mark["face"],5,float(mark.get("min_hold",.55)))
        for k,word in enumerate(words):
            if k >= len(b["_wt"]):
                break
            t = b["_wt"][k]-b["_t0"]
            speaker = next((n for x,y,n in windows if x-.01<=t<y),None)
            if word in ("sorry","apologized","apologised"):
                n = speaker or (roles.get(words[k-1]) if k else None)
                if n:
                    cue(n,t,"worried",2)
                    if duration-t>.95:
                        cue(n,t+.55,"sad",2,min(1.6,duration-t-.55))
            if k and word in ("smiled","grinned","laughed","panicked","cried","blushed","frowned"):
                n = roles.get(words[k-1])
                if words[k-1]=="i" and speaker:
                    n = speaker
                if n:
                    face = dict(smiled="grin",grinned="grin",laughed="happy",panicked="terror",
                                cried="sad",blushed="blushing",frowned="worried")[word]
                    cue(n,t,face,2,.65)
        # Resolve collisions by priority before the actor's own move layers add faces.
        locks = b["_protected"] = []
        for priority,n,t,face,hold in sorted(candidates,key=lambda c:(-c[0],c[2])):
            if hold<=0 or t>=duration:
                issues.append(f"beat {i}: invalid expression window for {n}")
                continue
            end = min(duration,t+hold)
            if priority>=4 and end-t+1e-6<hold:
                issues.append(f"beat {i}: extend beat to hold {n} {face} for {hold:.2f}s")
            clash = next((c for c in locks if c["who"]==n and t<c["end"] and end>c["at"]),None)
            if clash:
                if priority>=4 and face!=clash["face"]:
                    issues.append(f"beat {i}: conflicting protected faces for {n}")
                continue
            locks.append(dict(who=n,at=t,end=end,face=face,important=priority>=4))
        for c in locks:
            n,t = c["who"],c["at"]
            for a in list(actions):
                if a.get("who")!=n or not t-.04 <= time(a)<c["end"] or not a.get("face"):
                    continue
                if a["do"]=="face":
                    actions.remove(a)
                elif a["do"]=="gesture" and a["face"]!=c["face"]:
                    a["face"]=c["face"]
                    if a.get("gesture") in ("double_take","flinch","gasp","stumble") and c["face"] in ("happy","grin","sad"):
                        a["gesture"]="slump" if c["face"]=="sad" else "lean_forward"
            actions.append(dict(who=n,do="face",at=t,face=c["face"],_story=True))
        for n in names:
            if n in locked:
                continue
            prefs,pitch,delay,rhythm = PERSONALITY[avatar(n)]
            own = sorted([a for a in actions if a.get("who")==n],key=time)
            if n in self.last and duration>.55 and self.last[n][0]==i-1:
                # Preserve the previous reaction through the first few frames of a cut.
                for a in own:
                    if id(a) not in scripted and not a.get("_story") and a.get("face") and time(a)<.14:
                        a["at"]=.14
                        if a.get("duration"):
                            a["duration"]=min(a["duration"],duration-.14)
            for a in own:
                if a["do"]!="gesture":
                    continue
                start=time(a)
                if id(a) not in scripted:
                    options=choices.get(a.get("face"),(a["gesture"],))
                    last=self.previous.get(n,(-10,None))
                    if b["_t0"]+start-last[0]<1.15 or any(
                            x["do"] in ("hold","give","eat") and time(x)<=start for x in own):
                        b.setdefault("_rests",[]).append(start)
                        a["do"]="face"
                        a.pop("gesture",None)
                        continue
                    a["gesture"]=min(options,key=lambda g:(g==last[1],self.recent.count(g),g not in prefs))
                    a["intensity"]=min(1.08,a.get("intensity",.8)*(.85 if delay>.2 else 1.06))
                self.recent.append(a["gesture"])
                self.previous[n]=(b["_t0"]+start,a["gesture"])
            faces=[a for a in own if a.get("face")]
            if faces:
                self.last[n]=(i,max(faces,key=time)["face"])
            for x,y,speaker in windows:
                if n==speaker or y-x<delay+.22 or any(a["do"] in ("look","look_at") and id(a) in scripted for a in own):
                    continue
                for a in own:
                    if a["do"]=="look_at" and a.get("_detail") and a.get("target")==speaker and x<=time(a)<x+.3:
                        a["at"]=x+delay
                        a["duration"]=min(a["duration"],y-x-delay)
        b["_lines"]=windows
        if shots is not None:
            self.camera(b,shots,windows,time,duration)
        return issues

    def camera(self,b,shots,windows,time,duration):
        # Keep dialogue and physical reveals intact. Cut to reactions in the gaps.
        for j,s in enumerate(shots):
            t=time(s)
            end=time(shots[j+1]) if j+1<len(shots) else duration
            action=next((a for a in b["do"] if a["do"] in ("fly","land","give","jump")
                         and t<=time(a)<end),None)
            line=next((n for x,y,n in windows if x<end and y>t),None)
            cue=next((c for c in b["_protected"] if t<=c["at"]<end),None)
            if action and action["do"]=="jump":
                continue
            if action and not line:
                s.pop("over",None)
                if action["do"]=="give" and action.get("to"):
                    s.update(on=[action["who"],action["to"]],size=.5,az=0,height="chest",follow=False)
                else:
                    s.update(on=action["who"],size=.43,follow=True,move="pull",amount=.1,height="chest")
            elif cue and not line:
                s.update(on=cue["who"],size="close",height="shoulder",move="push",amount=.14)
            elif line:
                s.update(amount=.08 if end-t>1.3 else .12)
            elif b.get("key_beat") and s.get("size")=="close":
                s.update(move="push",amount=.22)


def apply_scene(scene, actors, beat, at, fps):
    if beat.get("manual_direction"):
        return
    scene.performance["v3"]=True
    # Convert story time to the local frame grid just like the action scheduler.
    protected=scene.performance["protected"]=[
        dict(c,at=at(c["at"]),end=min(scene.duration,at(c["end"])))
        for c in beat.get("_protected",[])]
    for name,a in actors.items():
        a.flight_v3=(beat["_t0"], PERSONALITY[a.avatar][3], scene.set)
        a.protected_faces=[(c["at"],c["end"],c["face"]) for c in protected if c["who"]==name]
        if name in beat.get("no_reaction",[]) or any(d.get("who")==name and d["do"] in
                ("sleep","freeze","dead") for d in beat["do"]):
            continue
        _,pitch,delay,rhythm=PERSONALITY[a.avatar]
        lines=[(at(start),at(end)) for start,end,n in beat.get("_lines",[]) if n==name]
        exchanges=[]
        for d in beat["do"]:
            if d["do"] in ("give","hold") and d["who"]!=name and (
                    d.get("to")==name or d["do"]=="hold" and len(actors)==2):
                exchanges.append(at(d.get("at",0))+delay)
        add_acting(a,pitch,delay,rhythm,lines,exchanges,beat["_t0"])


def add_acting(actor,pitch,delay,rhythm,lines,exchanges,clock):
    for t in exchanges:
        actor.eye_cues=getattr(actor,"eye_cues",[])+[(t,0,-1),(t+.26,0,0)]
    for start,end,face in actor.protected_faces:
        if face in ("worried","sad","blushing","nervous"):
            actor.eye_cues=getattr(actor,"eye_cues",[])+[(start,1 if pitch>0 else -1,-1),
                                                       (min(end,start+.25),0,0)]
    if hasattr(actor,"eye_cues"):
        actor.eye_cues.sort(key=lambda x:x[0])
    @actor.layer
    def acting(a,t):
        phase=(clock+t)*rhythm
        nod=pitch*.45
        lean=0
        for start,end in lines:
            if start<=t<end:
                u=(t-start)/(end-start)
                strength=math.sin(math.pi*u)
                nod+=strength*4*math.sin((t-start)*10)
                lean+=strength*4
        for start in exchanges:
            u=(t-start)/.55
            if 0<u<1:
                lean+=7*math.sin(math.pi*u)
                nod+=5*math.sin(math.pi*u*2)
        return {"head.nod":nod,"torso.pitch":lean,"head.tilt":1.4*math.sin(phase*2.2)}


def flight(actor,t,h):
    clock,rhythm,place=actor.flight_v3
    phase=(clock+t)*rhythm*3.4
    gain=min(1,h/1.5)
    swing=gain*math.sin(phase)
    lag=gain*math.sin(phase-.65)
    z=h+.16*gain*math.sin(phase*1.7)
    duck=0
    if place=="school_hall":
        duck=max(0,min(1,(z-5)/.7))
        z=min(z,5.75)
    return {"root.z":z,"root.x":.13*swing,"torso.roll":6*swing,
            "head.nod":9*duck-3*lag,"lleg.swing":12*lag,"rleg.swing":-9*lag,
            "larm.raise":12*gain+6*lag,"rarm.raise":12*gain-6*lag}


def check_frames(data):
    """Inspect the baked result after expression arbitration and contact solving."""
    import shots
    issues=[]
    for c in data["performance"]["protected"]:
        frames=[f for j,f in enumerate(data["frames"]) if c["at"]<=j/data["fps"]<c["end"]]
        visible=0
        for f in frames:
            state=f["actors"].get(c["who"])
            if not state or (state.get("expression") or state["face"])!=c["face"]:
                issues.append(f"{c['who']} lost {c['face']} at {f['t']}s")
                break
            if c["important"] and state["vis"]:
                x,y,z=state["loc"]
                u,v,d=shots.project(f["cam"],(x,y,z+4.5*state["squash"]))
                visible+=int(d>.1 and 0<u<1 and 0<v<1)
        if not frames or c["important"] and visible<math.ceil(.18*data["fps"]):
            issues.append(f"{c['who']} {c['face']} too short or off camera at {c['at']:.2f}s")
    return issues
