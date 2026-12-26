"""V16–18, V21–22. Work on evaluated R6 transforms, never on source keyframes."""

import math

import anim
import contact
import numpy as np
from acting_v3 import PERSONALITY
from acting_v8 import limb, world
from scipy.optimize import least_squares

smooth = contact.smooth
TAU = math.tau
LEGS = ("Left Leg", "Right Leg")
ARMS = ("Left Arm", "Right Arm")
WALK = {"walk", "scurry", "run", "carry", "approach", "retreat"}
STRESS = {"shock", "terror", "angry", "nervous", "worried", "scream", "blushing"}


def clamp(x, b=1):
    return max(-b, min(b, x))


def look(state, point, weight):
    x, y, z = state["loc"]
    yaw = math.atan2(x - point[0], point[1] - y) - state["yaw"] - state["joints"]["Torso"][2]
    head = state["joints"]["Head"]
    head[2] += (clamp(math.remainder(yaw, TAU), 0.65) - head[2]) * weight
    pitch = math.atan2(point[2] - z - 4.5, max(0.1, math.dist((x, y), point[:2])))
    head[0] += (clamp(pitch, 0.42) - head[0]) * weight


def balance(s, lean, roll):
    j = s["joints"]
    prev = anim.lowest_point(j)
    j["Torso"][0] += lean
    j["Torso"][1] += roll
    for part in LEGS:
        j[part][0] -= lean * 0.86
        j[part][1] -= roll * 0.89
    x, y, z = s["loc"]
    s["loc"] = (x, y, z + (prev - anim.lowest_point(j)) * s["squash"])


def plant(s, part, anchor, weight):
    # Fit stance leg in the moving pelvis coordinate system, then share residual
    # with pelvis translation. R6 has no knee; keep the existing sole height.
    old = np.array(s["joints"][part])
    ground = anim.lowest_point(s["joints"])

    def residual(angles):
        s["joints"][part] = angles.tolist()
        return np.r_[np.subtract(limb(s, part, 1), anchor)[:2], 0.18 * (angles - old)]

    result = least_squares(residual, old, bounds=(old - 0.13, old + 0.13), max_nfev=7)
    s["joints"][part] = (old + weight * (result.x - old)).tolist()
    foot = limb(s, part, 1)
    x, y, z = s["loc"]
    s["loc"] = (
        x + clamp(anchor[0] - foot[0], 0.08) * weight,
        y + clamp(anchor[1] - foot[1], 0.08) * weight,
        z + (ground - anim.lowest_point(s["joints"])) * s["squash"],
    )


def body_ik(state, goals, w):
    """Fit the torso and both arm chains with the R6 feet as support constraints."""
    joints = state["joints"]
    feet = [limb(state, part, 1) for part in LEGS]
    origin = np.array(state["loc"])
    old = np.array(joints["Torso"])
    ground = anim.lowest_point(joints)
    radius = math.hypot(0.5, 1.62)

    def residual(x):
        state["loc"] = tuple(origin + np.r_[x[:2], 0])
        joints["Torso"] = (old + x[2:]).tolist()
        gaps = [np.linalg.norm(contact.point(state, side) - goal) - radius for side, goal in goals]
        return np.r_[gaps, x[:2] * 0.55, x[2:] * 0.27]

    result = least_squares(residual, np.zeros(5), bounds=(-0.19, 0.19), max_nfev=9)
    residual(result.x * w)
    for part, foot in zip(LEGS, feet):
        e = np.array(joints[part])

        def foot_error(x):
            joints[part] = x.tolist()
            return np.r_[np.subtract(limb(state, part, 1), foot)[:2], 0.03 * (x - e)]

        opt = least_squares(foot_error, e, bounds=(e - 0.28, e + 0.28), max_nfev=6)
        joints[part] = opt.x.tolist()
    x, y, z = state["loc"]
    state["loc"] = (x, y, z + (ground - anim.lowest_point(joints)) * state["squash"])


def meeting(a, b, shake):
    # The intersection of the two rigid reach spheres is a circle. Select
    # its audience-facing lower arc to avoid an inward elbow flip.
    axis = b - a
    length = max(0.001, np.linalg.norm(axis))
    normal = axis / length
    outward = np.array([0.0, 1.0, -0.51 + shake])
    lateral = outward - normal * np.dot(normal, outward)
    if np.linalg.norm(lateral) < 0.01:
        lateral = np.array([1.0, 0.0, 0.0])
    radius = math.sqrt(max(0.0, 0.5**2 + 1.62**2 - (length / 2) ** 2))
    return (a + b) / 2 + lateral * radius / np.linalg.norm(lateral)


def interact(frame, event):
    u = (frame["t"] - event["at"]) / event["duration"]
    if not 0 <= u <= 1:
        return
    a = frame["actors"][event["who"]]
    b = frame["actors"].get(event.get("other"))
    k = event["kind"]
    w = smooth(u / 0.29) * smooth((1 - u) / 0.26)
    mass = max(0, min(1, float(event.get("weight", 0.4))))
    errors = []

    def reach(s, side, goal):
        hand = contact.reach(s, side, np.array(goal), w)
        errors.append(math.dist(hand, goal))
        if w > 0.94:
            frame.setdefault("touch_points", []).append(hand.tolist())
        return hand

    if k in ("reach", "two_hands", "door", "locker"):
        target = event["target"]
        yaw = a["yaw"]
        if "prop_path" in event:
            from shot_check import _prop_at

            p = event["prop_path"]
            x, y, z, rotation = _prop_at(p, frame["t"])
            target = (x, y, z + 0.5 * p["size"][2])
            yaw = math.radians(rotation)
        if k in ("door", "locker"):
            import hinges

            target = hinges.handle(event, frame["t"])
        balance(a, -(0.025 + 0.065 * mass) * w, 0)
        look(a, target, w * 0.78)
        if k == "two_hands":
            width = float(event.get("width", 1.8))
            goals = [
                (side, np.add(target, np.multiply((math.cos(yaw), math.sin(yaw), 0), side * width / 2)))
                for side in (-1, 1)
            ]
        else:
            goals = [(-1 if event.get("side") == "left" else 1, target)]
        body_ik(a, goals, w)
        for side, goal in goals:
            reach(a, side, goal)
    else:
        sign = min((-1, 1), key=lambda j: math.dist(contact.point(a, j), b["loc"]))
        # Keep a three-quarter view of both faces even when inherited gaze
        # points in the opposite direction. Turn the torso before reaching.
        for actor, partner in ((a, b), (b, a)):
            aim = world(partner, (0, 0, 1.5))
            x, y, _ = actor["loc"]
            yaw = math.remainder(math.atan2(x - aim[0], aim[1] - y) - actor["yaw"], TAU)
            torso = actor["joints"]["Torso"]
            torso[2] += (clamp(yaw, 0.19) - torso[2]) * w
            head = actor["joints"]["Head"]
            head[2] += (clamp(yaw - torso[2], 0.31) - head[2]) * w
            head[0] += (0.03 - head[0]) * w
        response = smooth((u - 0.27) / 0.19) * smooth((1 - u) / 0.31)
        if k == "handshake":
            side = min((-1, 1), key=lambda j: math.dist(contact.point(a, sign), contact.point(b, j)))
            target = meeting(
                contact.point(a, sign), contact.point(b, side), 0.12 * math.sin(4 * math.pi * u)
            )
            left = reach(a, sign, target)
            right = reach(b, side, target)
            frame["palm_gap"] = max(frame.get("palm_gap", 0), math.dist(left, right) * w)
        elif k == "pat":
            b["joints"]["Head"][0] -= 0.09 * response
            side = min((-1, 1), key=lambda j: math.dist(contact.point(b, j), a["loc"]))
            reach(a, sign, contact.point(b, side) + [0, 0, 0.35 + 0.1 * math.sin(6 * math.pi * u)])
        elif k == "hug":
            for s, o in ((a, b), (b, a)):
                balance(s, -0.062 * w, 0)
                for side in (-1, 1):
                    reach(s, side, world(o, (-side * 1.15, -0.12, side * 0.31)))
        else:
            impulse = 1 if k == "push" else -1
            balance(a, -0.11 * impulse * w, 0)
            balance(b, 0.16 * response * impulse, 0.025 * response)
            for side in (-1, 1):
                reach(a, side, world(b, (-side * 0.77, 0.48, 0.07)))
    if w > 0.94:
        frame["reach_error"] = max(frame.get("reach_error", 0), max(errors))


def extras(frame, background, cfg):
    cast = frame["actors"]
    lead = cast.get(cfg["subject"])
    t = frame["t"]
    impulse = cfg["peak"] if cfg["intent"] in ("flee", "discover", "challenge") else None
    for e in cfg["world_events"]:
        if e["kind"] == "sound" and t >= e["at"]:
            impulse = e["at"]
    for j, name in enumerate(background):
        s = cast[name]
        if not s["vis"]:
            continue
        other = cast[background[j ^ 1]] if (j ^ 1) < len(background) else None
        level = 0.22 if cfg["key"] else 1
        if other and math.dist(s["loc"], other["loc"]) < 6:
            turn = 0.5 + 0.5 * math.sin(2.6 * (cfg["start"] + t) + j * math.pi)
            look(s, world(other, (0, 0, 1.55)), turn * 0.48 * level)
            s["joints"]["Right Arm"][0] += turn * 0.24 * level
        if impulse is not None and lead:
            delay = t - impulse - 0.11 - 0.06 * (j % 6)
            look(s, world(lead, (0, 0, 1.5)), 0.85 * smooth(delay / 0.22) * smooth((1.38 - delay) / 0.4))
        # Only extras yield. Keep authored marks and contact pairs in place.
        for n, o in cast.items():
            if n == name or not o["vis"]:
                continue
            x, y, z = s["loc"]
            dx, dy = x - o["loc"][0], y - o["loc"][1]
            dist = math.hypot(dx, dy)
            if 0.001 < dist < 2.4 and abs(z - o["loc"][2]) < 3:
                offset = 0.44 * smooth((2.4 - dist) / 1.4) / dist
                s["loc"] = (x + dx * offset, y + dy * offset, z)


def animate(scene, frames, cfg, fps):
    flags = set(cfg["features"])
    profiles = {a.name: a.avatar for a in scene.actors}
    background = [n for n in profiles if n not in cfg["cast"] and not n.startswith("_")]
    locked = set(cfg["fixed"]) | set(cfg["held"])
    steps = {}
    for event in scene.events("step"):
        steps.setdefault(event["actor"], []).append(event["t"])
    anchors, smiles = {}, {}
    if "body" in flags:
        for n in set(cfg["cast"]) - locked - set(cfg["authored"]):
            # Smooth isolated automatic head reversals without moving key poses.
            keys = [tuple(f["actors"][n]["joints"]["Head"]) for f in frames]
            for i in range(1, len(frames) - 1):
                f = frames[i]
                if any(
                    c["who"] == n and c["important"] and c["at"] <= f["t"] < c["end"]
                    for c in cfg["protected"]
                ):
                    continue
                for k in range(3):
                    a, b, c = keys[i - 1][k], keys[i][k], keys[i + 1][k]
                    diff = math.remainder(a - b, TAU) + math.remainder(c - b, TAU)
                    if 0.24 < abs(diff) < 1.5:
                        f["actors"][n]["joints"]["Head"][k] += diff * 0.23
    for i, fr in enumerate(frames):
        t = fr["t"]
        clock = t + cfg["start"]
        env = smooth(t / 0.19) * smooth((scene.duration - t) / 0.24)
        for n in cfg["cast"]:
            s = fr["actors"][n]
            if not s["vis"]:
                continue
            avatar = profiles[n]
            _, posture, delay, pace = PERSONALITY[avatar]
            phase = sum(map(ord, avatar)) % 37 * 0.42
            j = s["joints"]
            face = s.get("face") or "neutral"
            protected = any(c["who"] == n and c["at"] <= t < c["end"] for c in cfg["protected"])
            in_contact = any(
                n in (e["who"], e.get("other")) and e["at"] <= t <= e["at"] + e["duration"]
                for e in cfg["contacts"]
            )
            free = n not in locked and not in_contact and n not in cfg["authored"]
            feeling, until = cfg["memory"].get(n, ("neutral", -100))
            stress = max(
                float(face in STRESS), float(feeling in STRESS) * math.exp(-max(0, clock - until) / 1.35)
            )
            dt = t - cfg["peak"] - (0 if n == cfg["subject"] else delay)
            impulse = smooth((dt + 0.12) / 0.22) * smooth((1.18 - dt) / 0.63)
            if "story" in flags and cfg["intent"] != "listen" and free and not protected:
                if n in (cfg["subject"], cfg["partner"]):
                    other = cfg["subject"] if n == cfg["partner"] else cfg["partner"]
                    if other in fr["actors"]:
                        look(
                            s,
                            world(fr["actors"][other], (0, 0, 1.55)),
                            (0.36 + 0.045 * cfg["affinity"]) * impulse,
                        )
                    if face == "neutral" and 0.08 < dt < 0.82:
                        s["face"] = face = (
                            cfg["emotion"]
                            if n == cfg["subject"]
                            else (
                                "happy"
                                if cfg["affinity"] > 0
                                else "shock"
                                if cfg["intent"] == "discover"
                                else "neutral"
                            )
                        )
                    if cfg["intent"] == "hide" and n == cfg["subject"]:
                        j["Head"][2] += 0.18 * impulse
                        j["Head"][0] -= 0.11 * impulse
                    if cfg["intent"] == "flee":
                        # Abort only automatically added arm gestures.
                        for arm in ARMS:
                            j[arm][0] *= 1 - 0.55 * impulse
            if "life" in flags and free:
                cycle = TAU * clock * 0.31 * pace + phase
                breath = math.sin(cycle) + stress * 0.44 * math.sin(2 * cycle)
                balance(s, env * 0.014 * breath, env * 0.013 * math.sin(0.52 * cycle))
                j["Head"][0] += env * (0.006 * posture - 0.011 * math.sin(cycle - 0.23))
                j["Left Arm"][1] += env * 0.019 * math.sin(cycle - 0.4)
                j["Right Arm"][1] -= env * 0.012 * math.sin(cycle - 0.73)
                # Pause, glance, and recover at different rates across the official cast.
                accent = env * math.sin(phase + clock * pace * 2.15)
                if not protected and not s.get("mouth"):
                    if avatar == "finn":
                        j["Head"][2] += 0.073 * accent
                    elif avatar == "rex":
                        j["Torso"][2] += 0.047 * accent
                    elif avatar == "polly" and (stress or cfg["affinity"] > 0):
                        j["Head"][1] += 0.051 * accent
                    elif avatar == "zoe":
                        j["Head"][1] -= 0.03 * accent
                    elif avatar in ("mom", "grandma_rose"):
                        j["Head"][0] -= 0.023 * accent
                    elif avatar in ("miss_hart", "principal_cole"):
                        j["Head"][2] += 0.017 * accent
                    elif avatar == "mayor_grant":
                        j["Right Arm"][0] += 0.062 * accent
                    elif avatar == "noir":
                        j["Head"][2] += 0.032 * accent
                if not protected and cfg["blink"] and not s.get("mouth"):
                    blink = (clock + phase) % (3.45 / pace)
                    if blink < 0.085 or (stress and 0.18 < dt < 0.26):
                        s["blink"] = True
            if "face" in flags:
                if free and not protected:
                    dx, dy = s.get("eyes", (clamp((s.get("gaze") or [0])[0] / 40), 0))
                    flick = (clock + phase) % 1.73
                    if 0.16 < flick < 0.44:
                        dx += (0.25 + 0.14 * stress) * math.cos(phase)
                        dy += 0.13
                    s["eyes"] = (round(clamp(dx) * 8) / 8, round(clamp(dy) * 8) / 8)
                    if face in ("sus", "angry", "side_eye") and not s.get("lid"):
                        s["half_lid"] = "both"
                    if -0.16 < dt < 0 and cfg["intent"] != "listen":
                        s["micro"] = 1
                s["pupil"] = (
                    1.08 if face in ("shock", "terror") else 0.93 if face in ("angry", "sus") else 1.0
                )
                smile = s.get("smile", float(face in ("happy", "blushing", "joy", "grin", "smug")))
                value = smiles.get(n, smile if t == 0 else 0.0)
                value += clamp(smile - value, 6 / fps)
                smiles[n] = value
                if (
                    not protected
                    and not s.get("mouth")
                    and face in ("happy", "blushing", "joy", "grin", "smug")
                ):
                    s["smile_mix"] = round(value * 4) / 4
            if "body" in flags and not in_contact:
                walk = cfg["authored"].get(n) in WALK
                if free or walk:
                    future = frames[min(len(frames) - 1, i + max(1, round(fps * 0.13)))]["actors"][n]
                    j["Head"][2] += (
                        0.38 * clamp(math.remainder(future["yaw"] - s["yaw"], TAU), 0.42) * env
                    )
                if walk and n in steps:
                    # Use the actual gait's contact intervals, never extrapolate through a stop.
                    hits = steps[n]
                    k = sum(h <= t for h in hits) - 1
                    if k >= 0:
                        part = LEGS[1 - k % 2]
                        elapsed = t - hits[k]
                        end = min(0.28, hits[k + 1] - hits[k]) if k + 1 < len(hits) else 0.19
                        if elapsed < end:
                            key = (n, k)
                            anchor = anchors.setdefault(key, limb(s, part, 1))
                            plant(s, part, anchor, smooth((end - elapsed) / 0.08) * env)
                            s["stance"] = part
                    if n not in cfg["held"] and cfg["authored"][n] != "carry":
                        j["Head"][0] += env * 0.008 * posture
                        j["Head"][1] += env * 0.023 * math.sin(7 * clock) * pace
        if "world" in flags:
            extras(fr, background, cfg)
        for event in cfg["contacts"]:
            interact(fr, event)
