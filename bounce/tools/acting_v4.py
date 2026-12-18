"""V4 story direction. Preserve authored actions and V3 protected windows."""
import math
import re
from collections import Counter, defaultdict

import expression

SOCIAL = {"blushing", "love", "happy", "grin", "joy"}
STATIC = {"sleep","dead","hide","freeze","lie","sit","fall","ride","pose","loop"}
TRAVEL = {"run","walk","scurry","jump","fly","land","carry"}
CONTACT = {"give","hold","eat","hug","high_five","hand_over","grab","push"}


def theme(text):
    words = set(re.findall("[a-z]+", text.lower()))
    for mood, tokens in (
        ("fear","danger scared terrified panic screamed"),
        ("hurt","sorry sad tears hurt afraid cried"),
        ("surprise","shock suddenly froze revealed reveal"),
        ("warm","smiled laughing laughed happy saved promise"),
        ("shy","crush kiss love blush blushed closer date heartbeat"),
        ("tense","secret nervous worried lied lie hiding")):
        if words.intersection(tokens.split()):
            return mood
    return "quiet"


PALETTES = {
    "shy": ("blushing","nervous","happy"),
    "warm": ("happy","grin","blushing"),
    "fear": ("terror","shock","worried"),
    "hurt": ("sad","teary","worried"),
    "surprise": ("shock","confused","worried"),
    "tense": ("worried","thinking","nervous"),
    "quiet": ("neutral","thinking","neutral"),
}


class Director:
    def __init__(self, settings):
        self.cast = settings["cast"]
        self.state = {}
        self.history = defaultdict(Counter)
        self.romance = settings.get("romance", None)
        self.partner = settings.get("romantic_pair", ["noir","polly"])
        if not isinstance(self.partner,list) or len(self.partner)!=2 or len(set(self.partner))!=2:
            raise ValueError("romantic_pair requires two distinct avatar IDs")
        self.shy_until = -1

    def direct(self,b,names,locked,moving,original,windows,time,duration,i,shots):
        text = b["text"].lower()
        mood = theme(text)
        if mood == "shy" and re.search(r"\b(crush|kiss|love|date|heartbeat)\b", text):
            self.shy_until = i + 3
        pair = [n for avatar in self.partner for n in names if self.cast.get(n,n)==avatar]
        romantic = b.get("romance", self.romance)
        if romantic is None:
            labels = {s.get("text","").strip().lower() for s in b.get("signs",[])}
            romantic = (i <= self.shy_until or mood == "shy" or
                        bool(labels.intersection(self.partner)) and b.get("key_beat"))
        romantic = romantic and len(pair)==2 and len(names)==2 and not locked
        reveal = b.get("climax", b.get("key_beat") and (b.get("signs") or
                       re.search(r"\b(reveal|revealed|finally|truth|turns out)\b",text)))
        if romantic and reveal and mood not in ("fear","hurt"):
            mood = "shy"
        b["_pair"] = pair if romantic else []
        b["_peak"] = bool(reveal)
        b["_locked"] = sorted(locked)
        for n in names:
            if n in locked:
                continue
            own = sorted([a for a in b["do"] if a.get("who")==n],key=time)
            prev, last = self.state.get(n,(-2,"neutral"))
            inherited = last if prev==i-1 else "neutral"
            palette = PALETTES[mood]
            counts = self.history[n]
            def choose(options):
                def cost(face):
                    base = expression.ALIASES.get(face,face)
                    share = counts[base]/max(1,sum(counts.values()))
                    return (base!="neutral" and share>.35, face==inherited, options.index(face))
                return min(options,key=cost)
            for a in own:
                if not a.get("face") or a.get("_story") or a in original:
                    continue
                if any(c["who"]==n and c["at"]<=time(a)<c["end"] for c in b["_protected"]):
                    continue
                if a["face"] in ("thinking","confused","determined","sus","smug"):
                    a["face"] = choose(palette)
                if a["do"]=="gesture" and a["face"] in SOCIAL:
                    a["gesture"] = "peek" if a["face"]=="blushing" else "lean_forward"
            fixed = any(a in original and (a.get("face") or a["do"] in
                        ("react","shock","celebrate","tremble")) for a in own)
            fixed |= any(c["who"]==n for c in b["_protected"])
            if duration>2 and not any(c["who"]==n for c in b["_protected"]):
                gestures = [a for a in own if a in original and a["do"]=="gesture"]
                if gestures:
                    g = gestures[-1]
                    settle = time(g)+max(1.25,g.get("duration",.9)+.25)
                    if (not g.get("keep") and settle<duration-.5 and
                            not any(a.get("face") and time(a)>time(g) for a in own)):
                        own.append(self.face(b,n,settle,"happy" if romantic else "neutral"))
            sign = next((s for s in b.get("signs",[]) if s.get("over")==n),None)
            trigger = time({"at":sign["show"]}) if sign and sign.get("show") else .1
            # Keep the acted entrance, then play the reveal once its label actually appears.
            after_action = fixed and sign and trigger>.5 and all(
                time(a)+a.get("duration",.45)<=trigger for a in own
                if a in original and a.get("face"))
            if reveal and sign and trigger+.85<duration and (not fixed or after_action) and not any(
                    c["who"]==n for c in b["_protected"]):
                outcome = "blushing" if romantic or mood=="shy" else choose(palette)
                for t,face,length in [(trigger,"shock",.32),(trigger+.32,outcome,.48)]:
                    own.append(self.face(b,n,t,face))
                    b["_protected"].append(dict(who=n,face=face,at=t,end=t+length,important=True))
                if duration-trigger>1.65:
                    own.append(self.face(b,n,trigger+1.13,"happy" if romantic else "neutral"))
            elif not fixed and duration>.4:
                # Resolve old expressions even if this listener received no staging actions.
                first = next((a["face"] for a in own if a.get("face") and time(a)<.45),None)
                if not first:
                    own.append(self.face(b,n,.16,choose(palette)))
                if reveal and duration>.85 and n not in moving and not b.get("signs"):
                    start = .1
                    outcome = "blushing" if romantic else choose(palette)
                    for t,face in [(start,"shock"),(start+.32,outcome)]:
                        own.append(self.face(b,n,t,face))
                        b["_protected"].append(dict(who=n,face=face,at=t,
                            end=min(duration,t+(.32 if face=="shock" else .46)),important=False))
                elif romantic and duration>1.15 and mood in ("quiet","shy","warm"):
                    own.append(self.face(b,n,duration*.58,choose(("blushing","happy","grin"))))
                elif duration>1.6 and mood=="quiet" and inherited!="neutral":
                    own.append(self.face(b,n,duration*.68,"neutral"))
            faces = sorted([a for a in own if a.get("face")],key=time)
            t0 = 0
            for a in faces:
                counts[expression.ALIASES.get(inherited,inherited)] += max(0,time(a)-t0)
                t0,inherited = time(a),a["face"]
            counts[expression.ALIASES.get(inherited,inherited)] += max(0,duration-t0)
            self.state[n] = i,inherited
        if shots is not None:
            coverage(shots,b,names,locked,windows,duration,i,mood)

    @staticmethod
    def face(b,n,t,face):
        action = dict(who=n,do="face",at=t,face=face,_detail=True)
        b["do"].append(action)
        return action


def coverage(shots,b,names,locked,windows,duration,i,mood):
    # Keep physical reveals intact. Favor listener cutaways after a line ends.
    if not shots or b.get("signs") or any(a["do"] in CONTACT|TRAVEL for a in b["do"]):
        return
    cast = [n for n in names if n not in locked]
    if not cast:
        return
    pace = (.78 if i==0 else .86 if b["_peak"] or mood=="surprise" else
            1.42 if b["_pair"] else 1.24 if windows else 1.06)
    count = max(1,round(duration/pace))
    starts = [0.]
    for x,y,n in windows:
        if x>=.38 and duration-x>=.4:
            starts.append(x)
        if duration-y>=.52 and y-x>.42:
            starts.append(y)
    for j in range(1,count):
        t = duration*j/count
        if all(abs(t-x)>=.52 for x in starts):
            starts.append(t)
    clean = []
    for t in sorted(starts):
        if not clean or t-clean[-1]>=.36:
            clean.append(t)
    out = []
    for j,t in enumerate(clean):
        end = clean[j+1] if j+1<len(clean) else duration
        speaker = next((n for x,y,n in windows if x<end and y>t),None)
        prior = next((n for x,y,n in windows if 0<=t-y<.36),None)
        listener = next((n for n in cast if n!=prior),None) if prior else None
        who = speaker or listener or cast[j%len(cast)]
        wide = not speaker and not listener and j==0 and len(cast)==2 and (i%3==0 or b["_pair"])
        size = "medium" if wide else "xclose" if (b["_peak"] or i%4==1) and j else "close"
        if out and out[-1]["on"]==who and out[-1]["size"]==size:
            size = "medium" if size=="close" else "close"
        angle = (7,13,10,16)[(i+j)%4]
        out.append(dict(at=t,on=cast if wide else who,size=size,world_az=True,
                        az=0 if wide else (-angle if who==cast[0] else angle),
                        height="chest" if wide else "shoulder",move="pull" if wide else "push",
                        amount=.06 if wide else .16 if b["_peak"] else .09))
    shots[:] = out


def apply_scene(scene,actors,b,at):
    perf = scene.performance
    perf["v4"] = True
    perf["lines"] = [(at(x),at(y),n) for x,y,n in b.get("_lines",[])]
    perf["allow_dominant"] = b.get("allow_dominant",[])
    perf["cast_v4"] = list(actors)
    for n,a in actors.items():
        own = [d for d in b["do"] if d.get("who")==n]
        verbs = {d["do"] for d in own}
        if n in b.get("_locked",[]) or verbs & STATIC:
            continue
        partner = next((p for p in b.get("_pair",[]) if p!=n),None)
        if not partner and len(actors)==2:
            partner = next(k for k in actors if k!=n)
        install(a,actors.get(partner),own,b,at,perf["lines"],scene.duration)


def install(a,partner,own,b,at,lines,duration):
    intervals = [(at(d.get("at",0)),d.get("duration",d.get("dur",.85))) for d in own
                 if d["do"] in ("gesture","react") and not d.get("keep")]
    verbs = {d["do"] for d in own}
    free = (not verbs & (TRAVEL|CONTACT) and not getattr(a,"held",[]) and not hasattr(a,"fly_keys")
            and not any(d["do"] in TRAVEL|CONTACT for d in b["do"]))
    romantic = bool(b.get("_pair")) and partner is not None
    turns = [(x,y) for x,y,n in lines if n==a.name]
    seed = sum(map(ord,a.name))*.43
    side = 1 if partner and partner.value("root.x",0)<a.value("root.x",0) else -1
    explicit = any(d["do"] in ("look","look_at","turn") and not d.get("_detail") for d in own)
    if not explicit and partner:
        # Eyes arrive before the torso. A brief downward glance breaks sustained eye contact.
        cues = list(getattr(a,"eye_cues",[]))
        for x,y,n in lines:
            if n==partner.name and y-x>.3:
                cues.extend([(x+.06,side,0),(min(y,x+.44),0,0)])
        if romantic and duration>1:
            t = duration*(.34 if side>0 else .51)
            cues.extend([(t,-side,-1),(t+.19,side,0),(t+.42,0,0)])
        a.eye_cues = sorted(cues,key=lambda c:c[0])
    if free and b.get("blink",True) and a.blink and duration>1.1:
        for start,end,face in a.protected_faces:
            if face in ("worried","sad","blushing") and start>.12:
                a.blink_windows.append((start-.1,start-.025,"both"))
                break

    def filter_pose(p,t):
        speaking = max((max(0,min(1,1+(t-x)/.18,1+(y-t)/.18)) for x,y in turns),default=0)
        phase = (b["_t0"]+t)*2.65+seed
        if not free and verbs & {"jump","walk","run"} and not verbs & CONTACT and not explicit:
            # A delayed glance after landing or stopping, without altering foot placement.
            start = max(at(d.get("at",0)) for d in own if d["do"] in TRAVEL)
            if t>start+.9 and duration>start+1.45:
                if any(abs(a.value("root."+axis,t)-a.value("root."+axis,t-.08))>.02
                       for axis in ("x","y","z")):
                    return
                u = (t-start-.9)/(duration-start-.9)
                pulse = math.sin(math.pi*u)**2
                p["head.turn"] += side*10*pulse
                p["head.nod"] += 5*pulse*math.sin(2*math.pi*u)
                p["torso.roll"] += side*3*pulse
        if free:
            shift = math.sin(phase)
            p["root.x"] += .026*shift
            p["torso.roll"] += 1.8*shift
            p["torso.twist"] += 2.4*math.sin(phase-.4)
            p["lleg.raise"] -= shift*.85
            p["rleg.raise"] += shift*.85
            p["larm.swing"] += 2.8*math.sin(phase-.6)
            p["rarm.swing"] -= 2.2*math.sin(phase-.8)
            if not verbs & {"point","wave","look","shock","celebrate","speak_pose"}:
                last = max((x+d for x,d in intervals if x+d<=t),default=None)
                if last is not None and not any(x<=t<x+d for x,d in intervals):
                    u = min(1,(t-last)/.34)
                    recovery = u*u*(3-2*u)
                    upcoming = min((x for x,_ in intervals if x>t),default=t+1)
                    recovery *= min(1,(upcoming-t)/.16)
                    for arm in ("larm","rarm"):
                        for axis in ("raise","swing","twist"):
                            key = arm+"."+axis
                            p[key] *= 1-.84*recovery
            if partner and not explicit:
                listening = any(x<=t<y and n==partner.name for x,y,n in lines)
                lean = math.sin(math.pi*t/duration)
                p["torso.twist"] += side*lean*(5 if listening else 2)
                if romantic:
                    p["head.tilt"] += side*4*lean
                    p["torso.pitch"] += 3*lean
                    p["head.nod"] += 4*math.sin(2*math.pi*t/duration)*lean
            if not explicit:
                p["root.yaw"] = max(-30,min(30,(p["root.yaw"]+180)%360-180))
                base = p["root.yaw"]+p["torso.twist"]
                angle = base+p["head.turn"]
                limit = 43-11*speaking
                p["head.turn"] += max(-limit,min(limit,angle))-angle
        for start,end,face in a.protected_faces:
            if start<=t<end:
                pulse = math.sin(math.pi*(t-start)/(end-start))**2
                p["head.nod"] += pulse*(-3 if face in ("shock","joy") else 2)
                if b.get("_peak") and free:
                    p["torso.pitch"] += pulse*(-6 if face=="shock" else 4)
    a.pose_filter = filter_pose
