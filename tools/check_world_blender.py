"""Run from repo root with blender -b --python-exit-code 1 -P tools/check_world_blender.py."""

from pathlib import Path
import sys
import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "bounce" / p) for p in ("core", "render")]
import proplib
import world_items
import world_stage
import world_fx
import sets
from world_catalog import ITEMS, LOCATIONS, WEATHER, LAYOUTS
from world_motion import compile_events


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
print("Built", len(ITEMS), "items", flush=True)
for name in LOCATIONS:
    reset()
    world_stage.decorate(name, dict(panel_timing=(15, 24)))
    assert len(bpy.context.scene.objects) > 20, name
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
