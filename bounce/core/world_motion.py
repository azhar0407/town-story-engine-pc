"""V29/V33. Deterministic prop channels and sampled trajectories in seconds and studs."""

import math
from copy import deepcopy
from world_catalog import ITEMS

# Semantic verbs share channel implementations. Reject unsupported combinations.
CHANNELS = {}


def verbs(shapes, **groups):
    for shape in shapes.split():
        channels = CHANNELS.setdefault(shape, {})
        for channel, names in groups.items():
            channels.update(dict.fromkeys(names.split(), channel))


verbs("door locker appliance vehicle bus tent", open="open", close="close", lock="lock", unlock="unlock")
verbs("bag pack", open="open unzip", close="close zip", add="add pack", remove="remove unpack")
verbs("book", open="open read", close="close", flip="flip turn_page")
verbs("box", open="open unwrap", close="close wrap", reveal="reveal", add="add", remove="remove")
verbs(
    "bottle flask cup can barrel",
    open="open uncap",
    close="close cap",
    drink="drink sip",
    spill="pour spill",
)
verbs("fruit cake donut", bite="eat bite")
verbs("phone screen", on="on call", off="off hang_up", type="type text dial swipe", flash="photo flash")
verbs("seat sofa", sit="sit", stand="stand")
verbs("mirror", crack="crack", shatter="shatter")
verbs("mirror flask bottle", shatter="shatter")
verbs("light appliance wand vehicle bus", on="on switch_on", off="off switch_off", flash="flash")
verbs("vehicle bus", board="board", exit="exit", drive="drive", stop="stop")
verbs("balloon", pop="pop")
verbs("door locker block shelf", collapse="break collapse")
verbs("paper", flutter="flutter")
verbs("ball barrel can bottle", roll="roll")
for item in ITEMS.values():
    verbs(item["shape"], push="push", pull="pull", drop="drop", fall="fall", rotate="turn")
    if item["hand"]:
        verbs(item["shape"], throw="throw", bounce="bounce")
    item["interactions"] = sorted(CHANNELS[item["shape"]])

DESTROYED = {"shatter", "pop", "collapse"}
MOTION = {"drive", "push", "pull", "throw", "bounce", "roll", "drop", "fall", "flutter", "rotate"}


def trajectory(kind, pose, to, duration, mass, radius, fps=24):
    x, y, z, yaw, pitch = pose
    default = [x, y, 0]
    if kind in ("push", "pull", "drive", "roll", "throw"):
        default = [x + {"pull": -1, "push": 1, "drive": 12}.get(kind, 4), y, 0 if kind == "throw" else z]
    tx, ty, tz = (list(to) + [default[2]])[:3] if to is not None else default
    if kind in ("rotate", "fall"):
        tz = z
    if min(z, tz) < 0:
        raise ValueError("Motion below floor")
    steps = math.ceil(duration * fps)
    for i in range(steps + 1):
        u = i / steps
        v = u * u * (3 - 2 * u) if kind in ("push", "pull", "drive", "rotate") else u
        xx = x + (tx - x) * v
        yy = y + (ty - y) * v
        zz = z + (tz - z) * v
        angle = pitch
        if kind == "throw":
            zz += 0.5 * 32 * duration**2 * u * (1 - u)
        if kind == "bounce":
            for j, (a, b) in enumerate(((0, 0.5), (0.5, 0.8), (0.8, 1.0))):
                if u <= b:
                    t = (u - a) / (b - a)
                    zz = (
                        (z if j == 0 else tz) * (1 - t)
                        + tz * t
                        + 4 * t * (1 - t) * 3 * (0.40**j) / (1 + 0.12 * mass)
                    )
                    break
        if kind == "drop":
            zz = z + (tz - z) * u * u
        if kind == "roll":
            angle += math.degrees(math.hypot(tx - x, ty - y) * u / radius)
        if kind == "fall":
            angle += 90 * u * u
        if kind == "flutter":
            xx += math.sin(u * math.tau * 2) * 0.58
            angle += math.sin(u * math.tau * 3) * 28
        yield [duration * u, xx, yy, yaw + (90 * v if kind == "rotate" else 0), zz, angle]


def compile_events(prop, events, memory, clock, duration, fps=24):
    info = ITEMS[prop["prop"]]
    state = deepcopy(memory)
    pose = [*prop["pos"], prop.get("yaw", 0), state.get("pitch", 0)]
    prop["initial"] = deepcopy(state)
    prop["events"] = []
    end = -1
    for event in sorted(events, key=lambda e: clock(e["at"])):
        start = clock(event["at"])
        length = float(event.get("duration", 0.65))
        verb = event["action"]
        op = CHANNELS[info["shape"]].get(verb)
        if (
            not op
            or state.get("destroyed")
            or start < end - 1e-6
            or not 0.08 <= length <= duration - start + 0.041
        ):
            raise ValueError(f"Invalid, overlapping or out-of-beat action {event}")
        end = start + length
        if op in ("open", "reveal", "board", "exit") and state.get("locked"):
            raise ValueError("Unlock before opening")
        if op in ("lock", "unlock"):
            if op == "lock" and state.get("open"):
                raise ValueError("Close before locking")
            state["locked"] = op == "lock"
        if op in ("open", "close", "reveal"):
            state["open"] = op != "close"
        if op in ("add", "remove", "reveal"):
            item = event.get("item", state.get("item"))
            if not ITEMS.get(item, {}).get("hand"):
                raise ValueError("Expected handheld content")
            if op == "remove" and item != state.get("item"):
                raise ValueError("Missing content")
            if op == "add" and state.get("item"):
                raise ValueError("Container already full")
            state["item"] = None if op == "remove" else item
            state["revealed"] = op == "reveal"
        if op in ("sit", "stand"):
            if not event.get("who"):
                raise ValueError("Chair action requires an actor")
            state["occupied"] = op == "sit"
        if op in ("board", "exit"):
            actor = event.get("who")
            if (
                not actor
                or (op == "exit" and actor != state.get("rider"))
                or (op == "board" and state.get("rider"))
            ):
                raise ValueError("Vehicle needs one matching rider")
            state["rider"] = actor if op == "board" else None
            state["open"] = False
        if op in ("drive", "stop"):
            state["driving"] = op == "drive"
        if op in ("on", "off"):
            state["power"] = op == "on"
        if op in ("drink", "bite", "spill"):
            state["remaining"] = max(0, state.get("remaining", 1) - (0.5 if op == "spill" else 0.25))
        if op == "flip":
            state["page"] = state.get("page", 0) + 1
        if op == "crack":
            state["cracked"] = True
        if op in DESTROYED:
            state["destroyed"] = op
        if op in MOTION:
            if prop.get("path") and not prop.get("_motion"):
                raise ValueError("Choose path or motion actions")
            prop["_motion"] = True
            for t, x, y, yaw, z, pitch in trajectory(
                op, pose, event.get("to"), length, info["mass"], info["size"][2] / 2, fps
            ):
                prop.setdefault("path", []).append([start + t, x, y, yaw, z, pitch])
            pose = [x, y, z, yaw, pitch]
            state.update(pos=pose[:3], yaw=yaw, pitch=pitch)
        prop["events"].append(
            dict(
                at=start,
                duration=length,
                op=op,
                state=deepcopy(state),
                item=event.get("item", state.get("item")),
                pos=pose[:3],
            )
        )
    return state
