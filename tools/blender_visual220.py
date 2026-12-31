"""Blender-only tests. Run after the V160 catalog checks or directly from repo root."""

from pathlib import Path
import sys
import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "bounce" / p) for p in ("render", "tools", "core")]
import sets
import look220
import visual220
import surfaces220


def run():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    frames = [dict(actors=dict(hero=dict(loc=(0, 0, 0), vis=True)))]
    cfg = look220.configure(
        scene,
        sets.look_for("baseplate"),
        dict(performance=dict(world35=dict(weather="heavy_rain"))),
        "high",
        dict(color="agx", hour=17.5),
    )
    scene.world = bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    for i, material in enumerate(visual220.LIBRARY):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(i * 6, 0, -0.1))
        ob = bpy.context.object
        ob.name = material
        ob.scale = (4, 4, 0.2)
        ob.data.materials.append(sets.mat(material, "#c69065"))
    bpy.ops.mesh.primitive_cube_add(size=1)
    hero = bpy.context.object
    hero.data.materials.append(sets.mat("skin", "#fbd6b7"))
    rigs = {"hero": dict(parts={"Head": hero})}
    look220.environment(scene, frames, cfg)
    look220.protect(scene, frames, rigs, cfg, "hero")
    assert visual220.evidence(cfg, "high")
    assert cfg["materials"]["modified"] == len(visual220.LIBRARY), cfg
    assert cfg["reflection"] == "planar" and cfg["volumetric"] and cfg["wet"], cfg
    # Keep the sky and reflected horizon clear of infinite world extinction.
    volume = scene.objects["WeatherVolume220"]
    assert min(volume.scale) >= 76
    material = volume.data.materials[0]
    assert any(
        n.type == "OUTPUT_MATERIAL"
        and n.inputs["Volume"].is_linked
        and not n.inputs["Surface"].is_linked
        for n in material.node_tree.nodes
    )
    assert not any(
        n.type == "OUTPUT_WORLD" and n.inputs["Volume"].is_linked
        for n in scene.world.node_tree.nodes
    )
    assert cfg["materials"]["wet"] and cfg["materials"]["weathered"]
    assert cfg["materials"]["bump"] and cfg["materials"]["contacts"]
    assert cfg["skin_sss"] == 1 and cfg["sss"] and cfg["rim_materials"] == 1
    assert cfg["materials"]["sss"] == 3
    assert cfg["ao"] == "AMBIENT_OCCLUSION_ONLY"
    assert "AgX" in cfg["view"]
    for mode in visual220.MODES:
        warnings = []
        view = look220.view(scene, mode, warnings)
        if mode == "aces":
            assert "ACES" in view or (warnings and "AgX" in view)
        elif view == "ACES fitted curve":
            tree = bpy.data.node_groups.new("Test220", "CompositorNodeTree")
            image = tree.nodes.new("CompositorNodeRGB").outputs[0]
            assert look220.fitted(tree, image).is_output
    assert look220.view(scene, "standard", []) == "Standard"
    quick = visual220.settings("quick", "room", "heavy_rain", "mystery", {})
    assert not quick["wet"]
    assert surfaces220.grain() is not None
    print(
        "Constructed V220 material library, contact, SSS, reflection, scatter, rim and color nodes",
        flush=True,
    )


if __name__ == "__main__":
    run()
