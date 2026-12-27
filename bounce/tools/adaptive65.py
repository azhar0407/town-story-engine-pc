"""V56–V65. Paired EEVEE measurements, device limits and quality-constrained scheduling."""

import math
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path
from statistics import median

from PIL import Image

LEVELS = {"preview": (1, 2, 4, 8), "final": (6, 8, 12, 16)}
SIZES = {"preview": (540, 960), "final": (1080, 1920)}
CPU_SIZES = {"preview": (180, 320), "final": (270, 480)}
TARGET = {
    "preview": {"simple": 89, "medium": 92, "heavy": 95},
    "final": {"simple": 97, "medium": 98, "heavy": 99},
}


def kind(renderer, software):
    if software:
        return "cpu"
    if re.search(
        r"intel.*(?:uhd|iris|hd graphics|integrated)|apple m\d|radeon(?:\(tm\))? (?:graphics|vega \d+ graphics|\d{3}m\b)|integrated graphics",
        renderer,
        re.IGNORECASE,
    ):
        return "integrated"
    return "other"


def limits(h, backend):
    threads = max(1, h["effective"])
    if backend == "cpu":
        return 1, max(1, threads - int(threads >= 4)), 0.32
    if backend == "integrated":
        # The GPU and Blender share RAM. Allow two jobs only on roomy hosts.
        jobs = 2 if threads >= 8 and h["available_mib"] >= 12288 else 1
        return jobs, max(1, threads - 1), 0.38
    return 6, threads, 0.20


def environment(backend, threads):
    if backend == "cpu":
        return dict(
            os.environ, LP_NUM_THREADS=str(threads), OMP_NUM_THREADS=str(threads)
        )
    return os.environ.copy()


def score(metrics):
    """Heuristic similarity to the high-sample image, not a perceptual percentage."""
    if metrics["mean"] == 0:
        return 100.0
    penalty = (
        metrics["mean"]
        + metrics["detail_error"]
        + 80 * metrics["outliers"]
        + 4 * max(0, 1 - metrics["sharpness_ratio"])
    )
    return round(max(0, 100 - penalty), 4)


def evaluate(folder, device, read, sizes=SIZES):
    if __package__:
        from .dispatch55 import difference
    else:
        from dispatch55 import difference
    results = {}
    for stage, levels in LEVELS.items():
        raw = read(folder / f"{stage}.json")
        if not raw or raw["device"] != device:
            raise RuntimeError("Renderer changed during sample calibration")
        rows = []
        for n in levels:
            image = folder / f"{stage}-{n}.png"
            with Image.open(image) as im:
                lo, hi = im.convert("L").getextrema()
                if im.size != sizes[stage] or hi - lo < 8:
                    raise ValueError("Invalid sample benchmark frame")
            metrics = difference(image, folder / f"{stage}-{levels[-1]}.png")
            seconds = raw["times"][stage][str(n)]
            if not math.isfinite(seconds) or seconds <= 0:
                raise ValueError("Invalid EEVEE timing")
            rows.append(
                dict(
                    samples=n,
                    seconds=seconds,
                    score=score(metrics),
                    metrics=metrics,
                    size=list(sizes[stage]),
                )
            )
        results[stage] = rows
    return results


def calibrate(R, folder, cfg, epoch, force):
    path = folder / "samples65.json"
    key = R.digest([cfg["key"], cfg["device"], cfg["threads"], epoch])
    with R.exclusive(folder / ".samples65.lock", wait=True):
        old = R.read(path, {})
        if (
            not force
            and old.get("key") == key
            and R.digest(old.get("data")) == old.get("checksum")
        ):
            return old["data"]
        print(
            "V56 Measuring preview and final samples on the active renderer", flush=True
        )
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            root = Path(tmp)
            scene = R.benchmark_scene(root / "scene")
            cmd = [
                R.settings.blender_exe(),
                "-b",
                "-t",
                str(cfg["threads"]),
                "--python-exit-code",
                "1",
                "--python",
                str(R.B / "render/bench65.py"),
                "--",
                str(root),
                str(scene),
            ]
            sizes = CPU_SIZES if cfg["backend"] == "cpu" else SIZES
            for stage in LEVELS:
                p = subprocess.run(
                    cmd + ["%dx%d" % sizes[stage], stage],
                    capture_output=True,
                    check=False,
                    timeout=3600,
                    env=environment(cfg["backend"], cfg["threads"]),
                )
                if p.returncode:
                    raise RuntimeError(
                        (p.stdout + p.stderr)[-1200:].decode(errors="replace")
                    )
                print("V56", stage, "complete", flush=True)
            data = evaluate(root, cfg["device"], R.read, sizes)
        R.atomic(
            path,
            dict(
                key=key,
                time=time.time(),
                device=cfg["device"],
                data=data,
                checksum=R.digest(data),
            ),
        )
        return data


def budget(value):
    if value is not None and (
        type(value) not in (int, float) or not math.isfinite(value) or value <= 0
    ):
        raise ValueError("render_budget_seconds must be positive and finite")
    return value


def options(row, cfg, records, stage, minimum):
    tier = row["tier"]
    target = TARGET[stage][tier]
    table = cfg["calibration"][stage]
    minimum = max(minimum, LEVELS[stage][0])
    history = [
        s
        for r in records
        if r["key"] == cfg["key"]
        and r.get("device") == cfg["device"]
        and r["quality"] == stage
        and r.get("qc") in ("passed", "review")
        and not r.get("retries")
        for s in r["segments"]
        if s["tier"] == tier
        and not s.get("cached")
        and not s.get("repaired_frames")
        and s.get("frames")
        and s.get("seconds", 0) > 0
    ]
    local = [
        s
        for s in history
        if s.get("location") == row["location"] and row["location"] != "auto"
    ]
    if len(local) >= 3:
        history = local
    history = history[-30:]
    # A V54 quality retry is stronger evidence than the calibration scene.
    rejected = max(
        [
            s["planned_samples"]
            for s in history[-8:]
            if s.get("planned_samples", 0) and s["samples"] > s["planned_samples"]
        ]
        or [0]
    )
    minimum = max(minimum, min(LEVELS[stage][-1], rejected + 1))
    eligible = [
        x
        for x in table
        if x["samples"] >= minimum
        and x["score"] >= target
        and (stage == "preview" or not x["metrics"]["retry"])
    ]
    if minimum > table[-1]["samples"]:
        # Respect an explicit high floor. Extrapolate time only, never invent a score.
        top = table[-1]
        eligible = [
            dict(
                samples=minimum,
                seconds=top["seconds"] * minimum / top["samples"],
                score=None,
            )
        ]
    if not eligible:
        raise ValueError("No sample level satisfies quality constraints")
    # Scale unseen levels by the cost of comparable renders (including reference QC).
    rates = {x["samples"]: x["seconds"] for x in table}
    ratios = [
        s["seconds"] / s["frames"] / rates[s["samples"]]
        for s in history
        if s["samples"] in rates
    ]
    factor = (
        median(ratios) if ratios else {"simple": 1, "medium": 1.4, "heavy": 2}[tier]
    )
    if not ratios and cfg["backend"] == "cpu" and "benchmark" in cfg:
        if stage == "final":
            factor *= cfg["benchmark"]["times"]["final"] / rates[6]
        else:
            factor *= math.prod(SIZES[stage]) / math.prod(CPU_SIZES[stage])
    choices = []
    for x in eligible:
        n = x["samples"]
        prior = [s["seconds"] / s["frames"] for s in history if s["samples"] == n]
        spf = median(prior) if prior else x["seconds"] * factor
        choices.append(
            dict(
                planned_samples=n,
                score=x["score"],
                target=target,
                observations=len(prior),
                seconds=round(row["frames"] * spf, 4),
                rejected_through=rejected,
            )
        )
    return sorted(choices, key=lambda x: (x["seconds"], -x["planned_samples"]))


def makespan(rows, jobs):
    lanes = [0.0] * jobs
    for row in sorted(rows, key=lambda r: -r["cost"]):
        if row["tier"] == "heavy":
            lanes = [max(lanes) + row["seconds"]] * jobs
        else:
            lanes[lanes.index(min(lanes))] += row["seconds"]
    return max(lanes)


def schedule(rows, cfg, records, stage="final", minimum=0, seconds=None):
    limit = budget(seconds) if stage == "final" else None
    alternatives = []
    for row in rows:
        choices = options(row, cfg, records, stage, minimum)
        row.update(choices[0])
        alternatives.append(choices[1:])
    fastest = makespan(rows, cfg["jobs"])
    # Spend optional spare time on key beats, then complex scenes. Never cross the quality floor.
    if limit is not None and fastest <= limit:
        for row, choices in sorted(
            zip(rows, alternatives),
            key=lambda pair: (pair[0].get("key_beat", False), pair[0]["cost"]),
            reverse=True,
        ):
            for option in sorted(choices, key=lambda x: -x["score"]):
                if option["score"] <= row["score"]:
                    break
                original = row.copy()
                row.update(option)
                if makespan(rows, cfg["jobs"]) <= limit:
                    break
                row.update(original)
    total = makespan(rows, cfg["jobs"])
    return dict(
        quality=stage,
        backend=cfg["backend"],
        estimated_seconds=round(total, 3),
        fastest_seconds=round(fastest, 3),
        budget_seconds=limit,
        over_budget=limit is not None and total > limit,
        confidence="history"
        if rows and all(r["observations"] >= 3 for r in rows)
        else "provisional",
    )
