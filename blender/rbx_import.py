"""Blender side: build a posable R6 avatar from assets/avatars/<name>/avatar.json.

Roblox space (x right, y up, -z forward, studs) -> Blender (x, -z, y). 1 stud = 1 unit.
The avatar faces Blender +Y.

Returned rig: dict with 'root' (empty at the feet) and 'joints' {part name: empty}.
Rotate a joint empty to pose that limb (R6 parts are rigid, exactly like in Roblox).
"""
import json
import math
import os
import re

import bpy
from mathutils import Vector


def conv(p):
    return Vector((p[0], -p[2], p[1]))


def lin(c):
    """sRGB 0..1 -> linear, for colours typed in as hex."""
    return tuple(((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c[:3])


def _image(path):
    img = bpy.data.images.load(path, check_existing=True)
    return img


def _principled(name, roughness=0.6):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = roughness
    return mat, nt, bsdf


def _tex_node(nt, path, interpolation="Linear"):
    node = nt.nodes.new("ShaderNodeTexImage")
    node.image = _image(path)
    node.interpolation = interpolation
    node.extension = "EXTEND"
    return node


def body_material(name, tex_path, skin=None):
    mat, nt, bsdf = _principled(name, 0.62)
    tex = _tex_node(nt, tex_path)
    color = tex.outputs["Color"]
    if skin and skin[0].lower()!=skin[1].lower():
        # Replace only exposed skin texels on a shared R6 atlas.
        def rgb(h):
            return (*lin([v/255 for v in bytes.fromhex(h.lstrip("#"))]),1)
        distance = nt.nodes.new("ShaderNodeVectorMath")
        distance.operation = "DISTANCE"
        nt.links.new(color,distance.inputs[0])
        distance.inputs[1].default_value = rgb(skin[0])[:3]
        mask = nt.nodes.new("ShaderNodeMath")
        mask.operation = "LESS_THAN"
        mask.inputs[1].default_value = .014
        nt.links.new(distance.outputs["Value"],mask.inputs[0])
        replace = nt.nodes.new("ShaderNodeMixRGB")
        nt.links.new(mask.outputs[0],replace.inputs[0])
        nt.links.new(color,replace.inputs[1])
        replace.inputs[2].default_value = rgb(skin[1])
        color = replace.outputs[0]
    nt.links.new(color, bsdf.inputs["Base Color"])
    return mat


def head_material(name, face_path, color):
    """Skin colour with the face decal alpha-blended on top (how Roblox draws faces)."""
    mat, nt, bsdf = _principled(name, 0.62)
    color = lin(color)
    tex = _tex_node(nt, face_path, "Cubic")
    tex.extension = "CLIP"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    # Mix node (RGBA mode): inputs 0=Factor, 6=A colour, 7=B colour; outputs 2=colour result
    mix.inputs[6].default_value = (color[0], color[1], color[2], 1)
    nt.links.new(tex.outputs["Alpha"], mix.inputs[0])
    nt.links.new(tex.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    return mat


def accessory_material(name, tex_path, tint):
    mat, nt, bsdf = _principled(name, 0.7)
    tint = lin(tint)
    if tex_path:
        tex = _tex_node(nt, tex_path)
        if tuple(round(t, 3) for t in tint) != (1, 1, 1):
            mul = nt.nodes.new("ShaderNodeMix")
            mul.data_type = "RGBA"
            mul.blend_type = "MULTIPLY"
            mul.inputs[0].default_value = 1
            mul.inputs[7].default_value = (tint[0], tint[1], tint[2], 1)
            nt.links.new(tex.outputs["Color"], mul.inputs[6])
            nt.links.new(mul.outputs[2], bsdf.inputs["Base Color"])
        else:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (tint[0], tint[1], tint[2], 1)
    return mat


def make_mesh(name, g, material, collection):
    me = bpy.data.meshes.new(name)
    me.from_pydata([conv(v) for v in g["verts"]], [], g["faces"])
    uv = me.uv_layers.new(name="UVMap")
    uvs = g["uvs"]
    for loop in me.loops:
        u, v = uvs[loop.vertex_index]
        uv.data[loop.index].uv = (u, 1.0 - v)
    for p in me.polygons:
        p.use_smooth = True
    me.validate()
    me.update()
    if len(me.vertices) == len(g["normals"]):
        try:
            me.normals_split_custom_set_from_vertices([conv(n).normalized() for n in g["normals"]])
        except Exception as e:  # keep going with auto normals
            print("custom normals skipped for", name, e)
    me.materials.append(material)
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)
    return ob


def slender_c_arm(side):
    """Procedural slender arm + C-shaped grip hand (original geometry, not a bundle mesh).

    Roblox part-local space, same bounds as the R6 arm block (x/z within +-0.5,
    y -1..1) so the shoulder joint, animation channels and held-prop grips are
    unchanged. side: -1 left, +1 right; the C opening faces the body centre.
    UVs sample the arm strip of the body atlas along its length, so the shirt
    sleeve paints the upper arm and skin paints the forearm/hand as usual.
    """
    verts, normals, uvs, faces = [], [], [], []

    def add(v, n, uv):
        verts.append(v)
        normals.append(n)
        uvs.append(uv)
        return len(verts) - 1

    # tapered, slightly elliptical tube: (y, radius_x, radius_z) shoulder -> wrist,
    # with a gentle elbow narrowing around y=0.05
    rings = [(1.0, 0.16, 0.15), (0.92, 0.30, 0.27), (0.62, 0.29, 0.26),
             (0.28, 0.255, 0.235), (0.05, 0.235, 0.215), (-0.30, 0.225, 0.205),
             (-0.58, 0.205, 0.19), (-0.72, 0.185, 0.17)]
    seg = 14
    ring_idx = []
    for y, rx, rz in rings:
        row = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            ca, sa = math.cos(a), math.sin(a)
            # u along arm length in the atlas arm strip, v around the arm
            u = 0.424 + 0.121 * (y + 1.0) / 2.0
            v = 0.379 + 0.117 * (i / seg)
            row.append(add((rx * ca, y, rz * sa), (ca, 0.12, sa), (u, v)))
        ring_idx.append(row)
    for r in range(len(rings) - 1):
        for i in range(seg):
            j = (i + 1) % seg
            faces.append([ring_idx[r][i], ring_idx[r + 1][i], ring_idx[r + 1][j], ring_idx[r][j]])
    # shoulder cap
    top = add((0, 1.04, 0), (0, 1, 0), (0.545, 0.44))
    for i in range(seg):
        faces.append([top, ring_idx[0][(i + 1) % seg], ring_idx[0][i]])
    # wrist cap (mostly hidden inside the C hand)
    bot = add((0, -0.74, 0), (0, -1, 0), (0.43, 0.44))
    for i in range(seg):
        faces.append([bot, ring_idx[-1][i], ring_idx[-1][(i + 1) % seg]])

    # C hand: torus arc in the x/y plane, gap facing the body centre (-side x),
    # skin UV patch from the atlas hand region
    cy, big_r, tube = -0.88, 0.185, 0.072
    gap = math.radians(52)                       # half-angle of the opening
    centre_a = math.pi if side > 0 else 0.0      # opening direction: toward torso
    steps, tube_seg = 16, 8
    rows = []
    for s in range(steps + 1):
        a = centre_a + gap + (2 * math.pi - 2 * gap) * s / steps
        cx, cyy = big_r * math.cos(a), cy + big_r * math.sin(a)
        row = []
        for t in range(tube_seg):
            b = 2 * math.pi * t / tube_seg
            # tube circle: radial in x/y plane + z thickness
            nx, ny, nz = math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)
            row.append(add((cx + tube * nx, cyy + tube * ny, tube * nz),
                           (nx, ny, nz), (0.84, 0.70)))
        rows.append(row)
    for s in range(steps):
        for t in range(tube_seg):
            u2 = (t + 1) % tube_seg
            faces.append([rows[s][t], rows[s + 1][t], rows[s + 1][u2], rows[s][u2]])
    for end in (rows[0], rows[-1]):              # cap the two cut ends of the C
        cx = sum(verts[i][0] for i in end) / tube_seg
        cyy = sum(verts[i][1] for i in end) / tube_seg
        c = add((cx, cyy, 0), (0, -1, 0), (0.84, 0.70))
        for t in range(tube_seg):
            faces.append([c, end[t], end[(t + 1) % tube_seg]])
    return dict(verts=verts, normals=normals, uvs=uvs, faces=faces)


def _empty(name, collection, size=0.3):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = size
    collection.objects.link(e)
    return e


def import_avatar(avatar_dir, name=None, body_dir=None, skin=None):
    data = json.load(open(os.path.join(avatar_dir, "avatar.json")))
    name = name or data["name"]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)

    root = _empty(name + "_root", col, 1.0)          # at the feet
    parts, joints = {}, {}
    body_mats = {}

    def body_mat_for(tex):
        if tex not in body_mats:          # R6: one atlas (body.png); R15: one texture per limb (limb_*.png)
            body_mats[tex] = body_material("%s_%s" % (name, tex[:-4]), os.path.join(body_dir or avatar_dir, tex), skin)
        return body_mats[tex]

    # Torso first, then everything hanging off it
    order = sorted(data["parts"], key=lambda k: data["parts"][k]["parent"] is not None)
    for pname in order:
        p = data["parts"][pname]
        if p["texture"] == "body.png" or p["texture"].startswith("limb_"):
            mat = body_mat_for(p["texture"])
        else:
            mat = head_material(name + "_head", os.path.join(avatar_dir, p["texture"]), p["color"])
        joint = _empty("%s_%s_joint" % (name, pname), col)
        geo = p
        if data.get("arm_style") == "slender_c" and pname in ("Left Arm", "Right Arm"):
            geo = slender_c_arm(-1 if pname == "Left Arm" else 1)
        ob = make_mesh("%s_%s" % (name, pname), geo, mat, col)
        if p["parent"] is None:
            joint.parent = root
            joint.location = conv(p["center"]) + Vector((0, 0, 3.0))   # torso centre is 3 studs above the feet
            ob.parent = joint
        else:
            joint.parent = parts[p["parent"]]
            joint.location = conv(p["pivot"])
            ob.parent = joint
            ob.location = conv(p["center"]) - conv(p["pivot"])
        parts[pname], joints[pname] = ob, joint

    accessories = []
    for a in data["accessories"]:
        tex = os.path.join(avatar_dir, a["texture"]) if a["texture"] else None
        mat = accessory_material("%s_acc_%s" % (name, a["id"]), tex, a["tint"])
        ob = make_mesh("%s_%s" % (name, a["name"]), a, mat, col)
        ob.parent = parts[a["part"]]
        if a["part"] == "Head":
            # Classify head accessories for the whole-head swap: conflicting
            # face items hide during expressions; hair/cap/glasses stay at
            # their neutral fit (expression head = identity head bounds).
            ymax = max(v[1] for v in a["verts"]) if a.get("verts") else 1.0
            aname = (a.get("name") or "").lower()
            if re.search(r"mustache|moustache|stache|beard", aname):
                kind = "moustache"     # identity feature: KEEP during expressions (Azhar 2026-12-17)
            elif re.search(r"glasses|eyeglasses|spectacles", aname):
                kind = "glasses"       # keep at neutral fit
            elif ymax < 0.35:
                kind = "face"
            else:
                kind = "hair"
            ob["head_accessory_kind"] = kind
            accessories.append(ob)

    return dict(root=root, joints=joints, parts=parts, collection=col, height=data.get("height", 1.0),
                type=data.get("rig", "R6"), root_part=data.get("root_part", "Torso"), data=data,
                avatar_dir=avatar_dir, dynamic_head=bool(data.get("dynamic_head")),
                face_variants=data.get("face_variants") or {}, head_accessories=accessories)


def make_head_variant(rig, name, expr, heads_root):
    """Dynamic-head expression mesh parented like the classic Head part.

    Returns the variant object, or None when no cache exists for expr.
    Accessories stay parented to the original Head part, so cap/hair/glasses
    remain attached while the variant mesh shows.
    """
    path = os.path.join(heads_root, expr, "head.json")
    if not os.path.exists(path):
        return None
    g = json.load(open(path))
    tex = os.path.join(heads_root, expr, g.get("meta", {}).get("texture", "head.png"))
    mat = head_material("%s_head_%s" % (name, expr), tex, (0.9098, 0.7255, 0.5843))
    ob = make_mesh("%s_Head_%s" % (name, expr), g, mat, rig["collection"])
    head = rig["parts"]["Head"]
    # Expression meshes are already normalised to the identity head bounds
    # (x/z +-0.599, y +-0.601 in Roblox space).  They must sit at exactly the
    # identity head position/scale: no raise, no grow.  Raising them (the old
    # 0.18-0.28 stud offsets + 1.12x height) pushed the head through hair,
    # caps and glasses fitted to the neutral head.  Features sit wherever the
    # Marketplace head puts them inside those bounds; hair/hat/glasses keep
    # their neutral fit.
    ob.parent = head.parent
    ob.location = head.location
    ob.rotation_euler = head.rotation_euler
    ob.scale = head.scale
    ob["accessory_offset_z"] = 0.0
    ob["target_location"] = tuple(ob.location)
    ob["target_scale"] = tuple(ob.scale)
    ob["identity_location"] = tuple(head.location)
    ob["identity_scale"] = tuple(head.scale)
    ob.hide_render = True
    return ob


def set_head_accessory_offset(rig, active_variant, blend=1.0):
    """Keep cap/hair/glasses at their neutral fit.

    The expression head occupies exactly the identity head bounds, so
    accessories need no lift and no grow; this only restores base values in
    case an older bake moved them.
    """
    for ob in rig.get("head_accessories", []):
        base = ob.get("_base_location_z")
        if base is None:
            base = ob.location.z
            ob["_base_location_z"] = base
            ob["_base_scale"] = tuple(ob.scale)
        ob.location.z = base
        ob.scale = tuple(ob["_base_scale"])


def apply_expression_head(rig, active_variant, visible=True, blend=1.0, return_variant=None):
    """Whole-head swap, single head at every frame.

    Active: identity Head mesh hidden, only expression head shows;
    hair/cap/glasses AND moustache/beard stay aligned at neutral fit
    (expression head = identity bounds, so moustache sits above the
    expression mouth as it does above the identity mouth).  Neutral restores
    identity head + accessories.  blend 0..1 eases position/scale/accessory
    offset between identity and expression alignment over transition frames
    (return_variant is the outgoing expression when easing back to neutral);
    visibility itself is never blended, so no double head/face can appear.
    """
    blend = max(0.0, min(1.0, float(blend)))
    ease = blend * blend * (3.0 - 2.0 * blend)
    rig["expression_active"] = active_variant if visible else None
    head = rig["parts"].get("Head")
    if head is not None:
        if "_identity_location" not in rig:
            rig["_identity_location"] = tuple(head.location)
            rig["_identity_scale"] = tuple(head.scale)
        head.hide_render = (not visible) or active_variant is not None
        if active_variant is None and return_variant is not None and blend < 1.0:
            tloc = return_variant.get("target_location") or rig["_identity_location"]
            tscale = return_variant.get("target_scale") or rig["_identity_scale"]
            k = 1.0 - ease
            head.location = tuple(rig["_identity_location"][i] + (tloc[i]-rig["_identity_location"][i])*k for i in range(3))
            head.scale = tuple(rig["_identity_scale"][i] + (tscale[i]-rig["_identity_scale"][i])*k for i in range(3))
        elif active_variant is None:
            head.location = rig["_identity_location"]
            head.scale = rig["_identity_scale"]
    if active_variant is not None:
        iloc = active_variant.get("identity_location") or (head.location if head else (0,0,0))
        iscale = active_variant.get("identity_scale") or (head.scale if head else (1,1,1))
        tloc = active_variant.get("target_location") or tuple(active_variant.location)
        tscale = active_variant.get("target_scale") or tuple(active_variant.scale)
        active_variant.location = tuple(iloc[i] + (tloc[i]-iloc[i])*ease for i in range(3))
        active_variant.scale = tuple(iscale[i] + (tscale[i]-iscale[i])*ease for i in range(3))
    for ob in rig.get("head_accessories", []):
        # moustache/beard is part of the character identity: never hidden
        # by an expression swap, only by overall character visibility.
        ob.hide_render = not visible
    offset_variant = active_variant or return_variant
    offset_blend = ease if active_variant is not None else (1.0-ease if return_variant is not None else 0.0)
    set_head_accessory_offset(rig, offset_variant if visible else None, blend=offset_blend)
