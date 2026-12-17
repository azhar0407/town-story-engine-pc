"""ACTING+ move family: contact acting (push / grab-pull / slap), squash & anticipation, and
held emotional states (tremble / celebrate / cry / laugh) built on act.py poses, fall.hit_react
and walk.turn.

    squash(a, t, amount, dur)        root.squash dip -> overshoot -> 1 (no-op if channel absent)
    anticipation(a, t, pose, dur)    move into a counter pose (named act pose or channel dict)
    push(a, target, t, ...)          wind back, both hands shove; returns CONTACT time (t + 0.18)
    grab_pull(a, target, t, ...)     grab at t + 0.18, drag target `dist` studs toward a; returns end
    recoil(a, t, side)               hit_react + squash
    slap_react(a, target, t, ...)    act.slap + target hit_react at slap_contact; returns contact
    tremble(a, t0, t1)               cover pose + high-frequency shake layer; returns t1
    celebrate(a, t, dur)             arms up, two hops, squash on each landing; returns end
    cry(a, t, dur)                   hands on face, bowed head, shoulder-heave layer; returns end
    laugh(a, t, dur)                 head back, torso-rock layer, hands on belly; returns end
    shrug(a, t) / think(a, t)        pose wrappers with a held beat; return end

Conventions (as act/fall/walk): times are seconds, F = 1/30 reference frame, keys are targets and
the actor springs land them; arm/head lag (+1 fr) is the engine's. Contact moves face the target
with a cheat toward +y (the camera side) so the shove reads in frame, register
scene.contacts ((a.name, target.name), t0, t1) when the scene carries that list (collision-check
exemption, anim.Scene.collisions), record "contact" events on both actors, and drop sfx/impact
effects when a scene is passed. The victim's stagger is fall.hit_react's; this module only adds
the squash on top. root.squash is volume-preserving in the renderer (default 1.0); every squash
call is guarded so an actor without the channel simply skips it.
"""
import math
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(_HERE), "core"))
sys.path.insert(0, _HERE)
import anim  # noqa: E402,F401  (channel names / defaults; also puts core on the path for siblings)
import act  # noqa: E402
import fall  # noqa: E402
import walk  # noqa: E402

F = 1 / 30.0  # one reference frame

P = dict(
    cheat=0.25,              # fraction of the way facing is cheated toward +y (camera), max cheat_max deg
    cheat_max=30.0,
    push_contact=0.18,       # push(): t -> hands land
    push_wind=0.10,         # wind-back duration; the strike takes the rest
    push_reach=3.2,         # gap above this: step in first so the hands can touch
    push_gap=2.6,           # root-to-root gap after the step-in (hands ~2.3 fwd + torso front ~0.5)
    push_arm=88.0,           # arm swing at contact (horizontal, palms on the chest)
    push_lunge=0.45,        # max root lunge into the shove (studs, x strength)
    grab_contact=0.18,       # grab_pull(): t -> hands close
    grab_gap=2.6,
    shake_hz=(13.0, 17.3),   # tremble layer frequencies (incommensurate pair, no visible period)
)

__all__ = ["squash", "anticipation", "push", "grab_pull", "recoil", "slap_react",
           "tremble", "celebrate", "cry", "laugh", "shrug", "think"]


# ------------------------------------------------------------------ helpers

def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


def _pos(a, t):
    return a.value("root.x", t), a.value("root.y", t)


def _wrap180(deg):
    while deg > 180.0:
        deg -= 360.0
    while deg < -180.0:
        deg += 360.0
    return deg


def _face_toward(a, t, tx, ty):
    """walk.turn toward (tx, ty), cheated toward +y (yaw 0, the camera side) by P['cheat'] of the
    way, at most P['cheat_max'] deg, so a shove across the stage still shows the pusher's face."""
    ax, ay = _pos(a, t)
    heading = math.degrees(math.atan2(-(tx - ax), ty - ay))   # yaw 0 = +y, forward = (-sin, cos)
    cheat = _clamp(P["cheat"] * _wrap180(0.0 - heading), -P["cheat_max"], P["cheat_max"])
    return walk.turn(a, t, heading + cheat, scene=None)


def _side_from(target, other_xy, t):
    """fall.hit_react `side` for a hit arriving from other_xy: +1 = from the target's right."""
    tx, ty = _pos(target, t)
    yaw = math.radians(target.value("root.yaw", t))
    rx, ry = math.cos(yaw), math.sin(yaw)                     # target's right vector
    d = (other_xy[0] - tx) * rx + (other_xy[1] - ty) * ry
    return 1 if d >= -0.05 else -1                            # dead-front hit: default to the right


def _register_contact(scene, a, target, t0, t1):
    """Exempt the pair from the collision check while they touch, if the scene tracks contacts."""
    contacts = getattr(scene, "contacts", None) if scene is not None else None
    if isinstance(contacts, list):
        contacts.append(((a.name, target.name), t0, t1))


def _sfx(scene, t, name, gain=0.6):
    if scene is not None and hasattr(scene, "effect"):
        scene.effect(t, "sfx", name=name, gain=gain)


def _impact(scene, t, xy, radius=1.2):
    if scene is not None and hasattr(scene, "effect"):
        scene.effect(t, "impact", pos=(xy[0], xy[1], 1.8), radius=radius, n=5, style="burst", frames=2)


def _step_in(a, t, target, t_arrive, gap):
    """If a is too far from target for the hands to touch, key root.x/y (plus a stepping leg swing
    and a small root.z hop) so a arrives `gap` studs from the target at t_arrive. Returns the
    (x, y) a will occupy at t_arrive either way."""
    ax, ay = _pos(a, t)
    tx, ty = _pos(target, t)
    dx, dy = tx - ax, ty - ay
    d = math.hypot(dx, dy)
    if d <= P["push_reach"] or d < 1e-6:
        return ax, ay
    ux, uy = dx / d, dy / d
    dest = (tx - ux * gap, ty - uy * gap)
    a.move(t, max(F, t_arrive - t), {"root.x": dest[0], "root.y": dest[1]}, ease="out")
    mid = t + (t_arrive - t) * 0.55
    a.move(t, mid - t, {"lleg.swing": 30, "rleg.swing": -18, "root.z": 0.09}, ease="out")
    a.move(mid, max(F, t_arrive - mid), {"lleg.swing": 12, "rleg.swing": -8, "root.z": 0.0}, ease="smooth")
    return dest


def _layer(a, t0, t1, fn, ramp=0.12):
    """Additive layer active in [t0, t1] with a smoothstep envelope; fn(u_seconds) -> channel dict
    (unscaled). Returns {} outside the window, so layers can accumulate on the actor."""
    def _fn(actor, t):
        if t <= t0 or t >= t1:
            return {}
        e = _clamp(min((t - t0) / ramp, (t1 - t) / ramp), 0.0, 1.0)
        e = e * e * (3.0 - 2.0 * e)
        return {c: v * e for c, v in fn(t - t0).items()}
    a.layer(_fn)
    return _fn


# ------------------------------------------------------------------ squash / anticipation

def squash(a, t, amount=0.82, dur=0.18):
    """Squash-and-stretch beat on root.squash: dip to `amount` at t + 0.35 dur, overshoot to
    1 + (1 - amount) * 0.5 at t + 0.75 dur, back to 1 at t + dur (the channel's own spring adds
    a little more settle). amount < 1 squashes, > 1 stretches. Guarded: an actor without the
    root.squash channel is a silent no-op. Returns t + dur."""
    try:
        if "root.squash" not in a.ch:
            return t + dur
        over = 1.0 + (1.0 - amount) * 0.5
        a.key(t, {"root.squash": a.ch["root.squash"].sample(t)}, ease="smooth")
        a.key(t + 0.35 * dur, {"root.squash": amount}, ease="out")
        a.key(t + 0.75 * dur, {"root.squash": over}, ease="smooth")
        a.key(t + dur, {"root.squash": 1.0}, ease="smooth")
    except (KeyError, AttributeError, TypeError):
        pass
    return t + dur


def anticipation(a, t, pose_counter, dur=0.1):
    """Move into a counter pose over `dur` (the wind-back before a strike / jump / shove): a named
    act.POSES pose goes through act.pose (full upper body, no dip), a channel dict is keyed as-is
    (partial). The caller keys the action itself from t + dur. Returns t + dur."""
    if isinstance(pose_counter, str):
        act.pose(a, t, pose_counter, dur=dur, dip=False)
    elif pose_counter:
        a.move(t, dur, dict(pose_counter), ease="out")
    return t + dur


# ------------------------------------------------------------------ contact acting

def push(a, target, t, scene=None, strength=1.0, face=None):
    """Two-handed shove. Face target (cheated +y) and wind back over 0.1 s (arms cocked behind,
    torso counter-leaned, slight crouch + squash), then strike: both arms swing to ~88 deg
    (palms flat on the chest), torso lunges in and the root lunges a small step toward the
    target. CONTACT at t + 0.18: target recoils via fall.hit_react (side computed from where a
    stands, stagger included) plus a squash; a holds the follow-through ~0.12 s then recovers.
    If the gap is > 3.2 studs a steps in first so the gap is ~2.6 before contact and the hands
    actually reach. `strength` scales lunge/squash/sfx; `face` overrides a's expression
    (default "angry"). Registers the contact window, records "contact" events, sfx whoosh + thud.
    Returns the contact time."""
    strength = _clamp(strength, 0.3, 2.0)
    contact = t + P["push_contact"]
    wind = t + P["push_wind"]
    tx, ty = _pos(target, t)
    a.face(t, face or "angry")
    _face_toward(a, t, tx, ty)
    start = _step_in(a, t, target, wind, P["push_gap"])
    # wind back (counter pose), then strike into the contact
    anticipation(a, t, {"arms.swing": -38, "arms.raise": 22, "arms.twist": 0,
                        "torso.pitch": -10 * strength, "head.nod": 8, "root.z": -0.12}, dur=P["push_wind"])
    squash(a, t, 1.0 - 0.10 * strength, 0.16)
    dx, dy = tx - start[0], ty - start[1]
    d = math.hypot(dx, dy) or 1.0
    lunge = _clamp(d - 2.25, 0.12 if d > 1.8 else 0.0, P["push_lunge"] * strength)
    lx, ly = start[0] + dx / d * lunge, start[1] + dy / d * lunge
    a.move(wind, contact - wind, {"arms.swing": P["push_arm"], "arms.raise": 6, "arms.twist": 10,
                                  "torso.pitch": 16 * strength, "head.nod": -4,
                                  "root.x": lx, "root.y": ly, "root.z": 0.02}, ease="in")
    # held follow-through, then recover to a guard pose (keys run past the returned contact time)
    a.hold(contact + 0.12, ["larm.swing", "rarm.swing", "larm.raise", "rarm.raise", "torso.pitch"])
    a.move(contact + 0.12, 0.25, {"arms.swing": 25, "arms.raise": 10, "arms.twist": 0,
                                  "torso.pitch": 4, "head.nod": 0, "root.z": 0.0}, ease="smooth")
    # victim: recoil + squash at the contact frame
    walk.release(target, contact)
    fall.hit_react(target, contact, side=_side_from(target, (lx, ly), contact), scene=scene)
    squash(target, contact, _clamp(1.0 - 0.14 * strength, 0.70, 1.0), 0.22)
    _register_contact(scene, a, target, t - 0.1, t + 4.0)
    a.event(contact, "contact", kind="push", target=target.name)
    target.event(contact, "contact", kind="push", by=a.name)
    _sfx(scene, wind, "whoosh", 0.35)
    _sfx(scene, contact, "thud", _clamp(0.7 * strength, 0.2, 1.0))
    _impact(scene, contact, ((lx + tx) / 2.0, (ly + ty) / 2.0), radius=1.1 * strength)
    return contact


def grab_pull(a, target, t, scene=None, dist=1.6):
    """Grab the target and drag it `dist` studs toward a. Reach with both arms (stepping in first
    if the gap is too wide to touch), hands close at t + 0.18 (contact registered, target face
    -> shock), then the pull: target root keys in stagger steps toward a with alternating leg
    swings, arms flailing and head tossing, while a leans back, braces its legs and steps back a
    little so the pair does not collapse into each other. Ends still holding on (target hunched,
    a in the lean-back grip) for the caller to pose out of. Returns the end of the pull."""
    grab = t + P["grab_contact"]
    tx, ty = _pos(target, t)
    a.face(t, "angry")
    _face_toward(a, t, tx, ty)
    start = _step_in(a, t, target, grab, P["grab_gap"])
    anticipation(a, t, {"arms.swing": -25, "arms.raise": 18, "torso.pitch": -7, "head.nod": 6,
                        "root.z": -0.08}, dur=0.08)
    a.move(t + 0.08, grab - t - 0.08, {"arms.swing": 84, "arms.raise": 8, "arms.twist": 12,
                                       "torso.pitch": 12, "head.nod": -2, "root.z": 0.0}, ease="in")
    # pull geometry: from the target's grab-time spot straight toward a
    gx, gy = _pos(target, grab)
    dx, dy = start[0] - gx, start[1] - gy
    d = math.hypot(dx, dy) or 1.0
    ux, uy = dx / d, dy / d
    px, py = -uy, ux                                          # perpendicular, for the stagger wobble
    pull_dur = 0.35 + 0.18 * abs(dist)
    end = grab + pull_dur
    walk.release(target, grab)
    target.face(grab, "shock")
    squash(target, grab, 0.90, 0.18)
    n = max(2, int(round(abs(dist) / 0.55)))
    for i in range(1, n + 1):
        ti = grab + pull_dur * i / n
        wob = 0.08 * (1 if i % 2 else -1) * (1.0 - i / (n + 1.0))
        target.key(ti, {"root.x": gx + ux * dist * i / n + px * wob,
                        "root.y": gy + uy * dist * i / n + py * wob}, ease="smooth")
        lead, trail = ("lleg", "rleg") if i % 2 else ("rleg", "lleg")
        target.move(ti - pull_dur / n, pull_dur / n,
                    {lead + ".swing": 34, trail + ".swing": -20,
                     "torso.pitch": -12, "torso.roll": 9 if i % 2 else -9,
                     "head.tilt": -14 if i % 2 else 14, "head.nod": -8,
                     "arms.swing": (125, 45) if i % 2 else (45, 125),
                     "arms.raise": (55, 25) if i % 2 else (25, 55), "arms.twist": 0}, ease="out")
    # settle: legs under it, hunched, arms still up where they were grabbed
    target.move(end, 0.18, {"legs.swing": 0, "legs.raise": 6, "torso.pitch": 8, "torso.roll": 0,
                            "head.tilt": 0, "head.nod": 10, "arms.swing": 62, "arms.raise": 14},
                ease="smooth")
    target.face(end, "pain")
    # a hauls: lean back, braced legs, step back enough to keep a ~1.9-stud gap, grip held
    back = _clamp(abs(dist) - max(0.0, d - 1.9), 0.25, abs(dist))
    a.move(grab, pull_dur, {"torso.pitch": -15, "head.nod": 7, "arms.swing": 68, "arms.raise": 8,
                            "arms.twist": 12, "lleg.swing": 22, "rleg.swing": -24, "root.z": -0.06,
                            "root.x": start[0] + ux * back, "root.y": start[1] + uy * back}, ease="out")
    squash(a, grab, 0.92, 0.2)
    _register_contact(scene, a, target, t - 0.5, t + 4.0)
    a.event(grab, "contact", kind="grab", target=target.name)
    target.event(grab, "contact", kind="grab", by=a.name)
    target.event(end, "dragged", by=a.name, dist=dist)
    _sfx(scene, grab, "hit_soft_light", 0.4)
    _sfx(scene, grab + 0.05, "whoosh", 0.3)
    return end


def recoil(a, t, side=1, scene=None):
    """Hit reaction at contact time t: fall.hit_react (recoil, stagger, crying heave) + a squash
    dip on the impact. side +1 = hit arrives from a's right. Returns hit_react's end (t + 9 fr;
    the stagger/heave run on past it and are cancelable by the next fall/acting move)."""
    walk.release(a, t)
    end = fall.hit_react(a, t, side=side, scene=scene)
    squash(a, t, 0.86, 0.22)
    _sfx(scene, t, "hit_soft_light", 0.5)
    return end


def slap_react(a, target, t, scene=None, side="r"):
    """Slap with the reaction wired up: face the target (cheated +y), act.slap toward it, and at
    act.slap_contact(t) the target takes fall.hit_react (side computed) + squash. Registers the
    contact window and "contact" events; sfx whoosh + punch_light. Returns the contact time
    (a's held follow-through runs on past it, as in act.slap)."""
    tx, ty = _pos(target, t)
    _face_toward(a, t, tx, ty)
    act.slap(a, t, side=side, victim_xy=(tx, ty), scene=scene)
    contact = act.slap_contact(t)
    walk.release(target, contact)
    fall.hit_react(target, contact, side=_side_from(target, _pos(a, contact), contact), scene=scene)
    squash(target, contact, 0.88, 0.2)
    _register_contact(scene, a, target, t - 0.5, t + 4.0)
    a.event(contact, "contact", kind="slap", target=target.name)
    target.event(contact, "contact", kind="slap", by=a.name)
    _sfx(scene, t + 0.1, "whoosh", 0.35)
    _sfx(scene, contact, "punch_light", 0.8)
    return contact


# ------------------------------------------------------------------ held states

def tremble(a, t0, t1, amp=1.0, face="terror"):
    """Fear tremble held from t0 to t1: cover pose (arms folded high across the chest), crouched
    with the head bowed, plus a high-frequency shake layer (torso/head/arms, incommensurate
    ~13/17 Hz sines under a smooth envelope, so it reads as shivering, not vibration). `amp`
    scales the shake. Ends still in the cover pose; pose() out of it. Returns t1."""
    if face:
        a.face(t0, face)
    act.pose(a, t0, "cover", dur=3 * F, dip=False)
    a.move(t0, 3 * F, {"torso.pitch": 13, "head.nod": 17, "root.z": -0.15}, ease="out")
    f1, f2 = P["shake_hz"]
    w1, w2 = 2 * math.pi * f1, 2 * math.pi * f2

    def shake(u):
        return {
            "torso.roll": amp * (2.2 * math.sin(w1 * u) + 1.1 * math.sin(w2 * u + 1.7)),
            "torso.pitch": amp * 1.6 * math.sin(w2 * 0.87 * u + 0.6),
            "head.tilt": amp * 3.0 * math.sin(w1 * 1.1 * u + 2.1),
            "head.nod": amp * 1.8 * math.sin(w2 * 0.96 * u + 0.3),
            "larm.swing": amp * 3.5 * math.sin(w2 * 0.91 * u),
            "rarm.swing": amp * 3.5 * math.sin(w2 * 0.91 * u + 2.4),
            "larm.raise": amp * 2.5 * math.sin(w1 * u + 1.2),
            "rarm.raise": amp * 2.5 * math.sin(w1 * u + 3.6),
            "root.z": amp * 0.02 * math.sin(w1 * 1.07 * u + 0.9),
            "root.squash": amp * 0.015 * math.sin(w2 * u + 0.5),
        }
    _layer(a, t0, t1, shake, ramp=0.12)
    return t1


def celebrate(a, t, dur=1.2, face="joy"):
    """Celebration: arms thrown up (both_arms_up), head back, two small hops across `dur` with a
    crouch-squash before each takeoff and a landing squash on each touchdown, arms pumping and
    legs tucking in the air. Ends standing tall, arms still up. Returns t + dur."""
    if face:
        a.face(t, face)
    z0 = a.ch["root.z"].sample(t)
    act.pose(a, t, "both_arms_up", dur=3 * F, dip=False)
    a.move(t, 3 * F, {"head.nod": -15, "torso.pitch": -7}, ease="out")
    period = dur / 2.0
    for i in range(2):
        ts = t + i * period
        land = ts + period * 0.82
        squash(a, ts, 0.85, 0.16)                             # crouch load
        a.key(ts, {"root.z": z0}, ease="smooth")
        a.key(ts + period * 0.45, {"root.z": z0 + 0.55}, ease="out")   # apex
        a.key(land, {"root.z": z0}, ease="in")                # touchdown
        squash(a, land, 0.82, 0.18)                           # landing squash
        a.event(land, "land", kind="celebrate")
        a.move(ts, period * 0.45, {"arms.swing": 176, "arms.raise": -52, "legs.swing": 20,
                                   "head.nod": -18}, ease="out")
        a.move(ts + period * 0.45, land - ts - period * 0.45,
               {"arms.swing": 162, "arms.raise": -42, "legs.swing": 0, "head.nod": -12}, ease="smooth")
    a.move(t + dur - 0.12, 0.12, {"torso.pitch": -3, "head.nod": -10, "root.z": z0}, ease="smooth")
    return t + dur


def cry(a, t, dur=1.4):
    """Crying held for `dur`: hands_on_face pose, head bowed deep, shoulders heaving on a ~0.32 s
    layer (torso pitch + head lag + a breath of root.z/squash), face cry -> sob halfway. Ends in
    the pose; pose() out of it. Returns t + dur."""
    a.face(t, "cry")
    a.face(t + dur * 0.55, "sob")
    act.pose(a, t, "hands_on_face", dur=3 * F, dip=False)
    a.move(t, 4 * F, {"head.nod": 27, "torso.pitch": 17, "root.z": -0.12, "legs.swing": 17}, ease="out")
    w = 2 * math.pi / 0.32

    def heave(u):
        s = math.sin(w * u) + 0.35 * math.sin(2 * w * u + 0.8)   # sharp inhale, soft exhale
        return {"torso.pitch": 2.6 * s, "head.nod": 2.0 * math.sin(w * u - 1.1),
                "arms.swing": 3.0 * math.sin(w * u - 0.5), "root.z": 0.025 * s,
                "root.squash": -0.012 * s}
    _layer(a, t, t + dur, heave, ramp=0.15)
    return t + dur


def laugh(a, t, dur=1.2):
    """Laughing held for `dur`: head thrown back, hands on the belly, torso rocking on a ~3 Hz
    layer with the head lagging and a small root bounce. Face joy. Settles upright-ish at the
    end, still grinning. Returns t + dur."""
    a.face(t, "joy")
    act.pose(a, t, {"arms.swing": 48, "arms.twist": 38, "arms.raise": 10}, dur=3 * F, dip=False)
    a.move(t, 3 * F, {"head.nod": -17, "torso.pitch": -9, "legs.swing": -9}, ease="out")
    w = 2 * math.pi * 3.0

    def rock(u):
        return {"torso.pitch": 6.0 * math.sin(w * u), "head.nod": 5.0 * math.sin(w * u - 0.9),
                "torso.roll": 2.5 * math.sin(w * 0.5 * u + 0.4),
                "arms.swing": 4.0 * math.sin(w * u - 0.4),
                "root.z": 0.04 * abs(math.sin(w * 0.5 * u)), "root.squash": 0.02 * math.sin(w * u + 0.6)}
    _layer(a, t, t + dur, rock, ramp=0.12)
    a.move(t + dur - 0.15, 0.15, {"torso.pitch": -2, "head.nod": -6}, ease="smooth")
    return t + dur


def shrug(a, t, face=None, scene=None):
    """Shrug wrapper: act "shrug" pose with a held beat and a small head-tilt wiggle, then relax
    the shoulders halfway. Returns the end of the relax."""
    if face:
        a.face(t, face)
    act.pose(a, t, "shrug", dur=2 * F, dip=False)
    a.move(t + 0.18, 0.12, {"head.tilt": -10}, ease="smooth")
    a.move(t + 0.30, 0.15, {"arms.raise": 18, "arms.twist": -10, "head.tilt": 4, "head.nod": 0},
           ease="smooth")
    return t + 0.45


def think(a, t, face=None, scene=None):
    """Think wrapper: act "think" pose (hand to chin), free arm folded across the belly, a slow
    head tilt and one small nod as the idea lands. Returns the end of the nod."""
    if face:
        a.face(t, face)
    act.pose(a, t, "think", dur=3 * F, dip=False)
    a.move(t, 3 * F, {"larm.swing": 68, "larm.twist": 52, "larm.raise": 6, "torso.pitch": 5},
           ease="out")
    a.move(t + 0.25, 0.2, {"head.tilt": 16, "head.turn": -6}, ease="smooth")
    act.nod(a, t + 0.45, deg=9, quick=True)
    return t + 0.75
