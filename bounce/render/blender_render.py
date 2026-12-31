"""Blender side of the bounce engine: renders a baked scene (JSON from core/anim.py Scene.bake) to PNG frames.

    blender -b --python bounce/render/blender_render.py -- <bake.json> <outdir> [--res 540x960] [--samples 16]
            [--frames a-b] [--blur 0.5] [--dof 0] [--quality auto|preview|final] [--look day|night|interior]

Uses the project's R6 avatars (assets/avatars/<name>, real Roblox meshes) through blender/rbx_import.py.
EEVEE, Standard view transform, Roblox "Future"-like look (render/sets.py LOOKS): sun with a 2 deg penumbra,
blue-violet ambient, compositor bloom + saturation/contrast grade, distance haze, auto depth of field.

--dof   0 (default) = automatic from the look: background blur by shot size (framed height at the camera
          target): wides sharp, mediums ~3 px, close-ups ~6 px by day; night 5/8.5/11 px (at 540 wide).
        >0 = fixed physical f-stop (old behaviour), <0 = off.
--quality  preview (fast, ~0.2 s/frame at 540x960) | final (more shadow rays, raytraced GI, AO). auto = final
          when the width is >= 1080 or --samples >= 32.
--look  override the set's look. bake.json may also carry "look": "<name>" or {key: value} overrides.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
BOUNCE = os.path.dirname(HERE)
ROOT = os.path.dirname(BOUNCE)
sys.path.insert(0, os.path.join(ROOT, "blender"))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(BOUNCE, "core"))
import rbx_import  # noqa: E402
import sets as bsets  # noqa: E402  (bounce/render/sets.py)

argv = sys.argv[sys.argv.index("--") + 1:]
bake_path, outdir = os.path.abspath(argv[0]), os.path.abspath(argv[1])


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


RES = [int(v) for v in opt("--res", "540x960").split("x")]
SAMPLES = int(opt("--samples", 16))
BLUR = float(opt("--blur", 0.5))
DOF = float(opt("--dof", 0))          # 0 = auto from the look, >0 fixed f-stop, <0 off
FR = opt("--frames", None)
QUALITY = opt("--quality", "auto")
if QUALITY == "auto":
    QUALITY = "final" if (RES[0] >= 1080 or SAMPLES >= 32) else "preview"
FACES = os.path.join(ROOT, "assets", "generated", "faces")
HEADS_DYNAMIC = os.path.join(ROOT, "assets", "generated", "heads_dynamic")

data = json.load(open(bake_path))
frames = data["frames"]
# per-joint euler order (limbs "XZY" = Roblox CFrame.Angles(raise, twist, swing)); old bakes: all "XYZ"
JOINT_ORDER = data.get("joint_order", {})
SET_NAME = data.get("set", "baseplate")
LOOK = bsets.look_for(SET_NAME, opt("--look", None) or data.get("look"))

cine=data.get("performance",{}).get("cinematic")
if cine:
    sys.path.insert(0, os.path.join(BOUNCE,"core"))
    LOOK["panels"]=[e for e in cine["contacts"]+cine["world_events"] if e["kind"] in ("door","locker")]
    LOOK["panel_timing"]=(len(frames),data["fps"])
    import cine_light
    cine_light.configure(LOOK,cine)
world=data.get("performance",{}).get("world35")
if world:
    import world_fx
    LOOK["world35"]=world
    world_fx.configure(LOOK,world)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
try:
    scene.render.engine = "BLENDER_EEVEE"  # Blender 5.x
except TypeError:
    scene.render.engine = "BLENDER_EEVEE_NEXT"  # Blender 4.2-4.5
scene.render.resolution_x, scene.render.resolution_y = RES
scene.render.resolution_percentage = 100
scene.render.fps = data["fps"]
scene.frame_start, scene.frame_end = 1, len(frames)
if FR:
    a, b = FR.split("-")
    scene.frame_start, scene.frame_end = int(a), int(b)
ee = scene.eevee
ee.taa_render_samples = SAMPLES
final = QUALITY == "final"
for attr, val in (("use_shadows", True), ("use_raytracing", final), ("shadow_ray_count", 3 if final else 1),
                  ("shadow_step_count", 12 if final else 6), ("use_fast_gi", True),
                  ("fast_gi_distance", 6.0), ("shadow_resolution_scale", 1.0 if final else 0.5),
                  ("bokeh_max_size", 60.0), ("gi_diffuse_bounces", 2)):
    try:
        setattr(ee, attr, val)
    except Exception:
        pass
try:
    ee.ray_tracing_options.resolution_scale = "2"
except Exception:
    pass
visual=None
request220=data.get("performance",{}).get("visual220")
if not request220 or request220.get("color")!="aces":
    scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.view_settings.exposure = 0.0
if request220:
    sys.path.insert(0,os.path.join(BOUNCE,"tools"))
    import look220
    visual=look220.configure(scene,LOOK,data,opt("--visual220","quick"),request220)
scene.render.use_motion_blur = BLUR > 0
if BLUR > 0:
    scene.render.motion_blur_shutter = BLUR
    try:
        ee.motion_blur_steps = 2
    except Exception:
        pass
scene.render.image_settings.file_format = "PNG"
try:
    bpy.context.preferences.system.anisotropic_filter = "FILTER_16"   # keeps the stud grid crisp to the horizon
except Exception:
    pass
scene.render.film_transparent = False

# ------------------------------------------------------------------ camera (first: billboards track it)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.sensor_fit = "VERTICAL"
cam.data.sensor_height = 24.0
cam.data.clip_start = 0.1
cam.data.clip_end = 5000
cam.rotation_mode = "QUATERNION"

# ------------------------------------------------------------------ set
if not final and "--textures55" in argv:
    bsets.TEX = opt("--textures55", bsets.TEX)
studio110 = data.get("performance",{}).get("studio110")
if studio110 and world and not final and SAMPLES==1 and len(world.get("details",[]))>2:
    world["details"]=world["details"][:2]
SET = bsets.build(SET_NAME, scene, LOOK)
environment110=list(bpy.data.materials) if studio110 else []
for p in data.get("props", []):
    prop_root=bsets.prop(p, data["fps"])
    if world and (p.get("events") or p.get("initial")):
        world_fx.animate(prop_root,p,data["fps"])
if world:
    world_fx.weather(scene,world,frames,data["fps"])
if visual:
    look220.environment(scene,frames,visual)
bsets.finish(LOOK)
if cine:
    cine_light.build(scene,cine,frames,data["fps"])

# ------------------------------------------------------------------ actors
rigs = {}
city=data.get("performance",{}).get("city160")
if city:
    import catalog160
    if any(item[0] not in ("speed_dial","off_switch") for items in data.get("worn",{}).values() for item in items):
        raise ValueError("V160 rejects generated wardrobe")
    if city.get("models"):
        import props
        before=props.MODELS
        props.MODELS=str(catalog160.LOCAL/"models")
        try:
            for model in city["models"]:
                catalog160.model(model["id"])
                props._cache.pop(str(model["id"]),None)
                props.place(model["id"],model["pos"],model["yaw"],model["scale"])
                props._cache.pop(str(model["id"]),None)
        finally:
            props.MODELS=before
    if os.environ.get("PAINTED"):
        raise ValueError("V160 requires Roblox catalog clothing")
for name, avatar in data["actors"].items():
    cdir = os.path.join(ROOT, "assets", "avatars_classic", avatar)      # real catalogue shirts/pants
    adir = cdir if os.path.isdir(cdir) and not os.environ.get("PAINTED") else os.path.join(ROOT, "assets", "avatars", avatar)
    if city:
        adir, body, skin = catalog160.resolve(city["cast"][name])
        rig = rbx_import.import_avatar(adir, name, body, skin)
    else:
        rig = rbx_import.import_avatar(adir, name)
    rig["root"].rotation_mode = "XYZ"
    rigs[name] = rig
    for ob in rig.get("head_accessories",[]):
        if ob.get("head_accessory_kind")=="hair":
            ob.location.z += data.get("performance",{}).get("hair_lift",{}).get(name,0)
    for ob in rig["collection"].objects:
        if ob.type == "MESH":
            ob.visible_shadow = True

if world:
    world_fx.costumes(rigs,dict(world,outfits={}) if city else world)

# hand props (phone / camera) on the right hand, shown in their windows; belly shell for heavy characters
HELD = {}
BELLY = {}


def _hand_item(kind, arm):
    import bmesh  # noqa
    def bx(name, size, loc, color, emit=0.0):
        me = bpy.data.meshes.new(name)
        sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
        v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
             (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        me.from_pydata(v, [], f)
        me.materials.append(bsets.emit_mat(name, color, emit) if emit else bsets.mat(name, color, 0.35))
        ob = bpy.data.objects.new(name, me)
        scene.collection.objects.link(ob)
        ob.parent = arm
        ob.location = loc
        return ob
    if kind not in ("phone", "camera"):           # prop library item, gripped per core/propinfo.py
        import proplib
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "core"))
        import propinfo
        loc, rot = propinfo.grip(kind)
        root = proplib.build(kind, parent=arm)
        root.location = loc
        root.rotation_euler = tuple(math.radians(a) for a in rot)
        return [root] + list(root.children_recursive)
    if kind == "phone":       # held at the hand, screen toward the face
        return [bx("phone", (0.55, 0.12, 0.95), (0, 0.18, -1.2), "#15161a"),
                bx("phone_screen", (0.45, 0.03, 0.8), (0, 0.11, -1.2), "#7dd3fc", 1.2),
                bx("phone_case", (0.58, 0.06, 0.98), (0, 0.26, -1.2), "#f472b6")]
    return [bx("camera_body", (1.0, 0.6, 0.65), (-0.3, 0.45, -1.15), "#2b2d33"),
            bx("camera_lens", (0.45, 0.45, 0.45), (-0.3, 0.9, -1.15), "#111111"),
            bx("camera_ring", (0.5, 0.06, 0.5), (-0.3, 1.12, -1.15), "#c0c4cc"),
            bx("camera_flash", (0.3, 0.1, 0.18), (-0.55, 0.78, -0.8), "#f8fafc", 0.6)]


for aname, items in (data.get("held") or {}).items():
    arm = rigs[aname]["parts"].get("Right Arm")
    if arm is None:
        continue
    for kind, t0, t1 in items:
        HELD.setdefault(aname, []).append((_hand_item(kind, arm), t0, t1))

# World-space props for solved two-person handoffs and pen-to-paper contact.
contact_objects={}
perf = data.get("performance",{})
if any(f.get("shadows9") for f in frames):
    import shadow_v9
    shadow_v9.build(scene, frames, bsets.mat("Shadow9","#19182a",.95))
for ev in perf.get("contacts",[])+perf.get("actions9",[]):
    if ev["kind"] not in ("write","hand_over"):
        continue
    anchor=bpy.data.objects.new("Contact_"+ev["id"],None)
    scene.collection.objects.link(anchor)
    if ev["kind"]=="write":
        import proplib
        ob=proplib.build("marker",parent=anchor)
        ob.scale=(.62,)*3
        ob.rotation_euler=(math.pi-.18,-.24,0)
        ob.location=-(ob.rotation_euler.to_matrix() @ Vector((0,0,2.74*.62)))
        children=[ob]+list(ob.children_recursive)
    elif ev.get("item","phone") not in ("phone","camera"):
        import proplib
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "core"))
        import propinfo
        item = ev["item"]
        root = proplib.build(item, parent=anchor)
        depth = propinfo.size(item)[2]
        if depth < .25 and item != "ticket":
            root.rotation_euler.x = -math.pi/2
        root.location = -(root.rotation_euler.to_matrix() @ Vector((0,0,depth*.5)))
        children = [root]+list(root.children_recursive)
    else:
        anchor.rotation_euler.z=math.pi-.26
        children=_hand_item(ev.get("item","phone"),anchor)
        for ob in children:
            ob.location+=Vector((0,-.18,1.2))
    contact_objects[ev["id"]]=(anchor,children)
    stroke=[(f,fr["ink"][ev["id"]]) for f,fr in enumerate(frames,1) if ev["id"] in fr.get("ink",{})]
    if len(stroke)>1:
        ink=bpy.data.curves.new("MarkerLine","CURVE")
        ink.dimensions="3D"
        ink.bevel_depth=.019
        ink.bevel_resolution=2
        path=ink.splines.new("POLY")
        path.points.add(len(stroke)-1)
        ink.materials.append(bsets.mat("MarkerInk","#167649",.6))
        scene.collection.objects.link(bpy.data.objects.new("Writing",ink))
        for index,(frame,point) in enumerate(stroke):
            path.points[index].co=(*point,1.)
            ink.bevel_factor_end=index/(len(stroke)-1)
            ink.keyframe_insert("bevel_factor_end",frame=frame)
    for f,fr in enumerate(frames,1):
        xyz=fr.get("contact_props",{}).get(ev["id"])
        if xyz:
            if ev["id"] in fr.get("prop_tilt",{}):
                anchor.rotation_euler.y=fr["prop_tilt"][ev["id"]]
                anchor.keyframe_insert("rotation_euler",frame=f)
            anchor.location=xyz
            anchor.keyframe_insert("location",frame=f)

# wearables (upgrade 5): props worn on the body (speed_dial on the belt, off_switch on the neck),
# parented to the torso part at core/propinfo.wear_point, shown in their windows like held items
WORN = {}
for aname, items in (data.get("worn") or {}).items():
    if aname not in rigs:
        continue
    import proplib
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "core"))
    import propinfo
    for kind, t0, t1, *rest in items:
        part, loc, rot = propinfo.wear_point(kind)
        host = rigs[aname]["parts"].get(part)
        if host is None:
            continue
        root = proplib.build(kind, parent=host, variant=rest[0] if rest else None)
        root.location = loc
        root.rotation_euler = tuple(math.radians(a) for a in rot)
        WORN.setdefault(aname, []).append(([root] + list(root.children_recursive), t0, t1))

for aname, rig in rigs.items():
    if any("girth" in fr["actors"].get(aname, {}) for fr in frames[:: max(1, len(frames) // 40)] + frames[-1:]):
        tor = rig["parts"]["Torso"]
        shell = bpy.data.objects.new(tor.name + "_belly", tor.data)      # same mesh + shirt texture, widened
        scene.collection.objects.link(shell)
        shell.parent = rig["joints"]["Torso"]
        shell.location = tor.location
        shell.rotation_euler = tor.rotation_euler
        shell.hide_render = True
        BELLY[aname] = shell
        rig["collection"].objects.link(shell) if shell.name not in rig["collection"].objects else None

# cooties bug kit (baked "bug" 0..3): green spots climb the body (0-1), antennae pop out (2), wings flap (3)
BUGS = {}


def _bug_kit(aname, rig):
    import bmesh
    import random as _r
    from mathutils import Vector as _V
    rng = _r.Random(sum(map(ord, aname)) * 7919)
    spot_m = bsets.mat("cootie_spot", "#5fd13f", 0.45)
    dark_m = bsets.mat("cootie_spot_dk", "#3c9a2a", 0.5)
    me = bpy.data.meshes.new("cootie_spot")                         # one shared flattened-sphere mesh
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=1.0)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(spot_m)
    spots = []
    plan = [("Left Arm", 0.00, 0.40, 8), ("Torso", 0.25, 0.70, 10), ("Right Arm", 0.40, 0.80, 7),
            ("Left Leg", 0.50, 0.85, 5), ("Right Leg", 0.55, 0.90, 5), ("Head", 0.70, 1.00, 6)]
    for part, u0, u1, n in plan:
        ob = rig["parts"].get(part)
        if ob is None:
            continue
        bb = [_V(c) for c in ob.bound_box]
        lo = _V((min(c.x for c in bb), min(c.y for c in bb), min(c.z for c in bb)))
        hi = _V((max(c.x for c in bb), max(c.y for c in bb), max(c.z for c in bb)))
        for k in range(n):
            fz = (k + rng.uniform(0.1, 0.9)) / n                    # bottom -> top, so they "climb"
            if part == "Head":
                fz = 0.25 + 0.5 * fz
            z = lo.z + (hi.z - lo.z) * (0.06 + 0.88 * fz)
            face = rng.choice(("front", "front", "left", "right", "back")) if part != "Head" else rng.choice(("left", "right", "back", "front_side"))
            fx, fy = rng.uniform(0.15, 0.85), rng.uniform(0.15, 0.85)
            x = lo.x + (hi.x - lo.x) * fx
            y = lo.y + (hi.y - lo.y) * fy
            r = rng.uniform(0.11, 0.2) * (0.8 if part == "Head" else 1.0)
            sc = [r, r, r]
            if face in ("front", "front_side"):
                y, sc[1] = hi.y + 0.01, r * 0.3
                if face == "front_side":
                    x = lo.x + (hi.x - lo.x) * rng.choice((0.12, 0.88))
            elif face == "back":
                y, sc[1] = lo.y - 0.01, r * 0.3
            elif face == "left":
                x, sc[0] = lo.x - 0.01, r * 0.3
            else:
                x, sc[0] = hi.x + 0.01, r * 0.3
            s = bpy.data.objects.new("%s_spot" % aname, me)
            s.data = me
            scene.collection.objects.link(s)
            s.parent = ob
            s.location = (x, y, z)
            s.scale = sc
            if rng.random() < 0.3:                                  # a few darker spots (per-object material)
                s.material_slots[0].link = "OBJECT"
                s.material_slots[0].material = dark_m
            s.hide_render = True
            spots.append((s, u0 + (u1 - u0) * fz))
    head = rig["parts"].get("Head")
    ant = []
    if head is not None:
        bb = [_V(c) for c in head.bound_box]
        top = max(c.z for c in bb)
        cy = (min(c.y for c in bb) + max(c.y for c in bb)) / 2
        stem_m, tip_m = bsets.mat("cootie_ant", "#1f2937", 0.5), bsets.mat("cootie_tip", "#5fd13f", 0.4)
        for sx in (-1, 1):
            piv = bpy.data.objects.new("%s_antpiv" % aname, None)
            scene.collection.objects.link(piv)
            piv.parent = head
            piv.location = (sx * 0.35, cy + 0.1, top - 0.15)
            piv.rotation_euler = (math.radians(-15), math.radians(sx * 22), 0)
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.07, depth=1.5, location=(0, 0, 0.75))
            st = bpy.context.active_object
            st.data.materials.append(stem_m)
            st.parent = piv
            st.location = (0, 0, 0.75)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.2, location=(0, 0, 1.55))
            tp = bpy.context.active_object
            tp.data.materials.append(tip_m)
            tp.parent = piv
            tp.location = (0, 0, 1.55)
            for o in (st, tp):
                o.hide_render = True
            ant.append((piv, [st, tp]))
    tor = rig["parts"].get("Torso")
    wings = []
    if tor is not None:
        bb = [_V(c) for c in tor.bound_box]
        back = min(c.y for c in bb)
        ztop = max(c.z for c in bb)
        wing_m = bsets.emit_mat("cootie_wing", "#d9f7ff", 0.35)
        vein_m = bsets.mat("cootie_vein", "#7dd3fc", 0.4)
        for sx in (-1, 1):
            piv = bpy.data.objects.new("%s_wingpiv" % aname, None)
            scene.collection.objects.link(piv)
            piv.parent = tor
            piv.location = (sx * 0.25, back - 0.15, ztop - 0.35)
            parts = []
            for j, (L, Wd, dz) in enumerate(((2.6, 1.3, 0.35), (1.9, 0.9, -0.75))):   # big upper + small lower wing
                bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=0.5)   # oval wing
                w = bpy.context.active_object
                bpy.ops.object.shade_smooth()
                w.scale = (L, 0.05, Wd)
                w.location = (sx * (L / 2 + 0.1), 0, dz)
                w.rotation_euler = (0, math.radians(sx * (-18 if j == 0 else 15)), 0)
                w.data.materials.append(wing_m)
                w.parent = piv
                bpy.ops.mesh.primitive_cube_add(size=1.0)
                v = bpy.context.active_object
                v.scale = (L * 0.9, 0.07, 0.07)
                v.location = w.location
                v.rotation_euler = w.rotation_euler
                v.data.materials.append(vein_m)
                v.parent = piv
                parts += [w, v]
            for o in parts:
                o.hide_render = True
            wings.append((piv, parts, sx))
    BUGS[aname] = dict(spots=spots, ant=ant, wings=wings)


for aname, rig in rigs.items():
    if any(fr["actors"].get(aname, {}).get("bug", 0) > 0 for fr in frames):
        _bug_kit(aname, rig)


def _bug_update(name, st, vis, t_now):
    k = BUGS[name]
    g = st.get("bug", 0.0)
    for s, thr in k["spots"]:
        s.hide_render = (not vis) or min(g, 1.0) < thr + 1e-3 or g <= 0.0
    a = max(0.0, min(1.0, (g - 1.4) / 0.5))                          # antennae grow out (with a little overshoot)
    for piv, objs in k["ant"]:
        sc = a * (1.0 + 0.25 * math.sin(math.pi * a)) if a < 1 else 1.0
        piv.scale = (1.0, 1.0, max(0.001, sc))
        for o in objs:
            o.hide_render = (not vis) or a <= 0.02
    w = max(0.0, min(1.0, (g - 2.4) / 0.5))
    for piv, objs, sx in k["wings"]:
        flap = 28.0 * math.sin(t_now * 2 * math.pi * 7.0)              # buzz
        piv.rotation_euler = (0, math.radians(sx * flap), math.radians(sx * 35))
        piv.scale = (max(0.001, w), 1.0, max(0.001, w))
        for o in objs:
            o.hide_render = (not vis) or w <= 0.02


# holes: anyone below the floor stands in a visible pit (dark hole + cracked rim chunks) that follows them
HOLES = {}


def _make_hole(aname):
    import random as _r
    rng = _r.Random(hash(aname) & 0xffff)
    root = bpy.data.objects.new(aname + "_hole", None)
    scene.collection.objects.link(root)
    pit = bpy.data.meshes.new("pit")
    n, R = 20, 1.0
    vs = [(0.0, 0.0, 0.0)] + [(R * math.cos(2 * math.pi * k / n) * rng.uniform(0.9, 1.1),
                                R * math.sin(2 * math.pi * k / n) * rng.uniform(0.9, 1.1), 0.0) for k in range(n)]
    fs = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)]
    pit.from_pydata(vs, [], fs)
    pit.materials.append(bsets.mat("pit", "#1b1512", 0.95))
    po = bpy.data.objects.new("pit", pit)
    scene.collection.objects.link(po)
    po.parent = root
    po.location = (0, 0, 0.03)
    objs = [po]
    rim = [bsets.mat("rim_a", "#8a7f78", 0.85), bsets.mat("rim_b", "#5c534d", 0.85)]
    for k in range(14):                                   # broken floor chunks tilted around the edge
        a = 2 * math.pi * k / 14 + rng.uniform(-0.15, 0.15)
        me = bpy.data.meshes.new("chunk")
        sx, sy, sz = rng.uniform(0.18, 0.32), rng.uniform(0.12, 0.22), rng.uniform(0.06, 0.12)
        v = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
             (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
        f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        me.from_pydata(v, [], f)
        me.materials.append(rng.choice(rim))
        c = bpy.data.objects.new("chunk", me)
        scene.collection.objects.link(c)
        c.parent = root
        r = 1.05 + rng.uniform(-0.05, 0.12)
        c.location = (r * math.cos(a), r * math.sin(a), 0.07)
        c.rotation_euler = (rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), a)
        objs.append(c)
    HOLES[aname] = (root, objs)


for aname in rigs:
    if any(fr["actors"].get(aname, {}).get("loc", (0, 0, 0))[2] < -0.08 for fr in frames):
        _make_hole(aname)

GROUND = {}      # (round x, round y) -> top of the floor there (sidewalks and paths sit above z = 0)


def _ground_z(x, y):
    """Height of the walkable surface around (x, y): rays straight down at the hole's rim (outside the body),
    ignoring characters; the highest floor hit below 0.6 wins. Cached per 0.25 stud."""
    key = (round(x * 4), round(y * 4))
    if key in GROUND:
        return GROUND[key]
    dg = bpy.context.evaluated_depsgraph_get()
    rig_objs = {o.name for r in rigs.values() for o in r["collection"].objects}
    best = 0.0
    for dx, dy in ((1.9, 0), (-1.9, 0), (0, 1.9), (0, -1.9)):
        ok, loc, _n, _i, ob, _m = scene.ray_cast(dg, (x + dx, y + dy, 0.6), (0, 0, -1), distance=1.2)
        if ok and ob is not None and ob.name not in rig_objs and not ob.name.startswith(("pit", "chunk")):
            best = max(best, loc[2])
    GROUND[key] = best
    return best

# face swaps: one image node per head material, swapped by a frame handler.
# Dynamic-head guard: a dynamic head's texture is a UV atlas, so a classic flat
# face decal must NEVER be swapped onto it. Dynamic actors only use per-avatar
# texture variants (assets/avatars_classic/<avatar>/faces_dynamic/<face>.png,
# or avatar.json "face_variants" mapping); a missing variant keeps the base
# head texture and emotion is carried by the body pose.
# A per-actor material copy keeps temporary complexion changes off shared skin.
tints8 = {}
drops8 = {}
for actor_name, rig in rigs.items():
    cues = {fr["actors"][actor_name]["fx8"][0] for fr in frames
            if "fx8" in fr["actors"][actor_name]}
    if not cues:
        continue
    head8 = rig["parts"]["Head"]
    if "sweat" in cues:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1)
        drop = bpy.context.active_object
        drop.parent = head8
        drop.data.materials.append(bsets.mat("sweat8", "#74d7ff", .25))
        drop.hide_render = True
        drops8[actor_name] = drop
    if cues & {"pale", "blush"}:
        for slot in head8.material_slots:
            material = slot.material
            if not material or not material.node_tree:
                continue
            slot.link = "OBJECT"
            slot.material = material.copy()
            tree = slot.material.node_tree
            for shader in list(tree.nodes):
                color = shader.inputs.get("Base Color") if shader.type == "BSDF_PRINCIPLED" else None
                if color is None:
                    continue
                mix8 = tree.nodes.new("ShaderNodeMixRGB")
                if color.is_linked:
                    tree.links.new(color.links[0].from_socket, mix8.inputs[1])
                else:
                    mix8.inputs[1].default_value = color.default_value
                tree.links.new(mix8.outputs[0], color)
                mix8.inputs[0].default_value = 0
                tints8.setdefault(actor_name, []).append(mix8)
face_nodes = {}
for name, rig in rigs.items():
    head = rig["parts"]["Head"]
    for slot in head.material_slots:
        for n in slot.material.node_tree.nodes:
            if n.type == "TEX_IMAGE":
                face_nodes[name] = (n, n.image)
face_imgs = {}

# The bake resolves UV layers before Blender loads any shared meshes.
personal = set()
textures = {}
head_variants = {}
_head_trans = {}
_own_blink = set()  # actors whose own blink head may replace the blink decal
_explicit_faces = {}
_auto_blink = set()
for _fr in frames:
    for _n, _st in _fr["actors"].items():
        if _st.get("texture"):
            path = _st["texture"]
            if path not in textures:
                textures[path] = bpy.data.images.load(path, check_existing=True)
            continue
        if _st.get("own_head"):
            personal.add((_n, _st["face"]))
        if _st.get("face") and _st["face"] != "neutral":
            _explicit_faces.setdefault(_n, set()).add(_st["face"])
        if _st.get("blink"):
            _auto_blink.add(_n)
for _n, _rig in rigs.items():
    for _expr in sorted(_explicit_faces.get(_n, ())):
        _ob = rbx_import.make_head_variant(_rig, _n, _expr, os.path.join(_rig["avatar_dir"],"heads_dynamic") if (_n,_expr) in personal else HEADS_DYNAMIC)
        if _ob is not None:
            head_variants.setdefault(_n, {})[_expr] = _ob
    if _n in _auto_blink and "blink" not in _explicit_faces.get(_n, ()):
        _own_root = os.path.join(_rig.get("avatar_dir") or "", "heads_dynamic")
        if os.path.exists(os.path.join(_own_root, "blink", "head.json")):
            _ob = rbx_import.make_head_variant(_rig, _n, "blink", _own_root)
            if _ob is not None:
                head_variants.setdefault(_n, {})["blink"] = _ob
                _own_blink.add(_n)


def face_image(fname):
    if fname not in face_imgs:
        p = os.path.join(FACES, fname + ".png")
        face_imgs[fname] = bpy.data.images.load(p, check_existing=True) if os.path.exists(p) else None
    return face_imgs[fname]


def dynamic_face_image(name, fname):
    """Texture variant for a dynamic-head actor, or None to keep its base head."""
    if not fname:
        return None
    rig = rigs[name]
    rel = (rig.get("face_variants") or {}).get(fname) or os.path.join("faces_dynamic", fname + ".png")
    p = rel if os.path.isabs(rel) else os.path.join(rig.get("avatar_dir") or "", rel)
    key = (name, fname)
    if key not in face_imgs:
        face_imgs[key] = bpy.data.images.load(p, check_existing=True) if os.path.exists(p) else None
    return face_imgs[key]


# ------------------------------------------------------------------ compositor: bloom + grade


def build_compositor(lk):
    """Exposure -> bloom (glare) -> to sRGB -> saturation, contrast, lift -> back to linear.
    Grading in display space matches Roblox ColorCorrection (contrast pivots on mid grey)."""
    modern = hasattr(scene,"compositing_node_group")
    if modern:
        ng = bpy.data.node_groups.new("bounce_comp","CompositorNodeTree")
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    else:
        scene.use_nodes = True
        ng = scene.node_tree
        ng.nodes.clear()
    N, L = ng.nodes, ng.links.new
    rl = N.new("CompositorNodeRLayers")
    cur = rl.outputs["Image"]
    if lk.get("exposure"):
        ex = N.new("CompositorNodeExposure")
        ex.inputs["Exposure"].default_value = lk["exposure"]
        L(cur, ex.inputs["Image"])
        cur = ex.outputs["Image"]
    if lk.get("bloom"):
        g = N.new("CompositorNodeGlare")
        if "Type" in g.inputs:
            g.inputs["Type"].default_value = "Bloom"
            try:
                g.inputs["Quality"].default_value = "High" if final else "Medium"
            except Exception:
                pass
            g.inputs["Threshold"].default_value = lk.get("bloom_threshold", 0.9)
            g.inputs["Smoothness"].default_value = 0.25
            g.inputs["Strength"].default_value = lk["bloom"]
            g.inputs["Size"].default_value = lk.get("bloom_size", 0.55)
        else:
            g.glare_type="FOG_GLOW"
            g.quality="HIGH" if final else "MEDIUM"
            g.threshold=lk.get("bloom_threshold",.9)
            g.mix=lk["bloom"]-1
        L(cur, g.inputs["Image"])
        cur = g.outputs["Image"]
    if visual and visual["view"]=="ACES fitted curve":
        cur=look220.fitted(ng,cur)
    to = N.new("CompositorNodeConvertColorSpace")
    if visual and visual["view"].startswith("ACES " ) and visual["color"]=="aces":
        # The configured display transform owns color conversion.
        out=N.new("NodeGroupOutput" if modern else "CompositorNodeComposite")
        L(cur,out.inputs[0])
        if modern:scene.compositing_node_group=ng
        scene.render.use_compositing=True
        return
    to.from_color_space, to.to_color_space = "Linear Rec.709", "sRGB"
    L(cur, to.inputs["Image"])
    cur = to.outputs["Image"]
    if abs(lk.get("sat", 1.0) - 1.0) > 1e-3:
        hs = N.new("CompositorNodeHueSat")
        hs.inputs["Saturation"].default_value = lk["sat"]
        L(cur, hs.inputs["Image"])
        cur = hs.outputs["Image"]
    if abs(lk.get("contrast", 0.0)) > 1e-3:
        bc = N.new("CompositorNodeBrightContrast")
        bc.inputs["Contrast"].default_value = 100.0 * lk["contrast"]
        L(cur, bc.inputs["Image"])
        cur = bc.outputs["Image"]
    lift = lk.get("lift") or (0, 0, 0)
    if any(abs(v) > 1e-4 for v in lift):
        mx = N.new("ShaderNodeMix" if modern else "CompositorNodeMixRGB")
        if modern:
            mx.data_type = "RGBA"
        mx.blend_type = "ADD"
        mx.inputs[0].default_value = 1.0
        L(cur, mx.inputs[6 if modern else 1])
        mx.inputs[7 if modern else 2].default_value = (lift[0], lift[1], lift[2], 1.0)
        cur = mx.outputs[2 if modern else 0]
    back = N.new("CompositorNodeConvertColorSpace")
    back.from_color_space, back.to_color_space = "sRGB", "Linear Rec.709"
    L(cur, back.inputs["Image"])
    out = N.new("NodeGroupOutput" if modern else "CompositorNodeComposite")
    L(back.outputs["Image"], out.inputs[0])
    if modern:
        scene.compositing_node_group = ng
    try:
        scene.render.use_compositing = True
    except Exception:
        pass


if visual:
    look220.protect(scene,frames,rigs,visual,(cine or {}).get("subject","hero"))
build_compositor(LOOK)


# ------------------------------------------------------------------ DOF


def cam_quat(pos, target, roll):
    d = Vector(target) - Vector(pos)
    q = d.to_track_quat("-Z", "Y")
    q = q @ Euler((0, 0, math.radians(roll))).to_quaternion()
    return q


def _interp(table, h):
    """table: ((framed_height, px), ...) descending heights."""
    if h >= table[0][0]:
        return table[0][1]
    for (h0, p0), (h1, p1) in zip(table, table[1:]):
        if h >= h1:
            u = (h0 - h) / (h0 - h1)
            return p0 + (p1 - p0) * u
    return table[-1][1]


def auto_fstop(D, fov_deg, px540, behind=12.0):
    """f-stop that blurs a background `behind` studs past the focus plane by px540 px (at 540 wide)."""
    if px540 <= 0.05:
        return 0.0
    f = 12.0 / math.tan(math.radians(fov_deg) / 2)     # mm, 24 mm sensor height
    Dm, Db = D * 1000.0, (D + behind) * 1000.0
    coc_mm = px540 * (RES[0] / 540.0) / RES[1] * 24.0
    N = f * f * (Db - Dm) / (coc_mm * Db * max(Dm - f, 1.0))
    return max(0.02, min(64.0, N))


dof_table = LOOK.get("dof")
use_dof = DOF > 0 or (DOF == 0 and bool(dof_table))
cam.data.dof.use_dof = use_dof
if DOF > 0:
    cam.data.dof.aperture_fstop = DOF

# ------------------------------------------------------------------ keyframes (one per frame for everything)
dof_log = []
for i, fr in enumerate(frames):
    f = i + 1
    c = fr["cam"]
    cam.location = c["pos"]
    cam.rotation_quaternion = cam_quat(c["pos"], c["target"], c["roll"])
    cam.data.angle = math.radians(c["fov"])
    cam.data.shift_x, cam.data.shift_y = c["sx"], c["sy"]
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_quaternion", frame=f)
    cam.data.keyframe_insert("lens", frame=f)
    cam.data.keyframe_insert("shift_x", frame=f)
    cam.data.keyframe_insert("shift_y", frame=f)
    if use_dof:
        D = (Vector(c["pos"]) - Vector(c["target"])).length
        cam.data.dof.focus_distance = c.get("focus",D)
        cam.data.dof.keyframe_insert("focus_distance", frame=f)
        if DOF == 0:
            h = 2 * D * math.tan(math.radians(c["fov"]) / 2)
            px = _interp(dof_table, h)
            N = auto_fstop(D, c["fov"], px)
            cam.data.dof.aperture_fstop = N if N > 0 else 64.0
            cam.data.dof.keyframe_insert("aperture_fstop", frame=f)
            dof_log.append((f, round(h, 1), round(px, 1), round(N, 2)))
    for name, st in fr["actors"].items():
        rig = rigs[name]
        r = rig["root"]
        r.location = st["loc"]
        r.rotation_euler = (0, 0, st["yaw"])
        sq = max(0.55, min(1.45, st.get("squash", 1.0)))   # squash & stretch, volume-preserving
        size110=st.get("scale110",1.)
        r.scale = (size110 / math.sqrt(sq), size110 / math.sqrt(sq), sq*size110)
        r.keyframe_insert("location", frame=f)
        r.keyframe_insert("rotation_euler", frame=f)
        r.keyframe_insert("scale", frame=f)
        r.hide_render = not st.get("vis", True)
        r.keyframe_insert("hide_render", frame=f)
        for part, e in st["joints"].items():
            j = rig["joints"][part]
            j.rotation_mode = JOINT_ORDER.get(part, "XYZ")
            j.rotation_euler = e
            j.keyframe_insert("rotation_euler", frame=f)
if dof_log:
    print("DOF (frame, framed h, px, f-stop):", dof_log[:: max(1, len(dof_log) // 8)])


# Princess has mirrored UVs. Drive the two eyes separately on their mesh islands.
for name, rig in rigs.items():
    if data["actors"][name] != "polly" or not rig.get("dynamic_head"):
        continue
    head = rig["parts"]["Head"]
    geo = rig["data"]["parts"]["Head"]
    head.shape_key_add(name="Basis")
    keys = {side:head.shape_key_add(name=side) for side in ("left","right","open","smile","iris_x","iris_z","round_lips")}
    if cine and "face" in cine["features"]:
        keys["pupil"]=head.shape_key_add(name="pupil")
        keys["pupil"].slider_min=-1
    for i, ((x,y,z),(u,v)) in enumerate(zip(geo["verts"],geo["uvs"])):
        if z > -.15 or (u >= .65 and v >= .34):
            continue
        if -.38 < y < -.015 and abs(x) > .058:
            side = "left" if x<0 else "right"
            keys[side].data[i].co.z = -.19 + (y+.19)*.035 + 1.1*(abs(x)-.29)**2
        if u<.61 and v>.43 and -.36<y<0 and abs(x)>.06:
            if "pupil" in keys:
                keys["pupil"].data[i].co.x += (x-math.copysign(.29,x))*.1
                keys["pupil"].data[i].co.z += (y+.19)*.1
            keys["iris_x"].data[i].co.x += .036
            keys["iris_z"].data[i].co.z += .032
        if y < -.39 and abs(x)<.09 and z<-.49:
            keys["round_lips"].data[i].co.x *= .46
            for key in ("open","smile"):
                c = keys[key].data[i].co
                c.x *= 1.7
                if key=="open":
                    c.z = -.392 + (y+.426 + abs(x)*.47)*4.7
                else:
                    c.z = -.414 + (y+.426) + abs(x)*1.05
                c.y += .018
    for key in ("iris_x","iris_z","smile"):
        keys[key].slider_min=-1
    for f, frame in enumerate(frames,1):
        st = frame["actors"][name]
        lid = st.get("lid") or ("both" if st.get("blink") or st.get("face") in ("blink","sleep") else "")
        mouth = st.get("mouth")
        for side in ("left","right"):
            keys[side].value = 1. if lid in ("both",side) else .53 if st.get("half_lid") in ("both",side) else 0.
        keys["open"].value = {"A":1,"E":.48,"O":.85,"U":.42,"F":.22,"V":.22}.get(mouth,0 if mouth else float(st.get("face") in ("shock","terror","scream","talk")))
        if mouth and mouth not in ("M","B","P"):
            poses={"A":1,"E":.48,"O":.85,"U":.42,"F":.22,"V":.22}
            neighbours=[frames[max(0,min(len(frames)-1,f-1+k))]["actors"][name].get("mouth") for k in (-1,1)]
            keys["open"].value=.74*keys["open"].value+.13*sum(poses.get(v,0) for v in neighbours)
        keys["smile"].value = float(not mouth and st.get("face") in ("happy","grin","joy","blushing","smug"))
        if "micro" in st and not mouth:
            keys["smile"].value *= .76+.12*st["micro"]
        dx,dy=st.get("eyes",(max(-1,min(1,(st.get("gaze") or (0,0))[0]/40)),0))
        keys["iris_x"].value=0 if lid else dx
        keys["iris_z"].value=0 if lid else dy
        keys["round_lips"].value=float(mouth in ("U","O"))
        if not mouth and st.get("face") in ("angry","sad","cry","sob","worried"):
            keys["smile"].value=-.48
        if "smile" in st:
            keys["smile"].value = st["smile"]
            if mouth == "REST":
                keys["open"].value = 0.
        if "pupil" in keys:
            keys["pupil"].value=(st.get("pupil",1)-1)*10
            keys["open"].value*=st.get("jaw",1)
            if "smile" not in st:
                keys["smile"].value*=st.get("smile_mix",1)
        for key in keys.values():
            key.keyframe_insert("value",frame=f)

# visibility of children follows root via a handler (hide_render does not inherit)
stage_update=None
if studio110:
    sys.path.insert(0,os.path.join(BOUNCE,"tools"))
    import stage110
    stage_update=stage110.build(frames,rigs,not final and SAMPLES==1,environment110)

def _apply_frame(scn, *_):
    i = max(0, min(len(frames) - 1, scn.frame_current - 1))
    fr = frames[i]
    for ident,(_,children) in contact_objects.items():
        for ob in children:
            ob.hide_render=ident not in fr.get("contact_props",{})
    for name, st in fr["actors"].items():
        vis = st.get("vis", True)
        for ob in rigs[name]["collection"].objects:
            ob.hide_render = not vis
        t_now = (scn.frame_current - 1) / data["fps"]
        for objs, t0, t1 in HELD.get(name, []):
            show = vis and t0 <= t_now <= t1
            for o in objs:
                o.hide_render = not show
        for objs, t0, t1 in WORN.get(name, []):
            show = vis and t0 <= t_now <= t1
            for o in objs:
                o.hide_render = not show
        kind8, power8 = st.get("fx8", ("", 0))
        for tint in tints8.get(name, ()):
            tint.inputs[2].default_value = (1, .13, .12, 1) if kind8 == "blush" else (.92, .9, .83, 1)
            tint.inputs[0].default_value = power8 * (.21 if kind8 == "blush" else .28)
        if name in drops8:
            drop = drops8[name]
            drop.hide_render = not vis or not power8
            drop.location = (.51, .48, .19-.24*power8)
            drop.scale = (.072*power8, .072*power8, .14*power8)
        if name in HOLES:
            root, objs = HOLES[name]
            depth = -st["loc"][2]
            show = vis and depth > 0.08
            for o in objs:
                o.hide_render = not show
            if show:
                rad = 1.35 + 0.25 * min(1.0, depth / 2.0) + 0.25 * st.get("girth", 0.0)
                root.location = (st["loc"][0], st["loc"][1], HOLE_Z.get((name, scn.frame_current), 0.0))
                root.scale = (rad, rad, 1.0)
        if name in BUGS:
            _bug_update(name, st, vis, t_now)
        if name in BELLY:
            g = st.get("girth", 0.0)
            BELLY[name].hide_render = (not vis) or g < 0.03
            BELLY[name].scale = (1.0 + 0.22 * g, 1.0 + 1.25 * g, 0.92 - 0.05 * g)   # x wide, y = belly out
        fn = st.get("face")
        variants = head_variants.get(name) or {}
        if st.get("texture"):
            active = None
        elif fn and fn != "neutral":
            active = variants.get(fn)  # explicit expression wins, even mid-blink
        elif st.get("blink"):
            active = variants.get("blink") if name in _own_blink else None
        else:
            active = None  # neutral: own identity face
        for _expr, _ob in variants.items():
            _ob.hide_render = (not vis) or _ob is not active
        # Whole-head swap transition: 3-frame ease of position/scale/
        # accessories, visibility switches instantly so exactly one head
        # (identity XOR expression) renders at every frame.
        _trans = _head_trans.setdefault(name, {"active": None, "since": -99, "from": None})
        if _trans["active"] is not active:
            _trans["from"] = _trans["active"]
            _trans["active"] = active
            _trans["since"] = scn.frame_current
        _blend = min(1.0, max(0.0, (scn.frame_current - _trans["since"]) / 2.0))
        rbx_import.apply_expression_head(
            rigs[name], active, visible=vis, blend=_blend,
            return_variant=_trans["from"] if active is None else None)
        if name in face_nodes and active is None:
            node, orig = face_nodes[name]
            if st.get("texture"):
                node.image = textures[st["texture"]]
            elif rigs[name].get("dynamic_head"):
                # identity texture path: auto-blink variant, or faces_dynamic
                # fallback if a global expression head was missing. Neutral
                # keeps the original identity texture untouched.
                want = "blink" if st.get("blink") else (fn if fn and fn != "neutral" else None)
                node.image = dynamic_face_image(name, want) or orig
            elif st.get("blink") and face_image("blink"):
                node.image = face_image("blink")
            else:
                node.image = (face_image(fn) if fn else None) or orig   # None = the avatar's own face
        strength = data.get("performance", {}).get("hair", {}).get(name, 0)
        if city and data["actors"][name].startswith("resident_"):
            strength = max(strength,.18)
        if strength:
            old = frames[max(0,i-2)]["actors"].get(name,st)
            for ob in rigs[name].get("head_accessories",[]):
                if ob.get("head_accessory_kind")=="hair":
                    if "_rest_pitch" not in ob:
                        ob["_rest_pitch"] = ob.rotation_euler.x
                    diff = old["joints"]["Head"][0]-st["joints"]["Head"][0]
                    if data["performance"].get("v3") and i>=2:
                        mid=frames[i-1]["actors"].get(name,st)
                        accel=(st["loc"][2]-2*mid["loc"][2]+old["loc"][2])*data["fps"]**2
                        diff+=max(-.04,min(.04,.001*accel))
                    gust=fr.get("weather110",{}).get("wind",0)*(.055+.021*math.sin(fr["t"]*9))
                    ob.rotation_euler.x = ob["_rest_pitch"]+max(-.045,min(.045,strength*diff))+gust
        # prop follow-through: held/worn lag behind body motion (pendulum settle)
        prev = frames[max(0, i - 2)]["actors"].get(name, st)
        vx = (st["loc"][0] - prev["loc"][0]) * data["fps"] / 2.0
        vy = (st["loc"][1] - prev["loc"][1]) * data["fps"] / 2.0
        lag = max(-0.35, min(0.35, -0.04 * (vx + vy)))
        for objs, _t0, _t1 in HELD.get(name, []) + WORN.get(name, []):
            if objs:
                base = objs[0].get("_base_rot")
                if base is None:
                    base = tuple(objs[0].rotation_euler)
                    objs[0]["_base_rot"] = base
                objs[0].rotation_euler = (base[0] + lag, base[1], base[2] + lag * 0.5)
    if stage_update: stage_update(fr)
    bsets.update_effects(scn.frame_current, data, fr)
    bsets.update_cutaways(fr["cam"]["pos"], fr["cam"].get("target"))
    bsets.apply_shot_hides(fr.get("cut", 0), (scn.frame_current - 1) / data["fps"])   # per shot, never mid-shot


bsets.build_effects(data)
bsets.precompute_shot_hides(frames, data["fps"])
HOLE_Z = {}                         # (actor, frame) -> floor height under that actor's hole
for _fi, _fr in enumerate(frames):
    for _n in HOLES:
        _st = _fr["actors"].get(_n)
        if _st and _st["loc"][2] < -0.08:
            HOLE_Z[(_n, _fi + 1)] = _ground_z(_st["loc"][0], _st["loc"][1])
bpy.app.handlers.frame_change_pre.append(_apply_frame)

# linear interpolation between the per-frame keys (motion blur samples between frames)
for ob in list(bpy.data.objects) + [cam.data]:
    ad = getattr(ob, "animation_data", None)
    if ad and ad.action:
        try:
            for fc in ad.action.fcurves:
                if fc.data_path == "hide_render":
                    continue
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
        except AttributeError:  # Blender 5 layered actions
            for layer in ad.action.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        for fc in bag.fcurves:
                            if fc.data_path == "hide_render":
                                for kp in fc.keyframe_points:
                                    kp.interpolation = "CONSTANT"
                                continue
                            for kp in fc.keyframe_points:
                                kp.interpolation = "LINEAR"

os.makedirs(outdir, exist_ok=True)
scene.render.filepath = os.path.join(outdir, "")
scene.render.use_file_extension = True
if "--cycles80" in argv:
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=SAMPLES
    scene.cycles.use_denoising=False
print("LOOK", LOOK["name"], "quality", QUALITY, "dof", "auto" if DOF == 0 else DOF)
stats = {}
if "--detail55" in argv:
    import detail55
    stats = detail55.apply(frames, RES[1], final)
visible_meshes = [ob for ob in scene.objects if ob.type=="MESH" and not ob.hide_render]
stats.update(meshes=len(visible_meshes), vertices=sum(len(ob.data.vertices) for ob in visible_meshes),
             materials=len(bpy.data.materials), lights=sum(ob.type=="LIGHT" for ob in scene.objects))
if visual:
    stats["v220"]=visual
with open(os.path.join(outdir, "detail55.json"),"w") as f:
    json.dump(stats, f)
if "--recover55" in argv:
    scene.render.use_overwrite = False
if "--indices55" in argv:
    for index in sorted(set(map(int, opt("--indices55", "").split(",")))):
        if not 1 <= index <= len(frames):
            raise ValueError("Frame outside the baked segment")
        scene.frame_start = scene.frame_end = index
        bpy.ops.render.render(animation=True)
else:
    bpy.ops.render.render(animation=True)
print("RENDERED", scene.frame_start, scene.frame_end, "->", outdir)
