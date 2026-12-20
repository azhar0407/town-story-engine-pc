"""Animate block silhouettes in Blender world coordinates before compositing."""
import bpy
from mathutils import Vector


def build(scene, frames, material):
    actors = sorted({n for frame in frames for n in frame.get("shadows9", {})})
    for name in actors:
        sample = next(f["shadows9"][name] for f in frames if name in f.get("shadows9", {}))
        for index in range(len(sample)):
            mesh = bpy.data.meshes.new("ShadowBlock")
            mesh.from_pydata([(x,y,z) for x in (-.5,.5) for y in (-.5,.5) for z in (-.5,.5)],
                             [], [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)])
            mesh.materials.append(material)
            ob = bpy.data.objects.new(f"Shadow_{name}_{index}", mesh)
            scene.collection.objects.link(ob)
            ob.rotation_mode = "QUATERNION"
            ob.visible_shadow = False
            for i, frame in enumerate(frames,1):
                parts = frame.get("shadows9",{}).get(name)
                ob.hide_render = not parts
                ob.keyframe_insert("hide_render",frame=i)
                if not parts:
                    continue
                start, end, width = parts[index]
                a,b = Vector(start),Vector(end)
                delta = b-a
                ob.location = (a+b)*.5
                ob.rotation_quaternion = delta.to_track_quat("Z","Y")
                ob.scale = (width,.018 if abs(delta.z)<.05 else .12,delta.length+.06)
                for prop in ("location","rotation_quaternion","scale"):
                    ob.keyframe_insert(prop,frame=i)
