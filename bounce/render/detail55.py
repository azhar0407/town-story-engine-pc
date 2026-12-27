"""Optimize only decor owned by the world generator, never a lead or a story prop."""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "camera"))
import bpy
import shots


def decor(ob, frames, height, counts):
    from mathutils import Vector
    if ob.constraints or ob.parent.constraints or ob.animation_data or ob.parent.animation_data:
        return
    corners = [tuple(ob.matrix_world @ Vector(v)) for v in ob.bound_box]
    visible = False
    extent = 0
    for frame in frames:
        xyz = [shots.project(frame["cam"], p) for p in corners]
        if min(v[2] for v in xyz) <= .1:
            return
        x, y, _ = zip(*xyz)
        extent = max(extent, (max(x)-min(x))*height*shots.ASPECT, (max(y)-min(y))*height)
        if extent > 30:
            return
        visible |= min(x)<1.12 and max(x)>-.12 and min(y)<1.12 and max(y)>-.12
    if not visible:
        ob.hide_render = True
        counts["culled"] += 1
    elif extent < 12:
        ob.visible_shadow = False
        counts["small_shadows"] += 1
        for mod in ob.modifiers:
            if mod.type == "BEVEL" and mod.segments > 1:
                mod.segments = 1
                counts["lod"] += 1


def apply(frames, height, final):
    counts = dict(shared=0, culled=0, lod=0, small_shadows=0, scaled=0)
    bpy.context.view_layer.update()
    meshes = {}
    # Set boxes have fixed winding, a single material and no vertex attributes.
    for ob in bpy.context.scene.objects:
        if not final and ob.get("decor55") and ob.parent:
            decor(ob, frames, height, counts)
        if not ob.get("set_box_55") or ob.type != "MESH":
            continue
        me = ob.data
        if len(me.materials) != 1 or me.uv_layers or me.shape_keys or me.animation_data:
            continue
        key = (me.materials[0], tuple(tuple(v.co) for v in me.vertices))
        if key in meshes:
            ob.data = meshes[key]
            counts["shared"] += 1
        else:
            meshes[key] = me
        if not ob.get("distant_bird_55"):
            continue
        # Bound each bird at each sampled camera, retaining contributors to ray traced light.
        j = ob["distant_bird_55"] - 1
        largest = 0
        visible = False
        for f, fr in enumerate(frames, 1):
            c = fr["cam"]
            x, y, z = shots.project(c, (-14 + f / ob["rate_55"] * 4 + j, -17 - j, 9 + j * 0.58))
            if z < 1:
                visible = True
                largest = height
                break
            focal = height / (2 * math.tan(math.radians(c["fov"]) / 2))
            largest = max(largest, 0.7 * focal / (z - 1))
            pad = 2 * focal / (z - 1) / height
            visible |= -pad * 2 < x < 1 + pad * 2 and -pad < y < 1 + pad
        if largest < 20:
            for mod in ob.modifiers:
                if mod.type == "BEVEL":
                    mod.segments = 1
            counts["lod"] += 1
        if not final and largest < 30:
            ob.visible_shadow = False
            counts["small_shadows"] += 1
            if not visible:
                ob.hide_render = True
                ob.animation_data_clear()
                counts["culled"] += 1
    # Only repeatable ground materials, never faces, wardrobe or text.
    if not final:
        for image in bpy.data.images:
            if image.source != "FILE" or Path(image.filepath).parent.name != "textures":
                continue
            w, h = image.size
            if max(w, h) > 1024:
                scale = 1024 / max(w, h)
                image.scale(max(1, round(w * scale)), max(1, round(h * scale)))
                counts["scaled"] += 1
    return counts
