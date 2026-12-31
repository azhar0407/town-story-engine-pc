"""Scene-level lighting and color. The view transform is applied once on PNG export."""

import math
import bpy
from mathutils import Vector
import sets
import surfaces220 as surfaces
import visual220 as policy


def view(scene, requested, warnings):
    v = scene.view_settings
    v.look = "None"
    if requested == "aces":
        for name in (
            "ACES 2.0",
            "ACES 1.3",
            "ACES 1.0 - SDR Video",
            "ACES 1.0 SDR-video",
        ):
            try:
                v.view_transform = name
                return name
            except TypeError:
                continue
        warnings.append("No ACES display view available. Used AgX.")
    if requested == "aces_fit" and not hasattr(bpy.types, "CompositorNodeMath"):
        warnings.append("Fitted compositor curve unavailable. Used AgX.")
        requested = "agx"
    if requested in ("standard", "aces_fit"):
        v.view_transform = "Standard"
        return "ACES fitted curve" if requested == "aces_fit" else "Standard"
    try:
        v.view_transform = "AgX"
    except TypeError:
        warnings.append("AgX unavailable. Used Standard.")
        v.view_transform = "Standard"
        return "Standard"
    target = {"agx_high": "High Contrast", "stylized": "Punchy"}.get(
        requested, "Medium High Contrast"
    )
    try:
        v.look = "AgX - " + target
    except TypeError:
        warnings.append("AgX contrast look unavailable.")
    return v.view_transform + " / " + v.look


def configure(scene, look, data, level, req):
    perf = data.get("performance", {})
    world = perf.get("world35", {})
    mood = perf.get("cinematic", {}).get("lighting", "natural")
    cfg = policy.settings(level, look["name"], world.get("weather", "clear"), mood, req)
    warnings = []
    chosen = view(scene, cfg["color"], warnings)
    tier = cfg["tier"]
    sun = look["sun"]
    if cfg["custom_hour"] or not cfg["indoor"] and (mood == "morning" or cfg["dark"]):
        if not cfg["indoor"]:
            sun.update(
                elev=31 if cfg["dark"] else cfg["sun_elevation"],
                az=80 * math.sin((cfg["hour"] - 12) * math.pi / 13),
            )
            sun["energy"] = max(sun["energy"], 1.5) * (
                0.49
                if cfg["dark"]
                else 0.62 + 0.38 * math.sin(math.radians(cfg["sun_elevation"]))
            )
            sun["color"] = (
                "#a3c7ff"
                if cfg["dark"]
                else "#ffc38c"
                if cfg["sun_elevation"] < 25
                else "#fff0db"
            )
            look["night"] = cfg["dark"]
        elif cfg["dark"]:
            look["lights"] = look.get("lights", 1) * 0.82
    sun.update(
        angle=(5, 4, 3, 2.4)[tier] if not cfg["indoor"] else 6, shadow=sun["energy"] > 0
    )
    if look.get("haze"):
        look["haze"]["max"] = min(
            0.72, look["haze"]["max"] * (0.6 if cfg["volume"] else 1)
        )
    elif not cfg["indoor"]:
        look["haze"] = dict(color="#aac4df", max=0.36, start=48, scale=130)
    ee = scene.eevee
    for k, v in dict(
        use_shadows=True,
        shadow_ray_count=cfg["shadow_rays"],
        shadow_step_count=(5, 6, 9, 12)[tier],
        shadow_resolution_scale=(0.5, 0.65, 0.85, 1)[tier],
        use_fast_gi=True,
        fast_gi_method="AMBIENT_OCCLUSION_ONLY",
        fast_gi_ray_count=cfg["ao_samples"],
        fast_gi_step_count=(4, 6, 8, 10)[tier],
        fast_gi_distance=2.4,
        use_raytracing=tier >= 2,
    ).items():
        try:
            setattr(ee, k, v)
        except (TypeError, AttributeError, ValueError):
            warnings.append("Unsupported EEVEE setting " + k)
    # Meter the planned key, environmental illumination and weather once for the entire shot.
    flux = (
        0.22 * sun["energy"]
        + 0.95 * look["ambient"]["strength"]
        + (0.55 if cfg["indoor"] else 0.18)
    )
    compensation = max(-0.26, min(0.32, 0.36 * math.log2(1.55 / max(flux, 0.1))))
    if chosen.startswith("AgX"):
        compensation += 0.22
    look["exposure"] = max(-1.35, min(1.35, look.get("exposure", 0) + compensation))
    look["bloom"] = min(cfg["bloom"], look.get("bloom", cfg["bloom"]))
    look["bloom_threshold"] = 1.03 if cfg["dark"] else 1.18
    look["sat"] = min(
        1.28, look.get("sat", 1) * (1.085 if chosen.startswith("AgX") else 1)
    )
    if cfg["color"] == "stylized":
        look["sat"] = min(1.32, look["sat"] * 1.08)
    look["contrast"] = max(-0.07, min(0.07, look.get("contrast", 0) * 0.7))
    return dict(
        cfg,
        view=chosen,
        versions=policy.VERSIONS,
        warnings=warnings,
        exposure=round(look["exposure"], 4),
        bloom=look["bloom"],
        saturation=look["sat"],
        haze=look.get("haze"),
        contrast=look["contrast"],
        shadows=bool(getattr(ee, "use_shadows", True)),
        ao=getattr(ee, "fast_gi_method", "not available"),
        reflection="environment",
        volumetric=False,
    )


def add_plane(scene, row):
    _, center, normal, width = row
    probe = bpy.data.lightprobes.new("Mirror220", "PLANE")
    probe.influence_distance = 3
    probe.clip_start = 0.035
    ob = bpy.data.objects.new("Mirror220", probe)
    scene.collection.objects.link(ob)
    ob.location = center + normal * 0.012
    ob.rotation_euler = normal.to_track_quat("Z", "Y").to_euler()
    ob.scale = (width * 0.52, width * 0.52, 1)


def environment(scene, frames, cfg):
    report, target = surfaces.apply(scene, frames, cfg)
    cfg["materials"] = report
    if getattr(scene.eevee, "use_raytracing", False):
        cfg["reflection"] = "screen trace"
        if target:
            try:
                add_plane(scene, target)
                cfg["reflection"] = "planar"
            except (TypeError, AttributeError, RuntimeError):
                cfg["warnings"].append("Planar probe unavailable. Used screen trace.")
    if cfg["volume"]:
        # An infinite scattering world can extinguish the sky and reflected horizon.
        # Bound the participating medium to the action and keep the sky outside it.
        points = [
            Vector(f["actors"].get("hero", {}).get("loc", (0, 0, 0))) for f in frames
        ]
        lower = Vector([min(p[i] for p in points) - 76 for i in range(3)])
        upper = Vector([max(p[i] for p in points) + 76 for i in range(3)])
        import bmesh

        mesh = bpy.data.meshes.new("WeatherVolume220")
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=2)
        bm.to_mesh(mesh)
        bm.free()
        ob = bpy.data.objects.new("WeatherVolume220", mesh)
        scene.collection.objects.link(ob)
        ob.location = (lower + upper) * 0.5
        ob.scale = (upper - lower) * 0.5
        ob.display_type = "WIRE"
        mat = bpy.data.materials.new("WeatherVolume220")
        mat.use_nodes = True
        tree = mat.node_tree
        tree.nodes.clear()
        out = tree.nodes.new("ShaderNodeOutputMaterial")
        node = tree.nodes.new("ShaderNodeVolumeScatter")
        node.inputs["Density"].default_value = (
            0.004 if cfg["weather"] == "fog" else 0.0013
        )
        node.inputs["Anisotropy"].default_value = 0.24
        tree.links.new(node.outputs[0], out.inputs["Volume"])
        ob.data.materials.append(mat)
        cfg["volumetric"] = True
        scene.eevee.volumetric_samples = 32
    if not report["modified"]:
        cfg["warnings"].append("No matching editable set materials.")


def protect(scene, frames, rigs, cfg, subject):
    cfg.update(surfaces.character(rigs, cfg, subject))
    lamps = {o.name: o for o in scene.objects if o.type == "LIGHT"}
    # V25 already follows moving actors. Only supply missing lamps in legacy or minimal sets.
    for name, offset, power, color in [
        ("Key", (4, 4, 6), 105, "#ffedd9"),
        ("Fill", (-4, 4, 2), 68, "#bfd5ff"),
        ("Rim", (-3, -4, 4), 130, "#ffdbb9"),
    ]:
        ob = lamps.get("Cinema" + name)
        if ob is None:
            lamp = bpy.data.lights.new("Cinema" + name, "AREA")
            ob = bpy.data.objects.new(lamp.name, lamp)
            scene.collection.objects.link(ob)
            lamp.energy = power
            lamp.color = sets.hexcol(color)[:3]
            lamp.use_shadow = name == "Key"
            target = frames[0]["actors"].get("hero", {}).get("loc", (0, 0, 0))
            ob.location = Vector(target) + Vector((0, 0, 3)) + Vector(offset)
            ob.rotation_euler = (-Vector(offset)).to_track_quat("-Z", "Y").to_euler()
        ob.data.size = (
            (4.4 if cfg["indoor"] else 3.8)
            if name == "Key"
            else (4.9 if name == "Fill" else 2.9)
        )
        if name == "Fill" and cfg["dark"]:
            ob.data.color = sets.hexcol("#d3deff")[:3]
    cfg["lighting"] = "interior" if cfg["indoor"] else "exterior"
    cfg["checked"] = True


def fitted(tree, image):
    """Optional channel curve x(2.51x+.03)/(x(2.43x+.59)+.14). Not an OCIO ACES transform."""
    split = tree.nodes.new("CompositorNodeSeparateColor")
    join = tree.nodes.new("CompositorNodeCombineColor")
    tree.links.new(image, split.inputs[0])

    def op(kind, a, b):
        node = tree.nodes.new("CompositorNodeMath")
        node.operation = kind
        surfaces.feed(tree, a, node.inputs[0])
        surfaces.feed(tree, b, node.inputs[1])
        return node.outputs[0]

    for i in range(3):
        x = op("MAXIMUM", 0, split.outputs[i])
        top = op("MULTIPLY", x, op("ADD", op("MULTIPLY", x, 2.51), 0.03))
        bottom = op(
            "ADD", op("MULTIPLY", x, op("ADD", op("MULTIPLY", x, 2.43), 0.59)), 0.14
        )
        tree.links.new(op("MINIMUM", 1, op("DIVIDE", top, bottom)), join.inputs[i])
    tree.links.new(split.outputs[3], join.inputs[3])
    return join.outputs[0]
