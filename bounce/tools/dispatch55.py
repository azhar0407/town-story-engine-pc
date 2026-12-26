"""Bounded Blender queue, resumable raw PNGs and isolated per-segment quality retries."""

import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from pathlib import Path

import cv2
import psutil
from PIL import Image

if __package__:
    from . import render55 as R
    from . import studio_cine
else:
    import render55 as R
    import studio_cine


def clean_frames(folder, count, res, keep):
    valid = 0
    for path in folder.glob("*.png"):
        if (
            keep
            and path.stem.isdigit()
            and 1 <= int(path.stem) <= count
            and path.name == f"{int(path.stem):04d}.png"
        ):
            try:
                with Image.open(path) as im:
                    if im.format == "PNG" and im.size == tuple(map(int, res.split("x"))):
                        im.verify()
                        valid += 1
                        continue
            except (OSError, SyntaxError, ValueError):
                pass
        path.unlink()
    return valid


def difference(a, b):
    x = cv2.imread(str(a))
    y = cv2.imread(str(b))
    if x is None or y is None or x.shape != y.shape:
        raise ValueError("Missing reference frame")
    delta = cv2.absdiff(x, y)

    def edges(img):
        return float(cv2.Laplacian(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.CV_32F).var())

    loss = edges(x) / max(1, edges(y))
    return dict(
        mean=float(delta.mean()),
        outliers=float((delta > 36).mean()),
        sharpness_ratio=loss,
        retry=bool(delta.mean() > 5 or (delta > 36).mean() > 0.03 or loss < 0.55 and edges(y) > 15),
    )


def pressure(h, cfg):
    if h["disk_mib"] < 256:
        raise RuntimeError("Disk low. Free space and resume.")
    hot = (h["cpu_temp"] or 0) >= 92 or any((g["temp"] or 0) >= 86 for g in h["gpus"])
    busy = h["available_mib"] < max(1024, h["ram_mib"] * cfg["reserve"]) or any(
        g["free"] is not None and g["free"] < max(500, (g["total"] or 0) * 0.13) for g in h["gpus"]
    )
    return 0 if hot else 1 if busy else cfg["jobs"]


class Worker:
    def __init__(self, cfg):
        self.cfg = cfg
        self.proc = None
        self.calls = 0
        self.peak = 0

    def close(self):
        if self.proc:
            if self.proc.poll() is None:
                try:
                    self.proc.stdin.close()
                    self.proc.wait(5)
                except (OSError, subprocess.TimeoutExpired):
                    self.proc.kill()
                    self.proc.wait()
            self.log.close()
            self.proc = None

    def render(self, out, args):
        if not self.proc or self.proc.poll() is not None or self.calls >= 8:
            self.close()
            self.log = tempfile.TemporaryFile()
            self.proc = subprocess.Popen(
                [
                    R.settings.blender_exe(),
                    "-b",
                    "-t",
                    str(max(1, self.cfg["threads"] // self.cfg["jobs"])),
                    "--python-exit-code",
                    "1",
                    "--python",
                    str(R.B / "render/worker55.py"),
                ],
                stdin=subprocess.PIPE,
                stdout=self.log,
                stderr=subprocess.STDOUT,
                text=True,
            )
            self.calls = 0
        self.calls += 1
        receipt = out / "worker55.json"
        receipt.unlink(missing_ok=True)
        self.proc.stdin.write(json.dumps(dict(args=list(map(str, args)), receipt=str(receipt))) + "\n")
        self.proc.stdin.flush()
        last = time.monotonic()
        progress = None
        while not receipt.exists():
            if self.proc.poll() is not None:
                self.log.seek(max(0, self.log.tell() - 1200))
                raise RuntimeError(self.log.read().decode(errors="replace"))
            try:
                self.peak = max(self.peak, psutil.Process(self.proc.pid).memory_info().rss // R.M)
            except psutil.Error:
                pass
            sig = (self.log.tell(), Path(args[1]).stat().st_mtime_ns)
            if sig != progress:
                last = time.monotonic()
                progress = sig
            if time.monotonic() - last > 900:
                raise TimeoutError("Blender stalled")
            time.sleep(0.25)
        result = R.read(receipt, {})
        if not result.get("ok"):
            raise RuntimeError(result.get("error", "worker failed"))


def render_one(worker, clip, row, stamp, force):
    import post

    i = row["beat"]
    out = clip / "segs" / str(i)
    folder = out / "frames"
    folder.mkdir(parents=True, exist_ok=True)
    count = row["frames"]
    target = out / "render_stamp.json"
    state = out / "checkpoint55.json"
    previous = R.read(target, {})
    same = all(previous.get(k) == v for k, v in stamp.items())
    if (
        not force
        and same
        and previous.get("actual_samples", 0) >= stamp["samples"]
        and (stamp["quality"] != "final" or previous.get("reference"))
        and (out / "bake.json").exists()
        and len(list(folder.glob("*.png"))) == count
        and studio_cine.complete(folder, count, stamp["res"])
    ):
        return dict(row, seconds=0, cached=True, samples=previous["actual_samples"])
    started = time.monotonic()
    raw = not force and R.read(state) == stamp
    if not raw:
        (folder / "detail55.json").unlink(missing_ok=True)
    target.unlink(missing_ok=True)
    if not raw:
        state.unlink(missing_ok=True)
    clean_frames(folder, count, stamp["res"], raw)
    R.atomic(state, stamp)
    bake = out / "bake.json"
    cmd = [
        sys.executable,
        str(R.B / "run.py"),
        str(clip / "story.py"),
        "--bake-only",
        "--fps",
        str(stamp["fps"]),
        "--out",
        str(out),
    ]
    child = subprocess.run(cmd, env=dict(os.environ, SEG=str(i)), capture_output=True, timeout=600)
    if child.returncode:
        raise RuntimeError((child.stdout + child.stderr)[-1200:].decode(errors="replace"))
    data = R.read(bake)
    if len(data["frames"]) != count:
        raise ValueError("Frame count differs from plan")

    def draw(dest, samples, *extra):
        dest.mkdir(exist_ok=True)
        worker.render(
            out,
            [
                bake,
                dest,
                "--res",
                stamp["res"],
                "--samples",
                samples,
                "--quality",
                stamp["quality"],
                "--blur",
                "0",
                "--dof",
                stamp["dof"],
                *extra,
            ],
        )

    samples = stamp["samples"]
    if not studio_cine.complete(folder, count, stamp["res"]):
        extra = ["--textures55", worker.cfg["textures"]] if worker.cfg.get("textures") else []
        draw(folder, samples, "--detail55", "--recover55", *extra)
    if not studio_cine.complete(folder, count, stamp["res"]):
        raise RuntimeError("Invalid EEVEE output")
    check = {}
    if stamp["quality"] == "final":
        j = max(1, (count + 1) // 2)
        ref = out / "reference55"
        name = f"{j:04d}.png"
        high = max(12, samples + 2)
        (ref / name).unlink(missing_ok=True)
        draw(ref, high, "--frames", f"{j}-{j}")
        check = difference(folder / name, ref / name)
        if check["retry"]:
            state.unlink(missing_ok=True)
            clean_frames(folder, count, stamp["res"], False)
            samples = high
            draw(folder, samples)
            if (
                not studio_cine.complete(folder, count, stamp["res"])
                or difference(folder / name, ref / name)["retry"]
            ):
                raise RuntimeError("Reference mismatch after quality retry")
    # A partially composited sequence must never be mistaken for raw frames.
    state.unlink(missing_ok=True)
    post.captions(str(folder), data)
    post.sheet(str(folder), str(out), data["fps"])
    if not studio_cine.complete(folder, count, stamp["res"]):
        raise RuntimeError("Invalid post frames")
    stats = dict(
        row,
        seconds=round(time.monotonic() - started, 3),
        peak_process_tree_mib=worker.peak,
        samples=samples,
        reference=check,
        detail=R.read(folder / "detail55.json", {}),
    )
    R.atomic(out / "benchmark.json", stats)
    R.atomic(target, dict(stamp, actual_samples=samples, reference=check))
    return stats


def dispatch(clip, cfg, estimate, indices, stamps, force):
    start = time.monotonic()
    queue = sorted([estimate["segments"][i] for i in indices], key=lambda row: -row["cost"])
    workers = [Worker(cfg) for _ in range(cfg["jobs"])]
    free = workers.copy()
    active = {}
    done = []
    cap = len(workers)
    attempts = {}
    errors = []
    peak_ram = peak_gpu = 0
    total = sum(r["frames"] for r in queue)

    def monitor(status):
        finished = sum(r["frames"] for r in done)
        partial = sum(
            min(r["frames"], sum(1 for _ in (clip / "segs" / str(r["beat"]) / "frames").glob("*.png")))
            for _, r in active.values()
        )
        elapsed = round(time.monotonic() - start, 2)
        R.atomic(
            clip / "monitor55.json",
            dict(
                status=status,
                updated=time.time(),
                pid=os.getpid(),
                profile=cfg["profile"],
                active=[r["beat"] for _, r in active.values()],
                finished=finished,
                total_frames=total,
                frames_in_progress=partial,
                percent=round(100 * (finished + partial) / max(1, total), 1),
                segments_done=len(done),
                elapsed=elapsed,
                remaining_seconds=round((total - finished) * elapsed / finished)
                if finished
                else estimate["estimated_seconds"],
                telemetry=h,
                retries=errors,
            ),
        )

    h = R.telemetry(clip)
    paused = None
    try:
        with ThreadPoolExecutor(len(workers)) as ex:
            while queue or active:
                h = R.telemetry(clip)
                peak_ram = max(peak_ram, h["ram_mib"] - h["available_mib"])
                peak_gpu = max(
                    [peak_gpu]
                    + [g["total"] - g["free"] for g in h["gpus"] if g["total"] and g["free"] is not None]
                )
                allowed = min(cap, pressure(h, cfg))
                if allowed < cap or (queue and queue[0]["tier"] == "heavy") or cap < len(workers):
                    for w in free:
                        w.close()
                if not active and (
                    allowed == 0
                    or h["available_mib"] < 1000
                    or any(g["free"] is not None and g["free"] < 300 for g in h["gpus"])
                ):
                    paused = paused or time.monotonic()
                    monitor("cooling or waiting for memory")
                    if time.monotonic() - paused > 120:
                        raise RuntimeError("Memory or temperature unsafe. Resume when stable.")
                    time.sleep(3)
                    continue
                paused = None
                while queue and len(active) < allowed:
                    row = queue[0]
                    if active and (
                        row["tier"] == "heavy" or any(r["tier"] == "heavy" for w, r in active.values())
                    ):
                        break
                    queue.pop(0)
                    w = free.pop()
                    active[
                        ex.submit(
                            render_one,
                            w,
                            clip,
                            row,
                            stamps[row["beat"]],
                            force and row["beat"] not in attempts,
                        )
                    ] = (w, row)
                monitor("rendering")
                for future in wait(active, timeout=2, return_when=FIRST_COMPLETED).done:
                    w, row = active.pop(future)
                    free.append(w)
                    i = row["beat"]
                    try:
                        done.append(future.result())
                        print("V55 segment", i, "ok", flush=True)
                    except (OSError, RuntimeError, subprocess.SubprocessError) as err:
                        w.close()
                        cap = 1
                        errors.append(dict(beat=i, reason=str(err)[-700:]))
                        attempts[i] = attempts.get(i, 0) + 1
                        if attempts[i] >= 3:
                            raise
                        queue.insert(0, row)
        monitor("assembling")
        return dict(
            segments=done,
            retries=errors,
            peak_ram_mib=peak_ram,
            peak_gpu_mib=peak_gpu,
            seconds=time.monotonic() - start,
        )
    except BaseException:
        monitor("interrupted")
        raise
    finally:
        for w in workers:
            w.close()


def retry(call, *args, **kwargs):
    for attempt in range(3):
        try:
            return call(*args, **kwargs)
        except subprocess.CalledProcessError:
            if attempt == 2:
                raise
            time.sleep(1 + attempt)
