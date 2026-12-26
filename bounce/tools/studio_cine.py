"""V25 local production dashboard, stamped checkpoints and visual comparisons."""

import html
import json
import shutil
import subprocess
import time
from pathlib import Path
from tempfile import NamedTemporaryFile

from PIL import Image, ImageChops, ImageStat


def atomic(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", encoding="utf8", dir=path.parent, delete=False) as f:
        json.dump(value, f, indent=2)
    Path(f.name).replace(path)


def complete(folder, count, res):
    # Require sequential files and CRC-valid PNG chunks, including IEND.
    try:
        for i in range(1, count + 1):
            with Image.open(Path(folder) / f"{i:04d}.png") as im:
                if im.format != "PNG" or im.size != tuple(map(int, res.split("x"))):
                    return False
                im.verify()
    except (OSError, ValueError, SyntaxError):
        return False
    return True


def run(cmd, env, out):
    start = time.monotonic()
    ram = gpu = None
    try:
        import psutil
    except ImportError:
        psutil = None
    smi = shutil.which("nvidia-smi")
    with NamedTemporaryFile("w+", encoding="utf8", errors="replace", delete=False) as log:
        proc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
        while proc.poll() is None:
            if psutil:
                try:
                    root = psutil.Process(proc.pid)
                    processes = [root] + root.children(recursive=True)
                    ram = max(ram or 0, sum(p.memory_info().rss for p in processes) // 1048576)
                except psutil.Error:
                    pass
            if smi:
                try:
                    values = subprocess.check_output(
                        [smi, "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                        text=True,
                        timeout=2,
                        stderr=subprocess.DEVNULL,
                    )
                    gpu = max(gpu or 0, sum(map(int, values.split())))
                except (ValueError, subprocess.SubprocessError, OSError):
                    smi = None
            time.sleep(0.5)
        log.seek(0)
        text = log.read()
    Path(log.name).unlink(missing_ok=True)
    atomic(
        Path(out) / "benchmark.json",
        dict(
            seconds=round(time.monotonic() - start, 2),
            peak_process_tree_mib=ram,
            peak_system_gpu_mib=gpu,
            exit_code=proc.returncode,
        ),
    )
    return subprocess.CompletedProcess(cmd, proc.returncode, text, "")


def board(root, count, baseline=None):
    root = Path(root)
    reports = []
    for i in range(count):
        folder = root / "segs" / str(i)
        if not (folder / "bake.json").is_file():
            reports.append(dict(beat=i, status="pending"))
            continue
        bake = json.loads((folder / "bake.json").read_bytes())
        cfg = bake.get("performance", {}).get("cinematic", {})
        entry = dict(
            beat=i,
            set=bake["set"],
            intent=cfg.get("intent", ""),
            review=cfg.get("review", {}),
            status="stamped" if (folder / "render_stamp.json").exists() else "incomplete",
            tiles=[],
        )
        if (folder / "benchmark.json").is_file():
            entry["benchmark"] = json.loads((folder / "benchmark.json").read_bytes())
        for cut in cfg.get("cuts", []) or [dict(at=0, style="source")]:
            j = round(cut["at"] * bake["fps"]) + 1
            rel = Path("segs") / str(i) / "frames" / f"{j:04d}.png"
            if not (root / rel).exists():
                entry["status"] = "incomplete"
                continue
            tile = dict(file=rel.as_posix(), style=cut["style"], at=cut["at"])
            if baseline and (Path(baseline) / rel).is_file():
                with Image.open(root / rel) as a, Image.open(Path(baseline) / rel) as b:
                    size = (90, 160)
                    diff = ImageChops.difference(
                        a.convert("RGB").resize(size), b.convert("RGB").resize(size)
                    )
                    tile["mean_pixel_change"] = round(sum(ImageStat.Stat(diff).mean) / 3, 2)
            entry["tiles"].append(tile)
        reports.append(entry)
    if reports and all(row["status"] == "stamped" for row in reports):
        state = cfg.get("episode_state")
        if state is not None:
            atomic(root / "episode_state.json", state)
    atomic(root / "studio.json", reports)
    body = [
        """<!doctype html><meta charset=utf-8><title>Town Story · Studio</title>
    <style>body{background:#111822;color:#e6edf3;font:16px system-ui;margin:4vw}
    h2{color:#69dbc6}figure{display:inline-grid;margin:5px}img{width:144px;border-radius:6px}
    figcaption{padding:6px;font-size:13px}pre{white-space:pre-wrap;color:#ffcd91}</style>
    <h1>Town Story · Studio</h1>"""
    ]
    for row in reports:
        body.append(
            f"<h2>Beat {row['beat']} · {html.escape(row.get('intent', ''))} · {row['status']}</h2>"
        )
        for tile in row.get("tiles", []):
            label = f"{tile['at']:.2f}s · {tile['style']}"
            if "mean_pixel_change" in tile:
                label += f" · Δ {tile['mean_pixel_change']}"
            body.append(
                f'<figure><img loading=lazy src="{tile["file"]}"><figcaption>{html.escape(label)}</figcaption></figure>'
            )
        body.append(
            "<pre>"
            + html.escape(json.dumps([row.get("review"), row.get("benchmark")], indent=2))
            + "</pre>"
        )
    (root / "studio.html").write_text("".join(body), encoding="utf8")
    return reports


def storyboard(root):
    """Draw projected actor silhouettes before committing to a Blender render."""
    import math

    import anim
    import plan_story
    import shots
    from PIL import ImageDraw

    p = plan_story.Plan(str(root))
    tiles = []
    for i, _ in enumerate(p.segments()):
        d = plan_story.build_beat(p, i).bake(plan_story.FPS)
        cuts = {}
        for f in d["frames"]:
            cuts.setdefault(f["cut"], []).append(f)
        for items in cuts.values():
            f = items[len(items) // 2]
            tile = Image.new("RGB", (144, 256), "#152633")
            draw = ImageDraw.Draw(tile)
            for x in (48, 96):
                draw.line((x, 0, x, 256), fill="#233c49")
            for y in (85, 171):
                draw.line((0, y, 144, y), fill="#233c49")

            def depth(pair):
                return math.dist(f["cam"]["pos"], pair[1]["loc"])

            for name, s in sorted(f["actors"].items(), key=depth, reverse=True):
                if not s["vis"]:
                    continue
                points, _ = anim.body_points(s["joints"])
                x, y, z = s["loc"]
                c, sn = math.cos(s["yaw"]), math.sin(s["yaw"])
                color = "#f3ae62" if d["actors"][name] == "noir" else "#58b8ba"
                for j in range(0, len(points), 8):
                    uv = [
                        shots.project(
                            f["cam"], (x + c * a - sn * b, y + sn * a + c * b, z + h * s["squash"])
                        )
                        for a, b, h in points[j : j + 8]
                    ]
                    if min(v[2] for v in uv) < 0.1:
                        continue
                    xs, ys, _ = zip(*uv)
                    draw.rectangle(
                        (min(xs) * 144, min(ys) * 256, max(xs) * 144, max(ys) * 256),
                        fill=color,
                        outline="#152633",
                    )
                    if j == 8:
                        draw.text((144 * min(xs), 256 * min(ys)), name, fill="white")
            draw.rectangle((0, 239, 144, 256), fill="#101923")
            draw.text((4, 240), f"B{i}   {f['t']:.2f}s", fill="white")
            tiles.append(tile)
    for offset in range(0, len(tiles), 20):
        sheet = Image.new("RGB", (720, 256 * min(4, (len(tiles) - offset + 4) // 5)))
        for j, tile in enumerate(tiles[offset : offset + 20]):
            sheet.paste(tile, (144 * (j % 5), 256 * (j // 5)))
        sheet.save(root / f"storyboard_{offset // 20:03d}.jpg", quality=91)


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("clip", type=Path)
    ap.add_argument("--baseline", type=Path)
    ap.add_argument("--storyboard", action="store_true")
    args = ap.parse_args()
    if args.storyboard:
        storyboard(args.clip)
    plan = json.loads((args.clip / "plan.json").read_bytes())
    board(args.clip, len(plan["beats"]), args.baseline)
