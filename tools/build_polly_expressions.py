"""Build Polly-specific Dynamic Head expression variants.

Azhar chose these five Marketplace Heads for Polly. They are installed under
assets/avatars_classic/polly/heads_dynamic/<expr>/ so Polly keeps her
princess identity head for neutral/other expressions, while sad/happy/grin/
blink/blushing swap to these head meshes. Downloads use rbx.fetch (the PC
Roblox key and cache); nothing is purchased.
"""
import importlib.util
import json
import os
import shutil
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

spec = importlib.util.spec_from_file_location(
    "build_heads_dynamic", os.path.join(ROOT, "tools", "build_heads_dynamic.py"))
heads = importlib.util.module_from_spec(spec)
spec.loader.exec_module(heads)

# expr: (bundle, name, creator, price_robux, favorites, dynamic-head asset)
POLLY_HEADS = {
    "sad": (243457683095487, "Crying Chibi Face (Recolorable)", "Angeltician",
            75, 64006, 77871524155478),
    "happy": (777802, "Happy Chibi Cute Blush Makeup Face (Customizable)",
              "vhaega", 75, 24095, 89143424107569),
    "grin": (128757268754487, "moe cute doll face grin kawaii wide eyes",
             ": inzei :", 80, None, 74937841255226),
    "blink": (76000891758198, "(Animated) Happy Cute Girl Blink Face",
              '"Gothyc!"', 75, None, 124895683637882),
    "blushing": (69082405915364, "Animated Makeup Blush Face (Brown)",
                 "pond_ugc", 75, None, 117375358961572),
}


def main():
    polly = os.path.join(ROOT, "assets", "avatars_classic", "polly")
    out_root = os.path.join(polly, "heads_dynamic")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = os.path.join(ROOT, "backup-polly-expressions-" + stamp)
    os.makedirs(backup, exist_ok=True)
    # Back up the previous texture variants for these expressions and any
    # previous Polly head variants before replacing them.
    old_faces = os.path.join(polly, "faces_dynamic")
    for expr in POLLY_HEADS:
        src = os.path.join(old_faces, expr + ".png")
        if os.path.exists(src):
            dst = os.path.join(backup, "faces_dynamic")
            os.makedirs(dst, exist_ok=True)
            shutil.copy2(src, os.path.join(dst, expr + ".png"))
    if os.path.isdir(out_root):
        shutil.copytree(out_root, os.path.join(backup, "heads_dynamic"))
    print("backup ->", backup)

    metas = []
    for expr, values in POLLY_HEADS.items():
        meta = heads.build(expr, *values, out_root)
        # Chibi features sit low in these heads; raise the variant a touch so
        # the chin/mouth clears Polly's torso. Cap/hair stay on the Head part.
        meta["offset_z"] = 0.12
        hp = os.path.join(out_root, expr, "head.json")
        data = json.load(open(hp))
        data["meta"] = meta
        with open(hp, "w") as f:
            json.dump(data, f)
        metas.append(meta)
    with open(os.path.join(out_root, "mapping.json"), "w") as f:
        json.dump(metas, f, indent=1)

    lines = [
        "# Polly expression heads (Azhar's Marketplace choices)",
        "",
        "Installed as per-avatar Dynamic Head mesh variants in",
        "`assets/avatars_classic/polly/heads_dynamic/<expr>/`. Polly keeps her",
        "princess identity head for neutral and all other expressions.",
        "Textures are composited opaque over cast skin #e8b995; cap/hair stay",
        "parented to the Head part. Rebuild: `python tools/build_polly_expressions.py`",
        "(PC Roblox key; no purchases).",
        "",
        "| expr | bundle | name | creator | price R$ | favorites | head asset |",
        "|---|---|---|---|---|---|---|",
    ]
    for m in metas:
        fav = m["favorites"] if m["favorites"] is not None else "-"
        lines.append("| {expr} | {bundle} | {name} | {creator} | {price_robux} | {fav} | {head_asset} |".format(fav=fav, **m))
    lines += [
        "",
        "Limitations: UGC heads are not purchased (buy officially for channel",
        "rights); mood/FACS animation is not used, each expression is the static",
        "head mesh; skin tone is baked #e8b995.",
        "",
    ]
    with open(os.path.join(polly, "EXPRESSIONS.md"), "w") as f:
        f.write("\n".join(lines))
    print("built", len(metas), "Polly expression heads ->", out_root)


if __name__ == "__main__":
    main()
