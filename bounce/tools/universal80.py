"""V66–V74. Select the local renderer before scheduling a production."""

import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

if __package__:
    from . import render55 as R
else:
    import render55 as R

# (preview, final, job ceiling, EEVEE shading at delivery)
PRESETS = {
    "QUICK": (1, 1, 2, "preview"),
    "LOW": (1, 1, 1, "preview"),
    "INTEGRATED": (1, 2, 2, "preview"),
    "ENTRY": (1, 3, 2, "preview"),
    "MID": (2, 6, 3, "final"),
    "HIGH": (3, 8, 4, "final"),
    "WORKSTATION": (4, 12, 6, "final"),
}


class RendererFailure(RuntimeError):
    """A worker failed while drawing, not during story checks or assembly."""


def environments(h):
    yield "native", {}
    if sys.platform.startswith("linux"):
        if len(h["gpus"]) > 1 or "intel" in h["adapters"].lower():
            yield "prime", {"DRI_PRIME": "1"}
        if any("nvidia" in g["name"].lower() for g in h["gpus"]):
            yield (
                "nvidia",
                {
                    "__NV_PRIME_RENDER_OFFLOAD": "1",
                    "__GLX_VENDOR_LIBRARY_NAME": "nvidia",
                },
            )
        mesa = {"LIBGL_ALWAYS_SOFTWARE": "1", "GALLIUM_DRIVER": "llvmpipe"}
        yield "mesa", mesa
        if shutil.which("xvfb-run") and shutil.which("xauth"):
            yield "xvfb", mesa


def prefix(route):
    return ["xvfb-run", "-a"] if route == "xvfb" else []


def classify(h, device, seconds):
    name = device["renderer"].lower()
    backend = R.A.kind(name, R.software(device))
    if backend == "cpu":
        return "QUICK"
    if h["available_mib"] < 3500 or h["effective"] < 2 or seconds > 10:
        return "LOW"
    if backend == "integrated":
        return "INTEGRATED"
    # Use memory only from a matching adapter. Unknown adapters start conservatively.
    cards = [
        g for g in h["gpus"] if g["name"].lower() in name or name in g["name"].lower()
    ]
    ram = max([g.get("total") or 0 for g in cards] or [0])
    if ram >= 22000 or re.search(r"\b(?:4090|5090|a6000|h100)\b", name):
        return "WORKSTATION"
    if ram >= 11500 or re.search(r"\b[345]0[78]0\b", name):
        return "HIGH"
    if ram >= 6000 or re.search(r"\b[345]0[56]0\b", name):
        return "MID"
    return "ENTRY"


def device_key(h):
    return R.digest(
        [
            h["identity"],
            h["power"],
            R.engine(),
            os.getenv("DISPLAY"),
            os.getenv("LIBGL_ALWAYS_SOFTWARE"),
        ]
    )


def probe(folder, h, skip=(), reuse=False):
    key = device_key(h)
    path = folder / "devices80" / (key + ".json")
    saved = R.read(path, {})
    routes = dict(environments(h))
    if (
        reuse
        and not skip
        and saved.get("route") in routes
        and time.time() - saved.get("time", 0) < 300
    ):
        return saved, routes[saved["route"]]
    issues = []
    deadline = time.monotonic() + 30
    for route, env in routes.items():
        if route in skip:
            continue
        left = deadline - time.monotonic()
        if left < 1:
            break
        try:
            with tempfile.TemporaryDirectory(dir=folder) as temp:
                def measure(mode):
                    return R.workload(Path(temp),1,h["effective"],mode,route=route,
                                      environment=env,timeout=max(1,min(15,deadline-time.monotonic())))
                try:
                    run = measure(True)
                except subprocess.TimeoutExpired:
                    # An optional GPU comparison must not disable a working renderer.
                    if deadline-time.monotonic()<2: raise
                    run = measure("simple")
                    issues.append(f"{route}: comparison timed out, limiting output to standard")
            row = dict(
                time=time.time(),
                device=run["device"],
                route=route,
                seconds=run["times"]["simple"],
                samples110=run["times"],
                issues=issues,
            )
            R.atomic(path, row)
            return row, env
        except (RuntimeError, ValueError, OSError, subprocess.SubprocessError) as e:
            issues.append(f"{route}: {str(e)[-200:]}")
    if "cycles" not in skip and cycles_ok(folder, h):
        return dict(
            device=dict(renderer="Cycles CPU", backend="CYCLES"),
            route="cycles",
            seconds=0,
            issues=issues,
        ), {}
    # A timeout alone need not invalidate a recently proven route on this same machine.
    if (
        not skip
        and saved.get("route") in routes
        and time.time() - saved.get("time", 0) < 86400
    ):
        return dict(saved, issues=issues, conservative=True), routes[saved["route"]]
    R.atomic(folder / "renderer_failure80.json", dict(time=time.time(), issues=issues))
    raise RendererFailure(
        "No functional renderer. Check Blender and graphics drivers. "
        + " | ".join(issues)
    )


def profile(folder, jobs=6, skip=(), reuse=False):
    folder = Path(folder)
    h = R.hardware(folder)
    if not h["blender"] or jobs < 1:
        raise ValueError("Blender and positive jobs required")
    test, env = probe(folder, h, skip, reuse)
    device = test["device"]
    cpu = R.software(device) or test["route"] == "cycles"
    backend = R.A.kind(device["renderer"], cpu)
    name = (
        "QUICK"
        if cpu or test.get("conservative")
        else classify(h, device, test["seconds"])
    )
    base, final, cap, quality = PRESETS[name]
    threads = h["effective"]
    available = h["available_mib"]
    if cpu:
        cap = min(cap, threads, max(1, available // 2600))
    else:
        cap = min(cap, R.ceiling(h, device))
    if h["power"] == "battery" or available < 3500:
        cap = 1
        base = final = 1
        quality = "preview"
    key = R.digest(["auto", device_key(h), device, test["route"]])
    prior = R.history(folder, key)
    recent = [
        r
        for r in prior
        if r["quality"] == "final"
        and r.get("spf")
        and r.get("qc") in ("passed", "review")
    ][-10:]
    good = [
        r
        for r in recent
        if not r.get("retries")
        and not r.get("warnings")
        and not any(s.get("cached") or s.get("repaired_frames") for s in r["segments"])
    ]
    if good:
        by_jobs = {
            n: statistics.median(r["spf"] for r in good if r["jobs"] == n)
            for n in {r["jobs"] for r in good}
        }
        if len(by_jobs) > 1:
            cap = min(cap, min(by_jobs, key=by_jobs.get))
    failed = any(r.get("retries") for r in recent[-2:]) or any(
        r["key"] == key
        and r["time"] > max([time.time() - 86400] + [x["time"] for x in recent])
        for r in R.read(folder / "failures55.json", [])
    )
    if failed or skip or test.get("conservative"):
        cap = 1
    cfg = dict(
        revision=R.REVISION,
        versions=R.VERSIONS,
        mode="auto",
        profile=name,
        key=key,
        hardware=h,
        device=device,
        backend=backend,
        route=test["route"],
        environment=env,
        probe_seconds=test["seconds"],
        samples110=test.get("samples110",{}),
        warnings=test["issues"],
        threads=threads,
        jobs=min(jobs, cap),
        reserve=0.38 if backend == "integrated" else 0.2,
        preview=base,
        final=final,
        render_quality=quality,
        fps=24,
        budget_seconds=None,
        host="virtual" if h["virtual"] else h["device"],
        observations=len(good),
    )
    R.atomic(folder / "profile80.json", cfg)
    return cfg


def plan(rows, cfg, records, stage):
    for row in rows:
        n = cfg[stage]
        tier = row["tier"]
        if n > 1:
            if tier == "heavy" or row["key_beat"]:
                n = min(6 if stage == "preview" else 16, n + max(1, n // 3))
            elif tier == "simple":
                n = max(1, n * 3 // 4)
        similar = [
            s
            for r in records
            if r["key"] == cfg["key"]
            and r["quality"] == stage
            and r.get("qc") in ("passed", "review")
            and not r.get("retries")
            for s in r["segments"]
            if s.get("tier") == tier
            and not s.get("cached")
            and not s.get("repaired_frames")
            and s.get("frames")
            and s.get("samples") == n
            and s.get("seconds")
        ]
        local = [s for s in similar if s.get("location") == row["location"]]
        if len(local) >= 3:
            similar = local
        rates = [s["seconds"] / s["frames"] for s in similar[-30:]]
        row.update(
            planned_samples=n,
            observations=len(rates),
            seconds=round(row["frames"] * statistics.median(rates), 2)
            if rates
            else None,
        )
    known = all(r["observations"] for r in rows)
    return dict(
        profile=cfg["profile"],
        quality=stage,
        render_quality=cfg["render_quality"] if stage == "final" else "preview",
        jobs=cfg["jobs"],
        fps=24,
        over_budget=False,
        estimated_seconds=round(R.A.makespan(rows, cfg["jobs"])) if known else None,
        confidence="history" if known else "unknown",
    )


def cycles_ok(folder, h):
    record = R.read(folder / "cycles80.json", {})
    return (
        record.get("key") == device_key(h)
        and record.get("passed") is True
        and record.get("assets") == R.assets()
    )


def validate_cpu(folder):
    """Only enable emergency Cycles on installations passing paired production-rig comparisons."""
    if __package__:
        from .dispatch55 import difference
    else:
        from dispatch55 import difference
    h = R.hardware(folder)
    report = dict(key=device_key(h), assets=R.assets(), passed=False, checks=[])
    R.atomic(folder / "cycles80.json", report)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        root = Path(tmp)
        bake = R.benchmark_scene(root / "scene")
        for engine in ("eevee", "cycles"):
            cmd = [
                R.settings.blender_exe(),
                "-b",
                "-t",
                str(h["effective"]),
                "--python-exit-code",
                "1",
                "--python",
                str(R.B / "render/blender_render.py"),
                "--",
                str(bake),
                str(root / engine),
                "--res",
                "180x320",
                "--quality",
                "preview",
                "--samples",
                "1",
                "--indices55",
                "1,6,12",
                "--blur",
                "0",
            ]
            if engine == "cycles":
                cmd.append("--cycles80")
            subprocess.run(cmd, check=True, timeout=600, stdout=subprocess.DEVNULL)
        for i in (1, 6, 12):
            name = f"{i:04d}.png"
            report["checks"].append(
                difference(root / "cycles" / name, root / "eevee" / name)
            )
        report["passed"] = all(
            not m["retry"] and R.A.score(m) >= 95 for m in report["checks"]
        )
    R.atomic(folder / "cycles80.json", report)
    return report
