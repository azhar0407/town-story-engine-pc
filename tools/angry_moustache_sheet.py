"""Aligned head-swap sheet: fixed ortho camera, guide lines at identity bounds.

    python tools/head_swap_aligned_sheet.py
Output: bounce/out/thumbs/head_swap_aligned.jpg

Every cell uses the SAME camera (ortho, centred on the head centre z=4.5,
span 3.4 studs), so the red guide lines are the exact identity-head
top/bottom (z=5.101 / 3.899) in every cell.  Expression heads must sit
between those lines exactly like the neutral head, hair/hat unclipped.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "bounce", "out", "thumbs")
import json as _json
_cfg = _json.loads(os.environ.get("SHEET_CFG", "{}"))
CHARS = _cfg.get("chars", ["noir", "polly", "rex", "finn", "zoe", "miss_hart",
         "principal_cole", "mom", "grandma_rose", "mayor_grant"])
EXPRS = _cfg.get("exprs", ["neutral", "angry", "sad", "happy"])
HEADS_ROOT = _cfg.get("heads_root", os.path.join(ROOT, "assets", "generated", "heads_dynamic"))
OUT_NAME = _cfg.get("out_name", "angry_moustache_fix.jpg")
CELL = 360
SPAN = 3.4          # ortho span in studs, square cell
CENTRE_Z = 4.5      # identity head centre (torso 3.0 + pivot 1.0 + centre 0.5)
HEAD_TOP = CENTRE_Z + 0.601
HEAD_BOT = CENTRE_Z - 0.601


def guide_y(z):
    return (CENTRE_Z + SPAN / 2 - z) / SPAN * CELL


def render_cells():
    """Runs inside Blender (--render)."""
    import math
    sys.path.insert(0, os.path.join(ROOT, "blender"))
    import bpy
    from mathutils import Vector
    import rbx_import

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    R = scene.render
    R.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 16
    R.film_transparent = True
    R.image_settings.file_format = "PNG"
    R.image_settings.color_mode = "RGBA"
    R.resolution_x = R.resolution_y = CELL
    R.resolution_percentage = 100
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    world = bpy.data.worlds.new("w")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.62, 0.68, 0.82, 1)
    bg.inputs["Strength"].default_value = 0.55

    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = SPAN
    cam.location = (0, 40, CENTRE_Z)
    cam.rotation_euler = (math.radians(90), 0, math.radians(180))

    def sun(name, energy, az, elev, color=(1, 0.97, 0.92)):
        ld = bpy.data.lights.new(name, "SUN")
        ld.energy, ld.angle, ld.color = energy, math.radians(8), color
        ob = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(ob)
        d = Vector((math.sin(math.radians(az)) * math.cos(math.radians(elev)), math.cos(math.radians(az)) * math.cos(math.radians(elev)), math.sin(math.radians(elev))))
        ob.rotation_mode = "QUATERNION"
        ob.rotation_quaternion = (-d).to_track_quat("-Z", "Y")

    sun("key", 2.7, 35, 42)
    sun("fill", 0.7, -50, 12, (0.85, 0.9, 1.0))
    sun("rim", 2.6, -145, 28, (0.85, 0.92, 1.0))

    heads = HEADS_ROOT
    os.makedirs(OUT, exist_ok=True)
    for char in CHARS:
        for expr in EXPRS:
            # fresh scene objects per cell: hide everything, build one rig
            for ob in list(bpy.data.objects):
                if ob.name not in ("cam", "key", "fill", "rim"):
                    bpy.data.objects.remove(ob, do_unlink=True)
            adir = os.path.join(ROOT, "assets", "avatars_classic", char)
            rig = rbx_import.import_avatar(adir, f"{char}_{expr}")
            for ob in rig["collection"].objects:
                if ob.type == "MESH":
                    for poly in ob.data.polygons:
                        poly.use_smooth = len(ob.data.polygons) > 500
            if expr != "neutral":
                ob = rbx_import.make_head_variant(rig, char, expr, heads)
                assert ob is not None, (char, expr)
                ob.hide_render = False
                rbx_import.apply_expression_head(rig, ob)
                # prove alignment numerically in the log
                head = rig["parts"]["Head"]
                print("ALIGN", char, expr, "loc", tuple(ob.location),
                      "identity_loc", tuple(head.location),
                      "scale", tuple(ob.scale), "identity_scale", tuple(head.scale))
            R.filepath = os.path.join(OUT, f"aligned_{char}_{expr}.png")
            bpy.ops.render.render(write_still=True)
            print("WROTE", R.filepath)
    print("ALIGNED CELLS DONE")


def compose():
    from PIL import Image, ImageDraw, ImageFont
    label_h = 34
    sheet = Image.new("RGB", (len(EXPRS) * CELL, len(CHARS) * (CELL + label_h)),
                      (204, 204, 204))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    for path in ("C:/Windows/Fonts/arialbd.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            font = ImageFont.truetype(path, 21)
            break
        except OSError:
            continue
    for r, char in enumerate(CHARS):
        y0 = r * (CELL + label_h)
        for i, expr in enumerate(EXPRS):
            cell = Image.open(os.path.join(OUT, f"aligned_{char}_{expr}.png")).convert("RGBA")
            bg = Image.new("RGBA", cell.size, (204, 204, 204, 255))
            bg.alpha_composite(cell)
            sheet.paste(bg.convert("RGB"), (i * CELL, y0))
            draw.rectangle([i * CELL, y0 + CELL, (i + 1) * CELL, y0 + CELL + label_h],
                           fill=(30, 30, 30))
            draw.text((i * CELL + CELL // 2, y0 + CELL + label_h // 2),
                      f"{char} {expr}", fill=(255, 255, 255), font=font, anchor="mm")
        # exact identity-head top/bottom guide lines across the whole row
        for z in (HEAD_TOP, HEAD_BOT):
            y = y0 + guide_y(z)
            draw.line([(0, y), (sheet.width, y)], fill=(255, 0, 0), width=2)
    out = os.path.join(OUT, OUT_NAME)
    sheet.save(out, quality=90)
    print("sheet ->", out)


def main():
    if "--render" in sys.argv:
        render_cells()
        return
    sys.path.insert(0, ROOT)
    import settings
    cmd = [settings.blender_exe(), "-b", "--python", os.path.abspath(__file__), "--", "--render"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    for line in r.stdout.splitlines():
        if line.startswith(("ALIGN", "WROTE")):
            print(line)
    if "ALIGNED CELLS DONE" not in r.stdout:
        print(r.stdout[-5000:])
        print(r.stderr[-3000:])
        sys.exit("render failed")
    compose()


if __name__ == "__main__":
    main()
