"""Blender geometry evaluated from immutable frame samples, including out-of-order repairs."""

import math
import bpy
from mathutils import Vector
import sets
import proplib
import creatures
from studio110 import PALETTE
from strokes110 import lines


def rod(ob, a, b):
    a, b = Vector(a), Vector(b)
    ob.location = (a + b) * 0.5
    ob.scale.z = max(0.0001, (b - a).length)
    ob.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()


def caption(parent):
    curve = bpy.data.curves.new("Ink", "FONT")
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.size = 0.28
    curve.extrude = 0.006
    curve.materials.append(proplib._m("#172542"))
    label = bpy.data.objects.new("StoryMessage", curve)
    bpy.context.scene.collection.objects.link(label)
    label.parent = parent
    label.location = (0, 0.064, 0.03)
    label.rotation_euler = (math.pi / 2, 0, math.pi)
    return label


def item(model):
    k = proplib.Kit("Story_" + model)
    tool = label = pointer = None
    strokes = {}
    lid = None
    cracks = []
    if model == "key":
        proplib.key(k)
        for ob in k.root.children:
            ob.location.z -= 1.1
    elif model == "bridge":
        for j in range(12):
            k.box(
                (0.49, 1.7, 0.15), (j * 0.51, 0, 0), "#9d5b30" if j % 2 else "#d88c43"
            )
    elif model == "crate":
        k.box((1.45, 0.9, 1.1), (0, 0, 0), "#be743b")
        lid = k.box((1.55, 1.03, 0.14), (0, 0, 0.6), "#874516")
        for j in range(3):
            crack = k.box(
                (0.045, 0.045, 0.35), (0.09 * (j % 2), 0.47, 0.28 - j * 0.27), "#3e2921"
            )
            crack.rotation_euler.y = (-1) ** j * 0.4
            cracks.append(crack)
        for x in (-0.58, 0.58):
            k.box((0.09, 0.98, 1.22), (x, 0, 0), "#5f4539")
    elif model == "gauge":
        k.box((1.95, 0.2, 1.1), (0, 0, 0), "#123040")
        for j in range(9):
            k.box(
                (0.045, 0.08, 0.18),
                (0.8 - 0.2 * j, 0.12, 0.28),
                "#f7dd93" if j < 6 else "#f35753",
            )
        pointer = k.box((0.085, 0.09, 0.74), (0, 0.19, 0), "#ffffff")
    else:
        if model != "badge":
            k.box((1.68, 0.1, 1.16), (0, 0, 0), "#fff5dd")
            label = caption(k.root)
        for op in ("mark", "strike", "draw"):
            strokes[op] = [
                k.cyl(
                    0.052 if op != "draw" else 0.032,
                    1,
                    (0, 0, 0),
                    "#df243f" if op != "draw" else "#1979ef",
                    sides=8,
                    bevel=0,
                )
                for _ in lines(op)
            ]
        tool = k.cyl(0.065, 1, (0, 0, 0), "#ff9412", sides=10)
        tool.parent = None
    children = list(k.root.children)

    def update(row):
        for ob in children:
            ob.hide_render = not row
        if tool:
            tool.hide_render = True
        if not row:
            return
        k.root.location = row["pos"]
        k.root.rotation_euler.z = row.get("yaw", 0)
        u = row.get("progress", 1)
        op = row.get("op")
        if model == "key":
            k.root.scale = (0.52,) * 3
        if model == "bridge":
            k.root.scale.x = max(
                0.01, u if op == "bridge" else 1 if row.get("deployed") else 0.06
            )
        if lid:
            progress = (
                u
                if op == "open"
                else 1 - u
                if op == "close"
                else float(row.get("open", False))
            )
            lid.rotation_euler.x = 1.65 * progress
            lid.location.y = -0.51 + 0.51 * math.cos(lid.rotation_euler.x)
            lid.location.z = 0.6 + 0.51 * math.sin(lid.rotation_euler.x)
            for j, crack in enumerate(cracks):
                crack.hide_render = not row.get("damaged") or (
                    op == "damage" and u * 3 <= j
                )
        if pointer:
            pointer.location.x = 0.8 - 1.6 * row.get("value", 0) * (
                u if op == "gauge" else 1
            )
        if label:
            text = row.get("text", "")
            label.data.size = min(0.34, 2.3 / max(1, len(text)))
            label.data.body = (
                text[: math.ceil(len(text) * u)] if op == "write" else text
            )
        for key, objects in strokes.items():
            enabled = row.get("drawing" if key == "draw" else key)
            for j, (o, (a, b)) in enumerate(zip(objects, lines(key))):
                part = min(1, max(0, u * len(objects) - j)) if op == key else 1
                o.hide_render = not enabled or part <= 0
                rod(
                    o,
                    (-a[0], 0.091, a[1]),
                    (-a[0] - (b[0] - a[0]) * part, 0.091, a[1] + (b[1] - a[1]) * part),
                )
        if tool and row.get("tool"):
            tool.hide_render = False
            rod(tool, *row["tool"])

    return update


def wildlife(style):
    root = creatures.build(style, scale=0.52 if style == "dog" else 0.32)
    parts = [
        (o, o.location.copy(), o.rotation_euler.copy()) for o in root.children_recursive
    ]

    def update(row, t):
        visible = row and row["animal"] == style
        for o, p, r in parts:
            o.hide_render = not visible
            if not visible:
                continue
            o.location = p
            o.rotation_euler = r
            if style == "dog":
                if p.z > 1.73 and p.y > 1:
                    a = row["head"]
                    o.location.x = p.x * math.cos(a) - (p.y - 1) * math.sin(a)
                    o.location.y = 1 + p.x * math.sin(a) + (p.y - 1) * math.cos(a)
                    o.rotation_euler.z = r.z + a
                elif p.z < 0.8:
                    phase = row["step"] * 5 + (math.pi if p.x * p.y < 0 else 0)
                    o.location.y += math.sin(phase) * 0.21
                    o.location.z += max(0, math.cos(phase)) * 0.16
                elif p.y < -1:
                    o.rotation_euler.z = math.sin(11 * t) * 0.32
            elif o.name.startswith("bugwing"):
                o.rotation_euler.y = math.sin(t * 22) * 0.58
        if visible:
            root.location = (
                row["x"],
                row["y"],
                1.8 + 0.18 * math.sin(5 * t) if style == "firefly" else 0,
            )
            root.rotation_euler.z = row["yaw"]

    return update


def build(frames, rigs, lightweight, materials):
    rows = {
        n: item(p["model"])
        for n, p in {
            k: v for f in frames for k, v in f.get("items110", {}).items()
        }.items()
    }
    pets = [
        wildlife(style)
        for style in sorted({f["pet110"]["animal"] for f in frames if f.get("pet110")})
    ]
    kit = proplib.Kit("Atmosphere")
    bursts = (
        [
            kit.sphere(0.072, (0, 0, 0), "#ffd539", emit=1.1)
            for _ in range(7 if lightweight else 18)
        ]
        if any("burst110" in f for f in frames)
        else []
    )
    gusts = (
        [
            kit.box((0.84, 0.02, 0.03), (0, 0, 0), "#d3f6ff", emit=0.55)
            for _ in range(5 if lightweight else 12)
        ]
        if any(f.get("weather110", {}).get("wind") for f in frames)
        else []
    )
    links = {}
    wings = {}
    strips = {}
    gilded = {}
    colors = {f.get("weather110", {}).get("palette", "normal") for f in frames} - {
        "normal"
    }
    tinted = {}
    for mat in materials if colors else ():
        if not mat.use_nodes:
            continue
        for node in mat.node_tree.nodes:
            if node.type != "BSDF_PRINCIPLED":
                continue
            sock = node.inputs["Base Color"]
            if not sock.is_linked:
                tinted[sock] = tuple(sock.default_value)
    for name, rig in rigs.items():
        forms = {f["actors"][name].get("form110") for f in frames}
        if "gold" in forms:
            # Object overrides keep catalog meshes, UVs and shared materials intact.
            gold=proplib._m("#f7af21",rough=.23,emit=.12)
            for node in gold.node_tree.nodes:
                if node.type=="BSDF_PRINCIPLED":node.inputs["Metallic"].default_value=.55
            gilded[name]=[]
            for ob in rig["root"].children_recursive:
                if ob.type!="MESH" or ob==rig["parts"]["Head"]:continue
                for slot in ob.material_slots:
                    material=slot.material
                    slot.link="OBJECT"
                    slot.material=material
                    gilded[name].append((slot,material,gold))
        if forms & {"tail", "ribbon", "cable"}:
            for form, colorset, radius in (
                ("tail", ("#922039", "#f74851"), 0.15),
                ("ribbon", ("#7f28c8", "#f78ede"), 0.11),
                ("cable", ("#123040", "#ffbd29"), 0.085),
            ):
                if form in forms:
                    links[name, form] = [
                        kit.cyl(
                            radius * (1 - j * 0.032),
                            1,
                            (0, 0, 0),
                            colorset[j % 2],
                            sides=10,
                            bevel=0,
                        )
                        for j in range(12)
                    ]
        if "wings" in forms:
            wings[name] = []
            for side in (-1, 1):
                wing = proplib.Kit("Wing")
                wing.root.parent = rig["parts"]["Torso"]
                wing.root.location = (side * 0.7, -0.64, 0.3)
                for j, color in enumerate(("#863bce", "#29bdda", "#ffd04a")):
                    wing.sphere(
                        1,
                        (side * (1.12 - 0.17 * j), 0, 0.76 - j * 0.72),
                        color,
                        scale=(1.32 - 0.12 * j, 0.14, 0.53),
                    )
                wings[name].append((side, wing.root, list(wing.root.children)))
        if colors:
            k = proplib.Kit("TeamMarker")
            k.root.parent = rig["parts"]["Torso"]
            k.root.location.x = -1.8
            strips[name] = [
                (
                    color,
                    [k.box((0.21, 0.085, 1.8), (-0.8, 0.58, 0), PALETTE[color])]
                    + [
                        k.box(
                            (0.31, 0.08, 0.095),
                            (-0.8, 0.65, 0.58 - j * 0.26),
                            "#ffffff",
                        )
                        for j in range(list(PALETTE).index(color) + 1)
                    ],
                )
                for color in sorted(colors)
            ]
    fabrics = [
        (o, o.rotation_euler.copy())
        for o in bpy.context.scene.objects
        if gusts and any(k in o.name.lower() for k in ("curtain", "flag", "leaf"))
    ]

    def apply(f):
        t = f["t"]
        for n, fn in rows.items():
            fn(f.get("items110", {}).get(n))
        for fn in pets:
            fn(f.get("pet110"), t)
        for (n, form), objects in links.items():
            pts = f["actors"][n].get("chain110")
            for j, ob in enumerate(objects):
                ob.hide_render = (
                    not pts
                    or not f["actors"][n]["vis"]
                    or f["actors"][n].get("form110") != form
                )
                if pts:
                    rod(ob, pts[j], pts[j + 1])
        for n, slots in gilded.items():
            active=f["actors"][n].get("form110")=="gold"
            for slot,material,gold in slots:
                slot.material=gold if active else material
        for n, pair in wings.items():
            a = f["actors"][n]
            for sign, base, parts in pair:
                base.rotation_euler.z = sign * (0.45 + 0.4 * math.sin(9 * t))
                for o in parts:
                    o.hide_render = a.get("form110") != "wings" or not a["vis"]
        weather = f.get("weather110", {})
        wind = weather.get("wind", 0)
        for ob, r in fabrics:
            ob.rotation_euler.y = r.y + wind * 0.12 * math.sin(t * 6 + ob.location.x)
        for j, ob in enumerate(gusts):
            ob.hide_render = not wind
            ob.location = (
                (j * 4.3 + wind * t * 9) % 10 - 5,
                -1 - j % 3,
                1 + j * 0.55 % 4,
            )
        palette = weather.get("palette", "normal")
        for sock, old in tinted.items():
            color = sets.hexcol(PALETTE[palette]) if palette != "normal" else old
            sock.default_value = tuple(0.48 * a + 0.52 * b for a, b in zip(old, color))
        for name, variants in strips.items():
            a = f["actors"][name]
            for col, parts in variants:
                for ob in parts:
                    ob.hide_render = not a["vis"] or col != (
                        "gold" if a.get("form110") == "gold" else palette
                    )
        for j, ob in enumerate(bursts):
            event = f.get("burst110")
            ob.hide_render = not event
            if event:
                u = event["u"]
                v = math.tau * j / len(bursts)
                ob.location = Vector(event["pos"]) + Vector(
                    (math.cos(v), math.sin(v * 3), math.sin(v))
                ) * (1 + 1.9 * u)
                ob.scale = (1 - u,) * 3

    return apply
