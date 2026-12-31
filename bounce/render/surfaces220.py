"""V191–V200. Preserve albedo links, UVs, catalog meshes and authored normal maps."""

from collections import Counter, defaultdict
import math
import bpy
from visual220 import category, LIBRARY

FLOORS = {"concrete", "asphalt", "tile", "stone", "water"}
EXPOSED = FLOORS | {"metal", "timber", "paint"}


def feed(tree, source, target):
    if hasattr(source, "is_output"):
        tree.links.new(source, target)
    else:
        target.default_value = source


def source(sock):
    if sock.is_linked:
        return sock.links[0].from_socket
    v = sock.default_value
    return tuple(v) if hasattr(v, "__len__") else v


def math_node(t, op, a, b):
    n = t.nodes.new("ShaderNodeMath")
    n.operation = op
    feed(t, a, n.inputs[0])
    feed(t, b, n.inputs[1])
    return n.outputs[0]


def mix(t, op, fac, a, b):
    n = t.nodes.new("ShaderNodeMixRGB")
    n.blend_type = op
    for i, x in enumerate((fac, a, b)):
        feed(t, x, n.inputs[i])
    return n.outputs[0]


def grain():
    import numpy as np

    name = "TiledNoise220"
    if name in bpy.data.images:
        return bpy.data.images[name]
    rng = np.random.default_rng(220)
    data = np.zeros((96, 96), dtype=np.float32)
    for res, amp in [(12, 0.56), (24, 0.30), (48, 0.14)]:
        arr = rng.random((res, res))
        for axis in (0, 1):
            x = np.arange(96) * res / 96
            i = x.astype(int)
            a = (x - i).reshape((96, 1) if axis == 0 else (1, 96))
            a = a * a * (3 - 2 * a)
            arr = (1 - a) * arr.take(i, axis) + a * arr.take((i + 1) % res, axis)
        data += arr * amp
    im = bpy.data.images.new(name, width=96, height=96, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(
        np.stack((data, data, data, np.ones_like(data)), axis=2).ravel()
    )
    im.update()
    return im


def effect(t, bsdf, kind, cfg, report, scale, relief):
    size, rough, height, metal = LIBRARY[kind]
    wet = cfg["wet"] and kind in EXPOSED
    weathered = not cfg["indoor"] and kind in EXPOSED
    # Object coordinates stay attached to moving geometry. Account for nonuniform scale.
    coord = t.nodes.new("ShaderNodeTexCoord").outputs["Object"]
    vec = t.nodes.new("ShaderNodeVectorMath")
    vec.operation = "MULTIPLY"
    feed(t, coord, vec.inputs[0])
    vec.inputs[1].default_value = tuple(
        v * (0.14 if kind == "timber" and i == 0 else 1) for i, v in enumerate(scale)
    )
    n = t.nodes.new("ShaderNodeTexNoise")
    n.name = "Surface220"
    if cfg["tier"] == 0:
        # A small tiled texture avoids compiling a fractal noise shader on software OpenGL.
        t.nodes.remove(n)
        n = t.nodes.new("ShaderNodeTexImage")
        n.name = "Surface220"
        n.image = grain()
        n.projection = "FLAT" if kind in FLOORS else "BOX"
        n.projection_blend = 0
        vec.inputs[1].default_value = tuple(
            x / (size * 12) for x in vec.inputs[1].default_value
        )
    feed(t, vec.outputs[0], n.inputs["Vector"])
    if cfg["tier"]:
        n.inputs["Scale"].default_value = 1 / size
        n.inputs["Detail"].default_value = cfg["octaves"]
        n.inputs["Roughness"].default_value = 0.56
        noise = n.outputs["Fac"]
    else:
        noise = n.outputs["Color"]
    # Small low-frequency patches keep weathering distinct from the surface relief.
    patches = noise
    if weathered and cfg["tier"] > 0:
        low = t.nodes.new("ShaderNodeTexNoise")
        low.name = "Wear220"
        feed(t, vec.outputs[0], low.inputs["Vector"])
        low.inputs["Scale"].default_value = 0.34
        low.inputs["Detail"].default_value = 1.0
        patches = low.outputs["Fac"]
    base = bsdf.inputs["Base Color"]
    variation = 0.12 if not weathered else 0.22
    tint = mix(t, "MULTIPLY", variation, source(base), noise)
    if weathered:
        tint = mix(t, "MULTIPLY", 0.19 if wet else 0.11, tint, patches)
        report["weathered"] += 1
    feed(t, tint, base)
    r = bsdf.inputs["Roughness"]
    # Blend existing authored roughness with the physical preset and the microtexture.
    ref = math_node(t, "MULTIPLY", source(r), 0.33)
    blend = math_node(t, "ADD", ref, rough * 0.67 - 0.075)
    final = math_node(t, "ADD", blend, math_node(t, "MULTIPLY", noise, 0.15))
    if wet:
        mask = math_node(t, "MULTIPLY", patches, cfg["wetness"])
        final = math_node(t, "MULTIPLY", final, math_node(t, "SUBTRACT", 0.78, mask))
        report["wet"] += 1
    feed(t, math_node(t, "MAXIMUM", 0.06, final), r)
    if metal and not bsdf.inputs["Metallic"].is_linked:
        bsdf.inputs["Metallic"].default_value = max(
            metal, bsdf.inputs["Metallic"].default_value
        )
    if height and relief and not bsdf.inputs["Normal"].is_linked:
        bump = t.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.23 if cfg["tier"] == 0 else 0.38
        bump.inputs["Distance"].default_value = height
        feed(t, noise, bump.inputs["Height"])
        feed(t, bump.outputs["Normal"], bsdf.inputs["Normal"])
        report["bump"] += 1
    if kind in ("wax", "food", "leaf") and scatter(bsdf, cfg, 0.13):
        report["sss"] += 1
    if not (base.is_linked and r.is_linked and all(math.isfinite(v) for v in scale)):
        raise ValueError("V200 invalid inputs for " + kind)


def scatter(bsdf, cfg, weight):
    sock = bsdf.inputs.get("Subsurface Weight")
    if not cfg["sss"] or sock is None or sock.is_linked:
        return False
    sock.default_value = weight
    if "Subsurface Scale" in bsdf.inputs:
        bsdf.inputs["Subsurface Scale"].default_value = 0.042
    return True


def principal(mat):
    if not mat or not mat.use_nodes or not mat.node_tree:
        return None
    return next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)


def contact(scene, frames):
    # Project a soft contact patch into the receiver shader. Airborne feet lose contact.
    anchor = bpy.data.objects.new("Footprint220", None)
    scene.collection.objects.link(anchor)
    for i, f in enumerate(frames, 1):
        hero = f["actors"].get("hero", {})
        x, y, z = hero.get("loc", (0, 0, 40))
        anchor.location = (x, y, z if hero.get("vis") else -40)
        anchor.keyframe_insert("location", frame=i)
    return anchor


def foot(t, bsdf, anchor):
    c = t.nodes.new("ShaderNodeTexCoord")
    c.object = anchor
    squash = t.nodes.new("ShaderNodeVectorMath")
    squash.operation = "MULTIPLY"
    squash.inputs[1].default_value = (0.64, 1.1, 2.8)
    feed(t, c.outputs["Object"], squash.inputs[0])
    length = t.nodes.new("ShaderNodeVectorMath")
    length.operation = "LENGTH"
    feed(t, squash.outputs[0], length.inputs[0])
    falloff = math_node(
        t, "MAXIMUM", 0, math_node(t, "SUBTRACT", 1, length.outputs["Value"])
    )
    base = bsdf.inputs["Base Color"]
    feed(t, mix(t, "MULTIPLY", falloff, source(base), (0.49, 0.49, 0.52, 1)), base)


def plane(ob, kind):
    if kind not in ("water", "tile", "glass", "metal", "asphalt", "stone"):
        return None
    if ob.parent or ob.animation_data or ob.constraints:
        return None
    # Derive the plane from a single actual polygon. Never infer mirrors from a bounding box.
    m = ob.matrix_world
    for poly in ob.data.polygons:
        if len(poly.vertices) != 4:
            continue
        a, b, c, d = [m @ ob.data.vertices[i].co for i in poly.vertices]
        ab, ad = b - a, d - a
        normal = ab.cross(ad)
        if normal.length < 6 or abs(ab.normalized().dot(ad.normalized())) > 0.01:
            continue
        if (c - b - ad).length > 0.01:
            continue
        normal.normalize()
        if normal.z < 0.99 and not (kind == "glass" and abs(normal.z) < 0.01):
            continue
        yield (
            normal.length * ab.length * ad.length,
            (a + c) * 0.5,
            normal,
            max(ab.length, ad.length),
        )


def apply(scene, frames, cfg):
    bpy.context.view_layer.update()
    records = defaultdict(list)
    report = dict(
        examined=0,
        modified=0,
        weathered=0,
        wet=0,
        bump=0,
        contacts=0,
        sss=0,
        classes=Counter(),
        skipped=Counter(),
    )
    for ob in scene.objects:
        if ob.type != "MESH" or ob.hide_render:
            continue
        for slot in ob.material_slots:
            mat = slot.material
            if mat:
                records[mat].append(ob)
    report["examined"] = len(records)
    ranked = []
    for mat, objects in records.items():
        b = principal(mat)
        if (
            not b
            or mat.get("no_haze")
            or b.inputs["Emission Strength"].default_value > 0
            and (
                b.inputs["Emission Color"].is_linked
                or max(b.inputs["Emission Color"].default_value[:3]) > 0
            )
        ):
            report["skipped"]["light_or_special"] += 1
            continue
        names = {category(mat.name + " " + o.name) for o in objects}
        if len(names) > 1 or None in names:
            report["skipped"]["unknown_or_shared"] += 1
            continue
        kind = names.pop()
        ob = max(objects, key=lambda o: math.prod(sorted(o.dimensions)[1:]))
        size = math.prod(sorted(ob.dimensions)[1:])
        ranked.append((kind not in FLOORS, -size, mat.name, kind, ob, b))
    target = None
    anchor = None
    for _, _, name, kind, ob, b in sorted(ranked, key=lambda x: x[:3]):
        t = b.id_data
        if report["modified"] >= cfg["surfaces"]:
            report["skipped"]["budget"] += 1
            continue
        scale = [max(0.001, abs(s)) for s in ob.matrix_world.to_scale()]
        effect(t, b, kind, cfg, report, scale, report["bump"] < cfg["bump_limit"])
        report["modified"] += 1
        report["classes"][kind] += 1
        if (
            kind in FLOORS - {"water"}
            and report["contacts"] < 3
            and "hero" in frames[0]["actors"]
        ):
            if anchor is None:
                anchor = contact(scene, frames)
            foot(t, b, anchor)
            report["contacts"] += 1
        if cfg["planar"] and (kind in ("water", "glass", "tile") or cfg["wet"]):
            for row in plane(ob, kind):
                if target is None or row[0] > target[0]:
                    target = row
    return report, target


def character(rigs, cfg, subject):
    seen = set()
    rim = skin = 0
    for name in dict.fromkeys(["hero", subject]):
        if name not in rigs:
            continue
        rig = rigs[name]
        for part, ob in rig["parts"].items():
            for slot in ob.material_slots:
                mat = slot.material
                b = principal(mat)
                if not b or mat in seen:
                    continue
                seen.add(mat)
                if part == "Head" and scatter(b, cfg, 0.065):
                    skin += 1
                strength = b.inputs["Emission Strength"]
                color = b.inputs["Emission Color"]
                if (
                    strength.is_linked
                    or color.is_linked
                    or strength.default_value > 0
                    and max(color.default_value[:3]) > 0
                ):
                    continue
                t = mat.node_tree
                fresnel = t.nodes.new("ShaderNodeFresnel")
                fresnel.inputs["IOR"].default_value = 1.23
                strength.default_value = cfg["rim"]
                tint = (0.42, 0.65, 1, 1) if cfg["dark"] else (1, 0.69, 0.42, 1)
                feed(t, mix(t, "MULTIPLY", 1, fresnel.outputs[0], tint), color)
                rim += 1
    return dict(rim_materials=rim, skin_sss=skin)
