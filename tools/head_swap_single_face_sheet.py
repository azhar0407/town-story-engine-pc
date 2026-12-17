"""All-cast expression alignment sheet: close-up + full body per cell."""
import importlib.util
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location(
    "thumb", os.path.join(ROOT, "bounce", "tools", "thumb.py"))
thumb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(thumb)

CHARS = ["noir", "polly", "rex", "finn", "zoe", "miss_hart",
         "principal_cole", "mom", "grandma_rose", "mayor_grant"]
EXPRS = ["neutral", "sad", "happy", "angry", "blushing", "blink"]


def main():
    import sys
    compose_only="--compose-only" in sys.argv
    specs = {f"{c}_{e}": dict(avatar=c, pose="rest", face=e)
             for c in CHARS for e in EXPRS}
    if not compose_only:
        chars, order = thumb.bake(specs)
        thumb.run_blender(dict(mode="render", chars=chars, joint_order=order,
                               out=thumb.OUT, res=520, samples=16, engine="eevee"))
    cw, ch, label_h = 430, 340, 34
    sheet = Image.new("RGB", (len(EXPRS) * cw, len(CHARS) * (ch + label_h)),
                      (204, 204, 204))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    for path in ("C:/Windows/Fonts/arialbd.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            font = ImageFont.truetype(path, 21)
            break
        except OSError:
            continue
    for r, c in enumerate(CHARS):
        for i, expr in enumerate(EXPRS):
            x, y = i * cw, r * (ch + label_h)
            # close-up left (head/shoulders crop), full body right
            close = Image.open(os.path.join(thumb.OUT, f"{c}_{expr}_close.png")).convert("RGBA")
            bg = Image.new("RGBA", close.size, (204, 204, 204, 255))
            bg.alpha_composite(close)
            crop = bg.convert("RGB").crop((int(close.width * .22), 0,
                                            int(close.width * .78), int(close.height * .58)))
            crop.thumbnail((270, ch)); sheet.paste(crop, (x + (270-crop.width)//2, y + (ch-crop.height)//2))
            full = Image.open(os.path.join(thumb.OUT, f"{c}_{expr}_full.png")).convert("RGBA")
            bg2 = Image.new("RGBA", full.size, (204, 204, 204, 255))
            bg2.alpha_composite(full)
            full_img=bg2.convert("RGB"); full_img.thumbnail((150,ch)); sheet.paste(full_img,(x+275+(150-full_img.width)//2,y+(ch-full_img.height)//2))
            draw.rectangle([x, y + ch, x + cw, y + ch + label_h], fill=(30, 30, 30))
            draw.text((x + cw // 2, y + ch + label_h // 2), f"{c} {expr}",
                      fill=(255, 255, 255), font=font, anchor="mm")
    out = os.path.join(thumb.OUT, "head_swap_single_face.jpg")
    sheet.save(out, quality=90)
    print("sheet ->", out)


if __name__ == "__main__":
    main()
