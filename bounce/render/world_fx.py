"""V29–33. Translate baked, local-time channels to Blender animation."""

import math
import random
import sets as S
import proplib
from world_stage import key
from world_catalog import ITEMS, PALETTE, OUTFITS

RAIN = {"light_rain", "heavy_rain", "thunderstorm"}


def configure(lk, cfg):
    w = cfg["weather"]
    if w in RAIN | {"fog", "snow", "dust"}:
        lk["haze"] = dict(
            start=6,
            scale=11 if w == "fog" else 26,
            max=0.86,
            color="#f3d397" if w == "dust" else "#cee2f6",
        )
        lk["sun"]["energy"] *= 0.43 if w in RAIN else 0.75
    if w in ("sunrise", "sunset"):
        lk["sun"].update(elev=12, az=-68 if w == "sunrise" else 68, color="#ffb37e")


def costumes(rigs, cfg):
    if "prop_stand" in cfg:
        x, y, z = cfg["prop_stand"]
        S.box("Pedestal", (x, y, z * 0.5), (0.44, 0.44, z), S.mat("Post", "#5d3d2f"))
        S.box("Plinth", (x, y, z - 0.075), (1.65, 1.5, 0.15), S.mat("Plinth", "#98663e"))
    for actor, style in cfg["outfits"].items():
        if actor not in rigs:
            continue
        rig = rigs[actor]
        sleeves = []
        k = proplib.Kit(style)
        k.root.parent = rig["parts"]["Torso"]
        col = "#" + PALETTE[OUTFITS.index(style)]
        pale = "#fff5dd"
        dark = "#263155"
        # Open jacket over the character's original shirt. Preserve face, hair and avatar textures.
        for s in (-1, 1):
            k.box((0.55, 1.06, 1.94), (0.76 * s, 0, 0), col, bevel=0.04)
            k.box((0.14, 0.05, 1.83), (0.48 * s, 0.552, 0), pale, bevel=0.01)
            if style in ("rain", "winter", "camping", "graduation"):
                arm = k.box((1.066, 1.06, 1.36), (0, 0, 0.33), col)
                sleeves.append(arm)
                arm.parent = rig["parts"]["Right Arm" if s > 0 else "Left Arm"]
            if style in ("sports", "beach", "sleep"):
                for j in range(3 if style == "sports" else 6):
                    k.box(
                        (0.42, 0.05, 0.061 if style != "sleep" else 0.13),
                        (0.78 * s, 0.55, -0.67 + j * 0.27),
                        pale,
                    )
        if style in ("uniform", "formal", "graduation"):
            k.box((0.23, 0.12, 0.91), (0, 0.56, 0.32), dark if style == "formal" else "#bf383e")
            k.box((0.45, 0.14, 0.23), (0, 0.57, 0.81), pale)
        elif style == "hospital":
            for w, h in ((0.35, 0.11), (0.11, 0.35)):
                k.box((w, 0.08, h), (0.8, 0.57, 0.47), "#d62b47")
        elif style == "rain":
            k.box((2.08, 1.12, 0.21), (0, 0, -0.77), pale)
        elif style == "winter":
            k.box((2.23, 1.23, 0.4), (0, 0, 0.79), "#bc3a53")
        elif style == "camping":
            k.box((1.7, 0.86, 1.88), (0, -0.91, 0), dark)
        # The existing frame handler hides every object in the avatar collection together.
        for ob in [k.root, *k.root.children, *sleeves]:
            rig["collection"].objects.link(ob)


def weather(scene, cfg, frames, fps):
    w = cfg["weather"]
    rng = random.Random(cfg["seed"])
    end = len(frames)
    if w in ("lightning", "thunderstorm"):
        lamp = S.point((-4, -3, 12), "#dbe9ff", 0, 6).data
        for t, e in ((0, 0), (0.31, 0), (0.34, 8500), (0.38, 0), (0.41, 4400), (0.46, 0)):
            key(lamp, "energy", 1 + (end - 1) * t, e)
    if w in ("day_to_night", "sunrise", "sunset"):
        fade = 0.16 if w == "day_to_night" else 0.54
        a, b = (fade, 1) if w == "sunrise" else (1, fade)
        for ob in scene.objects:
            if ob.type == "LIGHT" and ob.data.type == "SUN":
                base = ob.data.energy
                for frame, val in ((1, a), (end, b)):
                    key(ob.data, "energy", frame, base * val)
        for node in scene.world.node_tree.nodes:
            if node.type == "BACKGROUND":
                strength = node.inputs["Strength"]
                base = strength.default_value
                for f, v in [(1, a), (end, b)]:
                    key(strength, "default_value", f, base * v)
    if w == "clear" or not cfg["outside"] and w not in RAIN | {"snow"}:
        return
    if w in RAIN | {"snow", "leaves", "wind", "dust"}:
        count = {"light_rain": 55, "heavy_rain": 150, "thunderstorm": 180, "snow": 98}.get(w, 32)
        speed = 21 if w in RAIN else 2.6
        color = "#b2d9ff" if w in RAIN else "#ffffff" if w == "snow" else "#dfa64f"
        material = S.mat("Drift", color, emit=0.45)
        size = (
            (0.025, 0.025, 0.51)
            if w in RAIN
            else (0.22, 0.12, 0.04)
            if w in ("leaves", "wind")
            else (0.077,) * 3
        )
        for i in range(count):
            x = rng.uniform(-16, 16)
            y = rng.uniform(-11, 2) if cfg["outside"] else -11.35
            z = rng.uniform(0, 14)
            ob = S.box("Drift", (x, y, z), size, material, bevel=0)
            ob.visible_shadow = False
            ob.rotation_euler.y = -0.14
            for f in range(1, end + 1):
                t = (f - 1) / fps
                height = (z - speed * t) % 14
                key(
                    ob,
                    "location",
                    f,
                    (
                        x + math.sin(t * 2 + i) * 0.38 + (14 - height) * (0.12 if w in RAIN else 0.45),
                        y,
                        height,
                    ),
                )
                if w in ("leaves", "wind"):
                    key(ob, "rotation_euler", f, (t * 3, i, t * 5 + i))
    if not cfg["outside"]:
        return
    if w in RAIN | {"puddles", "snow"}:
        k = proplib.Kit("Wet")
        for j in range(11):
            k.sphere(
                1,
                (rng.uniform(-13, 13), rng.uniform(-6, 6), 0.023),
                "#eef8ff" if w == "snow" else "#779bab",
                (rng.uniform(0.52, 1.8), rng.uniform(0.35, 0.83), 0.03),
                rough=0.044,
            )
        for name in cfg["outfits"]:
            last = None
            for i, f in enumerate(frames):
                s = f["actors"].get(name)
                if not s or not s["vis"]:
                    continue
                x, y, z = s["loc"]
                if z > 0.25 or (last and math.dist(last, (x, y)) < 1.25):
                    continue
                last = x, y
                foot = k.sphere(1, (x, y, 0.06), "#a3b1bb", (0.29, 0.59, 0.018))
                key(foot, "hide_render", 0, True)
                key(foot, "hide_render", i + 1, False)
    if w == "rainbow":
        batch = S.Batch("Rainbow")
        for j, col in enumerate(("#ff6969", "#ffc456", "#fff470", "#6ac892", "#5db2ec", "#9868d8")):
            mat = S.mat("Spectrum", col, emit=0.35)
            for t in range(51):
                a = t * math.pi / 50
                batch.box(
                    ((17 - j * 0.43) * math.cos(a), -31, (17 - j * 0.43) * math.sin(a)),
                    (1, 0.27, 1),
                    mat,
                )
        batch.build(False)
    if w in ("clouds", "wind", "rainbow"):
        for i in range(6):
            k = proplib.Kit("Cloud")
            for x in range(-2, 3):
                k.sphere(1, (x * 1.8, 0, -x * x * 0.39), "#fff8f1", (2.3, 1.5, 1.8))
            for f in (1, end):
                key(k.root, "location", f, (i * 11 - 33 + f / fps * 1.4, -32, 13 + i % 3 * 2))


def particles(op, pos, f, d):
    rng = random.Random(f)
    k = proplib.Kit("Impact")
    x, y, z = pos
    if op == "spill":
        pool = k.sphere(1, (x, y + 0.6, 0.055), "#65c4ec", (1.12, 0.75, 0.04), rough=0.08)
        key(pool, "scale", f, (0,) * 3)
        key(pool, "scale", f + d, (1,) * 3)
    for i in range(14):
        color = {"shatter": "#c9f6ff", "spill": "#74cbff", "pop": "#e86281", "collapse": "#a47955"}.get(
            op, "#e9cfac"
        )
        v = 0.26 if op == "collapse" else 0.08
        ob = k.box((v, v * 2, v * 0.55), (x, y, z), color)
        key(ob, "scale", f - 1, (0,) * 3)
        key(ob, "scale", f, (1,) * 3)
        dx, dy = rng.uniform(-1.6, 1.6), rng.uniform(-1.6, 1.6)
        for j in range(9):
            u = j / 8
            height = (z + 0.55) * (1 - u) + 0.04 + u * (1 - u) * rng.uniform(1, 2)
            key(ob, "location", f + u * d, (x + u * dx, y + u * dy, height))
            key(ob, "rotation_euler", f + u * d, (u * 5, 0, u * i))
        if op not in ("collapse", "shatter"):
            key(ob, "scale", f + d + 1, (0,) * 3)


def animate(root, prop, fps):
    parts = [o for o in root.children if "channel" in o]
    info = ITEMS[prop["prop"]]
    w, l, h = info["size"]
    original = {o: (o.location.copy(), o.rotation_euler.copy()) for o in parts}
    content = {}

    def state_at(state, f):
        for o in parts:
            loc, rot = original[o]
            loc, rot = loc.copy(), rot.copy()
            channel = o["channel"]
            scale = 1
            if state.get("open"):
                if channel in ("panel", "lock"):
                    # Hinge at left jamb, rotate both panel and handle together.
                    loc.x, loc.y = -w * 0.46 - (loc.y - 0.2 * l), 0.2 * l + loc.x + w * 0.46
                    rot.z += math.pi / 2
                if channel == "cover":
                    loc.x = -loc.x - w
                    rot.z += math.pi
                if channel == "lid":
                    loc.z += h * 0.75
                    rot.y += 0.38
                if channel == "zip":
                    loc.x += w * 0.26
            if channel == "lock" and state.get("locked"):
                rot.y += math.pi / 2
            if channel in ("display", "bulb") and not state.get("power", True):
                scale = 0
            if state.get("destroyed"):
                scale = 0
            if "remaining" in state:
                scale *= state["remaining"] ** 0.5
            if channel == "page" and state.get("page", 0) % 2:
                loc.x -= w
            if channel == "glass" and state.get("cracked"):
                rot.y = 0.045
            if state.get("occupied") and not channel:
                loc.z *= 0.976
            key(o, "location", f, loc)
            key(o, "rotation_euler", f, rot)
            key(o, "scale", f, (scale,) * 3)
        for name, obj in content.items():
            active = state.get("item") == name and not state.get("destroyed")
            key(obj, "scale", f, (0.62 if active else 0,) * 3)
            key(obj, "location", f, (0, 0, h * (1.1 if state.get("revealed") else 0.31)))

    if info["shape"] == "light":
        bulb = S.point(prop["pos"], info["color"], 130, 1.8)
        bulb.parent = root
        bulb.location = (0, 0, h * 0.84)
        key(bulb.data, "energy", 0, 130 if prop["initial"].get("power", True) else 0)
        for e in prop["events"]:
            start = e["at"] * fps + 1
            key(bulb.data, "energy", start, bulb.data.energy)
            if e["op"] == "flash":
                key(bulb.data, "energy", start + e["duration"] * fps / 2, 600)
            key(
                bulb.data,
                "energy",
                start + e["duration"] * fps,
                130 if e["state"].get("power", True) else 0,
            )
    for state in [prop["initial"]] + [e["state"] for e in prop["events"]]:
        name = state.get("item")
        if name and name not in content:
            content[name] = proplib.build(name, parent=root)
    prev = prop["initial"]
    state_at(prev, 0)
    if prev.get("pitch") and not prop.get("path"):
        root.rotation_euler.x = math.radians(prev["pitch"])
    for e in prop["events"]:
        f = 1 + round(fps * e["at"])
        d = max(2, round(e["duration"] * fps))
        op = e["op"]
        state_at(prev, f)
        if op in ("board", "exit"):
            state_at(dict(prev, open=True), f + d / 2)
        state_at(e["state"], f + d)
        prev = e["state"]
        if op in ("spill", "pop", "shatter", "collapse", "drop", "bounce", "fall", "throw"):
            particles(
                op, e["pos"], f + d if op in ("drop", "bounce", "fall", "throw") else f + d // 2, d
            )
        if op in ("flash", "type", "flip", "drink", "spill", "drive", "crack"):
            for o in parts:
                ch = o["channel"]
                if (op == "flash" and ch in ("bulb", "display")) or (op == "type" and ch == "display"):
                    key(o, "scale", f + d // 2, (1.26,) * 3)
                if op == "flip" and ch == "page":
                    key(o, "rotation_euler", f + d // 2, (0, 0, math.pi / 2))
                if op in ("drink", "spill"):
                    key(o, "rotation_euler", f + d // 2, (1.13, 0, 0))
                if op == "drive" and ch == "wheel":
                    key(o, "rotation_euler", f + d, (math.pi / 2, 0, math.tau * 3))
                if op == "crack" and ch == "glass":
                    for j in range(5):
                        crack = S.box(
                            "Crack",
                            (0, 0, 0),
                            (0.035, 0.025, h * 0.48),
                            S.mat("Fracture", "#faffff"),
                            bevel=0,
                        )
                        crack.parent = root
                        crack.location = (0, l * 0.36, h * 0.57)
                        crack.rotation_euler.y = j * 0.54
                        key(crack, "scale", f, (0,) * 3)
                        key(crack, "scale", f + d, (1,) * 3)
