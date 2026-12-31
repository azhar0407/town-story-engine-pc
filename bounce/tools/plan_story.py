"""Automatic staging: plan.json (beats: line, place, marks, actions, optional shots) -> animated segments.

A clip folder with plan.json gets this story.py (make_video.py writes it):

    import os, sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
    import plan_story
    FPS, SEGMENTS, frames_of, build = plan_story.load(os.path.dirname(os.path.abspath(__file__)))

plan.json
{
  "cast": {"leo": "red", "mia": "mia"},                 role -> avatar (assets/avatars_classic/<avatar> preferred)
  "beats": [
    {"text": "In this world, when you fall for someone, you literally fall.",   exact script words, in order
     "set": "school_front",                                                     render/sets.py, sets_school, setlib
     "place": {"leo": [-7, 0.5, -90], "mia": [9, -1.5, 90]},                    x, y, yaw (yaw 0 faces the camera +y)
     "do": [{"who": "leo", "do": "run", "to": [-0.5, 0.5], "at": "w0"},
            {"who": "leo", "do": "face", "face": "love", "at": "w5"},
            {"who": "leo", "do": "fall", "at": "w9"}],                          fall: the IMPACT lands at that word
     "shots": [{"at": "w0", "on": "leo", "size": "medium", "height": "chest", "az": 45, "follow": true}],  optional
     "life": [4, 2],            extras: walkers, idle groups (default from the set; [0, 0] = nobody)
     "wear": {"leo": ["speed_dial", {"prop": "off_switch", "state": "off"}]},
                                wearables on the body all beat (propinfo.WEAR: speed_dial=belt, off_switch=neck);
                                dict entries take "value" (dial 0-10) / "state" (on|off|broken) and optional
                                "show"/"hide" ("wN"). A top-level plan "wear" applies to every beat;
                                a beat's "wear" replaces it per actor.
     "bus": "w2",               a school bus passes behind (school_front)
     "sfx": [["sparkle", "w5", 0.5]],
     "look": "hall_night"}      optional look override
  ]
}

"at": "wN" = start of the beat's N-th word (0-based), "wN+0.3" / "wN-0.2" offsets, or seconds from the beat start.
Verbs: push grab_pull slap recoil tremble celebrate cry laugh squash look_at blink, walk run scurry carry (to [x,y], "stop": false keeps walking), fall (face, direction), fall_back,
drop (height: falls out of the sky, impact at "at"), sink (to/by, slam), pop (out of the floor), slide (dist, after a fall), backwards (dist, dur), get_up,
help_up (target), jump (dx, dy, height), hop, pose (pose, face), look (turn, nod), nod, shock, wave (side),
point (xy), face (face), turn (yaw), alive (until), hide, show, sfx (name, gain), hold (item), sit (on), stand,
lie, sleep (on: bed), eat (item, until), ride (to, until), give (to, item). See STORY_PIPELINE "Using the set".
Actors with no actions in a beat stay alive (breathing). Shots: omitted -> automatic coverage (a cut every
<= 2.2 s, size/angle variety, follow on walkers, a low kick shot on every fall, a punch on reactions).
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
import expression
import performance
import anim  # noqa: E402
import walk as W  # noqa: E402
import jump as J  # noqa: E402
import fall as FL  # noqa: E402
import sit as SI  # noqa: E402
import act as A  # noqa: E402
import shots as C  # noqa: E402
import crowd  # noqa: E402
import setinfo  # noqa: E402
import propinfo  # noqa: E402
import use as U  # noqa: E402
import acting as ACT  # noqa: E402

F = anim.F30
FPS = 24
AUTO = [("medium", "chest", 20), ("wide", "chest", -35), ("close", "chest", 10), ("medium", "high", 55),
        ("medium", "ground", -50), ("wide", "high", 120), ("close", "chest", -25)]
# Natural shot grammar: acting must be visible - medium/close only, wide reserved for explicit plans.
AUTO_NATURAL = [("medium", "chest", 20), ("close", "chest", -18), ("medium", "chest", -35),
                ("close", "chest", 24), ("medium", "high", 45), ("close", "chest", -30)]

from video_defaults import resolve, style as anim_style, dialogue_file, lead_roles
from video_defaults import OFFICIAL, archived_clip, check_cast

def _words(text):
    return [w for w in text.split() if w.strip()]


def _norm(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


class Plan:
    def __init__(self, clip, *, production=True):
        self.clip = clip
        with open(os.path.join(clip,"plan.json"),encoding="utf8") as f:
            raw = json.load(f)
            self.official = not archived_clip(clip)
            if self.official:
                check_cast(raw)
            from video_defaults import production_plan
            self.p = production_plan(raw,clip) if production else resolve(raw,clip)
        from output110 import output
        self.fps = output(self.p)[0] if self.p.get("studio_version")==110 else FPS
        self.style = anim_style(self.p)
        W.set_style("natural" if self.style == "expressive" else self.style)
        tp = os.path.join(clip, "timings.json")
        self.tm = None
        if os.path.exists(tp):
            with open(tp,encoding="utf8") as f:
                self.tm = json.load(f)
        self._time_beats()
        # Validate both scripted and generated reactions against the actual cast.
        for beat in self.p["beats"]:
            for action in beat.get("do", []):
                if (action.get("face") or action["do"]=="react") and "who" in action:
                    name = action["who"]
                    expression.validate(self.p["cast"].get(name,name),performance.emotion(action))

    def _time_beats(self):
        beats = self.p["beats"]
        if self.tm:
            words, times = self.tm["words"], self.tm["times"]
            dur = self.tm["duration"]
        else:                                    # no voice yet: 2.6 words per second placeholder timing
            words = [w for b in beats for w in _words(b["text"])]
            times = [[i / 2.6, (i + 1) / 2.6] for i in range(len(words))]
            dur = len(words) / 2.6 + 0.5
        k = 0
        for b in beats:
            bw = _words(b["text"])
            b["_wt"] = []
            for w in bw:
                # tolerate small mismatches: search forward a few words for the same word
                j = k
                while j < min(len(words), k + 4) and _norm(words[j]) != _norm(w):
                    j += 1
                if j >= len(words) or _norm(words[j]) != _norm(w):
                    j = min(k, len(words) - 1)
                b["_wt"].append(times[j][0])
                k = j + 1
        for i, b in enumerate(beats):
            t0 = 0.0 if i == 0 else b["_wt"][0]
            t1 = beats[i + 1]["_wt"][0] if i + 1 < len(beats) else dur
            b["_t0"], b["_t1"] = t0, t1
        self.duration = dur
        self.direction_issues = []
        self.enhanced = (self.style == "expressive" and self.p.get("direction") == "crush_jumps"
                         and self.p.get("acting_version") in (2,3,4,5,6,7,8,9,10,11))
        self.v3 = self.enhanced and self.p["acting_version"] >= 3
        self.v4 = self.v3 and self.p["acting_version"] >= 4
        self.v5 = self.v4 and self.p["acting_version"] >= 5
        self.v6 = self.v5 and self.p["acting_version"] in (6,7,8,9,10,11)
        self.v7 = self.v6 and self.p["acting_version"] in (7,8,9,10,11)
        self.v8 = self.v7 and self.p["acting_version"] in (8,9,10,11)
        self.v9 = self.v8 and self.p["acting_version"] in (9,10,11)
        self.v10 = self.v9 and self.p["acting_version"] >= 10
        self.v11 = self.v10 and self.p["acting_version"] == 11
        import cinematic
        import video_defaults
        if self.v11 and self.p.get("world_version")==35 and cinematic.enabled(self.p) and not video_defaults.historical(self.clip):
            if self.p.get("story_version")==45:
                import story45
                story45.bind(self)
            import world35
            if self.p.get("studio_version")==110:
                import studio110
                studio110.compile_plan(self,_at)
            world35.prepare(self, _at)
        cinematic.prepare(self)
        if self.v9:
            import acting_v9
            acting_v9.prepare(self.p, _at)
        if self.v8:
            import acting_v8
            acting_v8.prepare(self.p, _at)
        if self.v5:
            import acting_v5
            acting_v5.prepare(self.p, _at)
        if self.v6:
            import acting_v6
            acting_v6.prepare(self.p, _at)
        leads = lead_roles(self.p, self.clip)
        if self.style == "expressive" and self.p.get("direction") == "crush_jumps":
            import crush_direction
            self.direction_issues = crush_direction.stage(beats, _at, leads, self.p if self.enhanced else None)
        if hasattr(self,"world_report"):
            self.world_report=world35.report(beats,world35.snapshot(self.clip))
        if leads and beats:
            screen_time = {}
            for b in beats:
                names = set(b.get("place", {})) | set(b.get("wear", {}))
                names.update(a[k] for a in b.get("do", []) for k in ("who", "target", "to")
                             if isinstance(a.get(k), str))
                for role in {"hero" if name in leads else name for name in names}:
                    screen_time[role] = screen_time.get(role, 0) + b["_t1"] - b["_t0"]
            if "hero" not in screen_time or screen_time["hero"] < max(screen_time.values()):
                self.direction_issues.append(
                    f"Stage {self.p['cast']['hero']} as protagonist (hero) for at least as much "
                    "scene time as any supporting role.")
        if self.p.get("continuity", self.style != "legacy"):   # natural: continuity on unless opted out
            last_place, last_face = {}, {}
            for b in beats:
                place = b.setdefault("place", {})
                who = {d["who"] for d in b.get("do", []) if "who" in d} | set(b.get("wear") or {}) | {d[k] for d in b.get("do", []) for k in ("target", "to") if isinstance(d.get(k), str)}
                for name in who:
                    if name not in place and name in last_place:
                        place[name] = list(last_place[name])
                for name, pl in place.items():
                    last_place[name] = list(pl[:3])
                b["_inherit_face"] = dict(last_face) if self.p.get("expression_continuity",True) else {}
                for d in sorted(b.get("do", []), key=lambda d: _at(b, d.get("at", 0), b["_t0"])):
                    if d.get("do") in ("walk", "run", "scurry", "carry", "teleport") and "who" in d and d.get("to"):
                        yaw = last_place.get(d["who"], [0, 0, 0])[2]
                        last_place[d["who"]] = [d["to"][0], d["to"][1], yaw]
                    default_face = {"sleep":"sleep","shock":"shock","wave":"happy","celebrate":"joy",
                                    "tremble":"terror","hug":"happy","high_five":"happy"}.get(d["do"])
                    if default_face and "who" in d:
                        last_face[d["who"]] = default_face
                    if d.get("face") and "who" in d:
                        last_face[d["who"]] = d["face"]
                    if d.get("do") == "react":
                        last_face[d["who"]] = performance.emotion(d)

    def segments(self):
        return [("b%02d" % i, b["_t0"], b["_t1"], b.get("set", "baseplate"), None) for i, b in enumerate(self.p["beats"])]


def frames_of(t0, t1, fps=FPS):
    return int(round(t0 * fps)), int(round(t1 * fps))


def _at(b, v, T0):
    """'wN[+-x]' or seconds-from-beat-start -> segment-local seconds."""
    if isinstance(v, (int, float)):
        return 0.0 if v == 0 else max(0.0, b["_t0"] - T0 + v)
    m = re.match(r"w(\d+)\s*([+-]\s*[\d.]+)?$", str(v).strip())
    if not m:
        return max(0.0, b["_t0"] - T0)
    i = min(int(m.group(1)), len(b["_wt"]) - 1)
    off = float(m.group(2).replace(" ", "")) if m.group(2) else 0.0
    return max(0.0, b["_wt"][i] - T0 + off)


# ------------------------------------------------------------------ story helpers (segment-local times)

def fall_now(S, a, t, face="love", direction=1):
    t0 = t - 5 * F
    if face:
        a.face(t0 - F, face)
    W.release(a, t0 - F)
    FL.trip_fall(a, t0, direction=direction, scene=S)


def drop_from(a, s, e, h):
    @a.layer
    def fn(actor, t):
        if t <= s:
            return {"root.z": h}
        if t >= e:
            return {}
        u = (t - s) / (e - s)
        return {"root.z": h * (1 - u * u)}


def slide(a, s, dist, dur=0.45):
    @a.layer
    def fn(actor, t):
        if t <= s:
            return {}
        u = min(1.0, (t - s) / dur)
        d = dist * (1 - (1 - u) ** 3)
        yaw = math.radians(actor.value("root.yaw", t))
        return {"root.x": -math.sin(yaw) * d, "root.y": math.cos(yaw) * d}


def backwards(a, s, e, dist):
    yaw = math.radians(a.value("root.yaw", s))
    x0, y0 = a.value("root.x", s), a.value("root.y", s)
    a.hold(s, ["root.x", "root.y"])
    a.ch["root.x"].key(e, x0 + math.sin(yaw) * dist, "linear")
    a.ch["root.y"].key(e, y0 - math.cos(yaw) * dist, "linear")

    @a.layer
    def fn(actor, t):
        if t < s or t > e:
            return {}
        k = math.sin(2 * math.pi * (t - s) / (10 * F))
        return {"lleg.swing": 26 * k, "rleg.swing": -26 * k, "larm.swing": -22 * k, "rarm.swing": 22 * k,
                "root.z": 0.05 * abs(k), "torso.pitch": -6}


def reach_down(a, t):
    W.release(a, t - F)
    A.pose(a, t, {"torso.pitch": 42, "head.nod": 18, "rarm.swing": 75, "larm.swing": 20, "rarm.raise": 6}, dur=2 * F)


def straighten(a, t, face=None):
    A.pose(a, t, {"torso.pitch": 0, "head.nod": 0, "rarm.swing": 0, "larm.swing": 0, "rarm.raise": 0}, dur=2 * F,
           face=face)


def bus_pass(S, t_mid, y=-9.5, speed=42.0, direction=1):
    span = 140.0
    ta, tb = t_mid - span / 2 / speed, t_mid + span / 2 / speed
    yaw = 0.0 if direction > 0 else 180.0
    S.props.append(dict(kind="bus", pos=(-direction * span / 2, y, 0.06), yaw=yaw,
                        path=[(ta, -direction * span / 2, y, yaw), (tb, direction * span / 2, y, yaw)]))
    S.effect(t_mid - 3.0, "sfx", name="bus_pass", gain=0.45)


# ------------------------------------------------------------------ creature props (turkey)

def _turkey_keys(start, legs, pecks, dur, speed=5.5, z0=0.0):
    """Waddle keys: start (t, x, y, yaw); legs [(t, x, y)] walk to each point from t; pecks [t]. Body bobs and
    rocks while walking, a peck pitches the whole bird forward. Keys every 1/12 s."""
    t0, x, y, yaw = start
    plan = []                         # (t_start, t_end, x0, y0, x1, y1)
    cx, cy, ct = x, y, t0
    for (t, x1, y1) in legs:
        ts = max(t, ct)
        d = math.hypot(x1 - cx, y1 - cy)
        plan.append((ts, ts + d / speed, cx, cy, x1, y1))
        cx, cy, ct = x1, y1, ts + d / speed
    keys = []
    n = int(dur * 12) + 1
    yw = yaw
    for i in range(n):
        t = i / 12.0
        px, py, z, rock, moving = x, y, 0.0, 0.0, False
        for (a, b_, x0, y0, x1, y1) in plan:
            if t >= b_:
                px, py = x1, y1
            elif t >= a:
                u = (t - a) / max(1e-6, b_ - a)
                px, py = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
                yw = math.degrees(math.atan2(-(x1 - x0), (y1 - y0)))
                z = 0.18 * abs(math.sin((t - a) * 14))
                rock = 8 * math.sin((t - a) * 14)
                moving = True
                break
        pitch = 0.0
        for pk in pecks:
            if 0 <= t - pk < 0.35:
                pitch = -28 * math.sin(math.pi * (t - pk) / 0.35)
        if not moving and pitch == 0.0:
            z = 0.03 * math.sin(t * 5)
        keys.append((t, px, py, yw + rock, z + z0, pitch))
        x, y = px, py
    return keys


def add_turkeys(S, b, at, actors):
    """beat["turkeys"]: [{"id": "t1", "at": [x, y, yaw] or actor name, "show": "w3" (default 0), "hide": "w9",
    "walk": [["w4", x, y], ...], "pecks": ["w12"], "scale": 1.0}] -> animated turkey props.
    Verbs: {"who": "dad", "do": "turkey", "id": "t1", "at": "w5"} hides the person and pops the turkey in at their
    spot; {"who": "jax", "do": "unturkey", "id": "t1", "at": ...} pops the person back and removes the turkey."""
    out = {}
    for tk in b.get("turkeys", []):
        show = at(tk["show"]) if "show" in tk else 0.0
        if isinstance(tk.get("at"), str) and tk["at"] in actors:
            a = actors[tk["at"]]
            x, y, yaw = a.value("root.x", show), a.value("root.y", show), a.value("root.yaw", show)
        else:
            x, y, yaw = (tk.get("at") or [0, 0, 0])[:3]
        vis = [[0.0, show <= 0.0]]
        if show > 0:
            vis.append([show, True])
        if "hide" in tk:
            vis.append([at(tk["hide"]), False])
        legs = [(at(w[0]), w[1], w[2]) for w in tk.get("walk", [])]
        keys = _turkey_keys((0.0, x, y, yaw), legs, [at(p) for p in tk.get("pecks", [])], S.duration,
                            speed=tk.get("speed", 5.5), z0=tk.get("z", 0.0))
        if tk.get("trail") in actors:                # glued to an actor's path (e.g. the person who poofed)
            src = actors[tk["trail"]]
            keys = [(t, src.value("root.x", t), src.value("root.y", t), src.value("root.yaw", t), z, pt)
                    for (t, _x, _y, _yw, z, pt) in keys]
        # cooties creatures: "z_keys" [["w3", -9], ["w5", 0]] (rise out of the sand / dive), "hover": 0.3 (buzzing
        # bob for fliers), "scale_keys" [["w9", 1], ["w11", 0.2]] (shrink / grow, x the base scale)
        zk = [(at(w), v) for w, v in tk.get("z_keys", [])]
        sk = [(at(w), v) for w, v in tk.get("scale_keys", [])]
        hov = tk.get("hover", 0.0)
        if zk or sk or hov:
            def _lerp(ks, t, dflt):
                if not ks:
                    return dflt
                if t <= ks[0][0]:
                    return ks[0][1]
                for (ta, va), (tb, vb) in zip(ks, ks[1:]):
                    if ta <= t <= tb:
                        u = (t - ta) / max(1e-6, tb - ta)
                        u = u * u * (3 - 2 * u)
                        return va + (vb - va) * u
                return ks[-1][1]
            base = tk.get("scale", 1.0)
            keys = [(t, x_, y_, yw, (_lerp(zk, t, z) if zk else z) + hov * math.sin(t * 2 * math.pi * 1.4), pt,
                     base * _lerp(sk, t, 1.0))
                    for (t, x_, y_, yw, z, pt) in keys]
        S.props.append(dict(kind="turkey", pos=(x, y, 0.0), yaw=yaw, scale=tk.get("scale", 1.0), path=keys,
                            vis=vis, style=tk.get("style", "turkey")))
        out[tk["id"]] = (x, y)
    return out


# ------------------------------------------------------------------ follower crowds

def add_followers(S, b, at, actors, cast, seed, available=None):
    """beat["followers"]: [{"leader": "jax", "n": 30, "cols": 5, "gap": 2.0, "row": 2.2, "back": 3.0,
    "leave": "w12", "gait": "walk", "avatars": [...]}] -> extras in a block BEHIND the leader that walk where he
    walks (same start/end, each a beat later), stand idle when he stands, and with "leave" turn around one by one
    and walk away. Formation is built against the leader's heading over the beat."""
    import random
    for k, fd in enumerate(b.get("followers", [])):
        L = actors[fd["leader"]]
        dur = S.duration
        x0, y0 = L.value("root.x", 0.0), L.value("root.y", 0.0)
        x1, y1 = L.value("root.x", dur), L.value("root.y", dur)
        moving = math.hypot(x1 - x0, y1 - y0) > 1.0
        hd = math.radians(L.value("root.yaw", 0.0)) if not moving else math.atan2(-(x1 - x0), (y1 - y0))
        fx, fy = -math.sin(hd), math.cos(hd)           # leader forward
        rx, ry = fy, -fx                               # leader right
        n, cols = fd.get("n", 20), fd.get("cols", 5)
        gap, row, back = fd.get("gap", 2.0), fd.get("row", 2.3), fd.get("back", 3.2)
        rng = random.Random(seed * 31 + k)
        pool = fd.get("avatars") or (available if available is not None else
                                     [a for a in crowd.EXTRAS if a not in set(cast.values())])
        residents = available and available[0].startswith("resident_")
        if residents:
            if fd.get("avatars"):
                raise ValueError("Use residents for crowd casting")
            pool = [key for key in available if key not in {a.avatar for a in S.actors}]
            if n>len(pool):
                raise ValueError("Not enough distinct residents")
        if not pool:
            raise ValueError("CAST: no unused official follower available")
        leave = at(fd["leave"]) if "leave" in fd else None
        for i in range(n):
            r, c = i // cols, i % cols
            off_r = (c - (cols - 1) / 2) * gap + rng.uniform(-0.35, 0.35)
            off_b = back + r * row + rng.uniform(-0.3, 0.3)
            sx = x0 - fx * off_b + rx * off_r
            sy = y0 - fy * off_b + ry * off_r
            yaw = math.degrees(math.atan2(-fx, fy))
            a = S.actor(crowd._name(S), avatar=pool[i] if residents else rng.choice(pool), x=sx, y=sy, yaw=yaw)
            a.extra = True
            a.face(0.0, rng.choice(("happy", "neutral", "joy", "smug")))
            if "appear" in fd:                          # pops in on a cue (one by one, front rows first)
                ta = at(fd["appear"]) + i * fd.get("appear_step", 0.03)
                a.visible = [(0.0, False), (ta, True)]
                if i % 6 == 0:
                    S.effect(ta, "sparkle", pos=(sx, sy, 5.0), n=1)
            if fd.get("loop"):                          # copy the leader's action (brushing teeth, waving...)
                A.loop(a, at(fd.get("loop_at", 0.0)) + rng.uniform(0, 0.2), leave if leave else dur, kind=fd["loop"])
            if moving:
                ex = x1 - fx * off_b + rx * off_r
                ey = y1 - fy * off_b + ry * off_r
                W.walk(a, 0.12 + 0.05 * r + rng.uniform(0, 0.12), ex, ey, scene=S, gait=fd.get("gait", "walk"),
                       stop_at_end=not fd.get("through", False))
            elif not fd.get("loop"):
                SI.hold(a, 0.0, leave if leave else dur, kind="alive")
            if leave is not None:                       # one by one: turn around and walk away
                tl = leave + (n - 1 - i) * fd.get("leave_step", 0.06) + rng.uniform(0, 0.1)
                ax, ay = a.value("root.x", tl), a.value("root.y", tl)
                W.walk(a, tl, ax - fx * 40 + rx * rng.uniform(-6, 6), ay - fy * 40 + ry * rng.uniform(-6, 6),
                       scene=S, stop_at_end=False)


# ------------------------------------------------------------------ sinking (heavy = sinks into the floor)

def _sink_layer(a):
    """Additive root.z layer driven by a.sink_keys [(t, depth, dur)] (depth in studs below the floor)."""
    if getattr(a, "_sink_on", False):
        return
    a._sink_on = True

    @a.layer
    def fn(actor, t):
        d = actor.sink_start
        for (t0, depth, dur) in sorted(actor.sink_keys):
            if t >= t0 + dur:
                d = depth
            elif t > t0:
                u = (t - t0) / dur
                e = 1 - (1 - u) ** 3 + 0.12 * math.sin(math.pi * u) * (1 if depth > d else -1)   # small overshoot
                d = d + (depth - d) * min(1.1, e)
                break
            else:
                break
        return {"root.z": -d} if d else {}


# ------------------------------------------------------------------ cooties: bug stages + flying (2026-11-19)
# a.bug_keys [(t, stage, dur)] -> baked "bug" (0..3): 0-1 green spots climb the body (arm, torso, legs, head),
# 2 = antennae pop out, 3 = wings (flapping). Rendered by blender_render (_bug_kit).

CHEAT = 1.8      # hug / high five / draw: face a point this far toward the camera side (+y) of the partner, so
                 # both faces read on camera (stage "cheating out") instead of pure profiles


def _contact(S, a, b, t0, t1):
    """Intended body contact between a and b from t0 to t1 (hug, carry, high five): the collision check skips it."""
    if not hasattr(S, "contacts"):
        S.contacts = []
    S.contacts.append(((a.name, b.name), t0, t1))


def bug_to(a, t, stage, dur=0.6):
    if not hasattr(a, "bug_keys"):
        a.bug_keys = [(0.0, getattr(a, "bug_start", 0.0), 0.0)]
    a.bug_keys.append((t, max(0.0, min(3.0, stage)), dur))


def _fly_layer(a):
    """Additive root.z layer from a.fly_keys [(t, height, dur)]: eased take-off/landing, a buzz bob in the air."""
    if getattr(a, "_fly_on", False):
        return
    a._fly_on = True

    @a.layer
    def fn(actor, t):
        if hasattr(actor, "flight_v6"):
            return actor.flight_v6(t)
        h = 0.0
        for (t0, hh, dur) in sorted(actor.fly_keys):
            if t >= t0 + dur:
                h = hh
            elif t > t0:
                u = (t - t0) / dur
                h = h + (hh - h) * (1 - (1 - u) ** 3)
                break
            else:
                break
        if h <= 0.01:
            return {}
        if hasattr(actor,"flight_v3"):
            from acting_v3 import flight
            return flight(actor,t,h)
        return {"root.z": h + 0.25 * math.sin(t * 2 * math.pi * 1.6) * min(1.0, h / 1.5)}


def fly_to(a, t, h, dur=0.5):
    if not hasattr(a, "fly_keys"):
        a.fly_keys = [(0.0, getattr(a, "fly_start", 0.0), 0.0)]
    a.fly_keys.append((t, h, dur))
    _fly_layer(a)


GIRTH_AT = 2.6     # sunk this deep (studs) = full belly (girth 1.0)
BELLY = True       # plan.json "belly": false -> sinking does not grow a belly (e.g. grounded = sinks, not heavy)


def girth_to(a, t, g, dur=0.35):
    if not hasattr(a, "girth_keys"):
        a.girth_keys = [(0.0, min(1.0, getattr(a, "sink_start", 0.0) / GIRTH_AT), 0.0)]
    a.girth_keys.append((t, max(0.0, min(1.0, g)), dur))


def sink_to(a, t, depth, dur=0.35):
    if not hasattr(a, "sink_keys"):
        a.sink_keys, a.sink_start = [], getattr(a, "sink_start", 0.0)
    a.sink_keys.append((t, depth, dur))
    _sink_layer(a)
    if BELLY:
        girth_to(a, t, depth / GIRTH_AT, dur)            # heavier = bigger belly (and back when lifted)


def hold_item(a, item, t0, t1):
    if not hasattr(a, "held"):
        a.held = []
    a.held.append([item, round(t0, 3), round(t1, 3)])


def wear_of(plan, b):
    """Wearables for a beat: top-level plan "wear" merged under the beat's own "wear" (per actor)."""
    wear = dict(plan.p.get("wear") or {})
    wear.update(b.get("wear") or {})
    return wear


def _depth_at(a, t):
    d = getattr(a, "sink_start", 0.0)
    for (t0, depth, dur) in sorted(getattr(a, "sink_keys", [])):
        if t0 <= t:
            d = depth
    return d


# ------------------------------------------------------------------ build one beat

def build_beat(plan, i, *, inherit_pose=True):
    global BELLY
    BELLY = plan.p.get("belly", True)
    b = plan.p["beats"][i]
    FPS = plan.fps
    f0, f1 = frames_of(b["_t0"], b["_t1"], FPS)
    T0 = f0 / FPS
    S = anim.Scene("beat_%02d" % i, duration=(f1 - f0) / FPS, set_name=b.get("set", "baseplate"))
    S.contacts = []   # intended contact windows (push/grab/hug...) for collision check
    S.head_swap_actors = list(plan.p.get("head_swap") or [])  # legacy, ignored: all actors head-swap
    if b.get("look"):
        S.look = b["look"]
    cast = plan.p["cast"]
    wear = wear_of(plan, b)
    # plan-level wear only dresses actors already in the beat; a beat's own "wear" also summons its actors
    who = set(b.get("place", {})) | {d["who"] for d in b.get("do", []) if "who" in d} | set(b.get("wear") or {}) | {d[k] for d in b.get("do", []) for k in ("target", "to") if isinstance(d.get(k), str)}
    actors = {}
    for k, name in enumerate(sorted(who)):
        x, y, yaw = (b.get("place", {}).get(name) or [-3.5 * (len(who) - 1) / 2 + 3.5 * k, 0.0, 0.0])[:3]
        actors[name] = S.actor(name, avatar=cast.get(name, name), x=x, y=y, yaw=yaw)
        pl = b.get("place", {}).get(name) or []
        if len(pl) > 3 and pl[3]:                      # 4th value: already sunk this deep (studs)
            actors[name].sink_start = pl[3]
            actors[name].sink_keys = []
            _sink_layer(actors[name])
            if BELLY:
                girth_to(actors[name], 0.0, pl[3] / GIRTH_AT, 0.0)
    for name, st in (b.get("bugs") or {}).items():      # "bugs": {"lily": 2} = starts the beat at that bug stage
        if name in actors:
            actors[name].bug_start = float(st)
            bug_to(actors[name], 0.0, float(st), 0.0)
    for name, h in (b.get("flying") or {}).items():     # "flying": {"fogg": 5} = starts the beat in the air
        if name in actors:
            actors[name].fly_start = float(h)
            fly_to(actors[name], 0.0, float(h), 0.0)
    at = lambda v: _at(b, v, T0)  # noqa: E731
    W.set_style("natural" if plan.style == "expressive" else plan.style)
    if plan.p.get("continuity", plan.style != "legacy"):
        for name, a in actors.items():
            f = (b.get("_inherit_face") or {}).get(name)
            if f:
                a.face(0.0, f)
    if b.get("blink") is False or plan.p.get("blink") is False:
        for a in actors.values():
            a.blink = False
    dur = S.duration
    if plan.p.get("city_version")==160:
        invalid=set(b.get("catalog_looks",{}))-set(actors)
        if invalid:raise ValueError("Absent role in catalog_looks: "+str(sorted(invalid)))
    for name, items in wear.items():             # wearables: "speed_dial" | {"prop": ..., "value"/"state", "show", "hide"}
        if name not in actors:                   # plan-level wear for an actor absent from this beat
            continue
        a = actors[name]
        a.worn = []
        for it in items if isinstance(items, list) else [items]:
            entry = {"prop": it} if isinstance(it, str) else dict(it)
            prop = entry.pop("prop", None)
            if plan.p.get("city_version")==160 and prop in propinfo.WEAR and prop not in ("speed_dial","off_switch"):
                raise ValueError("Use Roblox catalog wardrobe instead of handmade wear "+prop)
            if prop not in propinfo.WEAR:
                raise ValueError("beat %d: %r is not a wearable (wearables: %s)"
                                 % (i, prop, sorted(propinfo.WEAR)))
            t0 = at(entry.pop("show")) if "show" in entry else 0.0
            t1 = at(entry.pop("hide")) if "hide" in entry else dur
            a.worn.append([prop, round(t0, 3), round(t1, 3), entry])   # entry = variant opts (value/state)
    performance.configure(S, actors, plan, b, T0)
    busy, falls, walkers, reactions = set(), [], [], []
    for d in b.get("do", []):
        verb = d["do"]
        t = at(d.get("at", 0.0))
        if verb == "sfx":
            S.effect(t, "sfx", name=d["name"], gain=d.get("gain", 0.8), dur=d.get("dur"))
            continue
        a = actors[d["who"]]
        busy.add(d["who"])
        if d.get("_solve9"):
            other = d.get("target") or d.get("to")
            if other and verb != "shadow" and not d.get("_invalid9"):
                busy.add(other)
                _contact(S, a, actors[other], t, t+d["_length9"])
            if d.get("face"):
                a.face(t, d["face"])
            continue
        if verb in ("walk", "run", "scurry", "carry"):
            if d.get("anticipate", True) and t > 0.12:   # counter-move before launch (upgrade 6)
                ACT.anticipation(a, max(0.0, t - 0.1), {"torso.pitch": -5, "root.z": -0.07, "arms.swing": -12}, dur=0.1)
            gait = "walk" if verb == "walk" else verb
            arrival = W.walk(a, t, d["to"][0], d["to"][1], scene=S, gait=gait, stop_at_end=d.get("stop", verb != "run"))
            if plan.v9:
                S.performance.setdefault("arrivals9", []).append([a.name, t, arrival])
            if d.get("face"):
                a.face(t, d["face"])
            walkers.append((t, a))
            if d.get("plow"):                        # sunk and moving: floor chunks and dust kick up along the path
                px, py = a.value("root.x", t), a.value("root.y", t)
                tt = t + 0.15
                while tt < dur - 0.1:
                    qx, qy = a.value("root.x", tt), a.value("root.y", tt)
                    if math.hypot(qx - px, qy - py) > 0.9:
                        S.effect(tt, "dust", pos=(qx, qy, 0.0), n=6, spread=1.6, size=0.5)
                        px, py = qx, qy
                    tt += 0.3
                S.effect(t + 0.1, "sfx", name="whoosh", gain=0.35)
        elif verb == "fall":
            ACT.squash(a, t, 0.8, 0.22)
            fall_now(S, a, t, face=d.get("face", "love"), direction=d.get("direction", 1))
            S.effect(t, "sfx", name="thud", gain=d.get("gain", 0.8))
            falls.append((t, a))
        elif verb == "drop":
            h = d.get("height", 8.0)
            drop_from(a, max(0.0, t - d.get("time", 0.7)), t, h)
            fall_now(S, a, t, face=d.get("face", "love"))
            S.effect(t, "sfx", name="thud", gain=1.0)
            S.effect(t, "impact", pos=(a.value("root.x", t), a.value("root.y", t), 0.3))
            falls.append((t, a))
        elif verb == "fall_back":
            FL.fall_back(a, t, scene=S)
            S.effect(t + 0.2, "sfx", name="thud", gain=0.8)
            falls.append((t + 0.2, a))
        elif verb == "slide":
            slide(a, t, d.get("dist", 6.0), d.get("dur", 0.55))
            S.effect(t + 0.1, "sfx", name="whoosh", gain=0.5)
        elif verb == "backwards":
            backwards(a, t, t + d.get("dur", 1.4), d.get("dist", 5.0))
        elif verb == "get_up":
            FL.get_up(a, t, scene=S)
        elif verb == "help_up":
            tg = actors[d["target"]]
            reach_down(a, t)
            FL.get_up(tg, t + 0.6, scene=S)
            straighten(a, t + 0.8)
            S.effect(t + 0.7, "sfx", name="boing", gain=0.4)
        elif verb == "teleport" and plan.v5:
            import acting_v5
            acting_v5.teleport(S,a,d,t)
        elif verb == "jump":
            ACT.squash(a, t, 0.85, 0.18)
            lively = plan.enhanced and not b.get("manual_direction")
            height = d.get("height")
            if lively and height is None:
                height = (.85, 1.15, .72, 1.35)[i % 4]
            J.jump(a, t, dx=d.get("dx", 0.0), dy=d.get("dy", 0.0), height=height, scene=S,
                   expressive=lively, lead=("r" if lively and i%2 and not (d.get("dx") or d.get("dy")) else None))
        elif verb == "hop":
            J.hop(a, t, scene=S)
        elif verb == "pose":
            A.pose(a, t, d["pose"], face=d.get("face"), dur=d.get("dur"),
                   flow=(plan.style != "legacy" and not d.get("snap")))
            reactions.append((t, a))
        elif verb == "look":
            A.look(a, t, turn=d.get("turn", 0.0), nod=d.get("nod", 0.0))
        elif verb == "nod":
            A.nod(a, t)
        elif verb == "shock":
            ACT.squash(a, t, 0.88, 0.2)
            A.shock(a, t)
            reactions.append((t, a))
        elif verb == "wave":
            A.wave(a, t, side=d.get("side", "r"), face=d.get("face", "happy"))
        elif verb == "point" and d.get("_aim8"):
            if d.get("face"):
                a.face(t, d["face"])
        elif verb == "point":
            A.point(a, t, at_xy=tuple(d.get("xy", (0.0, 8.0))), face=d.get("face"))
        elif verb == "face":
            a.face(t, d["face"])
        elif verb == "turn":
            W.turn(a, t, d.get("yaw", 0.0), scene=S)
        elif verb == "alive":
            SI.hold(a, t, at(d["until"]) if "until" in d else dur, kind="alive")
        elif verb == "turkey":                       # the person poofs into turkey `id` (its show time = t)
            a.show(t, False)
            S.effect(t, "sparkle", pos=(a.value("root.x", t), a.value("root.y", t), 2.5), n=4, area=1.2)
            S.effect(t, "dust", pos=(a.value("root.x", t), a.value("root.y", t), 0.0), n=9, spread=2.2)
            S.effect(t, "sfx", name="ui_pop", gain=0.6)
            S.effect(t, "sfx", name="sparkle", gain=0.4)
            reactions.append((t, a))
        elif verb == "unturkey":                     # the person pops back (turkey `id` hides at t)
            a.visible = [(0.0, False), (t, True)]
            S.effect(t, "sparkle", pos=(a.value("root.x", t), a.value("root.y", t), 2.5), n=5, area=1.5)
            S.effect(t, "sfx", name="sparkle", gain=0.6)
            reactions.append((t, a))
        elif verb == "sink":                         # {"to": depth studs (0 = standing on the floor), "dur"}
            sink_to(a, t, d.get("to", _depth_at(a, t) + d.get("by", 0.3)), d.get("dur", 0.35))
            if d.get("slam"):                        # "slam": true = a hard drop: thud, dust ring, floor impact
                px, py = a.value("root.x", t), a.value("root.y", t)
                S.effect(t + 0.05, "sfx", name="thud", gain=0.9)
                S.effect(t + 0.05, "dust", pos=(px, py, 0.0), n=9, spread=2.0)
                S.effect(t + 0.05, "impact", pos=(px, py, 0.05), style="ground", radius=2.0)
                reactions.append((t, a))
            else:
                S.effect(t, "sfx", name="hit_soft_light", gain=0.4)
        elif verb == "pop":                          # pop out of the floor like a cork: fast rise + hop + dust
            sink_to(a, t, 0.0, d.get("dur", 0.22))
            J.hop(a, t + d.get("dur", 0.22), scene=S)
            px, py = a.value("root.x", t), a.value("root.y", t)
            S.effect(t, "dust", pos=(px, py, 0.0), n=8, spread=1.8)
            S.effect(t, "sfx", name="boing", gain=0.6)
            S.effect(t + 0.1, "sparkle", pos=(px, py, 4.5), n=2, area=1.0)
            reactions.append((t, a))
        elif verb == "hold":                         # {"item": any propinfo.HAND item, "until", "arm": "down"}
            t_end = at(d["until"]) if "until" in d else dur
            item = d.get("item", "phone")
            hold_item(a, item, t, t_end)
            if item not in ("phone", "camera") and d.get("arm") != "down":   # classic Roblox tool hold
                A.pose(a, t, {"rarm.swing": 88, "rarm.raise": -4}, face=d.get("face"))
                if t_end < dur - 0.2:
                    A.pose(a, t_end, {"rarm.swing": 0, "rarm.raise": 0})
        elif verb == "selfie":                       # arm up, flash, click, sinks a notch
            A.pose(a, t - 0.25, {"rarm.swing": 150, "rarm.raise": -12, "head.nod": -12, "larm.swing": 0},
                   face=d.get("face", "smug"))
            hold_item(a, "phone", max(0.0, t - 0.45), t + 0.9)
            S.effect(t, "flash", color="#ffffff", half=1.5, peak=d.get("flash", 0.45), frames=5)
            S.effect(t, "sfx", name="ui_toggle", gain=0.6)
            if d.get("sink", 0.3):
                sink_to(a, t + 0.05, _depth_at(a, t) + d.get("sink", 0.3), 0.3)
                S.effect(t + 0.1, "sfx", name="hit_soft_light", gain=0.3)
            reactions.append((t, a))
        elif verb == "photo":                        # camera to the eye, flash; the target rises a notch
            A.pose(a, t - 0.3, {"rarm.swing": 95, "larm.swing": 95, "rarm.raise": 18, "larm.raise": 18,
                                "head.nod": 5}, face=d.get("face", "happy"))
            hold_item(a, d.get("item", "camera"), max(0.0, t - 0.5), t + 1.0)
            S.effect(t, "flash", color="#ffffff", half=2.0, peak=d.get("flash", 0.6), frames=6)
            S.effect(t, "sfx", name="ui_toggle", gain=0.7)
            if d.get("target") in actors:
                tg = actors[d["target"]]
                sink_to(tg, t + 0.08, max(0.0, _depth_at(tg, t) - d.get("lift", 0.4)), 0.35)
                S.effect(t + 0.1, "sparkle", pos=(tg.value("root.x", t), tg.value("root.y", t), 4.5), n=1)
                S.effect(t + 0.1, "sfx", name="rise", gain=0.4)
            reactions.append((t, a))
        elif verb == "loop":                         # repeated arm motion: scrub / stir / sharpen
            A.loop(a, t, at(d["until"]) if "until" in d else dur, kind=d.get("kind", "scrub"))
        elif verb == "sit":                          # {"on": "chair2" | "bench1" | "bed" | "swing1" | "floor", "h"}
            on = d.get("on", "floor")
            if on == "floor":
                st_ = dict(h=0.0)
            else:
                seat_prop = next((p for p in b.get("props",[]) if p.get("name",p.get("prop")) == on
                                  and propinfo.PROPS.get(p.get("prop"),{}).get("shape") in ("seat","sofa")), None)
                if seat_prop:
                    x,y = seat_prop["pos"][:2]
                    st_ = dict(x=x,y=y,yaw=seat_prop.get("yaw",0),h=1.5)
                else:
                    st_ = propinfo.seat(b.get("set", "baseplate"), on, S.props)
            st_["box"] = False
            done = SI.sit(a, t, seat=st_, scene=S, face=d.get("face"))
            if on.startswith("swing"):
                done = U.hold_ropes(a, done)
            SI.sit_idle(a, done, at(d["until"]) if "until" in d else dur)
            reactions.append((t, a))
        elif verb == "stand":
            SI.stand_up(a, t, face=d.get("face"))
        elif verb in ("lie", "sleep"):              # {"x", "y", "z" (bed top 2.5), "yaw"} or {"on": "bed"}
            if d.get("on") == "bed":
                lx, ly, lz, lyaw = -8.6, -3.6, 2.6, 0.0
            else:
                lx, ly = d.get("x", a.value("root.x", t)), d.get("y", a.value("root.y", t))
                lz, lyaw = d.get("z", 0.0), d.get("yaw", 0.0)
            done = U.lie(a, t, lx, ly, lz, lyaw, face="sleep" if verb == "sleep" else d.get("face"))
            if verb == "sleep":
                U.sleep_layer(a, done, dur)
        elif verb == "eat":                          # pair with "hold" of a cookie / pizza_slice
            if d.get("item"):
                hold_item(a, d["item"], t, at(d["until"]) if "until" in d else dur)
            U.eat(a, t, at(d["until"]) if "until" in d else dur)
            reactions.append((t, a))
        elif verb == "rock_race":                    # {"to": [x, y], "dur": 2.0}: sits in a rocking chair that
            x0, y0 = a.value("root.x", t), a.value("root.y", t)  # rocks itself along to [x, y] (the maze, 2026-11-20)
            x1, y1 = d["to"]
            yaw = math.degrees(math.atan2(-(x1 - x0), (y1 - y0)))
            ride = d.get("dur", 2.0)
            done = SI.sit(a, t, seat=dict(x=x0, y=y0, yaw=yaw, h=1.6, box=False), scene=S, face=d.get("face"))
            cx, cy = a.value("root.x", done), a.value("root.y", done)
            a.move(done, ride, {"root.x": cx + (x1 - x0), "root.y": cy + (y1 - y0)}, ease="linear")
            n = max(2, int(ride / 0.2))
            for k in range(n):                       # rock back and forth while rolling
                a.move(done + k * ride / n, ride / n, {"torso.pitch": 10 if k % 2 else -8, "head.nod": 6 if k % 2 else -4},
                       ease="out")
            fy = math.radians(yaw)
            ox, oy = math.sin(fy) * 0.0, -math.cos(fy) * 0.0
            keys = [(0.0, x0, y0, yaw, 0.0, 0.0), (done, x0, y0, yaw, 0.0, 0.0)]
            for k in range(n + 1):
                tk = done + k * ride / n
                u = k / n
                keys.append((tk, x0 + (x1 - x0) * u + ox, y0 + (y1 - y0) * u + oy, yaw, 0.0, (9 if k % 2 else -9)))
            S.props.append(dict(kind="lib", prop="rocking_chair", name="rocking chair", said=True, pos=(x0, y0, 0.0),
                                yaw=yaw, scale=1.0, size=propinfo.size("rocking_chair"), path=keys))
            if d.get("face"):
                a.face(t, d["face"])
            walkers.append((t, a))
        elif verb == "ride":                         # {"to": [x, y], "until": "w9"}: pedal a bike there
            U.ride(S, a, t, at(d["until"]) if "until" in d else dur, d["to"][0], d["to"][1])
            if d.get("face"):
                a.face(t, d["face"])
            walkers.append((t, a))
        elif verb == "give":                         # {"to": "mia", "item": "cookie"}
            U.give(a, actors[d["to"]], t, d.get("item", "cookie"),
                   hold_to=at(d["until"]) if "until" in d else dur)
            busy.add(d["to"])
            reactions.append((t, a))
        elif verb == "bug":                          # {"to": 1 spots | 2 antennae | 3 wings, "dur"}
            st_ = float(d.get("to", 1))
            bug_to(a, t, st_, d.get("dur", 0.9 if st_ <= 1 else 0.3))
            px, py = a.value("root.x", t), a.value("root.y", t)
            if st_ <= 1:
                S.effect(t, "sfx", name=d.get("sfx", "hit_soft_light"), gain=0.5)
            else:
                S.effect(t, "sfx", name="boing" if st_ < 3 else "whoosh", gain=0.6)
                S.effect(t, "sparkle", pos=(px, py, 5.2 if st_ < 3 else 3.5), n=2, area=0.8)
            reactions.append((t, a))
        elif verb == "cure":                         # drawn cootie shot: spots/antennae/wings gone, lands
            bug_to(a, t, 0.0, 0.15)
            if getattr(a, "fly_keys", None):
                fly_to(a, t, 0.0, 0.45)
            px, py = a.value("root.x", t), a.value("root.y", t)
            S.effect(t, "sparkle", pos=(px, py, 3.0), n=6, area=1.6)
            S.effect(t, "sfx", name="sparkle", gain=0.7)
            reactions.append((t, a))
        elif verb == "hug":                          # {"to": "mom", "until"}: both turn in and wrap their arms
            tg = actors[d["to"]]
            busy.add(d["to"])
            t_end = at(d["until"]) if "until" in d else min(dur, t + 1.6)
            hug = {"arms.swing": (88, 88), "arms.raise": (-30, -30), "arms.twist": (0, 0), "head.tilt": 8}
            _contact(S, a, tg, t - 0.4, t_end + 0.4)
            for p_, q_ in ((a, tg), (tg, a)):
                W.face(p_, t - 0.2, q_.value("root.x", t), q_.value("root.y", t) + CHEAT, scene=S)
                A.pose(p_, t, hug, face=d.get("face", "happy"))
                if t_end < dur - 0.2:
                    A.pose(p_, t_end, "neutral")
            S.effect(t + 0.1, "sfx", name="hit_soft_light", gain=0.35)
            reactions.append((t, a))
        elif verb == "high_five":                    # {"to": "red"}: hands meet overhead with a slap
            tg = actors[d["to"]]
            busy.add(d["to"])
            _contact(S, a, tg, t - 0.4, t + 0.6)
            for p_, q_, arm in ((a, tg, "rarm"), (tg, a, "larm")):
                W.face(p_, t - 0.25, q_.value("root.x", t), q_.value("root.y", t) + CHEAT, scene=S)
                A.pose(p_, t - 0.2, {arm + ".swing": 150, arm + ".raise": -18}, face=d.get("face", "happy"))
                A.pose(p_, t + 0.45, "neutral")
            mx = (a.value("root.x", t) + tg.value("root.x", t)) / 2
            my = (a.value("root.y", t) + tg.value("root.y", t)) / 2
            S.effect(t, "sfx", name="punch_light", gain=0.8)
            S.effect(t, "sparkle", pos=(mx, my, 6.0), n=2, area=0.6)
            reactions.append((t, a))
        elif verb == "draw":                         # {"on": "lily" (optional), "until"}: marker circles
            t_end = at(d["until"]) if "until" in d else min(dur, t + 1.2)
            hold_item(a, d.get("item", "marker"), t, t_end)
            if d.get("on") in actors:
                tg = actors[d["on"]]
                W.face(a, t - 0.2, tg.value("root.x", t), tg.value("root.y", t) + CHEAT, scene=S)
                _contact(S, a, tg, t - 0.2, t_end + 0.3)
                busy.add(d["on"])
            A.loop(a, t, t_end, kind="draw")
            if t_end < dur - 0.2:
                A.pose(a, t_end, "neutral")
            S.effect(t + 0.1, "sfx", name="ui_pop", gain=0.3)
        elif verb == "scoop":                        # {"who": "dad", "target": "lily"}: lifts them into his arms
            tg = actors[d["target"]]
            busy.add(d["target"])
            A.lift(a, t, "hold_forward")
            _contact(S, a, tg, t - 0.2, dur)
            yaw = math.radians(a.value("root.yaw", t))
            fx, fy = -math.sin(yaw), math.cos(yaw)
            U.lie(tg, t + 0.1, a.value("root.x", t) + fx * 1.5, a.value("root.y", t) + fy * 1.5, 3.0,
                  a.value("root.yaw", t) + 90.0, face=d.get("face"))
            S.effect(t, "sfx", name="whoosh", gain=0.4)
            reactions.append((t, a))
        elif verb == "fly":                          # {"h": 5 (studs), "dur"}: hover with a buzz bob
            fly_to(a, t, d.get("h", 5.0), d.get("dur", 0.6))
            if not plan.v6 or b.get("manual_direction"):
                S.effect(t, "sfx", name="whoosh", gain=0.5)
        elif verb == "land":
            fly_to(a, t, 0.0, d.get("dur", 0.45))
        elif verb == "hide":
            a.show(t, False)
        elif verb == "vanish":                       # gone forever: poof of sparkles and the person disappears
            a.show(t, False)
            S.effect(t, "sparkle", pos=(a.value("root.x", t), a.value("root.y", t), 2.5), n=6, area=1.6)
            S.effect(t, "sfx", name="ui_pop", gain=0.5)
        elif verb == "show":
            a.visible = [(0.0, False), (t, True)]
        elif verb in ("push", "grab_pull", "slap"):
            tg = actors[d.get("target") or d.get("to")]
            busy.add(d.get("target") or d.get("to"))
            if verb == "push":
                ACT.push(a, tg, t, scene=S, strength=d.get("strength", 1.0), face=d.get("face"))
            elif verb == "grab_pull":
                ACT.grab_pull(a, tg, t, scene=S, dist=d.get("dist", 1.6))
            else:
                ACT.slap_react(a, tg, t, scene=S, side=d.get("side", "r"))
            reactions.append((t, a))
        elif verb == "recoil":
            ACT.recoil(a, t, side=d.get("side", 1), scene=S)
            reactions.append((t, a))
        elif verb == "tremble":
            ACT.tremble(a, t, at(d["until"]) if "until" in d else dur, amp=d.get("amp", 1.0), face=d.get("face", "terror"))
        elif verb == "celebrate":
            ACT.celebrate(a, t, dur=d.get("dur", 1.2), face=d.get("face", "joy"))
            reactions.append((t, a))
        elif verb == "cry":
            ACT.cry(a, t, dur=d.get("dur", 1.4))
        elif verb == "laugh":
            ACT.laugh(a, t, dur=d.get("dur", 1.2))
        elif verb == "squash":
            ACT.squash(a, t, d.get("amount", 0.82), d.get("dur", 0.2))
        elif verb == "look_at" and d.get("track", plan.p.get("dynamic_gaze", plan.style == "expressive")):
            performance.track(a, actors.get(d.get("target")), d, t, dur)
            if d.get("avert"):
                a.eye_cues = sorted(getattr(a,"eye_cues",[]) + [(t, d["avert"], -.6), (t+.19,0,0)])
            if d.get("face"):
                a.face(t, d["face"])
        elif verb == "look_at":
            if d.get("target") in actors:
                tg = actors[d["target"]]
                xy = (tg.value("root.x", t), tg.value("root.y", t))
            else:
                xy = tuple(d.get("xy", (0.0, 8.0)))
            ang = A._local_angle(a, t, xy)
            turn = max(-55.0, min(55.0, -ang))
            nod = d.get("nod", 0.0)
            A.look(a, t, turn=turn, nod=nod)
            a.gaze_keys.append((t, round(turn, 1), round(nod, 1)))
            if d.get("face"):
                a.face(t, d["face"])
        elif verb in performance.BLINKS:
            performance.blink(a, d, t)
        elif verb in ("react", "gesture"):
            target = actors.get(d.get("target"))
            kind = d.get("gesture")
            length = d.get("duration",d.get("dur",1.05/a.profile.get("reaction_speed",1)))
            if target:
                performance.track(a,target,dict(d,duration=length),t,dur)
            if kind == "pacing":
                x,y = a.value("root.x",t),a.value("root.y",t)
                back = W.walk(a,t,x+d.get("distance",2),y,scene=S)
                W.walk(a,back+.05,x,y,scene=S)
            solve_contact=(kind in ("hand_over","grab_shoulder") and target is not None
                           and d.get("item","phone")=="phone" and d.get("contact",True)) or (
                           kind in ("write","lean_on_desk") and "desk" in d)
            if solve_contact:
                events=S.performance.setdefault("contacts",[])
                events.append(dict(id=str(len(events)),actor=a.name,other=d.get("target"),kind=kind,
                                   start=t,length=length,desk=d.get("desk"),ready=d.get("ready",False)))
            if kind in ("hand_over","grab_shoulder") and target:
                busy.add(target.name)
                _contact(S,a,target,t,t+length)
                if d.get("face_target",True):
                    W.face(a,t,target.value("root.x",t),target.value("root.y",t),scene=S)
                if kind=="hand_over":
                    mid = t+length*.52
                    item = d.get("item","phone")
                    if not solve_contact:
                        hold_item(a,item,t,mid-.002)
                        hold_item(target,item,mid,dur)
                    else:
                        d=dict(d,contact_side="left")
                    performance.perform(target,dict(gesture="hand_over",do="gesture",duration=length),t)
                else:
                    if solve_contact:
                        d=dict(d,contact_side="left")
                    if solve_contact:
                        performance.perform(target,dict(do="gesture",gesture="freeze",intensity=.8,
                                                        duration=length*.66),t+length*.27)
                    else:
                        ACT.recoil(target,t+.25*length,scene=S)
            if kind=="write" and not solve_contact:
                hold_item(a,d.get("item","marker"),t,t+length)
            performance.perform(a, d, t)
        elif verb == "speak":
            if d.get("_directed") and not dialogue_file(plan.clip).is_file():
                continue
            speech=dict(auto_phonemes=plan.p.get("auto_phonemes",False))
            speech.update(d)
            if "audio" not in d and "dur" not in d and "duration" not in d:
                speech["duration"]=max(0,dur-t)
            performance.speak(a, speech, t, plan.clip, T0)
        else:
            raise ValueError("unknown verb %r in beat %d" % (verb, i))
    # "talk" cues use only their own window. Plain narration never animates the entire cast.
    if plan.p.get("auto_lip_sync") and dialogue_file(plan.clip).is_file():
        explicit={d.get("who") for d in b.get("do",[]) if d["do"]=="speak"}
        for name,actor in actors.items():
            if name in explicit:
                continue
            keys=list(dict(actor.face_keys).items())
            for idx,(start,face) in enumerate(keys):
                stop=min(dur,keys[idx+1][0] if idx+1<len(keys) else dur)
                start=max(0,start)
                if face=="talk" and stop>start:
                    performance.speak(actor,dict(duration=stop-start,auto_phonemes=plan.p.get("auto_phonemes",True)),
                                      start,plan.clip,T0)
    for d in b.get("do", []):
        if d.get("do") == "turkey":                  # turkeys born from a person appear when the person vanishes
            for tk in b.get("turkeys", []):
                if tk["id"] == d.get("id"):
                    tk.setdefault("show", d.get("at", 0.0))
                    tk.setdefault("at", d["who"])
        if d.get("do") == "unturkey":
            for tk in b.get("turkeys", []):
                if tk["id"] == d.get("id"):
                    tk.setdefault("hide", d.get("at", 0.0))
    for name, a in actors.items():
        if plan.style == "expressive":
            continue
        if name not in busy:
            SI.hold(a, 0.0, dur, kind="alive")
        else:
            U.alive_layer(a, 0.0, dur)               # busy characters never freeze between actions
    # held reaction poses relax back to rest after ~1.6 s unless something else moves the arms first
    UPPER = ("pose", "point", "wave", "shock", "selfie", "photo", "hold", "eat", "give", "sit", "lie", "sleep",
             "ride", "loop", "fall", "drop", "fall_back")
    evs = [(at(d.get("at", 0.0)), d) for d in b.get("do", []) if d.get("do") in UPPER and "who" in d]
    for t_, d in evs:
        if d["do"] != "pose" or d.get("keep"):
            continue
        nxt = min([u for u, e in evs if e["who"] == d["who"] and u > t_ + 0.01] + [dur])
        tr = t_ + d.get("hold", 1.6)
        if tr < nxt - 0.3 and tr < dur - 0.4:
            A.pose(actors[d["who"]], tr, "neutral")
    add_turkeys(S, b, at, actors)
    available = None
    if plan.official:
        reserved = set(cast.values()) | {a.avatar for a in actors.values()}
        available = [name for name in OFFICIAL if name not in reserved]
    city = plan.p.get("city_version")==160
    if city:
        import city160
        available = city160.pool(S,plan,b)
    add_followers(S, b, at, actors, cast, i, available)
    for (na, nb, c0, c1) in b.get("contacts", []):  # intended touching: [["kai", "red", "w8", "w12"]] (holding hands)
        _contact(S, actors[na], actors[nb], at(c0), at(c1) if c1 != "end" else dur)
    for fr in b.get("frames", []):                   # invisible framing box for "prop:<name>" shots (aerials):
        S.props.append(dict(kind="frame", name=fr["name"], pos=tuple(fr["pos"]), size=tuple(fr["size"]), yaw=0))
    for sg in b.get("signs", []):                    # floating sign: {"text": "3 DAYS", "over": "lily" | "pos": [x,y,z],
        show = at(sg.get("show", 0.0))               #   "show": "w0", "hide": "w5", "color": "#facc15", "size": 1.0}
        if sg.get("over") in actors:
            o = actors[sg["over"]]
            pos = (o.value("root.x", show), o.value("root.y", show), sg.get("z", 6.4))
        else:
            pos = tuple((list(sg.get("pos", [0, 0, 6])) + [6.0])[:3])
        vis = [[0.0, show <= 0.0]] + ([[show, True]] if show > 0 else [])
        if "hide" in sg:
            vis.append([at(sg["hide"]), False])
        S.props.append(dict(kind="sign", text=sg["text"], pos=pos, vis=vis, show=show, color=sg.get("color", "#facc15"),
                            size=sg.get("size", 1.0), name="sign"))
        S.effect(show, "sfx", name=sg.get("sfx", "ding"), gain=0.5)
    for pr in b.get("props", []):
        if pr.get("prop"):                           # prop library: {"prop": "cookie_jar", "on": "dining_table", "x"}
            if pr.get("on"):
                px, py, pz = propinfo.place_on(b.get("set", "baseplate"), pr["on"], pr.get("x"), pr.get("y"))
            else:
                px, py, pz = (list(pr["pos"]) + [0.0])[:3]
            nm = pr.get("name", pr["prop"])
            said = any(w and re.search(r"\b%s" % re.escape(w), b["text"].lower()) for w in nm.lower().split())
            lp = dict(kind="lib", prop=pr["prop"], name=nm, said=said, pos=(px, py, pz),
                      yaw=pr.get("yaw", 0), scale=pr.get("scale", 1.0),
                      size=tuple(v * pr.get("scale", 1.0) for v in propinfo.size(pr["prop"])))
            if pr.get("path"):          # moving prop: [[t, x, y, yaw(, z, pitch, scale)], ...], t = seconds or "wN"
                lp["path"] = [tuple([at(k[0]) if isinstance(k[0], str) else at(k[0])] + [float(v) for v in k[1:]])
                              for k in pr["path"]]
                for k_ in range(len(lp["path"])):    # pad z with the prop's own height so 4-value keys keep it
                    if len(lp["path"][k_]) == 4:
                        lp["path"][k_] = lp["path"][k_] + (pz,)
            if pr.get("show") is not None or pr.get("hide") is not None:      # {"show": "w3", "hide": "w9"}
                sh = at(pr["show"]) if pr.get("show") is not None else 0.0
                lp["vis"] = [[0.0, sh <= 0.0]] + ([[sh, True]] if sh > 0 else [])
                if pr.get("hide") is not None:
                    lp["vis"].append([at(pr["hide"]), False])
            if "events" in pr:
                lp.update(events=pr["events"],initial=pr["initial"])
            S.props.append(lp)
            continue
        # simple boxes: {"pos": [x, y, z_bottom], "size": [...], "color"}
        nm = pr.get("name")
        said = bool(nm) and any(re.search(r"\b%s" % re.escape(w), b["text"].lower()) for w in nm.lower().split())
        S.props.append(dict(kind="box", pos=tuple(pr["pos"]), size=tuple(pr["size"]), color=pr.get("color", "#a3a2a5"),
                            yaw=pr.get("yaw", 0), name=nm, said=said))
    if plan.v3:
        import acting_v3
        acting_v3.apply_scene(S, actors, b, at, FPS)
        if plan.v4 and not b.get("manual_direction"):
            import acting_v4
            acting_v4.apply_scene(S, actors, b, at)
            if plan.v5:
                import acting_v5
                acting_v5.perform(S, actors, b, at)
                if plan.v6:
                    import acting_v6
                    acting_v6.perform(S, actors, b, at)
                    if plan.v8:
                        import acting_v8
                        acting_v8.perform(S, actors, b, at)
                        if plan.v9:
                            import acting_v9
                            previous = None
                            if inherit_pose and b.get("_carry9"):
                                previous = build_beat(plan, i-1, inherit_pose=False)
                            acting_v9.perform(S, actors, b, at, previous, FPS)
                            if plan.v11:
                                import acting_v11
                                acting_v11.perform(S, b)
    # extras
    info = setinfo.get(S.set)
    life = b.get("life", [4, 2] if info.get("lanes") else [0, 0])
    if city:
        city160.populate(S,plan,b,info,i,actors,available)
    elif (life[0] or life[1]) and available != []:
        xs = [a.value("root.x", 0) for a in actors.values()] or [0]
        ys = [a.value("root.y", 0) for a in actors.values()] or [0]
        ko = (min(xs) - 8, min(ys) - 4, max(xs) + 8, max(ys) + 4)
        avoid = tuple(set(cast.values()))           # extras never look like a story character
        if life[0]:
            crowd.walkers(S, 0.0, dur, n=life[0], seed=11 + i, keep_out=ko, avoid=avoid, avatars=available)
        if life[1]:
            crowd.groups(S, 0.0, dur, n=life[1], seed=61 + i, avoid=avoid, avatars=available)
    if b.get("bus") is not None:
        bus_pass(S, at(b["bus"]), direction=b.get("bus_dir", 1))
    for name, tt, g in b.get("sfx", []):
        S.effect(at(tt), "sfx", name=name, gain=g)
    # shots
    if plan.v10:
        S.performance.update(v10=True, camera10=[])
    group = list(actors.values())
    if b.get("shots"):
        for index, sh in enumerate(b["shots"]):
            on = sh.get("on")
            if isinstance(on, dict):                 # frame a spot (e.g. a turkey): invisible stand-in actor there
                px = S.actor("_spot%d" % len(S.actors), avatar="noir" if plan.official else "red",
                             x=on["x"], y=on["y"], yaw=on.get("yaw", 0))
                px.visible = [(0.0, False)]
                px.extra = False
                SI.hold(px, 0.0, dur, kind="dead")
                subj = px
                # a spot is usually a small creature: frame it wide from chest height (never inside it)
                sh = dict(sh, size="medium" if sh.get("size") in ("close", None) else sh["size"],
                          height="chest" if sh.get("height") == "ground" else sh.get("height", "chest"))
            else:
                def _res(n):                          # "prop:<name>" frames a prop (pos + size) like an actor
                    if isinstance(n, str) and n.startswith("prop:"):
                        pn = n[5:].lower()
                        for pr in S.props:
                            if pn in ((pr.get("name") or "").lower(), (pr.get("prop") or "").lower()):
                                return dict(pos=pr["pos"], size=pr["size"], yaw=pr.get("yaw", 0))
                        raise ValueError("beat %d: shot on unknown prop %r" % (i, n))
                    return actors[n]
                subj = [_res(n) for n in on] if isinstance(on, list) else (_res(on) if on else group)
            t = at(sh.get("at", 0.0))
            t = 0.0 if t < 0.06 else t
            if sh.get("over") in actors and isinstance(on, str) and on in actors:
                C.prepare(S)
                over = actors[sh["over"]]
                gap = math.dist(subj.bounds(t)["head"], over.bounds(t)["head"])
                auto_over = plan.v6 and sh in b.get("_coverage", [])
                if 3.5 < gap < 9:
                    back = 3.3 if auto_over else 2.2
                    cam = C.ots(S, t, subj, over, size=5.38/(gap+back), amount=.08,
                                height=over.bounds(t)["head"][2]+1.65 if auto_over else None,
                                side=sh.get("side", "right"), shoulder_offset=2.18 if auto_over else .9)
                    if auto_over:
                        from shot_check import shot_problems
                        cam.info["check_parts"] = True
                        others = [a for a in actors.values() if a is not subj]
                        if not any(shot_problems(S, t+dt, cam, subj, others) for dt in (.05,.15,.5)):
                            continue
                    elif not _blocked(S, t, [over]):
                        continue
                    S.cuts.pop()
                if auto_over:
                    S.performance.setdefault("ots_fallbacks", []).append(t)
            subj_list = subj if isinstance(subj, list) else [subj]
            others = [x for x in actors.values() if x not in subj_list]
            c = None
            base_az = sh.get("az", 0)
            face_y = sh.get("face_y9", .51 if sh.get("follow") == "face" else None)
            width = .94 if isinstance(on,list) and sh in b.get("_coverage", []) else None
            repair = plan.v10 and b.get("_camera8") and sh.get("repair10")
            if repair:
                from camera_v10 import choose
                end = at(b["shots"][index+1]["at"]) if index+1 < len(b["shots"]) else dur
                c = choose(S, t, end, subj, sh, face_y)
            for daz in (() if repair else (0, 45, -45, 90, -90, 135, -135)):      # auto-rotate until no cast member blocks the lens
                c = C.shot(S, t, subj, size=sh.get("size", "medium"), height=sh.get("height", "chest"),
                           az=base_az + daz, face_y=face_y, width=width,
                           move=sh.get("move", "push"), amount=sh.get("amount", 0.25),
                           follow=sh.get("follow", False), pose_t=at(sh["pose_at"]) if "pose_at" in sh else None,
                           world_az=sh.get("world_az", False))
                if not others or not _blocked(S, t, others):
                    break
                S.cuts.pop()
                c = None
            if c is None:
                c = C.shot(S, t, subj, size=sh.get("size", "medium"), height=sh.get("height", "chest"),
                           az=base_az, face_y=face_y, width=width,
                           move=sh.get("move", "push"), amount=sh.get("amount", 0.25),
                           follow=sh.get("follow", False), world_az=sh.get("world_az", False))
            if "kick" in sh:
                C.kick(c, at(sh["kick"]))
            if "punch" in sh:
                C.punch(c, at(sh["punch"]), sh.get("punch_amount", 0.13))
    else:
        _auto_shots(S, i, group, falls, walkers, reactions, dur, natural=(plan.style != "legacy"))
    if plan.enhanced:
        from acting_director import caption_rows
        S.performance["caption_rows"] = caption_rows(S, actors.values(), C, FPS)
    if "_cine" in b:
        import cinematic
        cinematic.bind(S,b,actors,at)
        if "_studio110" in b:
            from copy import deepcopy
            S.performance["studio110"]=deepcopy(b["_studio110"])
        if "_world" in b:
            S.performance["world35"] = b["_world"]
        if "_story45" in b:
            S.performance["story45"] = b["_story45"]
    if city:
        city160.bind(S,plan,b)
    if plan.p.get("visual_version")==220:
        import visual220
        S.performance["visual220"]=visual220.request(plan.p,b)
    return S


def _blocked(S, t, others, samples=(0.05, 0.5)):
    """True when another character stands between the camera and the shot's target (start or 0.5 s in)."""
    for dt in samples:
        try:
            cam = S.camera_at(t + dt).sample(t + dt)
        except Exception:
            return False
        c, tg = cam["pos"], cam.get("target")
        if tg is None:
            continue
        d = [tg[k] - c[k] for k in range(3)]
        L2 = sum(v * v for v in d) or 1e-9
        for o in others:
            if not o.visible_at(t + dt):
                continue
            p = (o.value("root.x", t + dt), o.value("root.y", t + dt), 2.6 - getattr(o, "sink_start", 0.0))
            u = sum((p[k] - c[k]) * d[k] for k in range(3)) / L2
            if not 0.05 < u < 0.9:
                continue
            q = [c[k] + d[k] * u for k in range(3)]
            if sum((p[k] - q[k]) ** 2 for k in range(3)) ** 0.5 < 1.5:
                return True
    return False


def _auto_shots(S, i, group, falls, walkers, reactions, dur, natural=False):
    """Coverage with a cut every <= 2.2 s. Hook beat (i == 0): punchy push + follow from frame 1."""
    cuts = [0.0]
    for t, a in falls:                       # a low kick shot 0.35 s before every impact
        cuts.append(max(0.0, t - 0.35))
    for t, a in reactions:
        cuts.append(max(0.0, t - 0.05))
    cuts = sorted(set(round(c, 2) for c in cuts if c < dur - 0.4))
    filled = []
    for k, c in enumerate(cuts):
        nxt = cuts[k + 1] if k + 1 < len(cuts) else dur
        filled.append(c)
        gap = 1.7 if natural else 2.2
        while nxt - filled[-1] > gap:
            filled.append(filled[-1] + min(2.0, (nxt - filled[-1]) / 2))
    out = []
    for c in filled:
        if not out or c - out[-1] > 0.45:
            out.append(c)
    for k, c in enumerate(out):
        fall = next(((t, a) for t, a in falls if c <= t < c + 1.0), None)
        walker = next((a for t, a in walkers if t <= c + 0.3), None)
        if fall:
            sh = C.shot(S, c, fall[1], size="wide", height="ground", az=50 if k % 2 else -50, move="hold",
                        pose_t=fall[0] + 0.3)
            C.kick(sh, fall[0])
            continue
        table = AUTO_NATURAL if natural else AUTO
        size, height, az = table[(i * 3 + k) % len(table)]
        subj = walker or (group if len(group) > 1 and size != "close" and not natural else (group[k % len(group)] if group else None))
        if subj is None:
            continue
        hook = i == 0 and k == 0
        sh = C.shot(S, c, subj, size="medium" if hook else size, height=height, az=az,
                    move="push", amount=0.45 if hook else 0.25, follow=bool(walker))
        r = next((t for t, a in reactions if c <= t < c + 1.0), None)
        if r is not None:
            C.punch(sh, r, 0.13)


# ------------------------------------------------------------------ module interface for story_render / run.py

def load(clip):
    plan = Plan(clip)
    segs = plan.segments()

    def build(index=None):
        i = int(os.environ.get("SEG", "0")) if index is None else index
        return build_beat(plan, i)

    build.story_report = getattr(plan,"story_report",None)
    build.world_report = getattr(plan,"world_report",None)
    build.direction_issues = plan.direction_issues
    build.studio_report = getattr(plan,"studio_report",None)
    return plan.fps, segs, lambda a,b: frames_of(a,b,plan.fps), build
