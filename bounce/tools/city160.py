"""Persistent residents, catalog-only wardrobe and shot-level inspection."""

import random
from functools import lru_cache
from zlib import crc32
import catalog160 as catalog

VERSIONS = list(range(111, 161))
DENSITY = {
    "QUICK": (3, 6),
    "LOW": (4, 8),
    "INTEGRATED": (5, 12),
    "ENTRY": (5, 12),
    "MID": (8, 20),
    "HIGH": (15, 35),
    "WORKSTATION": (25, 60),
}
JOBS = {
    "schoolboy": (40, "ben dex jax kai milo red remy theo"),
    "schoolgirl": (40, "ivy lily mia nora tess skye"),
    "educator": (15, "teacher miss_hart principal"),
    "neighbor": (40, "dad ivy ben red tess remy lily jax"),
    "retired": (15, "grandma gary grandma_rose"),
    "security": (15, "principal principal_cole"),
    "medical": (15, "doctor"),
    "merchant": (20, "lunchlady pizza_guy teacher"),
    "builder": (10, "dad_rain dex"),
    "driver": (10, "fogg pizza_guy"),
    "athlete": (15, "ben mia milo lily"),
    "festival": (15, "santa mrsclaus holly pip doctor_suit"),
}
HEADS = "ben dad dex doctor fogg gary grandma ivy jax kai lily lunchlady mayor mia milo nora pizza_guy principal red remy skye teacher tess theo".split()
STYLES = {
    "uniform": "zoe teacher",
    "sports": "ben mia milo lily",
    "sleep": "dad tess",
    "rain": "dad_rain",
    "beach": "lily skye ben",
    "winter": "dad red tess grandma",
    "formal": "principal mayor teacher miss_hart",
    "camping": "ivy jax dex",
    "hospital": "doctor",
    "graduation": "principal teacher miss_hart",
}
SEASONS = {
    "winter": "winter",
    "autumn": "camping",
    "spring": "sports",
    "summer": "beach",
    "christmas": "festival",
}


@lru_cache(maxsize=1)
def registry():
    result = {}
    used = set()
    for job, (count, options) in JOBS.items():
        pairs = [(h, b) for h in HEADS for b in options.split() if h != b]
        random.Random(job).shuffle(pairs)
        for head, look in pairs:
            d = catalog.library()[1]
            signature = (
                tuple(sorted(d[head]["accessories"])),
                d[look]["shirt"],
                d[look]["pants"],
            )
            if signature in used:
                continue
            used.add(signature)
            key = f"resident_{len(result) + 1:03}"
            result[key] = dict(job=job, head=head, look=look)
            count -= 1
            if not count:
                break
        if count:
            raise ValueError(f"Insufficient distinct looks for {job}")
    return result


def pool(S, plan, b):
    import world_catalog

    place = world_catalog.LOCATIONS.get(S.set, {})
    group = place.get("district", place.get("group", ""))
    if S.set.startswith("school_") or S.set in ("classroom", "cafeteria"):
        group = "school"
    jobs = {
        "school": "schoolboy schoolgirl educator",
        "medical": "medical",
        "hospital": "medical",
        "police": "security",
        "transport": "driver",
        "industry": "builder",
        "mall": "merchant",
        "dining": "merchant",
        "fantasy": "festival",
        "sports": "athlete",
    }.get(group, "neighbor retired driver").split()
    base = place.get("base160", S.set)
    if base in (
        "hospital",
        "nurse_room",
        "police_station",
        "soccer_field",
        "restaurant",
        "cafe",
    ):
        jobs = [
            dict(
                police_station="security",
                soccer_field="athlete",
                restaurant="merchant",
                cafe="merchant",
            ).get(base, "medical")
        ]
    keys = list(registry())
    seed = str(plan.p.get("city_seed", "town")) + S.set
    rng = random.Random(seed)
    rng.shuffle(keys)
    keys.sort(key=lambda k: registry()[k]["job"] not in jobs)
    priority = b.get("residents", [])
    if len(set(priority)) != len(priority) or any(
        k not in registry() for k in priority
    ):
        raise ValueError("Use unique resident IDs from the registry")
    # Alternate occupations and favor distinct silhouettes at the front of a crowd.
    if group == "school":
        keys.sort(key=lambda k: registry()[k]["job"] not in ("schoolgirl", "schoolboy"))
    first, seen = [], set()
    for k in keys:
        head = registry()[k]["head"]
        if head not in seen and registry()[k]["job"] in jobs:
            first.append(k)
            seen.add(head)
    return list(dict.fromkeys(priority + first + keys))


def populate(S, plan, b, info, i, actors, available):
    import crowd, act

    tier = plan.p.get("city_profile", "QUICK")
    lo, limit = DENSITY[tier]
    lanes, spots = info.get("lanes"), info.get("spots")
    if any(type(v) != int or v < 0 for v in b.get("life", [])):
        raise ValueError("Use non-negative integer life counts")
    if S.set == "classroom":
        return classroom(
            S, b, [k for k in available if k not in {a.avatar for a in S.actors}], lo
        )
    if not (lanes or spots):
        return
    count = lo + crc32((S.set + str(plan.p.get("city_seed", "town"))).encode()) % (
        limit - lo + 1
    )
    walkers, groups = b.get(
        "life",
        [count * 2 // 3 if lanes else 0, count - count * 2 // 3 if lanes else count],
    )
    used = {a.avatar for a in S.actors}
    available = [key for key in available if key not in used]
    budget = max(0, limit - sum(k in registry() for k in used))
    xs = [a.value("root.x", 0) for a in actors.values()] or [0]
    ys = [a.value("root.y", 0) for a in actors.values()] or [0]
    keep = (min(xs) - 7, min(ys) - 3, max(xs) + 7, max(ys) + 3)
    seed = crc32(S.set.encode())
    moving = (
        crowd.walkers(
            S,
            0,
            S.duration,
            n=min(walkers, budget),
            seed=seed,
            keep_out=keep,
            avatars=available,
        )
        if lanes
        else []
    )
    static = (
        crowd.groups(
            S,
            0,
            S.duration,
            n=min(groups, budget - len(moving)),
            seed=seed + 1,
            avatars=available,
        )
        if spots
        else []
    )
    newcomers = moving + static
    available = iter(available)
    # Reserve the path of every authored actor. Yield a crossing lane to the earlier resident.
    reserved = [a for a in S.actors if a not in newcomers]
    steps = max(2, int(S.duration * 6))

    def path(a):
        return [
            (
                a.value("root.x", j * S.duration / steps),
                a.value("root.y", j * S.duration / steps),
            )
            for j in range(steps + 1)
        ]

    paths = [path(a) for a in reserved]
    standing = []
    for a in newcomers:
        p = path(a)
        if any(
            (x - u) ** 2 + (y - v) ** 2 < 2.45**2
            for q in paths
            for (x, y), (u, v) in zip(p, q)
        ):
            S.actors.remove(a)
            continue
        a.avatar = next(available)
        paths.append(p)
        if a in static:
            standing.append(a)
            if len(standing) % 2 == 0:
                act.look(standing[-2], 0.15, turn=23, nod=-4)
                act.look(a, 0.24, turn=-23, nod=3)
            if S.duration > 1:
                act.pose(
                    a,
                    0.38,
                    {
                        "security": "arms_crossed",
                        "athlete": "hips",
                        "merchant": "shrug",
                    }.get(registry()[a.avatar]["job"], "hips"),
                )
        event = next(
            (
                e
                for e in b.get("_studio110", {}).get("events", [])
                if e["op"] in ("damage", "burst", "transform", "reveal")
            ),
            None,
        )
        if event:
            reaction = event["t"] + 0.14 + 0.055 * (len(paths) % 4)
            if reaction < S.duration:
                a.face(reaction, "shock")
                a.face(reaction + 0.78, "neutral")


def outfit(plan, b, actor):
    world = b.get("_world", {})
    context = world.get("outfits", {}).get(actor.name)
    season = plan.p.get("season")
    if season and season not in SEASONS:
        raise ValueError("Unknown season")
    if season and context not in ("rain", "hospital", "graduation", "formal"):
        context = SEASONS[season]
    wardrobe = plan.p.get("wardrobe", {}).get(actor.name, {})
    chosen = b.get("catalog_looks", {}).get(
        actor.name, wardrobe.get(context, wardrobe.get("default"))
    )
    if chosen:
        return chosen
    if context == "uniform" and actor.avatar in (
        "miss_hart",
        "principal_cole",
        "mom",
        "grandma_rose",
        "mayor_grant",
    ):
        return actor.avatar
    if context == "festival":
        options = JOBS["festival"][1]
    elif context in STYLES:
        options = STYLES[context]
    else:
        return actor.avatar
    # Stable across camera changes. No random reassignment on resume.
    return random.Random(actor.avatar + context).choice(options.split())


def bind(S, plan, b):
    cast = {}
    fallbacks = []
    residents = {}
    for actor in S.actors:
        key = actor.avatar
        if key in registry():
            if not getattr(actor, "extra", False) or key in residents:
                raise ValueError("Invalid or duplicate NPC")
            r = registry()[key]
            residents[key] = r["job"]
            cast[actor.name] = catalog.bind(r["head"], r["look"])
        else:
            selected = outfit(plan, b, actor)
            try:
                cast[actor.name] = catalog.bind(key, selected)
            except FileNotFoundError:
                if (
                    selected == key
                    or actor.name in b.get("catalog_looks", {})
                    or actor.name in plan.p.get("wardrobe", {})
                ):
                    raise
                cast[actor.name] = catalog.bind(key, key)
                fallbacks.append(dict(actor=actor.name, missing=selected, used=key))
    models = []
    for model in b.get("store_models", []):
        import math

        receipt = catalog.model(model["id"])
        x, y, z = model["pos"]
        yaw, scale = model.get("yaw", 0), model.get("scale", 1)
        if (
            not all(math.isfinite(v) for v in (x, y, z, yaw, scale))
            or not 0 < scale <= 20
            or z < 0
        ):
            raise ValueError("Invalid model placement")
        if abs(x) < 6 + scale * max(receipt["size"][:2]) / 2 and y > -8:
            raise ValueError("Keep large Creator Store models clear of the acting zone")
        models.append(dict(id=model["id"], pos=[x, y, z], yaw=yaw, scale=scale))
    S.performance["city160"] = dict(
        versions=VERSIONS,
        cast=cast,
        residents=residents,
        fallbacks=fallbacks,
        models=models,
        profile=plan.p.get("city_profile", "QUICK"),
    )


def audit(data, i):
    city = data["performance"].get("city160", {})
    actors = data["actors"]
    if city.get("versions") != VERSIONS or set(city.get("cast", {})) != set(actors):
        raise ValueError(f"beat {i}: incomplete city or wardrobe evidence")
    residents = {}
    for name, key in actors.items():
        row = city["cast"][name]
        catalog.resolve(row)
        if key in registry():
            r = registry()[key]
            if key in residents or (row["head"], row["look"]) != (r["head"], r["look"]):
                raise ValueError("NPC mismatch")
            residents[key] = r["job"]
        elif row["head"] != key:
            raise ValueError("Character identity mismatch")
    if residents != city["residents"]:
        raise ValueError("Resident list mismatch")
    return dict(beat=i, **city)


def inspect_pixels(data, folder, row):
    """Measure cast visibility and contrast in projected torso crops at three instants."""
    import shots
    from PIL import Image, ImageStat

    frames = data["frames"]
    counts = {name: 0 for name in data["actors"]}
    samples = []
    for j in sorted({0, len(frames) // 2, len(frames) - 1}):
        f = frames[j]
        if not f["actors"]:
            continue
        with Image.open(folder / f"{j + 1:04d}.png") as im:
            for name, state in f["actors"].items():
                if not state["vis"]:
                    continue
                x, y, z = state["loc"]
                u, v, depth = shots.project(
                    f["cam"], (x, y, z + 3 * state.get("scale110", 1))
                )
                if depth < 0.1 or not (0.05 < u < 0.95 and 0.05 < v < 0.95):
                    continue
                counts[name] += 1
                w, h = im.size
                a, b = round(w * u), round(h * v)
                radius = max(2, round(0.045 * w))
                patch = im.crop(
                    (a - radius, b - radius, a + radius, b + radius)
                ).convert("L")
                samples.append(
                    dict(
                        frame=j + 1,
                        actor=name,
                        luma=round(ImageStat.Stat(patch).mean[0], 1),
                        contrast=round(ImageStat.Stat(patch).stddev[0], 1),
                    )
                )
    row.update(projected=counts, samples=samples)
    row["warnings"] = [
        f"Missing automatic look {item['missing']}, used original for {item['actor']}"
        for item in row.get("fallbacks", [])
    ]
    if row["residents"] and not any(
        counts[n] for n, k in data["actors"].items() if k in row["residents"]
    ):
        row["warnings"].append("no NPC torso projected in the three samples")
    for name in counts:
        regions = [r for r in samples if r["actor"] == name]
        if regions and all(r["luma"] < 8 or r["luma"] > 249 for r in regions):
            row["warnings"].append(f"inspect clipped wardrobe lighting on {name}")


def classroom(S, b, available, limit):
    """Seat classmates on existing fixed desks without adding substitute chairs."""
    import propinfo, sit

    reserved = {d.get("on") for d in b.get("do", []) if isinstance(d.get("on"), str)}
    world = b.get("_world", {})
    if not world.get("fixed_desks") and world.get("layout", "rows") not in (
        "rows",
        "computers",
        "chalkboard",
        "festival",
    ):
        return
    n = min(sum(b.get("life", [limit, 0])), limit, len(available))
    if n <= 0 or b.get("followers"):
        return
    import crowd

    for j in (2, 3, 1, 4, 5, 8):
        key = f"desk{j}"
        if key in reserved:
            continue
        seat = propinfo.seat("classroom", key)
        if any(
            (a.value("root.x", t) - seat["x"]) ** 2
            + (a.value("root.y", t) - seat["y"]) ** 2
            < 9
            for a in S.actors
            for t in (0, S.duration * 0.5, S.duration)
        ):
            continue
        a = S.actor(
            crowd._name(S),
            avatar=available.pop(0),
            x=seat["x"],
            y=seat["y"],
            yaw=seat["yaw"],
        )
        a.extra = True
        sit.sit(a, -1, seat=dict(seat, box=False))
        sit.sit_idle(a, 0, S.duration)
        n -= 1
        if not n:
            break
