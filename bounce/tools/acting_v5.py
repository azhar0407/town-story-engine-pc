"""V5. Plan narrative cues in beat time, then check them on the final frame grid."""
from collections import Counter, defaultdict, deque
import math
import re

import jump
import performance
from acting_v3 import PERSONALITY
from acting_v4 import CONTACT, STATIC, TRAVEL
from video_defaults import OFFICIAL

PHYSICAL = TRAVEL | CONTACT | {"teleport", "slide", "ride", "hop", "drop"}
EMOTIONS = {"sad", "teary", "blushing", "worried", "grin", "angry", "terror", "shock", "joy", "happy", "nervous"}
REACTIONS = {
    "went quiet": "shock", "fell silent": "shock", "froze": "shock",
    "turned pink": "blushing", "turned red": "blushing", "blushed": "blushing",
    "wasn't smiling": "sad", "stopped smiling": "sad", "sighed": "deadpan",
    "laughed": "joy", "gasped": "shock", "grinned": "grin", "cried": "sad",
    "frowned": "worried", "smiled": "happy",
}
APPROACH = re.compile(r"\b(?:stepped closer|moved closer|walked (?:toward|towards)|took (?:one|a)(?: more| tiny)? step)\b")
JUMP = re.compile(r"\b(?:jump(?:ed|s)?|leap(?:s|t)?|leapt|flew|flying|feet left the ground)\b")


def word_time(b,index):
    return b["_wt"][min(index,len(b["_wt"])-1)]-b["_t0"]


def subjects(b, cast):
    """Only match direct narrated actions. Avoid requests and quoted claims."""
    text = re.sub(r'["“][^"”]*["”]',lambda m:" "*len(m[0]),b["text"].lower()).replace("’","'")
    for avatar in OFFICIAL:
        label = avatar.replace("_"," ")
        pattern = r"\b"+re.escape(label)+r"\s+("+"|".join(REACTIONS)+r")\b"
        for match in re.finditer(pattern,text):
            role = next((n for n in b.get("place",{}) if cast.get(n,n)==avatar),None)
            role = role or next((n for n,v in cast.items() if v==avatar),avatar)
            index = len(b["text"][:match.start()].split())
            yield role, word_time(b,index), REACTIONS[match[1]]


def place_reaction(b,role,cast,previous):
    """Only introduce an already established supporting actor on a clear mark."""
    places = b.get("place",{})
    if role in places or any(role in (a.get("who"),a.get("target"),a.get("to")) for a in b["do"]):
        return
    if (not places or role not in previous or cast.get(role,role) not in OFFICIAL or b.get("shots")
            or b.get("signs") or any(a["do"] in PHYSICAL for a in b["do"])
            or cast.get(role,role)=="noir" or len(places)>2):
        return
    xs = [p[0] for p in places.values()]
    for mark in (previous[role], [min(xs)-4.5,0,-14], [max(xs)+4.5,0,14]):
        if all(math.dist(p[:2],mark[:2])>=4.3 for p in places.values()):
            places[role] = list(mark[:3])
            return


def jump_timing(d,default):
    height = d.get("height") or default
    p = jump.P
    takeoff = sum(p[k] for k in ("crouch_fr","crouch_hold_fr","unroll_fr"))*jump.F
    air = p["air_fr"]*jump.F*math.sqrt(max(.15,height)/p["clearance"])
    return takeoff+air/2,takeoff+air


def prepare(plan,at):
    """Run before action generation so cameras and movement use the same timings."""
    cast = plan["cast"]
    last = defaultdict(dict)
    variations = Counter()
    for i,b in enumerate(plan["beats"]):
        if b.get("manual_direction"):
            if any(a["do"]=="teleport" for a in b.get("do",[])):
                raise ValueError(f"beat {i}: use V5 direction for teleport")
            continue
        actions = b.setdefault("do",[])
        places = b.get("place",{})
        duration = b["_t1"]-b["_t0"]
        previous = last[b.get("set","baseplate")]
        b["_reactions"] = []
        b["_notes"] = []
        text = b["text"].lower()
        for n,t,face in sorted(subjects(b,cast),key=lambda cue:cue[1]):
            if n in b.get("no_reaction",[]) or n in b.get("offscreen",[]):
                continue
            place_reaction(b,n,cast,previous)
            b["_reactions"].append(dict(who=n,at=t,face=face))
        marks = dict(places)
        def clock(v):
            return at(b,v,b["_t0"])
        for a in actions:
            verb = a["do"]
            if verb=="sfx":
                continue
            if verb=="react":
                # Resolve the authored emotion before scaling movement intensity.
                a.setdefault("face",performance.emotion(a))
            if verb in ("jump","gesture","react","teleport"):
                peak = a.get("peak_at")
                if verb=="jump":
                    apex,land = jump_timing(a,(.85,1.15,.72,1.35)[i%4])
                    if peak is None and not a.get("lock_time"):
                        matches = list(JUMP.finditer(text))
                        if matches:
                            hit = min(matches,key=lambda m:abs(word_time(b,len(text[:m.start()].split()))-
                                                              clock(a.get("at",0))-apex))
                            peak = word_time(b,len(text[:hit.start()].split()))
                    if peak is not None:
                        a["at"] = max(0,min(clock(peak)-apex,duration-land-.08))
                        a["_landing"] = a["at"]+land
                elif peak is not None:
                    kind = a.get("gesture")
                    rise = (.44 if kind in ("slump","chin_touch","head_scratch","peek")
                            else .28 if kind in ("flinch","gasp","interrupt","freeze") else .34)
                    delay = 0 if verb=="teleport" else rise*a.get("duration",a.get("dur",.95))
                    a["at"] = max(0,clock(peak)-delay)
                if peak is not None:
                    a["_peak_at"] = clock(peak)
                if verb=="teleport":
                    a.setdefault("at",min(.32,duration*.32))
        for a in sorted(actions,key=lambda action:clock(action.get("at",0))):
            verb = a["do"]
            if verb not in ("walk","run","teleport","approach","retreat"):
                continue
            n = a["who"]
            target = a.get("toward") or a.get("away_from")
            if verb in ("teleport","approach","retreat"):
                target = target or a.get("target")
            if verb=="walk" and not target and len(places)==2 and APPROACH.search(text) and not a.get("lock_path"):
                target = next((k for k in places if k!=n),None)
            if verb=="teleport":
                a["_variant"] = variations[verb]%3
                variations[verb] += 1
                a.setdefault("_peak_at",clock(a["at"]))
            if not target:
                if verb in ("approach","retreat","teleport") and not a.get("to"):
                    raise ValueError(f"beat {i}: {verb} needs a target or destination")
            else:
                if n==target or n not in places or target not in places:
                    raise ValueError(f"beat {i}: place both {n} and {target} for directed travel")
                start,end = marks[n][:2],marks[target][:2]
                gap = math.dist(start,end)
                away = bool(a.get("away_from") or verb=="retreat")
                a["_relation"] = dict(target=target,away=away)
                if a.get("lock_path") and not a.get("to"):
                    raise ValueError(f"beat {i}: lock_path requires a destination")
                if not a.get("lock_path"):
                    step = float(a.get("distance",3 if verb=="teleport" else 1.65))
                    if step<=0 or gap<.001:
                        raise ValueError(f"beat {i}: invalid travel distance or overlapping marks")
                    if not away:
                        step = min(step,max(0,gap-max(3.1,float(a.get("clearance",3.7)))))
                    if step<.25:
                        b["_notes"].append(f"allow more starting space for {n} to approach {target}")
                    sign = -1 if away else 1
                    a["to"] = [x+sign*(y-x)*step/gap for x,y in zip(start,end)]
                    if verb!="teleport" and step<.25:
                        a["do"]="nod"
                        a.pop("to",None)
                        continue
            if verb in ("approach","retreat"):
                a["do"]="walk"
            if a.get("to") and n in marks:
                marks[n]=[*a["to"][:2],marks[n][2]]
        previous.update(marks)


def protect(b,n,start,face,hold,duration):
    """Fill an unclaimed expression interval without displacing stronger story cues."""
    start = max(0,start)
    end = min(duration,start+hold)
    for cue in b["_protected"]:
        if cue["who"]!=n or start>=cue["end"] or end<=cue["at"]:
            continue
        if cue["at"]<=start:
            return
        end = min(end,cue["at"])
    if end-start>=.18:
        b["_protected"].append(dict(who=n,at=start,end=end,face=face,important=False))


def emotions(b,original,locked,time,duration):
    locks = b["_protected"]
    marks = list(b.get("story_cues",[]))+list(original)
    for c in locks:
        if c["face"] not in EMOTIONS:
            continue
        if any(m.get("who")==c["who"] and m.get("exact_hold") and
               abs(time(m)-c["at"])<.02 for m in marks):
            c["exact_hold"]=True
            continue
        limits = [duration]+[v["at"] for v in locks if v["who"]==c["who"] and v["at"]>c["at"]]
        limits += [time(m) for m in marks if m.get("who")==c["who"] and m.get("face")
                   and m["face"]!=c["face"] and time(m)>=c["end"]]
        c["end"] = max(c["end"],min(min(limits),c["at"]+1.05))
    for cue in b["_reactions"]:
        if cue["who"] not in locked:
            protect(b,cue["who"],cue["at"],cue["face"],.94,duration)
    for a in original:
        if "_landing" in a and a["who"] not in locked and not a.get("face"):
            # Carry the startled look through impact, then let the next reaction take over.
            start = max(time(a),a["_peak_at"]-.13)
            protect(b,a["who"],start,"shock",a["_landing"]+.26-start,duration)
        if a.get("who") in locked or a.get("face") not in EMOTIONS or a["do"] not in ("gesture","react"):
            continue
        start = time(a)
        next_key = min([duration]+[time(m) for m in marks if m.get("who")==a["who"]
                        and m.get("face") and time(m)>start])
        protect(b,a["who"],start,a["face"],min(next_key-start,.83),duration)


class Director:
    def __init__(self,plan):
        self.cast = plan["cast"]
        self.counts = Counter()
        self.history = defaultdict(lambda:deque(maxlen=3))
        self.last = len(plan["beats"])-1

    def direct(self,b,names,locked,original,windows,time,duration,i,shots,choices):
        b["_reactions"] = [r for r in b["_reactions"] if r["who"] not in locked]
        for r in b["_reactions"]:
            if r["who"] not in names:
                b["_notes"].append(f"stage named reaction for {r['who']} or mark offscreen")
        b["_reactions"] = [r for r in b["_reactions"] if r["who"] in names]
        emotions(b,original,locked,time,duration)
        punch = b.get("punchline",i==self.last and bool(windows))
        if punch and windows:
            start,end,speaker = windows[-1]
            b["_punch"] = (start,end,speaker)
            lead = [a for a in b["do"] if a.get("who")==speaker and a["do"]=="gesture"
                    and start-.72<time(a)<start and not a.get("lock_time") and "peak_at" not in a]
            if lead:
                a = max(lead,key=time)
                a["at"] = max(0,start-.13)
                a["duration"] = min(a.get("duration",.95),duration-a["at"])
            for listener in names:
                if listener!=speaker and listener not in locked and duration-end>.43:
                    protect(b,listener,end+.14,"shock",.55,duration)
        for a in b["do"]:
            n = a.get("who")
            if n in locked or a["do"] not in ("gesture","react"):
                continue
            avatar = self.cast.get(n,n)
            prefs = PERSONALITY[avatar][0]
            face = a.get("face","neutral")
            if a["do"]=="gesture":
                if a not in original:
                    options = choices.get(face,())
                    if face=="neutral":
                        options = prefs
                    if options:
                        recent = self.history[avatar]
                        a["gesture"] = min(options,key=lambda g:(g in recent,g not in prefs,self.counts[g]))
            kind = a.get("gesture",face)
            self.history[avatar].append(kind)
            a["_variant"] = self.counts[avatar,kind]%3
            self.counts[avatar,kind] += 1
            self.counts[kind] += 1
            if a not in original or "intensity" not in a:
                a["intensity"] = 1.1 if face in ("terror","shock","angry","joy") else .86 if face in ("sad","worried") else .97
        if shots is not None and not b.get("signs"):
            coverage(b,shots,names,locked,windows,time,duration,i)


def coverage(b,shots,names,locked,windows,time,duration,index):
    available = [n for n in names if n not in locked]
    if not available:
        return
    physical = [d for d in b["do"] if d["do"] in PHYSICAL]
    timed = [d for d in physical if d["do"] in ("jump","teleport") or d.get("_relation")]
    if physical and (not timed or len(physical)>1):
        return
    if timed:
        a = timed[0]
        n = a["who"]
        target = a.get("_relation",{}).get("target")
        start = time(a)
        if a["do"]=="jump":
            _,land = jump_timing(a,(.85,1.15,.72,1.35)[index%4])
            finish = start+land+.20
        else:
            finish = start+(.53 if a["do"]=="teleport" else .96)
        if windows:
            return
        out = []
        if start>.88:
            out.append(dict(on=n,at=0,size="close",height="shoulder",move="push",amount=.13))
        shot_start = max(0,start-.32) if out else 0
        if target:
            out.append(dict(at=shot_start,on=[n,target],size=.58,height="chest",world_az=True,
                            az=0,move="push",amount=.06,follow=False))
        else:
            out.append(dict(at=shot_start,on=n,size=.41,height="ground",move="pull",
                            amount=.10,follow=a["do"]=="jump",az=5))
        if duration-finish>.43:
            focus = next((c["who"] for c in b["_protected"] if c["important"] and
                          c["at"]<duration and c["end"]>finish),None)
            who = focus or (target if a.get("_variant")==1 else None) or n
            out.append(dict(at=finish,on=who,size="close",height="shoulder",
                            move="push",amount=.13,world_az=True,az=7))
            switch = max([finish+1.06]+[c["end"] for c in b["_protected"]
                         if c["important"] and c["who"]==who])
            if target and duration-switch>.45:
                out.append(dict(at=switch,on=n if who==target else target,size="close",
                                height="shoulder",move="push",amount=.11,world_az=True,az=-9))
        shots[:] = out
        return
    # Speaker and reaction starts take precedence over evenly spaced edits.
    reactions = b["_reactions"]
    pair = b.get("_pair",[])
    key = b.get("key_beat") or b.get("_peak") or b.get("_punch")
    pace = .8 if index==0 or key else 1.26 if pair else 1.04
    points = [0.]
    def insert(t,space):
        if duration-t>=space and min(abs(t-p) for p in points)>=space:
            points.append(t)
    for start,end,n in windows:
        insert(start,.38)
        insert(end,.44)
    for c in b["_protected"]:
        if not c["important"]:
            continue
        t = c["at"]
        for r in reactions:
            if r["who"]!=c["who"] and r["at"]<=t<r["at"]+.78:
                t = max(t,min(r["at"]+.78,c["end"]-.74))
        insert(t,.5)
    for r in reactions:
        insert(r["at"],.46)
        insert(r["at"]+.94,.54)
    count = max(1,round(duration/pace))
    for j in range(1,count):
        t = j*duration/count
        if not any(r["at"]<t<r["at"]+.76 for r in reactions):
            insert(t,.62)
    points.sort()
    out = []
    for j,t in enumerate(points):
        stop = points[j+1] if j+1<len(points) else duration
        speaker = next((n for x,y,n in windows if x<stop and y>t),None)
        reaction = next((r["who"] for r in reversed(reactions) if r["at"]<stop and r["at"]+.78>t),None)
        important = next((c["who"] for c in b["_protected"] if c["important"] and
                          c["at"]<stop and c["end"]>t),None)
        prior = next((n for x,y,n in windows if 0<=t-y<.35),None)
        listener = next((n for n in available if n!=prior),None) if prior else None
        lead_in = next((r["who"] for r in reactions if t<=r["at"]<stop and
                         not any(c["important"] and c["at"]<=t<c["end"] for c in b["_protected"])),None)
        who = speaker or lead_in or important or reaction or listener or available[j%len(available)]
        shared = not (speaker or reaction or important or listener) and len(available)==2 and (
            j==0 and (index%3==0 or pair) or j>0 and pair and not windows)
        if shared:
            out.append(dict(at=t,on=available,size=.63,height="chest",az=0,world_az=True,
                            move="push",amount=.075))
            continue
        emphasis = bool(speaker and (pair or key) or important or reaction)
        repeat = out and out[-1]["on"]==who
        size = "xclose" if repeat and emphasis and out[-1]["size"]!="xclose" else (
               "medium" if repeat and not emphasis else "close")
        az = (6,13,9,17,11)[(index+j)%5] * (-1 if who==available[0] else 1)
        if important or reaction:
            # Leave space in the viewing angle for the head turn during a reaction.
            az = max(-8,min(8,az))
        out.append(dict(at=t,on=who,size=size,world_az=True,az=az,
                        height="chest" if size=="medium" else "shoulder",
                        move="push" if emphasis or not repeat else "pull",
                        amount=.08 if size=="xclose" else .17 if emphasis else .09))
    shots[:] = out


def teleport(scene,actor,action,start):
    """A discrete move with three different anticipation, landing and settle poses."""
    old = tuple(actor.value("root."+axis,start) for axis in "xy")
    dest = action["to"][:2]
    variant = action.get("_variant",0)
    side = 1 if dest[0]>old[0] else -1
    height,roll,arms = ((.46,7,(22,22)),(.74,-13,(42,12)),(.35,10,(12,48)))[variant]
    actor.move(start-.001,.001,{"root.x":dest[0],"root.y":dest[1]},ease="linear")
    @actor.layer
    def motion(a,t):
        dt = t-start
        if dt<0:
            prep = max(0,1+dt/.18)**2
            return {"torso.pitch":8*prep,"head.nod":-5*prep,"torso.roll":-side*roll*.55*prep}
        fall = max(0,1-(dt/.23)**2)
        settle = math.exp(-7*dt)*math.cos(16*dt)
        return {"root.z":height*fall,"torso.roll":side*roll*settle,
                "torso.pitch":-7*settle,"head.tilt":-side*roll*.6*settle,
                "larm.raise":arms[0]*fall,"rarm.raise":arms[1]*fall,
                "lleg.swing":side*12*fall,"rleg.swing":-side*12*fall}
    for x,y in (old,dest):
        scene.effect(start,"sparkle",pos=(x,y+.15,2.8),n=7,area=1.65)
    scene.effect(start,"flash",color="#ffe8fa",half=1.1,peak=.24,frames=4)
    scene.effect(start,"sfx",name="pop",gain=.6)
    scene.effect(max(0,start-.16),"sfx",name="whoosh",gain=.3)


# Resting arm pitch, outward angle, accent hand, body amplitude. Indexed by avatar, not role.
STYLE = {
    "noir": (9,6,1,1.04), "polly": (13,4,-1,.90), "rex": (-6,12,1,1.16),
    "finn": (16,8,-1,1.13), "zoe": (10,5,1,.85), "miss_hart": (8,4,-1,.81),
    "principal_cole": (-8,8,1,.80), "mom": (11,6,-1,.92),
    "grandma_rose": (14,4,1,.68), "mayor_grant": (3,9,-1,.98)
}


def pulse(t,start,length):
    u = (t-start)/length
    return math.sin(math.pi*u)**2 if 0<u<1 else 0.


def movement(actor,other,own,beat,at,duration):
    base = getattr(actor,"pose_filter",None)
    pitch,spread,hand,scale = STYLE[actor.avatar]
    verbs = {a["do"] for a in own}
    if verbs & (STATIC|CONTACT) or getattr(actor,"held",[]) or hasattr(actor,"fly_keys"):
        return
    if any(a.get("gesture") in ("hand_over","grab_shoulder","lean_on_desk","write") or
           a.get("keep") for a in own):
        return
    still = not verbs & (PHYSICAL|{"point","wave","shock","celebrate","turn","look"})
    explicit = any(a["do"] in ("look","look_at","turn") and not a.get("_detail") for a in own)
    relation = any(a.get("_relation") for a in own)
    events = [(at(a.get("at",0)),a.get("duration",a.get("dur",.9)),a.get("_variant",0),a)
              for a in own if a["do"] in ("gesture","react")]
    accents = []
    # Keep the inside arm clear of nearby partners, including non-romantic pairs.
    x = actor.value("root.x",0)
    near = min((mark[0]-x for name,mark in beat.get("place",{}).items()
                if name!=actor.name),key=abs,default=math.inf)
    for start,length,variant,action in events:
        kind = action.get("gesture")
        if kind not in ("awkward_pause","peek","slump","double_take","freeze"):
            continue
        # A frozen reaction releases into a gesture only after the actual freeze.
        begin = start+(length if kind=="freeze" else .05)
        stop = min(duration,begin+min(1.65,length+.56),
                   min((x for x,_,_,_ in events if x>start),default=duration))
        if stop-begin>.44:
            side = hand*(-1 if variant==1 else 1)
            if abs(near)<4.35:
                side = 1 if near<0 else -1
            angle = 38 if kind=="slump" else 46 if kind=="double_take" else 42
            accents.append((begin,stop,side,angle*scale*min(1.2,action.get("intensity",1))))
    lines = [(at(x),at(y)) for x,y,n in beat.get("_lines",[]) if n==actor.name]
    punch = beat.get("_punch")
    if other and not explicit:
        side = 1 if other.value("root.x",0)<actor.value("root.x",0) else -1
        if duration>.75:
            start = min(duration*.35,.46 if side>0 else .63)
            actor.eye_cues = sorted(list(getattr(actor,"eye_cues",[]))+
                [(start,side,0),(start+.27,0,0)],key=lambda x:x[0])
    def pose(p,t):
        if base:
            base(p,t)
        if other and not explicit and (still or relation):
            delta = actor.value("root.x",t)-other.value("root.x",t)
            side = max(-1,min(1,delta/2))
            weight = pulse(t,0,duration)
            if relation:
                # A small sideways step should not leave the speaker facing away.
                p["root.yaw"] = max(-34,min(34,(p["root.yaw"]+180)%360-180))
            p["torso.twist"] += side*5*weight
            facing = p["root.yaw"]+p["torso.twist"]
            p["head.turn"] = max(-42-facing,min(42-facing,
                p["head.turn"]*(1-.55*weight)+(side*33-facing)*weight*.55))
            p["head.tilt"] += 3.5*side*weight
        if not still:
            return
        phase = (beat["_t0"]+t)*2.7+pitch
        # Fade the resting posture out of active poses rather than displacing their peaks.
        for arm,sign in (("larm",-1),("rarm",1)):
            swing,raise_ = arm+".swing",arm+".raise"
            idle = max(0,1-max(abs(p[swing]),abs(p[raise_]))/32)
            p[swing] += idle*(pitch*(1 if sign==hand else .32)+sign*2.4*math.sin(phase))
            p[raise_] += idle*(spread+sign*1.8*math.sin(phase-.6))
        for start,length,variant,action in events:
            if action.get("gesture")=="freeze":
                continue
            sign = hand*(-1 if variant==1 else 1)
            strength = scale*min(1.2,action.get("intensity",.9))*(1,.93,1.08)[variant]
            body = pulse(t,start,length)*strength
            accent = pulse(t,start+.045,length*.86)*strength
            p["torso.roll"] += sign*4.5*body
            p["torso.twist"] += sign*5*body
            p["lleg.raise"] -= sign*2.3*body
            p["rleg.raise"] += sign*2.3*body
            p["head.tilt"] -= sign*3*pulse(t,start+.07,length)
            for arm,handed in (("larm",-1),("rarm",1)):
                for axis in ("swing","raise"):
                    key = arm+"."+axis
                    amp = .22 if handed==sign else .12
                    if abs(p[key])<100:
                        p[key] += p[key]*amp*accent*min(1,(100-abs(p[key]))/25)
                if action.get("gesture") in ("explain","shrug","interrupt","disagree","lean_forward","gasp"):
                    p[arm+".raise"] += accent*(12 if handed==sign or variant==2 else 4)
        for start,end,side,angle in accents:
            u = max(0,min(1,(t-start)/.22,(end-t)/.32))
            weight = u*u*(3-2*u)
            arm = "rarm" if side==1 else "larm"
            key = arm+".swing"
            weight *= max(0,min(1,(p[key]+18)/16))
            p[key] += weight*max(0,angle+3*math.sin(phase)-p[key])
            p[arm+".raise"] += weight*4
        for start,end in lines:
            if end-start<.4:
                continue
            # One measured speech accent, with a brief pause before a punchline.
            offset = .16 if punch else .04
            u = pulse(t,start+offset,min(.82,end-start-offset))
            if u and not any(x<=t<x+length for x,length,_,_ in events):
                key = ("rarm" if hand==1 else "larm")+".swing"
                p[key] += scale*39*u
                p["torso.pitch"] += 4*u
                p["head.nod"] += 4*pulse(t,start+offset+.09,.52)
    actor.pose_filter = pose


def perform(scene,actors,b,at):
    perf = scene.performance
    perf["v5"] = True
    perf["direction_notes"] = b["_notes"]
    perf["reactions"] = [dict(r,at=at(r["at"])) for r in b["_reactions"]]
    perf["events_v5"] = []
    for a in b["do"]:
        if a["do"] not in ("jump","teleport","walk","run","gesture","react"):
            continue
        start = at(a.get("at",0))
        event = dict(who=a["who"],kind=a["do"],start=start,variant=a.get("_variant",0))
        if "_peak_at" in a:
            event["peak"] = at(a["_peak_at"])
        if "_relation" in a:
            event.update(a["_relation"])
        if a["do"] in ("gesture","react"):
            event.update(gesture=a.get("gesture",a.get("emotion","react")),
                         duration=a.get("duration",a.get("dur",.9)))
        perf["events_v5"].append(event)
    for n,actor in actors.items():
        if n in b.get("_locked",[]):
            continue
        own = [a for a in b["do"] if a.get("who")==n]
        pair = b.get("_pair",[])
        partner = next((k for k in pair if k!=n),None) if n in pair else None
        if any(n in (a.get("target"),a.get("to")) and
               (a["do"] in CONTACT or a.get("gesture") in CONTACT|{"grab_shoulder"}) for a in b["do"]):
            continue
        movement(actor,actors.get(partner),own,b,at,scene.duration)
