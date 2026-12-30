"""Additional solids, surface response and modular district architecture."""

from math import cos, sin, tau
import sets

SURFACES = {
    "metal": (0.33, 0.69),
    "wood": (0.61, 0.0),
    "cloth": (0.87, 0.0),
    "paper": (0.8, 0),
    "plastic": (0.36, 0.03),
    "ceramic": (0.26, 0),
    "glass": (0.14, 0.12),
    "food": (0.48, 0),
    "stone": (0.76, 0),
    "rubber": (0.85, 0),
}


def finish(parts, material):
    if material not in SURFACES:
        return
    rough, metal = SURFACES[material]
    used = {}
    for obj in parts:
        source = obj.active_material
        if not source:
            continue
        if source not in used:
            original = source.node_tree.nodes.get("Principled BSDF")
            if (
                not original
                or original.inputs["Emission Strength"].default_value > 0
                or original.inputs["Metallic"].default_value > 0.8
            ):
                continue
            m = used[source] = source.copy()
            shader = m.node_tree.nodes.get("Principled BSDF")
            shader.inputs["Metallic"].default_value = metal
            shader.inputs["Roughness"].default_value = rough
            if material in ("wood", "stone", "cloth"):
                nt = m.node_tree
                noise = nt.nodes.new("ShaderNodeTexNoise")
                noise.inputs["Scale"].default_value = 38 if material == "cloth" else 10
                noise.inputs["Detail"].default_value = 2
                bump = nt.nodes.new("ShaderNodeBump")
                bump.inputs["Distance"].default_value = 0.018
                bump.inputs["Strength"].default_value = 0.18
                nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
                nt.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
        obj.active_material = used[source]


def accents(d, box, ball, cylinder, trim):
    style = d["style160"]
    n = style + 2
    shape = d["shape"]
    brass, ink, ivory = "#dfa449", "#29374b", "#ffe6b0"
    if shape in ("vehicle", "bus"):
        for sign in (-1, 1):
            box(-0.09, sign * 0.38, 1.04, 0.52, 0.038, 0.08, ink)
            box(
                -0.495,
                sign * 0.34,
                0.48,
                0.07,
                0.19,
                0.12,
                "#bf2222",
                "bulb",
                emit=0.65,
            )
        for i in range(n):
            box(-0.3 + 0.42 * i / (n - 1), 0, 1.09, 0.055, 0.81, 0.05, brass)
        box(0.515, 0, 0.21, 0.08, 0.88, 0.115, ink)
    elif shape in ("sofa", "seat", "bed", "desk", "shelf"):
        for i in range(n):
            x = -0.36 + 0.72 * i / (n - 1)
            if shape == "desk":
                box(x, 0.421, 0.776, 0.61 / n, 0.056, 0.157, trim)
                ball(x, 0.46, 0.78, 0.035, 0.035, 0.035, brass)
            elif shape == "shelf":
                box(x, -0.39, 0.5, 0.045, 0.15, 0.91, brass)
            else:
                box(x, -0.37, 0.83, 0.58 / n, 0.07, 0.3, trim)
                ball(x, -0.333, 0.87, 0.034, 0.04, 0.034, brass)
    elif shape in ("tree", "plant", "fruit", "cake", "donut", "snack"):
        for i in range(n):
            a = tau * i / n
            if shape in ("tree", "plant"):
                ball(
                    0.32 * cos(a),
                    0.32 * sin(a),
                    0.57 + 0.26 * i / n,
                    0.17,
                    0.17,
                    0.11,
                    "#579446",
                )
                ball(
                    0.39 * cos(a),
                    0.39 * sin(a),
                    0.54 + 0.26 * i / n,
                    0.066,
                    0.065,
                    0.07,
                    "#ee7352",
                )
            elif shape == "fruit":
                ball(
                    0.085 * cos(a), 0.085 * sin(a), 0.91, 0.134, 0.087, 0.036, "#588e40"
                )
            else:
                ball(
                    0.32 * cos(a),
                    0.32 * sin(a),
                    0.90 if shape == "donut" else 0.96,
                    0.089,
                    0.086,
                    0.077,
                    ivory if i % 2 else "#cf4949",
                )
    elif shape in ("cup", "bottle", "barrel", "flask", "can", "light", "relic"):
        for i in range(n):
            cylinder(
                0.18 + 0.39 * i / (n - 1),
                0.41 if shape == "flask" else 0.49,
                0.042,
                brass if i % 2 else ink,
            )
    elif shape in (
        "door",
        "locker",
        "mirror",
        "screen",
        "appliance",
        "phone",
        "clock",
        "board",
        "sign",
    ):
        for side in (-1, 1):
            box(side * 0.48, 0.48, 0.5, 0.058, 0.09, 1.01, ink)
        for i in range(n):
            box(-0.32 + 0.64 * i / (n - 1), 0.532, 0.10, 0.062, 0.046, 0.04, brass)
    elif shape in (
        "tool",
        "pen",
        "wand",
        "umbrella",
        "charm",
        "optic",
        "ball",
        "balloon",
    ):
        for i in range(n):
            a = tau * i / n
            radius = 0.46 if shape in ("ball", "balloon") else 0.14
            z = 0.68 if shape == "balloon" else 0.5
            ball(
                radius * cos(a),
                radius * sin(a),
                z,
                0.075,
                0.075,
                0.045,
                brass if i % 2 else ivory,
            )
    else:
        # Spine, corner guards, inset rails or raised border.
        if style in (0, 3, 4):
            box(-0.42, 0.495, 0.50, 0.14, 0.085, 0.98, ink)
        if style in (1, 3, 5):
            box(0, 0.499, 0.09, 1, 0.09, 0.115, brass)
        for i in range(n):
            box(
                -0.33 + 0.66 * i / (n - 1),
                0.506,
                0.74 - 0.06 * (i % 2),
                0.39 / n,
                0.065,
                0.26,
                trim,
            )


def architecture(b, spec, lk, wood, metal, glass, accent, light):
    i = spec["address"]
    side = (-1, 1)[i % 2]
    x = side * (6.6 + i % 3 * 0.65)
    bays = 2 + i % 4
    h = 5.9 + 0.55 * (i % 5)
    outside = spec["outdoor"]
    y = -9.5 if outside else -10.9
    if outside:
        for k in range(bays):
            post = x + side * 2.3 * k
            b.box((post, y, h / 2), (0.29, 0.33, h), wood)
            b.box((post, y + 0.33, h - 0.5), (0.57, 0.58, 0.68), light)
        b.box((x + side * (bays - 1) * 1.15, y, h), (2.3 * bays, 2.9, 0.32), accent)
        for k in range(3):
            b.box((x, -6.7, 0.29 + 0.45 * k), (3.6, 0.39, 0.28), wood)
    else:
        b.box((x, y, h / 2), (4, 0.21, h), metal)
        for row in range(bays):
            z = (row + 0.5) * h / bays
            b.box((x, y + 0.13, z), (3.67, 0.13, h / bays - 0.18), glass)
            b.box((x, y + 0.53, z - 0.42 * h / bays), (4.1, 1.01, 0.095), wood)
            for j in range(1 + (row + i) % 4):
                b.box(
                    (x - 1.38 + j * 0.85, y + 0.49, z - 0.18 * h / bays),
                    (0.49, 0.47, 0.38 * h / bays),
                    accent if j % 2 else light,
                )
        b.box((x, y + 0.3, h), (4.15, 0.6, 0.2), light)
    if lk.get("night") or not outside:
        sets.point((x, y + 1, h - 0.8), "#ffd9a5", 170, 1.5)
