"""V6 scheduling, physical accents and frame-level face direction."""
import math
import re
from collections import Counter, defaultdict, deque

import anim
from camera_v6 import Coverage
from acting_v3 import PERSONALITY
from acting_v4 import STATIC, CONTACT
from acting_v5 import PHYSICAL, STYLE, protect, pulse, word_time

SMILES = {"happy": .93, "joy": 1., "grin": 1., "smug": .68, "blushing": .72,
          "love": .80, "relieved": .82, "forced_smile": .65, "embarrassed": .48}
FROWNS = {"angry", "sad", "cry", "sob", "worried", "teary", "disappointed", "nervous"}
RISE = r"\b(?:up|rose|rises?|floats?|floated|flying|flew|airborne|lifted|leaving the ground)\b"
FALL = r"\b(?:land(?:ed|s)?|sank|sink(?:ing)?|descended|came down|touched down)\b"


def clamp(x, lo=0., hi=1.):
    return max(lo, min(hi, x))


def prepare(plan, at):
    """Schedule flight before any director builds reaction windows or camera cuts."""
    for index, b in enumerate(plan["beats"]):
        if b.get("manual_direction"):
            continue
        length = b["_t1"]-b["_t0"]
        text = re.sub(r'["“][^"”]*["”]', lambda m: " "*len(m[0]), b["text"].lower())
        heights = dict(b.get("flying") or {})
        # V5 marks a named reaction on the subject. For a colour change the
        # adjective is the reveal, so leave the preceding expression visible.
        reveals = b["_colour_changes"] = {}
        for cue in b["_reactions"]:
            if cue["face"] != "blushing":
                continue
            name = plan["cast"].get(cue["who"],cue["who"]).replace("_"," ")
            for match in re.finditer(r"\b"+re.escape(name)+r" turned (pink|red)\b",text):
                if abs(word_time(b,len(text[:match.start()].split()))-cue["at"]) < .01:
                    cue["at"] = word_time(b,len(text[:match.start(1)].split()))
                    reveals[cue["who"]] = cue["at"]
                    break
        def time(a):
            return at(b, a.get("at", 0), b["_t0"])
        flights = sorted((a for a in b.get("do", []) if a["do"] in ("fly", "land")), key=time)
        for j, a in enumerate(flights):
            n = a["who"]
            start = time(a)
            target = 0 if a["do"] == "land" else float(a.get("h", 5))
            delta = target-heights.get(n, 0)
            heights[n] = target
            style = a.get("flight_style", "slow" if re.search(r"\b(slowly|gently|gradually)\b", text)
                          else "fast" if re.search(r"\b(suddenly|shot|instantly)\b", text) else "normal")
            if style not in ("slow", "normal", "fast", "soft"):
                raise ValueError(f"unknown flight_style {style}")
            duration = float(a.get("dur", .45+.074*abs(delta)))
            if target < 0 or duration <= 0:
                raise ValueError("flight requires non-negative height and positive duration")
            if not a.get("lock_time"):
                if style in ("soft", "slow"):
                    duration = max(duration, 1.36 if style == "slow" else .93)
                if style == "fast":
                    duration = min(duration, .49)
            peak = a.get("peak_at")
            hook = index == 0 and start < .45
            if peak is None and not hook and not a.get("lock_time") and b["_wt"]:
                hits = [word_time(b, len(b["text"][:m.start()].split()))
                        for m in re.finditer(RISE if delta > 0 else FALL, text)]
                if hits:
                    # Slow departures begin on the verb, rather than finishing there.
                    cue = min(hits, key=lambda x: abs(x-start-duration))
                    peak = cue + (.74*duration if style == "slow" else .12 if delta > 0 else 0)
            if peak is not None:
                a["_flight_peak"] = at(b, peak, b["_t0"])
                start = max(0., a["_flight_peak"]-duration)
                if n in reveals and delta > 0 and "peak_at" not in a:
                    start = max(start, min(reveals[n]+.18, a["_flight_peak"]-.32))
                duration = min(duration, max(.26, a["_flight_peak"]-start))
            if not a.get("lock_time") or peak is not None:
                stop = next((time(c) for c in flights[j+1:] if c["who"] == n), length)
                start = min(start, max(0., stop-.29))
                duration = min(duration, max(.04, stop-start-.045))
                a["at"] = start
            a["dur"] = duration
            a["_from_z"], a["_to_z"] = target-delta, target
            a["_flight_style"] = style


def flight_layer(actor):
    clock, rhythm, place = actor.flight_v3
    keys = sorted(actor.fly_keys, key=lambda key: key[0])

    def flight(t):
        h = prep = impact = speed = 0.
        for start, target, length in keys:
            if not length:
                if t >= start:
                    h = target
                continue
            dt = t-start
            if dt < 0:
                prep = pulse(t, start-.19, .19)
                break
            delta = target-h
            scale = clamp(delta/3., -1., 1.)
            if dt < length:
                u = dt/length
                # Smooth acceleration with a later braking point on descent.
                fall = delta < 0
                h += delta * (u*u*(3-2*u) if not fall else u**3*(4-3*u))
                speed = scale * math.sin(math.pi*u) * min(1., .84/length)
                break
            h = target
            tail = dt-length
            impact = abs(scale)*pulse(tail, 0, .31) if target == 0 else 0.
            if h > 0 and tail < .36:
                h += .105*scale*pulse(tail, 0, .36)
        gain = clamp(h/1.6)
        phase = (clock+t)*rhythm*3.4
        sway = gain*math.sin(phase)
        lag = gain*math.sin(phase-.72)
        z = h+.087*gain*math.sin(phase*1.55)
        duck = clamp((z-5)/.7) if place == "school_hall" else 0.
        return {"root.z": min(5.75,z) if place == "school_hall" else z,
                "root.x": .12*sway, "torso.roll": 5*sway+4*speed,
                "torso.pitch": -8*speed+10*prep+14*impact, "head.nod": 9*duck-3*lag+5*speed,
                "lleg.swing": 12*lag-15*speed, "rleg.swing": -9*lag+8*speed,
                "larm.raise": 16*gain+6*lag+20*abs(speed)+13*impact,
                "rarm.raise": 13*gain-6*lag+13*abs(speed)+11*impact}
    return flight


def eye_point(state):
    x, y, z = state["loc"]
    hx, hy, hz = anim.body_points(state["joints"])[1]
    c, s = math.cos(state["yaw"]), math.sin(state["yaw"])
    return x+c*hx-s*hy, y+s*hx+c*hy, z+hz*state["squash"]


def lip_curve(state):
    face = state["face"]
    curve = SMILES.get(face, -.48 if face in FROWNS else 0.)
    # Lip corners remain independent of vertical opening and lip closure.
    shape = state.get("mouth")
    mix = .52 if shape in ("U", "O") else .74 if shape in ("A", "F", "V") else 1.
    return round(curve*mix*(.86+.07*state.get("micro", 2)), 4)


def finish_faces(actors, beat, perf, skip):
    lines = perf["lines"]
    pair = beat.get("_pair", [])
    names = [n for n in actors if n not in beat["_locked"]]
    # Use prior head rotation for a short follow-through. Reset at every bake.
    previous = {}

    def frame(fr, t, fps):
        if t == 0:
            previous.clear()
        states = fr["actors"]
        targets = {n: eye_point(states[n]) for n in names if states[n]["vis"]}
        speaker = next((n for x,y,n in lines if x <= t < y), None)
        for n in actors:
            st = states[n]
            st["smile"] = lip_curve(st)
            if n in skip or n not in targets:
                continue
            others = [k for k in targets if k != n]
            if not others:
                continue
            other = speaker if speaker in others else next((k for k in pair if k in others),
                        min(others, key=lambda k: math.dist(targets[n], targets[k])))
            dx, dy, dz = (b-a for a,b in zip(targets[n], targets[other]))
            yaw = math.degrees(math.atan2(-dx, dy))
            pitch = math.degrees(math.atan2(dz, max(.1, math.hypot(dx, dy))))
            torso, head = (st["joints"][key] for key in ("Torso", "Head"))
            base = math.degrees(st["yaw"]+torso[2])
            turn, nod = math.degrees(head[2]), math.degrees(head[0])
            shy = n in pair and n != speaker and st["face"] in ("blushing","happy","nervous","love")
            away = pulse(t, .47 if n == pair[0] else .71, .47) if shy else 0.
            aim = clamp((yaw-base+180)%360-180, -38, 38)
            desired = turn*.34 + aim*(.66-.92*away)
            if beat.get("_v7") and n in pair:
                desired = turn*.18 + aim*(.82-.92*away)
            world = (base+desired+180)%360-180
            if abs((base+180)%360-180) < 70:
                desired += clamp(world, -38, 38)-world
            up = clamp(pitch-math.degrees(torso[0]), -29, 29)
            desired_up = nod*.38 + up*(.42 if n == speaker else .68) - 9*away
            old_x, old_z = previous.get(n, (nod, turn))
            alpha = 1-math.exp(-12/fps)
            rx = old_x+alpha*(desired_up-old_x)
            rz = old_z+alpha*(desired-old_z)
            previous[n] = rx, rz
            head[0], head[2] = round(math.radians(rx),5), round(math.radians(rz),5)
            side = clamp((yaw-base-rz+180)%360-180, -22, 22)
            st["eyes"] = (round(side/22) if away < .45 else -round(side/22),
                          -1 if away > .45 else round(clamp((up-rx)/8, -1, 1)))
            st["eye_target"] = other
    return frame


TRANSITIONS = {"shock": ("surprised", "worried"), "terror": ("worried", "shock"),
               "blushing": ("nervous","happy"), "joy": ("happy","grin"),
               "sad": ("worried","disappointed"), "angry": ("sus","annoyed")}
FILLERS = {"head_scratch","chin_touch","peek","shrug","lean_forward","awkward_pause",
           "double_take","explain","hide","cover_face","flinch"}


class Director:
    def __init__(self, plan):
        self.cast = plan["cast"]
        self.recent = defaultdict(lambda: deque(maxlen=4))
        self.counts = Counter()
        self.gaze = plan.get("dynamic_gaze", True)
        self.foley = plan.get("auto_foley", True)
        self.last_fx = {}
        self.last_sound = -10.
        self.camera = Coverage()
        self.v7 = None
        if plan.get("acting_version") in (7,8,9,10,11):
            from acting_v7 import Direction
            self.v7 = Direction()

    def direct(self, b, names, locked, windows, time, duration, index, shots, choices):
        b["_gaze_v6"] = self.gaze
        b["_sounds"] = []
        for n, reveal in b["_colour_changes"].items():
            if n in names and n not in locked and self.cast.get(n,n) == "rex":
                protect(b,n,0,"smug",reveal,duration)
        laughs = [(d["who"],time(d),time(d)+d.get("dur",1.2)) for d in b["do"] if d["do"]=="laugh"]
        cover_mouth = re.search(r"\bcover(?:s|ed|ing)? (?:my|her|his|their) mouth\b", b["text"], re.I)
        for a in sorted(b["do"], key=time):
            n = a.get("who")
            if n in locked or a["do"] != "gesture":
                continue
            avatar = self.cast.get(n,n)
            history = self.recent[avatar]
            kind = a["gesture"]
            face = a.get("face")
            laughing = face in ("grin","happy","joy") and "laugh" in b["text"].lower()
            fixed = any(a.get(k) for k in ("keep","lock_gesture","target","important")) or "peak_at" in a
            if not fixed and kind in FILLERS|{"fist_pump","excited_bounce"} and any(
                    n==who and time(a)<end and time(a)+a.get("duration",.9)>start
                    for who,start,end in laughs):
                # The laugh already drives both arms, shoulders and head.
                b["do"].remove(a)
                continue
            if not fixed and cover_mouth and kind == "cover_face":
                kind = a["gesture"] = "whisper"  # one cupped hand, eyes visible
            elif not fixed and kind in FILLERS and (kind in history or laughing):
                options = choices.get("happy" if laughing else face, ("lean_forward","explain","shrug"))
                options = [g for g in options if g != kind and
                           (g not in ("cover_face","hide") or not any(
                               s <= time(a) < e and n == who for s,e,who in windows))]
                if options:
                    kind = min(options, key=lambda g: (history.count(g),self.counts[avatar,g]))
                    a["gesture"] = kind
            if self.v7 and not fixed and kind in FILLERS and a.get("_generated7"):
                kind = a["gesture"] = self.v7.choose(b, kind, history, face, choices)
            a["_variant"] = self.counts[avatar,kind] % 3
            history.append(kind)
            self.counts[avatar,kind] += 1
        for c in sorted(list(b["_protected"]), key=lambda c:c["at"]):
            n, face = c["who"], c["face"]
            if n in locked or c.get("exact_hold"):
                continue
            if face in SMILES:
                # Continue a narrated smile into the same person's following line.
                for start,end,who in windows:
                    if who == n and c["at"] <= start <= c["end"]+.35 and end > c["end"]:
                        next_face = min((time(a) for a in b["do"] if a.get("who") == n
                                         and a.get("face") and a["face"] != face
                                         and time(a) >= c["end"]), default=end)
                        protect(b,n,c["end"],face,min(next_face,end)-c["end"],duration)
                        break
            if face in TRANSITIONS:
                before, after = TRANSITIONS[face]
                if c["at"] > .28:
                    protect(b,n,c["at"]-.25,before,.24,duration)
                if duration-c["end"] > .52:
                    protect(b,n,c["end"],after,.37,duration)
        if shots is not None:
            self.camera.stage(b, names, locked, windows, time, duration, index, shots)
        if self.v7:
            self.v7.stage(b, shots, time, duration, index, windows)
        if b.get("auto_foley", self.foley):
            self.sounds(b,time,duration,windows)

    def sounds(self, b, time, duration, windows):
        """Choose sparse accents, with a shared cooldown across beat boundaries."""
        candidates = []
        manual = [time(a) for a in b["do"] if a["do"] in ("sfx","teleport","jump")]
        manual.extend(time({"at":row[1]}) for row in b.get("sfx",[]))
        for a in b["do"]:
            start = time(a)
            verb = a["do"]
            if verb in ("fly","land"):
                down = a["_from_z"] > a["_to_z"]
                soft = a["_flight_style"] in ("slow","soft")
                effect = "cloth" if soft else "ui_drop" if down else "whoosh"
                candidates.append((start+.1*a["dur"], effect, .24 if soft else .37))
                if a["_to_z"] == 0:
                    candidates.append((start+a["dur"], "hit_soft_light", .43))
            if verb == "gesture":
                effect = {"fist_pump":"ui_confirm", "double_take":"ui_pop",
                          "excited_bounce":"boing", "stomp":"hit_soft_light",
                          "flinch":"cloth", "interrupt":"ui_toggle", "disagree":"ui_error",
                          "gasp":"ui_pop", "pull_away":"cloth"}.get(a.get("gesture"))
                if effect:
                    candidates.append((start+.28*a.get("duration",.9),effect,.21))
        for c in b["_protected"]:
            if c["face"] == "blushing" and b["_pair"]:
                candidates.append((c["at"]+.11,"sparkle",.24))
        for t,name,gain in sorted(candidates):
            clock = b["_t0"]+t
            if not 0 <= t < duration-.045 or any(abs(t-x)<.38 for x in manual):
                continue
            if clock-self.last_sound < .52 or clock-self.last_fx.get(name,-10) < 2.3:
                continue
            if any(x<=t<y for x,y,_ in windows):
                gain *= .62
            b["_sounds"].append((t,name,round(gain,3)))
            self.last_sound = self.last_fx[name] = clock


def accents(actor, own, b, at, lines):
    base = getattr(actor, "pose_filter", None)
    _, _, hand, strength = STYLE[actor.avatar]
    delay = PERSONALITY[actor.avatar][2]
    events = [(at(a.get("at",0)),a.get("duration",a.get("dur",.9)),a)
              for a in own if a["do"] in ("gesture","react") and not a.get("keep")
              and a.get("gesture") not in ("freeze","write","lean_on_desk")]
    listener = [(x+delay,y) for x,y,n in lines if n != actor.name and y-x > .45]
    paired = actor.name in b["_pair"]
    airborne = hasattr(actor,"fly_keys")

    def pose(p,t):
        if base:
            base(p,t)
        for start,length,a in events:
            if length <= 0:
                continue
            side = hand if a.get("_variant") != 1 else -hand
            scale = strength*clamp(a.get("intensity",.92),.25,1.2)
            prep = pulse(t,start-.17,.21)
            hit = pulse(t,start,length*.78)
            settle = pulse(t,start+length*.68,.4)
            lag = pulse(t,start+.09,length*.85)
            comic = a.get("gesture") in ("flinch","double_take","gasp","stumble")
            weight = scale*(hit-.6*prep-.33*settle)
            p["torso.pitch"] += (5 if comic else -3)*weight
            p["torso.roll"] += side*(4 if airborne else 2)*weight
            p["head.nod"] += scale*(6*prep-4*lag+3*settle)
            p["head.tilt"] -= side*3*lag
            if comic:
                p["head.turn"] += side*9*(pulse(t,start,.26)-pulse(t,start+.25,.36))
                p["torso.twist"] -= side*6*weight
            for arm,leg,sign in (("larm","lleg",-1),("rarm","rleg",1)):
                p[leg+".raise"] += sign*2*weight
                p[arm+".raise"] += scale*(lag*(11 if comic else 6)-3*prep)
            if (airborne or comic) and a.get("gesture") not in ("cover_face","hide"):
                key = ("rarm" if side == 1 else "larm")+".swing"
                p[key] += scale*lag*clamp((58-p[key])/36)*21
        for start,end in listener:
            p["head.nod"] += 5*pulse(t,start,min(.5,end-start+.17))
            p["torso.pitch"] += (5 if paired else 2)*pulse(t,start+.09,end-start+.18)
        if paired:
            p["head.tilt"] += (4 if actor.name == b["_pair"][0] else -4)*pulse(t,delay,1.25)
    actor.pose_filter = pose


def perform(scene, actors, b, at):
    perf = scene.performance
    perf.update(v6=True, flights=[], coverage_v6=b.get("_coverage", []))
    for a in b["do"]:
        if a["do"] in ("fly","land"):
            t = at(a.get("at",0))
            perf["flights"].append(dict(who=a["who"], start=t, end=t+a["dur"],
                target=a["_to_z"], origin=a["_from_z"], style=a["_flight_style"],
                peak=at(a["_flight_peak"]) if "_flight_peak" in a else t+a["dur"]))
    for t,name,gain in b["_sounds"]:
        scene.effect(at(t),"sfx",name=name,gain=gain,automatic=True)
    skip = set()
    for n,actor in actors.items():
        if hasattr(actor,"fly_keys"):
            actor.flight_v6 = flight_layer(actor)
        own = [a for a in b["do"] if a.get("who") == n]
        if (n in b["_locked"] or getattr(actor,"held",[]) or
                any(a["do"] in STATIC|CONTACT or a.get("gesture") in CONTACT for a in own) or
                any(a["do"] in CONTACT and n in (a.get("to"),a.get("target")) for a in b["do"])):
            skip.add(n)
            continue
        if not b["_gaze_v6"] or any(a["do"] in ("turn","look","look_at") and
                                   not a.get("_detail") for a in own):
            skip.add(n)
        if not any(a["do"] in PHYSICAL-{"fly","land"} for a in own):
            accents(actor, own, b, at, perf["lines"])
    scene.finish_frame = finish_faces(actors, b, perf, skip)
    if b.get("_v7"):
        import acting_v7
        acting_v7.perform(scene, actors, b, at, STATIC | CONTACT, CONTACT)
