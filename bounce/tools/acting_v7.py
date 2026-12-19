"""V7 additions to word-aligned V6 direction. No retiming of story actions."""
from collections import deque
import math
import re

from acting_v5 import STYLE, PHYSICAL, pulse

# Rhythm in radians per second, base motion amplitude and reaction delay in seconds.
RHYTHM = {
    "noir": (3.2, .92, .16), "polly": (3.8, .82, .20),
    "rex": (3.5, 1.17, .11), "finn": (4.6, 1.10, .10),
    "zoe": (3.0, .72, .15), "miss_hart": (2.7, .76, .21),
    "principal_cole": (2.4, .61, .23), "mom": (2.8, .86, .19),
    "grandma_rose": (2.1, .58, .27), "mayor_grant": (2.6, .89, .18),
}
CONTEXT = (
    (r"\b(scared|nervous|fine|lied)\b", ("awkward_pause", "peek", "head_scratch")),
    (r"\b(like you|love|crush|blush)\b", ("awkward_pause", "lean_forward", "peek")),
    (r"\b(why|how|what|really)\b", ("shrug", "chin_touch", "explain")),
    (r"\b(sad|alone|disappointed)\b", ("slump", "awkward_pause")),
)


class Direction:
    def __init__(self):
        self.frames = deque(maxlen=4)

    def choose(self, b, kind, history, face, choices):
        options = next((opts for pattern, opts in CONTEXT if re.search(pattern, b["text"], re.I)),
                       choices.get(face, (kind,)))
        safe = [g for g in options if g not in ("cover_face", "hide")]
        return min(safe, key=lambda g: (history.count(g), g == kind and g in history),
                   default=kind)

    def stage(self, b, shots, time, duration, index, windows):
        b["_v7"] = True
        b["_comic7"] = bool(b.get("_punch") or re.search(r"\b(joked|idiot|kidding|apparently)\b", b["text"], re.I))
        actions = [a for a in b["do"] if a["do"] in PHYSICAL]
        if index == 0:
            b["_hook7"] = [(a["do"], a.get("_peak_at", time(a)), a.get("who"))
                           for a in actions if a["do"] in ("teleport", "jump", "fly", "land", "slide", "hop", "drop")]
        if not shots or b.get("props") or b.get("signs") or b.get("frames"):
            return
        if index == 0:
            for a in actions:
                if a["do"] != "teleport" or not a.get("target") or not isinstance(a["target"], str):
                    continue
                if a["target"] not in b.get("place", {}) or a["who"] == a["target"]:
                    continue
                peak = a.get("_peak_at", time(a))
                if peak < 2 and not any(start < peak+.24 and who not in (a["who"], a["target"])
                                       for start, _, who in windows):
                    for sh in shots:
                        if time(sh) <= peak+.18:
                            sh.pop("over", None)
                            sh.update(on=a["who"], size=.275, height="chest",
                                      az=-15, move="pull", amount=.05, follow=True)
                    arrival = next((sh for sh in shots if time(sh) > peak+.18), None)
                    if arrival and time(arrival) < 2 and not any(
                            start < 2 and end > time(arrival) and who not in (a["who"], a["target"])
                            for start, end, who in windows):
                        arrival.pop("over", None)
                        arrival.update(on=[a["who"], a["target"]], size=.59, height="chest",
                                       az=0, move="push", amount=.045, follow=False)
        for j, shot in enumerate(shots):
            start = time(shot)
            end = time(shots[j+1]) if j+1 < len(shots) else duration
            on = shot.get("on")
            group = on if isinstance(on, list) else [on]
            moving = [a for a in actions if a.get("who") in group and
                      time(a) < end and time(a)+a.get("dur", .65) > start]
            if moving:
                if all(a["do"] in ("fly", "land", "jump", "walk", "run") for a in moving):
                    shot.update(follow=True, height="chest")
                    if len(group) == 1:
                        shot.update(size=.49, move="pull", amount=.055)
            elif not actions and len(group) == 2 and b["_pair"] and not windows:
                # Isolate the silent reaction only outside a key beat.
                cue = next((c for c in b["_protected"] if c["important"] and c["who"] in group
                            and c["at"] < end and c["end"] > start and c["face"] == "deadpan"), None)
                if cue and not b.get("key_beat"):
                    shot.update(on=cue["who"], size="xclose", height="shoulder", follow="face",
                                move="push", amount=.055, az=8)
            elif not actions and len(group) == 1 and not shot.get("over"):
                emotional = any(c["who"] == on and c["at"] < end and c["end"] > start
                                for c in b["_protected"])
                if emotional or on in b["_pair"]:
                    shot.update(move="push", amount=.07 if emotional else .05)
                    if shot.get("size") == "medium":
                        shot["size"] = "close"
                signature = (on, shot.get("size"))
                if signature in self.frames:
                    shot["az"] = (-1 if shot.get("az", 0) < 0 else 1) * (
                        6 if self.frames.count(signature) % 2 else 16)
                    if not emotional and not windows and on not in b["_pair"]:
                        shot.update(move="pull", size="medium", height="chest")
            self.frames.append((str(on), shot.get("size")))
        b["_coverage"] = shots


def layer(actor, b, own, at, lines, flights):
    base = getattr(actor, "pose_filter", None)
    rate, gain, delay = RHYTHM[actor.avatar]
    side = STYLE[actor.avatar][2]
    paired = actor.name in b["_pair"]
    comic = b["_comic7"]
    quiet = [(at(c["at"]), at(c["end"])) for c in b["_protected"]
             if c["who"] == actor.name and c["face"] == "deadpan" and c["important"]
             and not any(a["do"] == "gesture" and not a.get("_generated7") for a in own)]
    reactions = [x+delay+(.15 if comic else 0) for x, y, n in lines if n != actor.name]
    events = [(at(a.get("at", 0)), max(.1, a.get("duration", .75)), a.get("_variant", 0))
              for a in own if a["do"] in ("gesture", "react") and not a.get("keep")
              and a.get("gesture") not in ("freeze", "write", "lean_on_desk", "cover_face")]
    travel = [(at(a.get("at", 0)), a.get("dur", a.get("duration", .65)))
              for a in own if a["do"] in ("walk", "run", "jump")]

    def pose(p, t):
        if base:
            base(p, t)
        phase = (b["_t0"]+t)*rate + side
        sway = math.sin(phase)*gain
        p["torso.roll"] += .95*sway
        p["head.tilt"] -= .72*sway
        p["torso.pitch"] += .8*gain*math.sin(.72*phase)
        for start, length in travel:
            p["torso.pitch"] += gain*(4*pulse(t, start-.16, .18)
                                       - 3*pulse(t, start+length-.06, .29))
        for start, length, variant in events:
            hand = -side if variant == 1 else side
            hit = pulse(t, start, .82*length)
            prep = pulse(t, start-.14, .18)
            settle = pulse(t, start+.68*length, .35)
            weight = gain*(hit-.55*prep-.34*settle)
            p["torso.twist"] += hand*4*weight
            p["torso.roll"] += hand*2.4*weight
            p["head.nod"] += 3*(prep-settle)
            weak = "larm" if hand == 1 else "rarm"
            p[weak+".raise"] *= 1-.25*hit
            p[weak+".swing"] *= 1-.19*hit
        # Ease tall filler arcs away from the eyes, leaving authored contact alone.
        if events and not travel and not flights:
            for arm in ("larm", "rarm"):
                key = arm+".swing"
                if p[key] > 67:
                    p[key] = 67 + 18*math.tanh((p[key]-67)/18)
        for start, end in quiet:
            ease = max(0., min(1., (t-start+.09)/.19, (end+.12-t)/.21))
            for arm in ("larm", "rarm"):
                p[arm+".raise"] *= 1-.65*ease
                p[arm+".swing"] *= 1-.55*ease
        for start in reactions:
            nod = pulse(t, start, .36 if comic else .49)
            p["head.nod"] += (-7 if comic else 3)*gain*nod
            p["torso.pitch"] += (-5 if comic else 3 if paired else 1)*nod
            if paired:
                p["head.tilt"] += 4*side*pulse(t, start+.12, .58)
        for f in flights:
            start, end = f["start"], f["end"]
            delta = f["target"]-f["origin"]
            power = min(1, abs(delta)/3)
            lift = power*pulse(t, start, max(.08, end-start))
            impact = power*pulse(t, end-.04, .23) if f["target"] == 0 else 0
            recover = power*pulse(t, end+.12, .3) if f["target"] == 0 else 0
            p["torso.pitch"] += 11*impact-5*recover
            p["head.nod"] += 8*impact-4*recover
            p["lleg.swing"] += side*11*lift
            p["rleg.swing"] -= side*7*lift
            p["larm.raise"] += 7*lift+6*impact
            p["rarm.raise"] += 4*lift+4*recover
    actor.pose_filter = pose


def perform(scene, actors, b, at, static, contact):
    perf = scene.performance
    perf.update(v7=True, hook7=b.get("_hook7"), comic7=b["_comic7"])
    active = set()
    for name, actor in actors.items():
        own = [a for a in b["do"] if a.get("who") == name]
        if (name in b["_locked"] or actor.avatar not in RHYTHM or getattr(actor, "held", [])
                or any(a["do"] in static or a.get("gesture") in contact for a in own)
                or any(a["do"] in contact and name in (a.get("to"), a.get("target")) for a in b["do"])):
            continue
        active.add(name)
        layer(actor, b, own, at, perf["lines"], [f for f in perf["flights"] if f["who"] == name])
    original = scene.finish_frame
    previous = {}

    def finish(frame, t, fps):
        if not t:
            previous.clear()
        original(frame, t, fps)
        for n in active:
            st = frame["actors"][n]
            target = st["smile"]
            protected = any(c["who"] == n and c["at"] <= t < c["end"] for c in b["_protected"])
            if not protected and not (target > 0 and previous.get(n, target) <= 0):
                target += (previous.get(n, target)-target)*math.exp(-19/fps)
            st["smile"] = previous[n] = round(target, 4)
    scene.finish_frame = finish
