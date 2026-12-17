"""Labelled sheet: Noir/Polly/Rex x expressions, all same head-mesh swap.

    python tools/all_head_swap_sheet.py
Output: bounce/out/thumbs/all_head_swap.jpg
Neutral keeps identity face; non-neutral uses global heads_dynamic for all.
"""
import importlib.util
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location(
    "thumb", os.path.join(ROOT, "bounce", "tools", "thumb.py"))
thumb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(thumb)

CHARS = ["noir", "polly", "rex"]
EXPRS = ["neutral", "sad", "happy", "angry", "blushing", "blink"]


def main():
    specs = {f"{c}_{e}": dict(avatar=c, pose="rest", face=e)
             for c in CHARS for e in EXPRS}
    chars, order = thumb.bake(specs)
    thumb.run_blender(dict(mode="render", chars=chars, joint_order=order,
                           out=thumb.OUT, res=700, samples=32, engine="eevee"))
    cell, label_h = 460, 46
    cols, rows = len(EXPRS), len(CHARS)
    sheet = Image.new("RGB", (cols * cell, rows * (cell + label_h)), (204, 204, 204))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    for path in ("C:/Windows/Fonts/arialbd.ttf", "DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            font = ImageFont.truetype(path, 30)
            break
        except OSError:
            continue
    for r, c in enumerate(CHARS):
        for i, expr in enumerate(EXPRS):
            img = Image.open(os.path.join(thumb.OUT, f"{c}_{expr}_close.png")).convert("RGBA")
            bg = Image.new("RGBA", img.size, (204, 204, 204, 255))
            bg.alpha_composite(img)
            bg = bg.convert("RGB").resize((cell, cell))
            x, y = i * cell, r * (cell + label_h)
            sheet.paste(bg, (x, y))
            draw.rectangle([x, y + cell, x + cell, y + cell + label_h], fill=(30, 30, 30))
            draw.text((x + cell // 2, y + cell + label_h // 2), f"{c} {expr}",
                      fill=(255, 255, 255), font=font, anchor="mm")
    out = os.path.join(thumb.OUT, "all_head_swap.jpg")
    sheet.save(out, quality=90)
    print("sheet ->", out)


if __name__ == "__main__":
    main()
