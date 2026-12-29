"""Blender lighting and background animation for cinematic bakes."""

import math

import bpy
import sets
from mathutils import Vector

# key, bounce, exposure offset in stops, saturation ratio, base lighting ratio
PALETTE = {
    "morning": ("#ffdda6", "#a9d7ff", -0.07, 1.0, 0.94),
    "school_day": ("#ffefdc", "#afdbff", -0.11, 1.0, 0.95),
    "sunset": ("#ff9b5a", "#bc99f4", -0.24, 1.04, 0.73),
    "romantic": ("#ffb5a0", "#eda7df", -0.13, 0.98, 0.88),
    "mystery": ("#bcd8ff", "#787ad8", -0.29, 0.90, 0.73),
    "horror": ("#b1fee5", "#6670ca", -0.62, 0.76, 0.46),
    "sad": ("#b7dcff", "#929fc7", -0.22, 0.78, 0.88),
    "comedy": ("#fff1d2", "#c0e8ff", -0.06, 1.05, 0.99),
    "night": ("#83b7ff", "#ffa571", -0.52, 0.94, 0.44),
    "dramatic": ("#ffbe7b", "#809cfe", -0.32, 0.95, 0.68),
}


def configure(lk, cfg):
    if "lighting" not in cfg["features"]:
        return
    key, bounce, ev, sat, level = PALETTE[cfg["lighting"]]
    lk["exposure"] += ev
    lk["sat"] *= sat
    lk["ambient"]["strength"] *= level
    lk["ambient"]["color"] = bounce
    lk["sun"]["energy"] *= level
    lk["sun"].update(color=key, angle=4.0)
    lk["lights"] = lk.get("lights", 1.0) * level
    if cfg["lighting"] == "night":
        lk["night"] = True
    if cfg["lighting"] == "sunset":
        lk["sun"]["elev"] = 15


def build(scene, cfg, frames, fps):
    if "lighting" in cfg["features"]:
        key, bounce, _, _, level = PALETTE[cfg["lighting"]]
        scene.eevee.fast_gi_distance = 4.5
        for name, color, offset, power, size in (
            ("Key", key, (3.8, 4, 3.7), 160, 4.2),
            ("Fill", "#ffefe0", (-3, 3, 1), 105, 4.4),
            ("Rim", key, (-2, -3.7, 3.5), 192, 3.0),
        ):
            lamp = bpy.data.lights.new("Cinema" + name, "AREA")
            lamp.color = sets.hexcol(color)[:3]
            lamp.size = size
            lamp.use_shadow = name == "Key"
            ob = bpy.data.objects.new(lamp.name, lamp)
            scene.collection.objects.link(ob)
            for i, f in enumerate(frames, 1):
                s = f["actors"].get(cfg["subject"])
                target = (
                    Vector(s["loc"]) + Vector((0, 0, 4.1*s.get("scale110",1)))
                    if s and s["vis"]
                    else Vector(f["cam"]["target"])
                )
                direction = Vector(offset)
                if name == "Fill":
                    direction = (Vector(f["cam"]["pos"]) - target).normalized() * 3.6
                    direction.z += 0.9
                ob.location = target + direction
                ob.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
                ob.keyframe_insert("rotation_euler", frame=i)
                ob.keyframe_insert("location", frame=i)
                distance = (Vector(f["cam"]["pos"]) - target).length
                lamp.energy = power * (1.16 if name=="Rim" and cfg["lighting"] in ("night","horror","mystery") else 1) * (0.48 + 0.52 * level) * min(1, max(0.66, distance / 7))
                lamp.keyframe_insert("energy", frame=i)
    if "world" not in cfg["features"]:
        return
    for ob in list(scene.objects):
        if ob.name.startswith("clock_face"):
            for length, period in ((0.6, 60), (0.48, 3600), (0.32, 43200)):
                hand = sets.box(
                    "ClockHand",
                    (0, 0, 0),
                    (0.032, 0.028, length),
                    sets.mat("ClockInk", "#241629"),
                    bevel=0,
                )
                hand.parent = ob
                for i in range(1, len(frames) + 1):
                    phase = math.tau * ((i - 1) / fps + cfg["start"] + 9 * 3600 + 8 * 60) / period
                    hand.location = (
                        -length * 0.5 * math.sin(phase),
                        0.085,
                        length * 0.5 * math.cos(phase),
                    )
                    hand.rotation_euler.y = -phase
                    hand.keyframe_insert("rotation_euler", frame=i)
                    hand.keyframe_insert("location", frame=i)
        elif (
            any(word in ob.name.lower() for word in ("leaf", "leaves", "curtain", "foliage"))
            and ob.type == "MESH"
        ):
            # Wind modifier rotates around the base of the mesh, including batched geometry.
            wind = ob.modifiers.new("Wind", "SIMPLE_DEFORM")
            wind.deform_method = "BEND"
            wind.deform_axis = "Z"
            for i in range(1, len(frames) + 5, 4):
                wind.angle = 0.023 * math.sin(2.2 * ((i - 1) / fps + cfg["start"]) + len(ob.name))
                wind.keyframe_insert("angle", frame=i)


def panel(batch, kind, point):
    """Split only the animated door from its wall batch, retaining cutaway membership."""
    for event in getattr(batch, "panels", []):
        if event["kind"] == kind and math.dist(point, event["target"]) < 0.08:
            part = sets.Batch("hinge")
            batch.moving.append((part, event))
            return part
    return batch


def attach(batch, objects):
    if not batch.moving:
        return
    import hinges

    for part, event in batch.moving:
        origin = Vector(hinges.pivot(event))
        for ob in part.build():
            for vertex in ob.data.vertices:
                vertex.co -= origin
            ob.location = origin
            for i in range(batch.length):
                ob.rotation_euler.z = hinges.angle(event, i / batch.fps)
                ob.keyframe_insert("rotation_euler", frame=i + 1)
            objects.append(ob)
