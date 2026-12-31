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
    from . import studio_cine, universal80 as U, visual220
else:
    import render55 as R
    import studio_cine
    import universal80 as U
    import visual220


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
    gray = cv2.cvtColor(delta, cv2.COLOR_BGR2GRAY)
    residual = float(cv2.absdiff(gray, cv2.GaussianBlur(gray, (5, 5), 0)).mean())
    return dict(
        detail_error=residual,
        mean=float(delta.mean()),
        outliers=float((delta > 36).mean()),
        sharpness_ratio=loss,
        retry=bool(
            residual > 4
            or delta.mean() > 5
            or (delta > 36).mean() > 0.03
            or loss < 0.55
            and edges(y) > 15
        ),
    )


def pressure(h, cfg):
    if h["disk_mib"] < 256:
        raise RuntimeError("Disk low. Free space and resume.")
    if cfg.get("backend") == "cpu":
        h = dict(h, gpus=[])
    hot = (h["cpu_temp"] or 0) >= 92 or any((g["temp"] or 0) >= 86 for g in h["gpus"])
    busy = h["available_mib"] < max(1024, h["ram_mib"] * cfg["reserve"]) or any(
        g["free"] is not None and g["free"] < max(500, (g["total"] or 0) * 0.13) for g in h["gpus"]
    )
    if hot or h["available_mib"] < 1000 or any(g["free"] is not None and g["free"] < 300 for g in h["gpus"]):
        return 0
    if cfg.get("backend") == "integrated" and h["available_mib"] < 4096:
        return 1
    if h.get("battery") or busy or (h["cpu_temp"] or 0) >= 85 or any((g["temp"] or 0) >= 80 for g in h["gpus"]):
        return 1
    if any((g.get("usage") or 0) >= 97 for g in h["gpus"]):
        return max(1, cfg["jobs"] - 1)
    return cfg["jobs"]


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
        try:
            self._render(out,args)
        except (RuntimeError, TimeoutError, BrokenPipeError) as exc:
            raise U.RendererFailure(str(exc)) from exc

    def _render(self, out, args):
        recycle = self.cfg.get("hardware", {}).get("ram_mib", 16384) * 0.50 / self.cfg["jobs"]
        if not self.proc or self.proc.poll() is not None or self.calls >= 8 or self.peak > recycle:
            self.close()
            self.log = tempfile.TemporaryFile()
            self.proc = subprocess.Popen(
                [
                    *U.prefix(self.cfg.get("route")), R.settings.blender_exe(),
                    "-b",
                    "-t",
                    str(max(1, self.cfg["threads"] // self.cfg["jobs"])),
                    "--python-exit-code",
                    "1",
                    "--python",
                    str(R.B / "render/worker55.py"),
                ],
                env={**R.A.environment(self.cfg.get("backend"), max(1,self.cfg["threads"]//self.cfg["jobs"])), **self.cfg.get("environment",{})},
                stdin=subprocess.PIPE,
                stdout=self.log,
                stderr=subprocess.STDOUT,
                text=True,
            )
            self.calls = self.peak = 0
        self.calls += 1
        receipt = out / "worker55.json"
        receipt.unlink(missing_ok=True)
        verify = self.cfg.get("mode") == "auto" and self.cfg.get("route") != "cycles"
        request = dict(args=list(map(str, args)), receipt=str(receipt), verify_renderer=verify)
        self.proc.stdin.write(json.dumps(request) + "\n")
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
        if verify and result.get("renderer") != self.cfg["device"]["renderer"]:
            raise RuntimeError("Blender renderer changed after the hardware probe")


def reference_frames(data):
    count = len(data["frames"])
    points = {1, (count + 1) // 2, count}
    for event in data.get("performance", {}).get("actions9", []):
        peak = event.get("peak", (event["start"] + event["end"]) / 2)
        points.add(min(count, max(1, 1 + round(peak * data["fps"]))))
    return sorted(points)


def materials(folder):
    return {p.name: R.sha(p) for p in (folder / "materials").glob("layer_*.png")}


def intact(out, previous, count, final):
    """A trusted manifest is written only after post and the quality comparison."""
    if "visual220" in previous:
        record=previous.get("surface220")
        requested=previous.get("visual220")
        if (not isinstance(requested,dict) or requested.get("version")!=220
            or not visual220.evidence(record,requested.get("budget"))
            or R.digest(record)!=previous.get("surface_hash220")):
            return False
    if not previous.get("bake_sha") or previous["bake_sha"] != R.sha(out / "bake.json"):
        return False
    slot = previous.get("material_slot")
    if slot not in (".", "work55", "swap55") or previous.get("material_sha") != materials(out / slot):
        return False
    if not isinstance(previous.get("png_sha"), dict) or len(previous["png_sha"]) != count:
        return False
    if final:
        ref = previous.get("reference") or {}
        if not isinstance(ref, dict) or ref.get("retry", True) or ref.get("samples", 0) < 12:
            return False
        indices = reference_frames(R.read(out / "bake.json"))
        checks = ref.get("checks", {})
        if ref.get("indices") != indices or any(
            checks.get(str(j), {}).get("retry", True) for j in indices
        ):
            return False
    return True


def damaged(folder, count, previous):
    return [
        i
        for i in range(1, count + 1)
        if not previous["png_sha"].get(str(i))
        or R.sha(folder / f"{i:04d}.png") != previous["png_sha"][str(i)]
    ]


def verified(out, count, previous, final):
    folder = out / "frames"
    return (
        intact(out, previous, count, final)
        and len(list(folder.glob("*.png"))) == count
        and not damaged(folder, count, previous)
    )


def render_one(worker, clip, row, stamp, force):
    import post

    i = row["beat"]
    out = clip / "segs" / str(i)
    folder = out / "frames"
    folder.mkdir(parents=True, exist_ok=True)
    count = row["frames"]
    target = out / "render_stamp.json"
    previous = R.read(target, {})
    final = stamp.get("reference_required", stamp["quality"] == "final")
    repair = (
        not force
        and all(previous.get(k) == v for k, v in stamp.items())
        and previous.get("actual_samples", 0) >= stamp["samples"]
        and intact(out, previous, count, final)
    )
    needed = damaged(folder, count, previous) if repair else list(range(1, count + 1))
    if repair and not needed and len(list(folder.glob("*.png"))) == count:
        return dict(
            row,
            seconds=0,
            cached=True,
            samples=previous["actual_samples"],
            detail=R.read(out / "benchmark.json", {}).get("detail", {}),
        )
    started = time.monotonic()
    # Keep published frames untouched until every replacement is ready. A new
    # segment can still resume a legacy raw checkpoint in its original folder.
    # Bakes reference absolute generated face-layer paths. A failed new bake
    # must not replace any material still referenced by the published bake.
    slot = "swap55" if previous.get("material_slot") == "work55" else "work55"
    work = out / slot if target.exists() else out
    material_slot = previous["material_slot"] if repair else str(work.relative_to(out))
    dest = work / "frames"
    dest.mkdir(parents=True, exist_ok=True)
    bake = (out if repair else work) / "bake.json"
    state = work / "checkpoint55.json"
    samples = previous["actual_samples"] if repair else stamp["samples"]
    optimized = previous.get("optimized", True) if repair else True
    checkpoint = dict(stamp, repair=needed, prior=previous["bake_sha"]) if repair else stamp
    prior_bake = R.sha(bake)
    raw = not force and R.read(state) == checkpoint
    if not repair:
        child = subprocess.run(
            [
                sys.executable,
                str(R.B / "run.py"),
                str(clip / "story.py"),
                "--bake-only",
                "--fps",
                str(stamp["fps"]),
                "--out",
                str(work),
            ],
            env=dict(os.environ, SEG=str(i)),
            capture_output=True,
            timeout=600,
        )
        if child.returncode:
            raise RuntimeError((child.stdout + child.stderr)[-1200:].decode(errors="replace"))
    raw = raw and prior_bake == R.sha(bake)
    data = R.read(bake)
    if not data or len(data["frames"]) != count:
        raise ValueError("Frame count differs from plan")
    if not raw:
        (dest / "detail55.json").unlink(missing_ok=True)
    clean_frames(dest, count, stamp["res"], raw)
    R.atomic(state, checkpoint)

    def draw(where, n, indices, detail=False):
        where.mkdir(exist_ok=True)
        extra = ["--cycles80"] if worker.cfg.get("route")=="cycles" else []
        if "visual220" in stamp:
            extra.extend(["--visual220",stamp["visual220"]["budget"]])
        if detail:
            extra += ["--detail55", "--recover55"]
            if worker.cfg.get("textures"):
                extra.extend(["--textures55", worker.cfg["textures"]])
        if len(indices) < count:
            extra.extend(["--indices55", ",".join(map(str, indices))])
        worker.render(
            out,
            [
                bake,
                where,
                "--res",
                stamp["res"],
                "--samples",
                n,
                "--quality",
                stamp["quality"],
                "--blur",
                "0",
                "--dof",
                stamp["dof"],
                *extra,
            ],
        )

    def validate():
        if clean_frames(dest, count, stamp["res"], True) != len(needed) or any(
            not (dest / f"{j:04d}.png").exists() for j in needed
        ):
            raise RuntimeError("Invalid EEVEE sequence")

    if any(not (dest / f"{j:04d}.png").exists() for j in needed):
        draw(dest, samples, needed, optimized)
    validate()
    check = previous.get("reference", {}) if repair else {}
    if final and needed:
        points = reference_frames(data)
        compare = sorted(set(points).intersection(needed)) if repair else points
        if repair and not compare:
            compare = [needed[len(needed) // 2]]
        ref = work / "reference55"
        high = max(12, stamp["samples"] + 2)
        for j in compare:
            (ref / f"{j:04d}.png").unlink(missing_ok=True)
        draw(ref, high, compare)

        def evaluate():
            return {str(j): difference(dest / f"{j:04d}.png", ref / f"{j:04d}.png") for j in compare}

        tests = evaluate()
        if any(x["retry"] for x in tests.values()):
            state.unlink(missing_ok=True)
            # Never mix sampling levels within a completed segment.
            samples, optimized = high, False
            needed = list(range(1, count + 1))
            if compare != points:
                compare = points
                draw(ref, high, compare)
            clean_frames(dest, count, stamp["res"], False)
            draw(dest, samples, needed)
            validate()
            tests = evaluate()
            if any(x["retry"] for x in tests.values()):
                raise RuntimeError("Reference mismatch after quality retry")
        checks = {**check.get("checks", {}), **tests}
        check = dict(
            indices=points,
            checks=checks,
            retry=False,
            mean=max(x["mean"] for x in checks.values()),
            samples=high,
        )
    evidence={}
    if "visual220" in stamp:
        record=R.read(dest/"detail55.json",{}).get("v220")
        if not visual220.evidence(record,stamp["visual220"]["budget"]):
            raise RuntimeError("Missing V220 Blender evidence")
        if repair and record!=previous["surface220"]:
            raise RuntimeError("V220 visual settings changed during repair. Re-render the complete segment.")
        evidence=dict(surface220=record,surface_hash220=R.digest(record))
    state.unlink(missing_ok=True)
    post.captions(str(dest), data)
    validate()
    if dest != folder:
        for j in needed:
            name = f"{j:04d}.png"
            os.replace(dest / name, folder / name)
        if not repair:
            os.replace(bake, out / "bake.json")
    clean_frames(folder, count, stamp["res"], True)
    if not studio_cine.complete(folder, count, stamp["res"]):
        raise RuntimeError("Invalid post frames")
    post.sheet(str(folder), str(out), data["fps"])
    stats = dict(
        row,
        estimated_seconds=row.get("seconds"),
        seconds=round(time.monotonic() - started, 3),
        repaired_frames=needed if repair else [],
        rendered_frames=len(needed),
        peak_process_tree_mib=worker.peak,
        samples=samples,
        reference=check,
        detail=R.read(dest / "detail55.json", {}),
    )
    hashes = {str(j): R.sha(folder / f"{j:04d}.png") for j in range(1, count + 1)}
    R.atomic(out / "benchmark.json", stats)
    R.atomic(
        target,
        dict(
            stamp,
            actual_samples=samples,
            optimized=optimized,
            reference=check,
            bake_sha=R.sha(out / "bake.json"),
            png_sha=hashes,
            **evidence,
            material_slot=material_slot,
            material_sha=materials(out / material_slot),
        ),
    )
    return stats


def dispatch(clip, cfg, estimate, indices, stamps, force):
    start = time.monotonic()
    queue = sorted([estimate["segments"][i] for i in indices], key=lambda row: -row["cost"])
    for row in queue:
        if "calibration" in cfg and row.get("planned_samples") != stamps[row["beat"]]["samples"]:
            raise ValueError("V65 sample plan does not match the segment stamp")
    workers = [Worker(cfg) for _ in range(cfg["jobs"])]
    free = workers.copy()
    active = {}
    done = []
    cap = len(workers)
    stable = 0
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
                jobs_cap=0 if status in ("interrupted", "failed") else min(cap, pressure(h, cfg)),
                budget_seconds=estimate.get("budget_seconds"),
                active_samples={str(r["beat"]): stamps[r["beat"]].get("samples") for _, r in active.values()},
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
                if not active and allowed == 0:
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
                        stable += 1
                        if stable >= 2 and pressure(h, cfg) > cap:
                            cap += 1
                            stable = 0
                        print("V55 segment", i, "ok", flush=True)
                    except (OSError, RuntimeError, subprocess.SubprocessError) as err:
                        w.close()
                        stable = 0
                        cap = 1
                        errors.append(dict(beat=i, reason=str(err)[-700:]))
                        attempts[i] = attempts.get(i, 0) + 1
                        if attempts[i] >= 3:
                            monitor("failed")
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
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            if attempt == 2:
                raise
            time.sleep(1 + attempt)
