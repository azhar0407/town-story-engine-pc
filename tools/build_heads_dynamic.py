"""Build assets/generated/heads_dynamic/<expr>/ from Marketplace Dynamic Heads.

Mapping: most-favorited Heads (see assets/generated/FACES-HEADS.md), with
angry/pain/sleep replaced by more readable heads. Downloads go through
rbx.fetch (PC Roblox key, cache); nothing is purchased.
Each expression: head.json (mesh scaled to classic head bounds, smooth
normals) + head.png (texture composited opaque over cast skin #e8b995).
"""
import io
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from rbx import fetch, rbxm  # noqa: E402
from rbx.mesh import parse_mesh  # noqa: E402
from PIL import Image  # noqa: E402

SKIN = (232, 185, 149)
BOUNDS = (1.198, 1.202, 1.198)  # classic head x/y/z size in studs

# expr: (bundle, name, creator, price_robux, favorites)
HEADS = {
    "angry": (896296, "Upset Angry Rage Scene Face (Recolorable)", "Lastinker", 75, None, 83410194431579),
    "blank": (1952, "Faceless", "infchris", 75, 422717, 14488197116),
    "blink": (86776987494795, "Chibi Retro Wink Brown", "BAERI", 75, 69881, 81204300127865),
    "blushing": (91081, "Animated Cute Blush Face", "Bad_B0y", 75, 199633, 15170581959),
    "cry": (63075, "Animated Crying Chibi", "Bad_B0y", 75, 91921, 15058250148),
    "dizzy": (154227598351945, "Cute Dizziness Overwhelmed face", "Heisei trinkets", 75, 101419, 117425434989345),
    "evil": (1601912, "Evil Smirk", "VireDero", 75, 112600, 76488426374983),
    "furious": (195694403218853, "hmph! angry chibi face", "2 3", 75, 52797, 96840984375330),
    "grin": (231497873499598, "low quality small grin", "cxffee.", 75, 97227, 95289478498426),
    "happy": (93808226926689, "Super Super Happy Face Cheeks", "pettbles", 75, 161225, 108490595091797),
    "joy": (1187295, "Silly Smile", "VireDero", 75, 310658, 71993263971199),
    "love": (140759176994370, "Starstruck Face", "Unico!", 75, 67980, 102154183883771),
    "neutral": (949, "Man Face", "Roblox", 0, 361855, 10725826963),
    "pain": (390542, "Yikes..", "Tsuwukiz", 75, None, 18152200025),
    "sad": (14686035203029, "Crying Face", "BeigeDwarfBunny", 75, 76932, 71739668538226),
    "scream": (622700, "Surprised Scene Fang Face", "asteriiez", 75, 92685, 82835374320413),
    "shock": (54837545001237, "Suprised Face (Cheeks)", "Unico!", 75, 197660, 123650325173624),
    "sleep": (13407275988460, "Sleek Tired Girl (Lowered,Black,v2)", "42ider", 75, None, 132319662435395),
    "smug": (132921897850212, "Animated Kawaii Chibi Smug Face- Heart", "BenereV2", 75, 126776, 108052524034650),
    "sob": (243457683095487, "Crying Chibi Face (Recolorable)", "Angeltician", 75, 64006, 77871524155478),
    "sus": (934798, "Suspicious Eyes Girl Face", "Vickytoriaah_Faces", 75, 70496, 79220249782188),
    "talk": (966, "Squiggle Mouth", "Roblox", 250, 86381, 11308682721),
    "teary": (2595596911974, "white kawaii puppy doll pleading kitty eyes moe", "BLUSH!NG", 75, 57744, 107785492937628),
    "terror": (167466115097729, "neutral scared moe cutie anime face", "fading", 75, 50292, 127361963848048),
    "worried": (248730735947902, "Whimsy Mochi doll Worry Pout swirls face", "Heisei trinkets", 75, 181329, 82678537255908),
}




def smooth_normals(verts, faces):
    acc = [[0.0, 0.0, 0.0] for _ in verts]
    for a, b, c in faces:
        pa, pb, pc = verts[a], verts[b], verts[c]
        u = [pb[i] - pa[i] for i in range(3)]
        v = [pc[i] - pa[i] for i in range(3)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        for idx in (a, b, c):
            for i in range(3):
                acc[idx][i] += n[i]
    out = []
    for n in acc:
        ln = math.sqrt(sum(x * x for x in n)) or 1.0
        out.append([round(x / ln, 5) for x in n])
    return out


def composite(data):
    img = Image.open(io.BytesIO(data)).convert("RGBA")
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a == 255:
                continue
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            sat = max(r, g, b) - min(r, g, b)
            if 30 < a < 220 and lum < 80 and sat < 60:
                px[x, y] = SKIN + (255,)  # dark semi-transparent aura -> skin
            else:
                t = a / 255.0
                px[x, y] = tuple(round(c * t + s * (1 - t)) for c, s in zip((r, g, b), SKIN)) + (255,)
    return img


def build(expr, bundle, name, creator, price, fav, asset, out_root):
    root = rbxm.load(fetch.fetch(asset))[0]
    mesh_id = fetch.asset_id(root.props["MeshId"])
    tex_id = fetch.asset_id(root.props.get("TextureId") or root.props.get("TextureID"))
    m = parse_mesh(fetch.fetch(mesh_id))
    verts = [list(v) for v in m["verts"]]
    lo = [min(v[i] for v in verts) for i in range(3)]
    hi = [max(v[i] for v in verts) for i in range(3)]
    for v in verts:
        for i in range(3):
            span = (hi[i] - lo[i]) or 1.0
            v[i] = round(((v[i] - lo[i]) / span - 0.5) * BOUNDS[i], 5)
    faces = [list(f) for f in m["faces"]]
    out = os.path.join(out_root, expr)
    os.makedirs(out, exist_ok=True)
    meta = dict(expr=expr, bundle=bundle, name=name, creator=creator, price_robux=price,
                favorites=fav, head_asset=asset, mesh_id=mesh_id, texture_id=tex_id,
                verts=len(verts), faces=len(faces), texture="head.png")
    with open(os.path.join(out, "head.json"), "w") as f:
        json.dump(dict(meta=meta, verts=verts, normals=smooth_normals(verts, faces),
                       uvs=[[round(u, 5), round(v, 5)] for u, v in m["uvs"]], faces=faces), f)
    if tex_id:
        composite(fetch.fetch(tex_id)).save(os.path.join(out, "head.png"))
    else:
        Image.new("RGBA", (64, 64), SKIN + (255,)).save(os.path.join(out, "head.png"))
    print(expr, name, len(verts), "verts", len(faces), "faces")
    return meta


def main():
    out_root = os.path.join(ROOT, "assets", "generated", "heads_dynamic")
    only = sys.argv[1:] or list(HEADS)
    metas = []
    for expr in only:
        metas.append(build(expr, *HEADS[expr], out_root))
    all_metas = []
    for expr in HEADS:
        hp = os.path.join(out_root, expr, "head.json")
        if os.path.exists(hp):
            all_metas.append(json.load(open(hp))["meta"])
    with open(os.path.join(out_root, "mapping.json"), "w") as f:
        json.dump(all_metas, f, indent=1)
    print("built", len(metas), "heads ->", out_root)


if __name__ == "__main__":
    main()
