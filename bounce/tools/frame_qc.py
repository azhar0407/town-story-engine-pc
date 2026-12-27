"""Check the complete graded sequence before captioning and encoding."""

from pathlib import Path
import sys

from PIL import Image, ImageStat


def scan(clip, step=1, fps=24, expected=None):
    folder = Path(clip) / "frames"
    files = sorted(folder.glob("*.png"))
    if not files or (expected is not None and len(files) != expected):
        raise ValueError(f"Missing frames: found {len(files)}, expected {expected or 'a sequence'}")
    if any(f.name != f"{i:04d}.png" for i, f in enumerate(files, 1)):
        raise ValueError("Frame sequence must start at 0001.png without gaps")
    runs = []
    for i in range(0, len(files), step):
        with Image.open(files[i]) as src:
            im = src.convert("L").resize((54, 96))
        if ImageStat.Stat(im.crop((0, 0, 54, 70))).stddev[0] < 9:
            t = i / fps
            if runs and t - runs[-1][1] <= step / fps + 0.001:
                runs[-1][1] = t
            else:
                runs.append([t, t])
    return runs


def require(clip, fps=24, expected=None):
    runs = scan(clip, fps=fps, expected=expected)
    for a, b in runs:
        print(f"FRAME {a:.3f}-{b:.3f}s: almost a single flat colour")
    print(len(runs), "empty-frame problem(s)")
    if runs:
        raise ValueError("Correct blank frames before encoding")


if __name__ == "__main__":
    try:
        require(sys.argv[1])
    except (ValueError, OSError) as err:
        sys.exit(str(err))
