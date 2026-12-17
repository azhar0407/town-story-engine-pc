"""Render a labelled close-up sheet of Polly's expression heads.

    python tools/polly_expression_sheet.py
Output: bounce/out/thumbs/polly_expressions_new.jpg
"""
import importlib.util
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location(
    "thumb", os.path.join(ROOT, "bounce", "tools", "thumb.py"))
thumb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(thumb)

EXPRS = ["neutral", "sad", "happy", "grin", "blink", "blushing"]


def main():
    specs = {e: dict(avatar="polly", pose="rest", face=e) for e in EXPRS}
    chars, order = thumb.bake(specs)
    thumb.run_blender(dict(mode="render", chars=chars, joint_order=order,
                           out=thumb.OUT, res=900, samples=32, engine="eevee"))
    cell, label_h, cols = 620, 54, 3
    rows = (len(EXPRS) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * (cell + label_h)), (204, 204, 204))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    for path in ("C:/Windows/Fonts/arialbd.ttf", "DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            font = ImageFont.truetype(path, 34)
            break
        except OSError:
            continue
    for i, expr in enumerate(EXPRS):
        img = Image.open(os.path.join(thumb.OUT, expr + "_close.png")).convert("RGBA")
        bg = Image.new("RGBA", img.size, (204, 204, 204, 255))
        bg.alpha_composite(img)
        bg = bg.convert("RGB").resize((cell, cell))
        x, y = (i % cols) * cell, (i // cols) * (cell + label_h)
        sheet.paste(bg, (x, y))
        draw.rectangle([x, y + cell, x + cell, y + cell + label_h], fill=(30, 30, 30))
        draw.text((x + cell // 2, y + cell + label_h // 2), expr,
                  fill=(255, 255, 255), font=font, anchor="mm")
    out = os.path.join(thumb.OUT, "polly_expressions_new.jpg")
    sheet.save(out, quality=90)
    print("sheet ->", out)


if __name__ == "__main__":
    main()
