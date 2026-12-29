"""Independent EEVEE workload. Run in Blender background mode, with a private output directory."""

import json
import math
import sys
import time
from pathlib import Path

import bpy
import gpu
from mathutils import Vector

folder = Path(sys.argv[sys.argv.index("--") + 1])
folder.mkdir(exist_ok=True, parents=True)
start = time.monotonic()
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
try:
    s.render.engine = "BLENDER_EEVEE_NEXT"
except TypeError:
    s.render.engine = "BLENDER_EEVEE"
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.world = bpy.data.worlds.new("studio")
s.world.color = (0.15, 0.22, 0.3)
bpy.ops.object.camera_add(location=(0, -10, 4))
s.camera = bpy.context.object
s.camera.rotation_euler = (Vector((0, 0, 1.6)) - s.camera.location).to_track_quat("-Z", "Y").to_euler()
bpy.ops.object.light_add(type="AREA", location=(2, -3, 7))
lamp = bpy.context.object
lamp.data.energy = 1200
lamp.data.size = 4


def box(loc, scale, color):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.scale = scale
    mat = bpy.data.materials.new("paint")
    mat.diffuse_color = (*color, 1)
    obj.data.materials.append(mat)
    return obj


box((0, 0, -0.05), (20, 20, 0.1), (0.27, 0.36, 0.24))


def person(x, y):
    for z, dx, dim in [
        (2.45, 0, (0.9, 0.85, 0.9)),
        (1.5, 0, (1.1, 0.6, 1)),
        (0.5, 0.31, (0.48, 0.48, 1)),
        (0.5, -0.31, (0.48, 0.48, 1)),
        (1.5, 0.73, (0.35, 0.45, 1)),
        (1.5, -0.73, (0.35, 0.45, 1)),
    ]:
        box((x + dx, y, z), dim, (0.85, 0.55, 0.27) if z > 2 else (0.07, 0.18, 0.47))


person(0, 0)
data = {}


def render(name, w=180, n=2):
    s.render.resolution_x = w
    s.render.resolution_y = w * 16 // 9
    s.eevee.taa_render_samples = n
    s.render.filepath = str(folder / (name + ".png"))
    t = time.monotonic()
    bpy.ops.render.render(write_still=True)
    data[name] = time.monotonic() - t


render("simple", 108, 1)
device = dict(
    renderer=gpu.platform.renderer_get(),
    driver=gpu.platform.version_get(),
    vendor=gpu.platform.vendor_get(),
    backend=gpu.platform.backend_type_get(),
)
if "probe" in sys.argv and "--simple-only" not in sys.argv and not any(k in device["renderer"].lower() for k in
        ("llvmpipe","softpipe","swiftshader","software","basic render","swrast")):
    # Small GPU-only test before allowing a more expensive output clock.
    s.camera.data.lens=130
    render("closeup",108,1)
    s.camera.data.lens=50
    for i in range(5):
        person(i%3*1.7-1.7,2+i//3*2)
    render("crowd",108,1)
    s.render.use_motion_blur=True
    for k in (0,2):
        s.camera.location.x=k*.25
        s.camera.keyframe_insert(data_path="location",frame=k)
    s.frame_set(1)
    render("action",108,1)
if "probe" not in sys.argv:
    person(1.8, 1)
    box((-1.3, 0.6, 0.5), (0.8, 0.8, 1), (0.74, 0.24, 0.13))
    render("medium")
    for i in range(12):
        person(i % 4 * 1.8 - 2.7, 3 + i // 4 * 1.9)
    render("crowd")
    s.camera.data.dof.use_dof = True
    s.camera.data.dof.focus_distance = 10.2
    s.camera.data.dof.aperture_fstop = 1.5
    render("cinematic")
    s.render.use_motion_blur = True
    for k in (0, 2):
        s.camera.location.x = k * 0.25
        s.camera.keyframe_insert(data_path="location", frame=k)
    s.frame_set(1)
    render("action")
    s.render.use_motion_blur = False
    s.camera.data.lens = 130
    render("closeup")
    s.camera.data.lens = 50
    for i in range(64):
        box((math.sin(i) * 3, math.cos(i), 0.1 + i % 17 * 0.25), (0.016, 0.016, 0.14), (0.7, 0.8, 1))
    render("weather")
    s.eevee.use_raytracing = True
    s.eevee.shadow_ray_count = 3
    s.eevee.shadow_step_count = 12
    # The full-size measurement runs the same renderer, lights, rig and set as production.
    import runpy
    bake = sys.argv[-1]
    sys.argv = ["blender","--",bake,str(folder),"--res","1080x1920","--quality","final",
                "--samples","6","--frames","6-6","--detail55","--blur","0","--dof","0"]
    before = time.monotonic()
    runpy.run_path(str(Path(__file__).with_name("blender_render.py")),run_name="__main__")
    (folder/"0006.png").replace(folder/"final.png")
    data["final"] = time.monotonic()-before
(folder / "results.json").write_text(
    json.dumps(dict(device=device, times=data, total=time.monotonic() - start)), encoding="utf8"
)
