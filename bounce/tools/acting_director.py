"""Word-timed acting and camera choices for expressive staging."""
from collections import Counter, defaultdict, deque
import re


def sentences(text):
    """Keep a quoted line and its attribution together when creating a plan."""
    start = 0
    for end in re.finditer(r'["“][^"”]*["”]|[.!?]+(?=\s|$)', text):
        token = end.group()
        if token[0] in '"“':
            if not token.endswith(('."', '!"', '?"', '.”', '!”', '?”')):
                continue
            if re.match(r'\s+\w+\s+(said|asked|whispered|shouted|replied|yelled|cried)\b',
                        text[end.end():], re.I):
                continue
        yield text[start:end.end()].strip()
        start = end.end()
    if text[start:].strip():
        yield text[start:].strip()


CHOICES = {
    "shock": ("double_take", "freeze", "gasp", "flinch"),
    "terror": ("flinch", "gasp", "pull_away", "freeze"),
    "nervous": ("awkward_pause", "head_scratch", "peek", "hide"),
    "blushing": ("hide", "awkward_pause", "cover_face", "peek"),
    "thinking": ("chin_touch", "head_scratch", "explain", "lean_forward"),
    "confused": ("shrug", "double_take", "head_scratch", "disagree"),
    "determined": ("fist_clench", "lean_forward", "explain", "interrupt"),
    "surprised": ("double_take", "gasp", "freeze"),
    "angry": ("interrupt", "fist_clench", "stomp"),
    "happy": ("fist_pump", "excited_bounce", "lean_forward"),
    "sad": ("slump", "wipe_tears", "cover_face"),
    "worried": ("chin_touch", "awkward_pause", "freeze"),
}
PRELUDE = {"terror": "shock", "shock": "surprised", "blushing": "nervous",
           "happy": "surprised", "angry": "sus", "confused": "thinking",
           "nervous": "worried", "determined": "thinking"}


class Director:
    def __init__(self, settings, at):
        self.settings, self.at = settings, at
        self.history = defaultdict(lambda: deque(maxlen=3))
        self.recent = deque(maxlen=5)
        self.issues = []
        self.cut = 0
        self.v10 = settings.get("acting_version") in (10, 11)
        if self.v10:
            self.camera10 = deque(maxlen=6)
        self.v11 = settings.get("acting_version") == 11
        self.v3 = None
        self.v4 = None
        self.v5 = self.v6 = self.v9 = None
        if settings.get("acting_version") in (9,10,11):
            from acting_v9 import Director
            self.v9 = Director(settings)
        if settings.get("acting_version") in (3,4,5,6,7,8,9,10,11):
            from acting_v3 import Acting
            self.v3 = Acting(settings)
        if settings.get("acting_version") in (4,5,6,7,8,9,10,11):
            from acting_v4 import Director
            self.v4 = Director(settings)
        if settings.get("acting_version") in (5,6,7,8,9,10,11):
            from acting_v5 import Director as V5
            self.v5 = V5(settings)
        if settings.get("acting_version") in (6,7,8,9,10,11):
            from acting_v6 import Director as V6
            self.v6 = V6(settings)

    def dialogue(self, b, names, original, time, duration, i):
        windows = []
        for a in original:
            if a["do"] == "speak":
                start = time(a)
                windows.append((start, start+a.get("duration", a.get("dur", duration-start)), a["who"]))
        if windows:
            return windows
        lines = b.get("dialogue", [])
        if not lines and b.get("speaker"):
            lines = [dict(who=b["speaker"])]
        if not lines:
            # Infer quoted speech only when attribution identifies a visible actor.
            text = b["text"]
            aliases = {self.settings["cast"].get(n,n).replace("_"," "): n for n in names}
            aliases.update({n:n for n in names})
            aliases["i"] = next((n for n in names if self.settings["cast"].get(n,n)=="noir"), None)
            if len(names)==2 and aliases["i"]:
                other = next(n for n in names if n != aliases["i"])
                avatar = self.settings["cast"].get(other,other)
                aliases["she" if avatar in ("polly","zoe","mom","miss_hart","grandma_rose") else "he"] = other
            verbs = r"(?:said|asked|whispered|shouted|replied|yelled|cried)"
            for match in re.finditer(r'["“]([^"”]+)["”]', text):
                before = text[:match.start()].lower().rstrip(" ,:")
                after = text[match.end():].lower().lstrip(" ,")
                who = next((n for key,n in aliases.items() if
                            re.search(r"\b"+re.escape(key)+" "+verbs+"$", before) or
                            re.match(re.escape(key)+" "+verbs+r"\b", after)), None)
                if not who:
                    self.issues.append(f"beat {i}: identify the quoted speaker with dialogue.who")
                    continue
                first = len(text[:match.start()].split())
                lines.append(dict(who=who, at=f"w{first}", until=f"w{first+len(match[1].split())}"))
            if not lines and not any(q in text for q in ('"', '“', '”')):
                for alias,who in aliases.items():
                    prefix = re.match(re.escape(alias)+r"\s+(?:"+verbs+r"[:,]|(?:smiled|grinned)\.(?=\s+(?:yes|no|nope|yeah|never)\b))\s+",text.lower())
                    if prefix and who:
                        lines.append(dict(who=who, at=f"w{len(prefix[0].split())}"))
                        break
        for line in lines:
            who = line.get("who")
            start = time(line)
            stop = line.get("until", duration)
            if stop == f"w{len(b['_wt'])}":
                stop = duration
            end = min(duration, self.at(b, stop, b["_t0"]))
            if who not in names or end <= start or any(start < y and end > x for x,y,_ in windows):
                self.issues.append(f"beat {i}: invalid speaker or overlapping dialogue {line}")
                continue
            windows.append((start,end,who))
            if self.settings.get("auto_lip_sync"):
                b["do"].append(dict(do="speak", who=who, at=start, duration=end-start,
                                    offset=b["_t0"]+start, _directed=True))
        return sorted(windows)

    def direct(self, b, i, names, locked, moving, original, shots, auto):
        duration = b["_t1"]-b["_t0"]
        def time(a):
            return self.at(b, a.get("at", 0), b["_t0"])
        windows = self.dialogue(b, names, original, time, duration, i)
        jumps = [a for a in original if a["do"] == "jump"]
        if auto:
            for start,end,who in windows:
                nearest = min(shots, key=lambda s: abs(s["at"]-start))
                if start>.05 and abs(start-nearest["at"])>.30:
                    shots.append(dict(at=start, on=who, size="close"))
                elif start > .05 and abs(nearest["at"]-start) <= .3 and nearest["at"] > 0 and not any(
                        x==nearest["at"] and x!=start for x,_,_ in windows):
                    nearest["at"] = start
            shots.sort(key=time)
            for j,s in enumerate(shots):
                t = time(s)
                stop = time(shots[j+1]) if j+1<len(shots) else duration
                speaker = next((n for x,y,n in windows if x < stop and y > t),None)
                jump = next((a for a in jumps if t <= time(a) < stop),None)
                angle = (7,14,9,18,5,12,20,11,16)[self.cut % 9]
                self.cut += 1
                if speaker:
                    s.update(on=speaker, size="close", height="shoulder", follow=speaker in moving)
                    reverse = next((n for n in names if n != speaker and n not in locked),None)
                    if reverse and not moving and self.cut % 3 == 0:
                        s.update(over=reverse, side="left" if speaker==names[0] else "right")
                if jump:
                    s.pop("over",None)
                    s.update(on=jump["who"], size=.4, height="ground", follow=True,
                             move="pull", amount=.09, az=angle/2)
                else:
                    close = s["size"] in ("close","xclose")
                    s.update(az=(-angle if s["on"]==names[0] else angle) if close else angle/3,
                             move="push" if close else "pull", amount=.19 if close else .07)
        for start,end,who in windows:
            cuts = sorted(shots if auto else b.get("shots",[]), key=time)
            visible = [s for s in cuts if time(s) <= start+.001]
            on = visible[-1].get("on") if visible else None
            if not (self.v5 and auto) and on and who not in (on if isinstance(on,list) else [on]):
                self.issues.append(f"beat {i}: camera misses {who} at {start:.2f}s")
        for a in sorted(list(b["do"]), key=time):
            who = a.get("who")
            if not who or who in locked:
                continue
            if a["do"] == "gesture":
                if a not in original:
                    options = CHOICES.get(a.get("face"), (a["gesture"],))
                    a["gesture"] = min(options, key=lambda k: (k in self.history[who], self.recent.count(k)))
                self.history[who].append(a["gesture"])
                self.recent.append(a["gesture"])
            if a not in original and a["do"] in ("gesture","face"):
                start = time(a)
                speaker = next((n for x,y,n in windows if x<=start<y),names[0])
                if who != speaker:
                    a["at"] = min(duration-.36,start+.08+.045*((i+names.index(who))%4))
                    if "duration" in a:
                        a["duration"] = min(a["duration"],duration-a["at"])
                if a.get("face") in PRELUDE and a.get("duration",0) >= .7:
                    b["do"].append(dict(who=who, do="face", at=a["at"]+.17, face=a["face"], _detail=True))
                    a["face"] = PRELUDE[a["face"]]
        self.interact(b, names, locked, original, windows, time, duration, i)
        if self.v3:
            self.issues.extend(self.v3.direct(b, names, locked, original, windows, time,
                                              duration, i, shots if auto else None, CHOICES))
        if self.v4:
            self.v4.direct(b, names, locked, moving, original, windows, time, duration, i,
                           shots if auto else None)
        if self.v5:
            self.v5.direct(b,names,locked,original,windows,time,duration,i,
                           shots if auto else None,CHOICES)
        if self.v6:
            if self.v6.v7:
                for action in b["do"]:
                    if action not in original:
                        action["_generated7"] = True
            self.v6.direct(b,names,locked,windows,time,duration,i,shots if auto else None,CHOICES)
            if b.get("_v8"):
                from acting_v8 import direct
                direct(b, shots if auto else None, windows, time, duration)
                if self.v9:
                    self.v9.direct(b,i,names,original,shots if auto else None,windows,time,duration,CHOICES)
                    if auto and self.v10:
                        from camera_v10 import direct
                        direct(b, shots, windows, duration, self.camera10)
                        if b.get("_cine"):
                            from cinematic import coverage
                            coverage(b,shots,windows,duration)
                    if self.v11:
                        from acting_v11 import direct
                        direct(b, names, windows, duration, self.settings["cast"])

    def interact(self, b, names, locked, original, windows, time, duration, i):
        for n,who in enumerate(names):
            if who in locked:
                continue
            own = [a for a in original if a.get("who")==who]
            expressions = {a.get("face") for a in b["do"] if a.get("who")==who}
            uneasy = bool(expressions & {"worried","nervous","blushing"})
            if duration>.8 and (uneasy or (i+n)%3==1) and not expressions & {"shock","terror"} and b.get("blink",True) and self.settings.get("blink",True) and not any(
                    "blink" in a["do"] or a["do"]=="wink" for a in own):
                b["do"].append(dict(who=who,do="double_blink" if uneasy and duration>1.55 else "blink",
                                    at=.34*duration, _detail=True))
            if not self.settings.get("dynamic_gaze",True) or any(a["do"] in ("look_at","look") for a in own):
                continue
            partner = next((x for x in names if x!=who and x not in locked),None)
            if not partner:
                continue
            for start,end,speaker in windows or [(0,duration,names[0])]:
                target = speaker if speaker!=who else partner
                delay = .04 if speaker==who else .13+.04*(n%3)
                if end-start > delay+.2:
                    shy = any(x.get("who")==who and x.get("face") in ("blushing","nervous")
                              for x in b["do"] if start<=time(x)<end)
                    b["do"].append(dict(who=who,do="look_at",target=target,at=start+delay,
                                        duration=min(1.25,end-start-delay),eyes_first=True,_detail=True,
                                        avert=(-1 if n%2 else 1) if shy else 0))
        for a in original:
            if a["do"] not in ("give","hold","jump","hand_over") and a.get("gesture")!="hand_over":
                continue
            receiver = a.get("target") or a.get("to") or next((n for n in names if n!=a["who"]),None)
            if receiver not in names or receiver in locked:
                continue
            start = max(0,time(a)-.28) if a["do"]=="give" else time(a)+(.32 if a["do"]=="jump" else .19)
            if self.settings.get("dynamic_gaze",True) and start+.35 < duration and not any(x.get("who")==receiver and x["do"] in
                    ("nod","gesture","react","jump","fall","run","walk","look_at") for x in original):
                b["do"].append(dict(who=receiver,do="look_at",target=a["who"],at=start,
                                    nod=-13 if a["do"]=="jump" else 14,duration=.32,_detail=True))
                if start+.68 < duration:
                    b["do"].append(dict(who=receiver,do="look_at",target=a["who"],at=start+.32,
                                        duration=min(.65,duration-start-.32),_detail=True))
                if a["do"]=="give" and time(a)+.45<duration:
                    b["do"].append(dict(who=receiver,do="nod",at=time(a)+.12,_detail=True))

    def review(self, beats):
        shots = [s for b in beats for s in b.get("shots",[])]
        gestures = [a["gesture"] for b in beats for a in b.get("do",[]) if a.get("gesture")]
        if len(shots)>=12 and len({s.get("az",0) for s in shots})<4:
            self.issues.append("Vary the camera angles across the episode")
        if len(gestures)>=10 and Counter(gestures).most_common(1)[0][1] > len(gestures)*.4:
            self.issues.append("One gesture dominates the episode. Vary physical reactions.")
        for i,b in enumerate(beats):
            if b.get("manual_direction"):
                continue
            for action in b.get("do",[]):
                if action["do"] == "jump":
                    start = self.at(b,action.get("at",0),b["_t0"])
                    height = action.get("height") or (.85,1.15,.72,1.35)[i%4]
                    flight = .167 + .1833*(max(.15,height)/.7)**.5
                    if start+flight > b["_t1"]-b["_t0"]+.04:
                        self.issues.append(f"beat {i}: jump cut before landing, extend the beat or stage manually")
        return self.issues


def caption_rows(scene, actors, camera, fps):
    """One baseline per cut. Score projected head overlap over its entire duration."""
    camera.prepare(scene)
    rows = []
    candidates = (.61,.69,.76,.81,.26,.19)
    v3=getattr(scene,"performance",{}).get("v3")
    if v3:
        import contact, shot_check
        candidates=(.61,.68,.73,.28,.21)
    cuts = [0] + sorted({round(t*fps) for t,_ in scene.cuts if 0<t<scene.duration})
    cuts.append(round(scene.duration*fps))
    for first,last in zip(cuts,cuts[1:]):
        scores = dict.fromkeys(candidates,0)
        if v3 and rows:
            scores[rows[-1]]=-.005*(last-first)
        for frame in range(first,last):
            t = frame/fps
            sample = scene.camera_at(t).sample(t)
            def avoid(point,radius,weight):
                x,y,d=camera.project(sample,point)
                if d>.1 and .03<x<.97:
                    for row in candidates:
                        scores[row]+=weight*max(0,min(row+.035,y+radius)-max(row-.075,y-radius))
            if v3:
                for prop in scene.props:
                    if "pos" in prop and shot_check._visible_prop(prop,t):
                        avoid(shot_check._prop_at(prop,t)[:3],.07,.55)
            for actor in actors:
                if not actor.visible_at(t):
                    continue
                if v3:
                    w=actor.world(t)
                    held=any(start<=t<end for _,start,end in getattr(actor,"held",[]))
                    for side,arm in ((1,"Right Arm"),(-1,"Left Arm")):
                        hand=contact.point(dict(w,joints=w["eul"]),side,w["eul"][arm])
                        avoid(hand,.085 if held else .04,.65 if held else .24)
                head = actor.bounds(t)["head"]
                u,v,depth = camera.project(sample,head)
                if depth <= .1 or not -.2<u<1.2:
                    continue
                top = camera.project(sample,(*head[:2],head[2]+.9))[1]
                radius = max(.045,abs(v-top))
                for y in candidates:
                    scores[y] += max(0,min(y+.035,v+radius)-max(y-.075,v-radius))
        rows.extend([min(scores,key=scores.get)]*(last-first))
    return rows
