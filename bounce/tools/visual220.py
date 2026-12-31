"""Visual policy shared by the planner, worker and audit. No bpy or device probing here."""

import math
import re
import os
import hashlib
from pathlib import Path

VERSIONS = list(range(191, 221))
MODES = ("agx", "agx_high", "standard", "aces", "aces_fit", "stylized")
BUDGETS = ("quick", "low", "medium", "high")
# Size of surface features in studs, roughness, relief in studs, metalness.
LIBRARY = {
    "asphalt": (0.24, 0.84, 0.024, 0),
    "concrete": (0.38, 0.78, 0.018, 0),
    "timber": (0.72, 0.49, 0.014, 0),
    "tile": (1.3, 0.29, 0.004, 0),
    "metal": (0.45, 0.33, 0.006, 0.68),
    "glass": (1.8, 0.12, 0, 0),
    "leaf": (0.51, 0.69, 0.009, 0),
    "fabric": (0.13, 0.83, 0.008, 0),
    "plastic": (0.52, 0.44, 0.004, 0),
    "water": (1.7, 0.16, 0.018, 0),
    "paint": (0.7, 0.61, 0.007, 0),
    "food": (0.25, 0.49, 0.01, 0),
    "wax": (0.36, 0.43, 0.008, 0),
    "stone": (0.59, 0.68, 0.024, 0),
}
RULES = [
    ("water", "water|lake|pool|puddle|river|ocean|pond"),
    ("glass", "glass|window|mirror|windshield"),
    (
        "metal",
        "metal|steel|iron|alumin|chrome|silver|brass|locker|rail|faucet|pipe|carbody|alloy",
    ),
    ("timber", "wood|oak|birch|timber|plank|parquet|desk|bench|trunk|bark|crate|cork"),
    ("leaf", "leaf|leaves|plant|grass|hedge|bush|foliage|hill"),
    ("wax", "wax|candle"),
    ("food", "food|bread|fruit|apple|orange|cake|cheese|cookie|banana|sandwich"),
    ("fabric", "cloth|cotton|fabric|rug|carpet|curtain|pillow|cushion|sofa"),
    ("asphalt", "asphalt|road|street|tarmac"),
    ("stone", "rock|stone|granite|marble|brick"),
    ("tile", "tile|ceramic|floor|porcelain"),
    ("concrete", "concrete|sidewalk|ground|paving|pavement|cement"),
    ("plastic", "plastic|bin|toy|bottle|bucket|chair"),
    ("paint", "wall|paint|ceiling|plaster|door|panel"),
]
RAIN = {"heavy_rain", "light_rain", "thunderstorm"}


def category(name):
    tokens = re.findall(r"[a-z]+", re.sub("([a-z])([A-Z])", r"\1 \2", name).lower())
    if any(
        t
        in (
            "sky",
            "cloud",
            "glow",
            "ink",
            "text",
            "clockink",
            "shadow",
            "billboard",
            "decal",
            "sign",
            "face",
            "eye",
            "font",
            "screen",
            "icon",
            "spark",
            "fire",
            "smoke",
            "led",
            "neon",
        )
        for t in tokens
    ):
        return None
    return next(
        (
            kind
            for kind, pattern in RULES
            if any(re.fullmatch(pattern, t) for t in tokens)
        ),
        None,
    )


def validate(plan):
    if plan.get("visual_version") != 220:
        raise ValueError("Use visual_version 220")
    if plan.get("color_profile", "agx") not in MODES:
        raise ValueError("Unknown color_profile")
    for row in [plan, *plan.get("beats", [])]:
        if "time_of_day" in row:
            h = row["time_of_day"]
            if type(h) not in (float, int) or not 0 <= h < 24:
                raise ValueError("time_of_day must be a number from 0 to under 24")
        if row is not plan and ("visual_version" in row or "color_profile" in row):
            raise ValueError("Set visual_version and color_profile once per episode")


def request(plan, beat):
    return dict(
        version=220,
        color=plan.get("color_profile", "agx"),
        hour=beat.get("time_of_day", plan.get("time_of_day")),
    )


def budget(cfg):
    h = cfg.get("hardware", {})
    name = cfg.get("profile", "QUICK")
    if (
        name in ("QUICK", "ECO", "LOW")
        or cfg.get("backend") == "cpu"
        or cfg.get("route") == "cycles"
        or h.get("power") == "battery"
        or h.get("available_mib", 0) < 3500
        or re.search(
            "llvmpipe|softpipe|swiftshader|swrast|software|basic render",
            cfg.get("device", {}).get("renderer", ""),
            re.I,
        )
    ):
        return "quick"
    level = {
        "INTEGRATED": 1,
        "ENTRY": 1,
        "MID": 2,
        "HIGH": 3,
        "WORKSTATION": 3,
        "BALANCED": 1,
        "PERFORMANCE": 2,
        "ULTRA": 3,
        "CLOUD": 1,
    }.get(name, 0)
    if (
        h["available_mib"] < 6500
        or cfg.get("probe_seconds", 0) > 6
        or cfg.get("warnings")
    ):
        level = min(level, 1)
    if cfg.get("budget_seconds") or cfg.get("render_quality") == "preview":
        level = min(level, 2)
    if any(g.get("free") is not None and g["free"] < 1100 for g in h.get("gpus", [])):
        level = min(level, 1)
    return BUDGETS[level]


def identity(level):
    config = os.getenv("OCIO", "")
    path = Path(config)
    try:
        digest = hashlib.sha256(path.read_bytes()).hexdigest() if config else "bundled"
    except OSError:
        # OCIO can also name a bundled configuration that is not a local file.
        digest = "config-" + hashlib.sha256(config.encode()).hexdigest()
    return dict(version=220, budget=level, ocio=digest)


def settings(level, look, weather, mood, req):
    tier = BUDGETS.index(level)
    inside = look in ("hall", "hall_night", "room", "interior")
    hour = req.get("hour")
    if hour is None:
        hour = {"sunrise": 7, "sunset": 17.5}.get(
            weather,
            {"morning": 8, "night": 22, "sunset": 17.5}.get(
                mood, {"night": 22, "hall_night": 22, "dusk": 17.5}.get(look, 13)
            ),
        )
    dark = hour < 6 or hour >= 19
    wet = not inside and weather in RAIN
    fog = not inside and weather in RAIN | {"fog", "dust", "snow"}
    return dict(
        budget=level,
        tier=tier,
        indoor=inside,
        wet=wet,
        weather=weather,
        mood=mood,
        hour=hour,
        dark=dark,
        custom_hour=req.get("hour") is not None,
        sun_elevation=round(max(9, 61 * math.sin(math.pi * (hour - 6) / 13)), 2),
        color=req.get("color", "agx"),
        surfaces=(6, 14, 32, 64)[tier],
        bump_limit=(1, 5, 16, 40)[tier],
        octaves=(1, 1.5, 2, 3)[tier],
        shadow_rays=(1, 1, 2, 3)[tier],
        ao_samples=(1, 2, 3, 4)[tier],
        volume=tier == 3 and fog,
        planar=tier == 3,
        sss=tier >= 2,
        wetness=0.65 if wet else 0,
        rim=(0.095 if dark or mood in ("horror", "mystery") else 0.058),
        bloom=(0.18, 0.24, 0.31, 0.38)[tier] * (1.25 if dark else 1),
    )


def evidence(record, level):
    return (
        level in BUDGETS
        and isinstance(record, dict)
        and record.get("versions") == VERSIONS
        and record.get("budget") == level
        and record.get("view")
        and isinstance(record.get("materials"), dict)
        and isinstance(record["materials"].get("examined"), int)
        and record["materials"]["examined"] > 0
        and record.get("shadows")
        and record.get("checked") is True
    )
