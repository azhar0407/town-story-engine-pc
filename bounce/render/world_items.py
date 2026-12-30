"""Modular studio props. Movable parts have semantic channels independent of Blender names."""

import math
import bpy
from world_catalog import ITEMS, PALETTE

INK = "#24324b"
WHITE = "#fff2d5"
GOLD = "#ffc554"
WOOD = "#976145"
GLASS = "#97dae9"
CACHE = {}


def build(k):
    name = k.name[5:]
    if ITEMS[name]["shape"] == "mirror":
        w, l, h = ITEMS[name]["size"]
        if hasattr(bpy.data, "lightprobes"):
            probe = bpy.data.objects.new("Reflection", bpy.data.lightprobes.new("Mirror", "PLANE"))
            bpy.context.scene.collection.objects.link(probe)
            probe.parent = k.root
            probe.location = (0, 0.28 * l, h / 2)
            probe.rotation_euler = (-math.pi / 2, 0, 0)
            probe.scale = (w / 2, h / 2, 1)
    if name in CACHE:
        for src in CACHE[name]:
            ob = src.copy()
            ob.animation_data_clear()
            ob.parent = k.root
            bpy.context.scene.collection.objects.link(ob)
        return
    d = ITEMS[name]
    shape = d["shape"]
    w, l, h = d["size"]
    c = d["color"]
    n = d["edition"]
    trim = "#" + PALETTE[(n + 4) % 10]
    parts = []

    def tag(ob, key):
        ob["channel"] = key
        parts.append(ob)
        return ob

    def box(x, y, z, a, b, f, color=c, key="", **kw):
        return tag(k.box((a * w, b * l, f * h), (x * w, y * l, z * h), color, **kw), key)

    def cylinder(z, r, height, color=c, key="", top=None, **kw):
        return tag(
            k.cyl(w * r, h * height, (0, 0, h * z), color, r2=None if top is None else top * w, **kw),
            key,
        )

    def ball(x, y, z, a, b, f, color=c, key=""):
        return tag(k.sphere(1, (x * w, y * l, z * h), color, (a * w, b * l, f * h)), key)

    def emblem(z=0.55, y=0.513):
        box(0, y, z, 0.48, 0.035, 0.24, WHITE)
        for i in range(n % 4 + 1):
            box((i - n % 4 / 2) * 0.09, y + 0.03, z, 0.052, 0.035, 0.15, trim)

    if shape == "clock":
        ball(0, 0, 0.48, 0.5, 0.42, 0.44, c)
        ball(0, 0.21, 0.48, 0.42, 0.25, 0.38, WHITE)
        for side in (-1, 1):
            ball(side * 0.29, 0, 0.87, 0.18, 0.31, 0.13, GOLD)
            box(side * 0.26, 0, 0.095, 0.08, 0.24, 0.19, INK)
        for a in (n * 30, 115):
            angle = math.radians(a)
            box(
                0.14 * math.sin(angle),
                0.48,
                0.48 + 0.13 * math.cos(angle),
                0.04,
                0.06,
                0.32,
                INK,
                rot=(0, a, 0),
            )
    elif shape == "relic":
        for z in (0.055, 0.945):
            cylinder(z, 0.5, 0.11, WOOD)
        if n < 2:
            cylinder(0.29, 0.4, 0.38, c, top=0.04)
            cylinder(0.71, 0.04, 0.38, GLASS, top=0.4)
        else:
            ball(0, 0, 0.5, 0.46, 0.48, 0.39, c)
            ball(0.18, 0.39, 0.59, 0.08, 0.05, 0.06, WHITE)
    elif shape == "snack":
        box(0, 0, 0.31, 1, 1, 0.62)
        emblem(0.3)
        for i in range(7):
            box(
                (i - 3) * 0.129,
                (-1) ** i * 0.15,
                0.68,
                0.108,
                0.28,
                0.44 + 0.08 * ((i + n) % 4),
                GOLD,
                rot=(0, i * 3 - 9, 0),
            )
    elif shape == "optic":
        box(0, 0, 0.5, 0.92, 0.29, 0.32, INK)
        for side in (-1, 1):
            for y, r, length, color in (
                (0, 0.31, 0.83, c),
                (0.43, 0.25, 0.08, GLASS),
                (-0.43, 0.19, 0.14, INK),
            ):
                tag(k.cyl(r, length, (side * 0.38, y, 0.38), color, (90, 0, 0)), "")
    elif shape == "ladder":
        for side in (-1, 1):
            box(side * 0.46, 0, 0.5, 0.08, 1, 1)
        for i in range(n % 3 + 6):
            box(0, 0, (i + 1) / (7 + n % 3), 0.92, 0.69, 0.032, WHITE)
    elif shape == "board":
        box(0, 0, 0.5, 1, 1, 1, WOOD)
        box(0, 0.46, 0.5, 0.95, 0.2, 0.93, c)
        for i in range(5):
            box(-0.08, 0.6, 0.78 - i * 0.14, 0.48 + (i + n) % 4 * 0.09, 0.11, 0.03, WHITE)
    elif shape in ("book", "paper"):
        box(0, 0, 0.5, 1, 0.88, 1, WHITE)
        if shape == "book":
            box(-0.46, 0, 0.5, 0.08, 1, 1)
            box(0, 0.47, 0.5, 1, 0.06, 1, c, "cover")
            box(0, 0.51, 0.5, 0.95, 0.03, 0.94, WHITE, "page")
            box(0, 0.54, 0.5, 1, 0.025, 1, c, "cover")
        for i in range(3 + n % 4):
            box(
                0,
                0.57,
                0.76 - i * 0.09,
                0.52 if i == 0 else 0.74,
                0.05,
                0.036,
                trim if i else GOLD,
                "cover",
            )
    elif shape in ("pen", "wand", "tool"):
        cylinder(0.41, 0.46 if shape == "pen" else 0.095, 0.82, c)
        cylinder(0.73, 0.49 if shape == "pen" else 0.12, 0.09, GOLD)
        if shape == "tool":
            box(0, 0, 0.89, 1, 1, 0.22, INK, rot=(0, (n % 3 - 1) * 10, 0))
            box(-0.39, 0, 0.87, 0.22, 1, 0.26, WHITE)
        elif shape == "pen":
            cylinder(0.91, 0.45, 0.18, INK, top=0.01)
        else:
            ball(0, 0, 0.87, 0.49, 0.49, 0.13, "#ef4865" if name == "rose" else GOLD, "bulb")
    elif shape in ("flask", "bottle", "cup", "can", "barrel"):
        top = {"flask": 0.23, "bottle": 0.36, "cup": 0.5}.get(shape, 0.46)
        cylinder(0.41, 0.37 if shape == "cup" else 0.48, 0.82, c, top=top, rough=0.24)
        cylinder(0.42, 0.45 if shape == "cup" else (0.39 if shape == "flask" else 0.48), 0.21, WHITE)
        cylinder(0.9, top, 0.16, INK, "lid")
        cylinder(0.99, top, 0.02, trim, "lid")
        if shape == "cup":
            box(0.2, 0, 0.99, 0.065, 0.065, 0.43, trim, "lid", rot=(0, 12, 0))
    elif shape in ("fruit", "ball", "balloon"):
        if shape == "balloon":
            cylinder(0.18, 0.012, 0.36, WHITE, "string")
        z = 0.685 if shape == "balloon" else 0.45 if shape == "fruit" else 0.5
        ball(0, 0, z, 0.5, 0.5, 1 - z if shape != "fruit" else 0.45, "#df4034" if name == "apple" else c)
        if shape == "fruit":
            box(0, 0, 0.9, 0.08, 0.08, 0.2, WOOD)
            ball(0.14, 0, 0.95, 0.18, 0.08, 0.05, "#699938")
        elif shape == "ball":
            for a in (0, 90):
                tag(k.torus(0.49 * w, 0.018 * w, (0, 0, z * h), INK, (a, 0, n * 12)), "")
        else:
            ball(0.23, 0.36, 0.78, 0.09, 0.03, 0.07, WHITE)
    elif shape in ("cake", "donut"):
        if shape == "cake":
            cylinder(0.4, 0.48, 0.8, "#b97649")
            cylinder(0.4, 0.49, 0.17, WHITE)
            cylinder(0.84, 0.5, 0.22, c)
        else:
            tag(k.torus(0.335 * w, 0.16 * w, (0, 0, h * 0.5), color=c), "")
        for i in range(n + 4):
            a = i * 2.4
            ball(
                0.34 * math.cos(a),
                0.34 * math.sin(a),
                0.95,
                0.049,
                0.049,
                0.07,
                WHITE if i % 2 else trim,
            )
    elif shape in ("bag", "pack", "box", "block"):
        box(0, 0, 0.45, 1, 1, 0.9)
        box(0, 0, 0.94, 1.04, 1.04, 0.12, trim, "lid")
        if shape == "box":
            box(0, 0, 0.46, 0.14, 1.02, 0.92, GOLD)
            for x in (-0.13, 0.13):
                ball(x, 0, 1.05, 0.14, 0.11, 0.09, GOLD, "lid")
        elif shape == "block":
            emblem()
        else:
            box(0, 0.51, 0.38, 0.72, 0.22, 0.45, INK)
            box(0, 0.637, 0.52, 0.62, 0.025, 0.04, GOLD, "zip")
            box(0, 0, 1.04, 0.4, 0.16, 0.1, INK, "lid")
    elif shape in ("phone", "screen"):
        box(0, 0, 0.5, 1, 1, 1, INK)
        box(0, 0.51, 0.57, 0.88, 0.065, 0.74, c, "display", emit=0.45)
        for i in range(3):
            box(0, 0.56, 0.76 - i * 0.14, 0.64 - i * 0.08, 0.04, 0.06, WHITE, "display")
        box(0, 0.53, 0.11, 0.18, 0.08, 0.07, GOLD)
    elif shape in ("charm", "watch", "badge"):
        tag(k.torus(0.4 * w, 0.078 * w, (0, 0, 0.54 * h), GOLD, (90, 0, 0)), "")
        if name != "wedding_ring":
            ball(0, 0, 0.54, 0.38, 0.42, 0.38, c)
            box(0, 0.43, 0.61, 0.08, 0.12, 0.25, WHITE, rot=(0, 15 * n, 0))
    elif shape == "umbrella":
        cylinder(0.46, 0.012, 0.92, INK)
        cylinder(0.88, 0.5, 0.22, c, "canopy", 0.065, sides=10)
        cylinder(0.78, 0.505, 0.035, trim, "canopy", sides=10)
        cylinder(0.95, 0.018, 0.1, GOLD)
    elif shape in ("door", "locker", "mirror"):
        box(0, -0.36, 0.5, 1, 0.28, 1, INK)
        for x in (-0.47, 0.47):
            box(x, 0, 0.5, 0.06, 1, 1)
        if shape == "mirror":
            glass = box(0, 0.14, 0.5, 0.87, 0.26, 0.94, GLASS, "glass", rough=0.02)
            mat = glass.data.materials[0].copy()
            mat.node_tree.nodes.get("Principled BSDF").inputs["Metallic"].default_value = 0.98
            glass.data.materials[0] = mat
        else:
            box(0, 0.2, 0.5, 0.88, 0.58, 0.98, c, "panel")
            box(0.29, 0.54, 0.46, 0.11, 0.22, 0.042, GOLD, "lock")
            for i in range(3):
                box(0, 0.51, 0.89 - 0.055 * i, 0.59, 0.03, 0.022, INK, "panel")
    elif shape == "light":
        cylinder(0.025, 0.5, 0.05, INK)
        cylinder(0.46, 0.064, 0.87, INK)
        cylinder(0.88, 0.5, 0.24, c, "bulb", 0.26, emit=1.7)
        cylinder(0.79, 0.36, 0.04, WHITE, "bulb", emit=2)
    elif shape in ("seat", "sofa", "bed", "desk"):
        top = {"seat": 1.5 / h, "sofa": 1.5 / h, "bed": 0.62, "desk": 1}[shape]
        for x in (-0.4, 0.4):
            for y in (-0.37, 0.37):
                box(x, y, top / 2, 0.09, 0.11, top, WOOD)
        box(0, 0, top - 0.07, 1, 1, 0.14, c if shape != "desk" else WOOD)
        if shape != "desk":
            box(0, -0.44, (top + 1) / 2, 1, 0.12, 1 - top)
            if shape == "bed":
                box(0, -0.27, 0.72, 0.72, 0.21, 0.19, WHITE)
                box(0, 0.17, 0.68, 1, 0.65, 0.16, trim)
            elif shape == "sofa":
                for x in (-0.465, 0.465):
                    box(x, 0, 0.48, 0.08, 1, 0.32)
            else:
                box(0, -0.36, 0.86, 0.74, 0.06, 0.08, trim)
        else:
            box(0, 0, 0.78, 0.92, 0.85, 0.18)
            # Keep silhouettes below the shared three-stud interaction surface.
            if name in ("counter","reception_desk"):
                box(0, .38, .39, .88, .12, .74, c)
                for j in range(-4,5):
                    box(j*.09,.45,.39,.028,.04,.64, trim if name=="counter" else WOOD)
            elif name in ("lab_table","workbench"):
                box(0,0,.24,.87,.75,.06,trim)
                for j in (-1,1):
                    box(.22*j,0,.38,.32,.63,.22,c)
                    box(.22*j,.32,.40,.16,.04,.03,WHITE)
            elif name in ("vanity","teacher_desk","writing_desk"):
                for j in range(3):
                    box(.26,.01,.18+.2*j,.30,.78,.18,trim if j==1 else c)
                    box(.26,.42,.18+.2*j,.10,.05,.03,WHITE)
            elif name=="magic_table":
                for j in range(5):
                    box((j-2)*.16,.435,.78,.08,.02,.08,trim,emit=1.4)
            elif name=="cafe_table":
                for j in range(-4,5):
                    box(.11*j,.485,.78,.11,.025,.15,c if j%2 else WHITE)
    elif shape in ("shelf", "appliance"):
        box(0, -0.45, 0.5, 1, 0.1, 1)
        for x in (-0.46, 0.46):
            box(x, 0, 0.5, 0.08, 1, 1)
        if shape == "shelf":
            for j in range(4):
                box(0, 0, 0.04 + 0.299 * j, 1, 1, 0.07, WOOD)
                if j < 3:
                    for i in range(6):
                        color = "#" + PALETTE[(i + j + n) % 10]
                        height = 0.13 + 0.022 * ((i + j + n) % 5)
                        box(
                            -0.34 + i * 0.135,
                            0,
                            0.075 + 0.299 * j + height / 2,
                            0.117,
                            0.75,
                            height,
                            color,
                        )
        else:
            box(0, 0, 0.5, 0.84, 0.93, 1, INK, "panel")
            box(0, 0.48, 0.62, 0.68, 0.1, 0.44, GLASS, "display", emit=0.4)
            box(0, 0.49, 0.21, 0.56, 0.08, 0.08, WHITE, "panel")
    elif shape in ("vehicle", "bus"):
        box(0, 0, 0.4, 1, 1, 0.48)
        box(-0.05, 0, 0.77, 0.9 if shape == "bus" else 0.54, 0.92, 0.44, INK)
        windows = 6 if shape == "bus" else 2
        for j in range(windows):
            spacing = (0.88 if windows == 6 else 0.51) / windows
            box(-0.05 + (j - (windows - 1) / 2) * spacing, 0, 0.78, spacing * 0.86, 0.95, 0.32, GLASS)
        box(-0.05, 0, 0.97, 0.94 if windows == 6 else 0.59, 0.96, 0.06, c)
        box(0.21, 0.49, 0.55, 0.18, 0.055, 0.65, trim, "panel")
        for x in (-0.32, 0.32):
            for y in (-0.48, 0.48):
                tag(k.cyl(0.17 * h, 0.14 * l, (x * w, y * l, 0.17 * h), INK, (90, 0, 0)), "wheel")
                tag(k.cyl(0.09 * h, 0.15 * l, (x * w, y * l, 0.17 * h), WHITE, (90, 0, 0)), "wheel")
        for y in (-0.36, 0.36):
            box(0.504, y, 0.46, 0.025, 0.2, 0.14, WHITE, "bulb", emit=1)
    elif shape in ("tree", "plant"):
        if shape == "plant":
            cylinder(0.15, 0.27, 0.3, WOOD, top=0.34)
        cylinder(0.34, 0.072, 0.62, WOOD if shape == "tree" else "#438051")
        if name in ("pine_tree", "frost_tree"):
            for i in range(3):
                cylinder(0.52 + i * 0.15, 0.52 - i * 0.09, 0.36, c, "leaves", 0, sides=7)
        else:
            for i in range(5):
                ball(
                    0.26 * math.cos(i * 2.4),
                    0.26 * math.sin(i * 2.4),
                    0.54 + 0.057 * i,
                    0.24,
                    0.24,
                    0.22,
                    c if i % 2 else trim,
                    "leaves",
                )
    elif shape == "sign":
        box(0, 0, 0.42, 0.06, 0.52, 0.84, INK)
        box(0, 0, 0.8, 1, 1, 0.4)
        emblem(0.8)
    elif shape == "tent":
        for side in (-1, 1):
            box(side * 0.245, 0, 0.5, 0.04, 1, 1.18, c, rot=(0, -side * 34, 0))
            box(side * 0.21, 0.45, 0.23, 0.14, 0.07, 0.46, trim, "panel")
        box(0, 0, 0.02, 0.95, 0.94, 0.04, INK)
    elif shape in ("column", "arch"):
        for x in (-0.42, 0.42) if shape == "arch" else (0,):
            box(x, 0, 0.5, 0.14 if x else 0.68, 0.74, 1, c)
            for z in (0.065, 0.935):
                box(x, 0, z, 0.21 if x else 1, 1, 0.13, WHITE)
        if shape == "arch":
            box(0, 0, 0.93, 1, 1, 0.14, c)
    elif shape in ("cap", "phones", "glove", "glasses", "scarf"):
        if shape == "cap":
            ball(0, 0, 0.28, 0.54, 0.54, 0.72)
            box(0, 0.42, 0.1, 0.8, 0.49, 0.17, trim)
        elif shape == "phones":
            for side in (-1, 1):
                ball(side * 0.44, 0, 0.51, 0.13, 0.46, 0.5)
            tag(k.torus(1.04, 0.08, (0, 0, 0.35), INK, (90, 0, 0)), "")
        elif shape == "glasses":
            box(0, 0, 0.51, 0.94, 0.6, 0.13)
            for x in (-0.25, 0.25):
                tag(k.torus(0.36, 0.052, (x * w, 0.04, 0.24), c, (90, 0, 0)), "")
        else:
            box(0, 0, 0.5, 1, 1, 1)
            box(0, 0, 0.85, 1.03, 1.03, 0.21, trim)
    else:
        raise ValueError(shape)
    if "style160" in d:
        import detail160
        detail160.accents(d,box,ball,cylinder,trim)
        detail160.finish(parts,d["material"])
    # Cache untouched prototypes, sharing mesh data and materials, never animation.
    CACHE[name] = [ob.copy() for ob in parts]
