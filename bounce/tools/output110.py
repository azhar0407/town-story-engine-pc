"""Freeze the delivery clock in the plan before alignment, never inside a worker."""

FORMATS = {
    "standard": (24, "1080x1920"),
    "fluid": (30, "1080x1920"),
    "smooth": (60, "1080x1920"),
    "ultra": (60, "1440x2560"),
}


def output(plan):
    key = plan.get("delivery", "standard")
    if not isinstance(key, str) or key not in FORMATS:
        raise ValueError("delivery must be standard, fluid, smooth or ultra")
    return FORMATS[key]


def choose(cfg, seconds, requested="auto"):
    # Do not assume CUDA or an advertised GPU is the active Blender renderer.
    hw = cfg["hardware"]
    tier = cfg["profile"]
    top = {"MID": 1, "HIGH": 2, "WORKSTATION": 3}.get(tier, 0)
    if (
        hw.get("power") == "battery"
        or cfg.get("backend") == "cpu"
        or cfg.get("probe_seconds", 0) > 10
    ):
        top = 0
    tests = cfg.get("samples110")
    if tests is not None:
        if any(not tests.get(k) for k in ("action", "closeup", "crowd")):
            top = 0
        elif max(tests[k] for k in ("action", "closeup", "crowd")) > 2:
            top = min(top, 1)
    free = hw.get("disk_mib", 0)
    candidates = []
    for i, (key, (fps, res)) in enumerate(FORMATS.items()):
        pixels = 16 / 9 if key == "ultra" else 1
        mib = round(seconds * fps * (5 * pixels + 1))
        candidates.append(
            dict(
                delivery=key,
                fps=fps,
                res=res,
                disk_mib=mib,
                relative_work=round(pixels * fps / 24, 2),
                feasible=i == 0
                or (
                    i <= top
                    and free > mib + 512
                    and hw.get("available_mib", 0) >= 3500 * i
                ),
            )
        )
    allowed = [r["delivery"] for r in candidates if r["feasible"]]
    best = allowed[-1]
    # UHD is opt-in. Avoid increasing default load on an unproven adapter.
    if requested == "auto":
        limit = 2 if cfg.get("observations", 0) >= 2 else 1
    else:
        limit = list(FORMATS).index(requested)
    selected = allowed[min(limit, len(allowed) - 1)]
    return dict(
        profile=tier,
        requested=requested,
        recommended=best,
        delivery=selected,
        candidates=candidates,
        sample_seconds=tests,
        probe_seconds=cfg.get("probe_seconds"),
    )


def estimate(result, plan, stage):
    fps, res = output(plan)
    result.update(fps=fps, resolution=res if stage == "final" else "540x960")
    if stage == "final" and res == "1440x2560":
        for row in [result, *result.get("segments", [])]:
            for k in ("seconds", "estimated_seconds"):
                if row.get(k) is not None:
                    row[k] = round(row[k] * 16 / 9, 2)
        result["scaled_from_1080"] = True
        result["estimated_disk_mib"] = sum(
            r.get("frames", 0) * 9 for r in result.get("segments", [])
        )
        if result.get("estimated_seconds") and result.get("budget_seconds"):
            result["over_budget"] = (
                result["estimated_seconds"] > result["budget_seconds"]
            )
    return result
