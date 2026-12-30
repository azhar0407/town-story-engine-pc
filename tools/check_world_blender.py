"""Run from repo root with blender -b --python-exit-code 1 -P tools/check_world_blender.py."""

from pathlib import Path
import sys
import math
import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "bounce" / p) for p in ("core", "render")]
import proplib
import world_items
import world_stage
import world_fx
import sets
from world_catalog import OUTFITS, ITEMS, LOCATIONS, WEATHER, LAYOUTS
from world_motion import compile_events


def gallery(name):
    """Optional diagnostic only. Workbench does not reproduce EEVEE lighting."""
    if "--gallery" not in sys.argv:
        return
    from mathutils import Vector

    dest = Path(sys.argv[sys.argv.index("--gallery") + 1])
    dest.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    bpy.ops.object.camera_add(location=(0, 11, 6))
    scene.camera = bpy.context.object
    scene.camera.rotation_euler = (
        (Vector((0, -4, 3)) - scene.camera.location).to_track_quat("-Z", "Y").to_euler()
    )
    scene.camera.data.lens = 23
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.color_type = "RANDOM"
    scene.render.resolution_x, scene.render.resolution_y = 144, 256
    scene.render.resolution_percentage = 100
    scene.render.filepath = str(dest / (name + ".png"))
    bpy.ops.render.render(write_still=True)
    assert Path(scene.render.filepath).is_file()


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    world_items.CACHE.clear()
    proplib._MATS.clear()
    sets.OCCLUDERS.clear()
    sets.CUTAWAYS.clear()
    if "props" in sys.modules:
        sys.modules["props"]._cache.clear()
        sys.modules["props"]._mats.clear()


reset()
for i, name in enumerate(ITEMS):
    if i and i % 70 == 0:
        reset()
    proplib.build(name)
    assert world_items.CACHE[name], name
    for part in world_items.CACHE[name]:
        if part.type == "MESH":
            assert part.data.vertices and part.data.polygons and part.data.materials, name
print("Built", len(ITEMS), "items", flush=True)
for name in LOCATIONS:
    reset()
    world_stage.decorate(name, dict(panel_timing=(15, 24)))
    assert len(bpy.context.scene.objects) > 20, name
    geo = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    assert any(o.get("decor55") for o in geo), name
    assert all(all(math.isfinite(v) for v in ob.dimensions) for ob in geo), name
    import detail55

    cam = dict(pos=(0, 12, 6), target=(0, 0, 3), roll=0, sx=0, sy=0, fov=45)
    detail55.apply([dict(cam=cam)], 960, False)
    assert any(not ob.hide_render and len(ob.data.vertices) for ob in geo), name
    gallery(name)
print("Built", len(LOCATIONS), "sets", flush=True)
for layout in LAYOUTS:
    reset()
    lk = sets.look_for("classroom")
    lk["world35"] = dict(layout=layout, windows=5)
    sets.build("classroom", bpy.context.scene, lk)
print("Built", len(LAYOUTS), "classrooms", flush=True)
for w in WEATHER:
    reset()
    lk = sets.look_for("day")
    cfg = dict(weather=w, seed=12, outside=True, outfits={})
    scene = bpy.context.scene
    world_fx.configure(lk, cfg)
    sets.sky(scene, "day", lk)
    world_fx.weather(scene, cfg, [{}] * 16, 24)
print("Built", len(WEATHER), "weather modes", flush=True)
reset()
cases = {
    "school_bag": "unzip add remove zip",
    "diary": "read flip close",
    "gift": "reveal",
    "front_door": "lock unlock open close break",
    "water_bottle": "drink pour",
    "mirror": "crack shatter",
    "apple": "bite eat",
    "smartphone": "call type photo hang_up",
    "party_balloon": "pop",
    "chair": "push fall",
    "floor_lamp": "off on flash",
    "basketball": "throw bounce roll",
    "letter": "flutter",
    "locker": "open close",
    "cargo_crate": "collapse",
    "taxi": "board drive stop exit",
}
for name, actions in cases.items():
    prop = dict(prop=name, pos=[0, 0, 0], kind="lib")
    events = [
        dict(action=a, at=i, duration=0.8, item="rose", who="hero")
        for i, a in enumerate(actions.split())
    ]
    compile_events(prop, events, {}, float, len(events))
    root = sets.prop(prop, 24)
    world_fx.animate(root, prop, 24)
    assert any(c.animation_data for c in root.children), name
    assert not any(c.animation_data for c in proplib.build(name).children), name
print("Animated", len(cases), "props", flush=True)
sys.path[:0] = [str(ROOT / "blender"), str(ROOT / "bounce/tools")]
import rbx_import
from video_defaults import OFFICIAL

for i, name in enumerate(OFFICIAL):
    reset()
    rig = rbx_import.import_avatar(str(ROOT / "assets/avatars_classic" / name), name)
    assert all(k in rig["parts"] for k in ("Head", "Torso", "Right Arm", "Left Arm")), name
    for style in OUTFITS:
        before = len(rig["collection"].objects)
        world_fx.costumes({name: rig}, dict(outfits={name: style}))
        assert len(rig["collection"].objects) > before, (name, style)
print("Constructed", len(OFFICIAL) * len(OUTFITS), "cast and outfit pairs", flush=True)

import catalog160
import city160
for key in ("resident_001","resident_099","resident_250"):
    reset()
    resident=city160.registry()[key]
    row=catalog160.bind(resident["head"],resident["look"])
    head,body,skin=catalog160.resolve(row)
    rig=rbx_import.import_avatar(head,key,body,skin)
    mat=rig["parts"]["Torso"].active_material
    images=[n.image for n in mat.node_tree.nodes if n.type=="TEX_IMAGE"]
    assert len(images)==1 and Path(images[0].filepath).resolve()==Path(body)/"body.png"
    assert all(part.parent for part in rig["parts"].values())
print("Constructed verified V160 resident outfits",flush=True)

import stage110

for model in ("note", "board", "badge", "bridge", "key", "crate", "gauge"):
    reset()
    update = stage110.item(model)
    row = dict(pos=[1, 1, 3], drawing=True, text="LOOK UP", op="write", progress=.5)
    update(row)
    if model == "note":
        assert bpy.data.objects["StoryMessage"].data.body == "LOOK"
    update(None)
    assert all(o.hide_render for o in bpy.context.scene.objects if o.type in ("MESH", "FONT"))
    update(dict(row, progress=1))
    assert any(not o.hide_render for o in bpy.context.scene.objects if o.type == "MESH")
print("Studio V110 geometry and out-of-order visibility", flush=True)
