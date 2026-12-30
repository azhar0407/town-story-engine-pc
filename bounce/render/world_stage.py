"""V26/28/32. Modular sets with protected centre stage, cutaways and moving backgrounds."""

import math
import random
import bpy
import sets as S
import proplib
from world_catalog import table_style, LOCATIONS, PALETTE, CHAIR


def key(ob, attribute, frame, value):
    setattr(ob, attribute, value)
    ob.keyframe_insert(attribute, frame=frame)


def place(name, x, y, z=0, yaw=0, scale=1):
    root = proplib.build(name)
    root.location = (x, y, z)
    root.rotation_euler.z = math.radians(yaw)
    root.scale = (scale,) * 3
    return root


def decorate(name, lk):
    address = name
    spec = LOCATIONS[address]
    name = spec.get("base160",address)
    arch = spec["arch"]
    cfg = lk.get("world35", {})
    rng = random.Random(cfg.get("seed", 7))
    n, fps = lk.get("panel_timing", (48, 24))
    layout = cfg.get("layout", "rows")
    outside = spec["outdoor"]
    accent = S.mat("Accent", spec["accent"])
    paint = S.mat("Paint", cfg.get("paint", spec["accent"]))
    cream = S.mat("Stucco", "#f9e9cb")
    ink = S.mat("Steel", "#263451", 0.3)
    wood = S.mat("Timber", "#a66740")
    light = S.mat("WarmLight", "#ffe2a6", emit=1.3)
    glass = S.mat("Glass", "#425389" if lk.get("night") else "#97dffc", 0.18, 0.35)
    turf = S.mat("Hill", "#619a61" if cfg.get("weather") != "snow" else "#effbff")
    water = S.mat("Sea", "#3297b2", 0.09)
    colors = [S.mat("Confetti", "#" + v) for v in PALETTE]
    b = S.Batch("District")
    if "address" in spec:
        import detail160
        detail160.architecture(b,spec,lk,wood,ink,glass,accent,light)
    if cfg.get("city160") and outside and "rain" in cfg.get("weather",""):
        wet=S.mat("Rainwater","#6d829a",.105,spec=.65)
        for j in range(7):
            b.box(((-1)**j*rng.uniform(3.6,11),rng.uniform(-6,4),.015),(rng.uniform(.55,2),rng.uniform(.33,1.05),.014),wet)
    wild = arch in ("woods", "camp", "alpine", "river", "pitch")
    ground = (
        turf
        if wild
        else S.mat("Ground", "#e6c285" if name == "beach" else "#a1adbf" if outside else "#eed6b3")
    )
    S.plane("Ground", -180, -180, 180, 180, 0, ground)
    if not outside:
        for j in range(-10, 11):
            b.box((0, j * 1.5, 0.004), (37, 0.022, 0.008), wood)
        for side in (-1, 1):
            wall = S.Batch("Wainscot")
            wall.box((side * 18, 0, 6), (0.4, 28, 12), cream)
            for j in range(-3, 4):
                wall.box((side * 17.74, j * 4, 5), (0.18, 3.55, 6), glass)
                wall.box((side * 17.6, j * 4, 2), (0.32, 3.9, 0.26), paint)
            S.cutaway(wall.build(), (side * 18, 0, 0), (-side, 0, 0))
        roof = S.box("Ceiling", (0, 0, 12.18), (36, 27, 0.25), cream, bevel=0)
        S.cutaway([roof], (0, 0, 12), (0, 0, -1))
        for x in (-6, 0, 6):
            S.box("CeilingLight", (x, -7, 11.94), (3.5, 1.55, 0.18), light, bevel=0.04)
        S.point((-3, -4, 8), "#ffe8c5", 680, 4)
        wall = S.Batch("Facade")
        wall.box(
            (0, -13, 6), (36, 0.36, 12), ink if arch in ("void", "tube", "cellar", "grotto") else cream
        )
        wall.box((0, -12.7, 1.75), (36, 0.36, 3.5), accent)
        wall.box((0, -12.5, 3.5), (36, 0.24, 0.22), paint)
        for x in range(-16, 17, 4):
            wall.box(
                (x, -12.45, 5.7),
                (0.24, 0.32, 11.4),
                wood if arch in ("loft", "study", "cozy", "stacks") else paint,
            )
        count = cfg.get("windows", 4)
        if arch in ("lab", "clinic", "tile", "store", "shop", "diner"):
            for i in range(7):
                wall.box((0, -12.39, 4 + i), (36, 0.04, 0.045), accent)
            for x in range(-17, 18):
                wall.box((x, -12.38, 7), (0.04, 0.04, 6), accent)
        if arch in ("civic", "keep", "arcade", "platform", "stage"):
            for x in (-14, -10, 10, 14):
                wall.cone((x, -11.8, 0), 0.76, 0.65, 11, cream, 12)
                wall.box((x, -11.8, 10.5), (2.2, 2.2, 0.8), accent)
            for j in range(11):
                a = math.pi * j / 10
                wall.box((7 * math.cos(a), -12, 5 + 5 * math.sin(a)), (2.3, 0.7, 1.35), accent)
        if arch == "stage":
            for x in (-15, -12, -9, 9, 12, 15):
                wall.cone((x, -10.9, 0), 1.45, 1.7, 11, accent, 10)
        elif arch in ("void", "grotto", "tube", "cellar"):
            for j in range(38):
                x = rng.uniform(-17, 17)
                wall.cone(
                    (x, -11.6, 0),
                    rng.uniform(0.6, 1.6),
                    0,
                    rng.uniform(3, 10),
                    rng.choice([ink, accent, paint]),
                    5,
                )
                wall.box((x, -10.55, rng.uniform(3, 11)), (0.11, 0.11, 0.11), light)
        else:
            if arch == "cabin":
                count = 7
            for j in range(count):
                x = (j - (count - 1) / 2) * 29 / count
                width = min(6, 24 / count)
                wall.box((x, -12.12, 6.6), (width + 0.45, 0.38, 5.25), ink)
                wall.box((x, -11.9, 6.6), (width, 0.15, 4.86), glass)
                wall.box((x, -11.8, 6.6), (0.11, 0.18, 5), cream)
                wall.box((x, -11.8, 6.6), (width, 0.18, 0.12), cream)
                if arch == "cabin":
                    wall.box((x, -11.6, 9.6), (width + 1, 0.67, 0.58), light)
                if arch in ("cozy", "lounge", "loft", "study", "stacks"):
                    for side in (-1, 1):
                        wall.box((x + side * width * 0.47, -11.54, 6.4), (0.63, 0.45, 6.4), paint)
            for side in (-1, 1):
                wall.box((side * 15, -11.4, 6.4), (3, 0.2, 4), cream)
                for j in range(4):
                    wall.box(
                        (side * 15, -11.25, 5 + j * 0.84),
                        (rng.uniform(1, 2.6), 0.12, 0.52),
                        rng.choice(colors),
                    )
        if arch in ("shop", "arcade", "diner"):
            for j in range(-17, 18):
                wall.box((j, -11.3, 9), (1, 2, 0.85), accent if j % 2 else cream)
            for side in (-1, 1):
                door = S.box("SlidingDoor", (side * 1.65 + 9, -11.1, 3.55), (3.3, 0.3, 7.1), glass)
                for f, t in [(1, 1.65), (n * 0.35, 4.6), (n * 0.7, 4.6), (n, 1.65)]:
                    key(door, "location", f, (side * t + 9, -11.1, 3.55))
        if arch == "inverted":
            for x in (-11, -6, 6, 11):
                item = place(rng.choice(["chair", "houseplant", "cafe_table"]), x, -9, 10)
                item.rotation_euler.x = math.pi
        if arch == "loft":
            for x in range(-16, 17, 4):
                wall.box((x, 0, 10 - 0.015 * x * x), (0.52, 29, 0.6), wood)
        S.cutaway(wall.build(), (0, -13, 0), (0, 1, 0))
        S.point((0, -7, 8), spec["accent"], 450, 3)
    else:
        for i in range(26):
            a = i * math.tau / 26
            x, y = 52 * math.cos(a), 52 * math.sin(a)
            if wild or arch == "coast":
                b.cone(
                    (x, y, -0.15),
                    13,
                    0,
                    rng.uniform(10, 34 if arch == "alpine" else 19),
                    rng.choice([turf, turf, accent]),
                )
            else:
                high = rng.uniform(8, 29)
                b.box((x, y, high / 2), (10, 9, high), rng.choice([cream, paint, accent]))
                for j in range(2, int(high) - 1, 3):
                    for off in (-3, 0, 3):
                        b.box(
                            (x + off, y + 4.56, j),
                            (1.55, 0.16, 1.66),
                            light if rng.random() < 0.52 else glass,
                        )
        if arch in ("coast", "river", "docks", "bridge"):
            b.box((0, -27, 0.01), (86, 31, 0.02), water)
            for j in range(120):
                b.box(
                    (rng.uniform(-40, 40), rng.uniform(-40, -12), 0.03),
                    (rng.uniform(0.6, 4), 0.11, 0.025),
                    glass,
                )
            if arch in ("bridge", "docks"):
                for j in range(-14, 15):
                    b.box((1.45 * j, -0.5, 0.02), (1.42, 23, 0.04), wood)
        if arch in ("roof", "bridge", "docks"):
            for x in range(-24, 25, 3):
                b.box((x, -11, 1.55), (0.24, 0.32, 3.1), ink)
            b.box((0, -11, 3.2), (49, 0.38, 0.36), accent)
        if wild:
            for i in range(17):
                x = rng.uniform(-25, 25)
                y = rng.uniform(-32, -14)
                S.lowpoly_pine(b, x, y, rng.uniform(0.8, 1.55), turf, wood)
            if arch == "pitch":
                for x in (-6, 6):
                    b.box((x, -11, 3), (0.36, 0.36, 6), cream)
                b.box((0, -11, 6), (12, 0.36, 0.36), cream)
                for j in range(23):
                    b.box((j * 0.5 - 5.5, -11, 3), (0.04, 0.06, 6), cream)
        if arch in ("street", "plaza", "forecourt", "ruins"):
            traffic(b, n, fps, ink, cream, arch, name)
        if arch == "camp":
            for j in range(5):
                b.cone((-3 + j * 0.3, -7, 0), 0.45, 0, rng.uniform(0.7, 1.8), light)
            S.point((-2.4, -7, 1), "#ff772f", 380, 1)
        for j in range(5):
            bird = S.box("Bird", (0, 0, 0), (0.5, 0.24, 0.16), ink, bevel=0.06)
            bird["distant_bird_55"] = j+1
            bird["rate_55"] = fps
            for f in range(1, n + 6, 5):
                key(
                    bird,
                    "location",
                    f,
                    (-14 + f / fps * 4 + j, -17 - j, 9 + j * 0.58 + math.sin(f * 0.28 + j) * 0.4),
                )
                key(bird, "rotation_euler", f, (0, 0.4 * math.sin(f * 0.6), 0))
    if layout == "festival":
        for j in range(-14, 15):
            b.cone((j, -8, 7.2 + 0.01 * j * j), 0.008, 0.5, 0.83, rng.choice(colors), 3)
    b.build()
    # Preserve two physical interaction marks. Keep incidental decor off the centre line.
    roots = []

    def prop(*args):
        obj = place(*args)
        roots.append(obj)
        return obj

    # In portrait framing the first six studs either side of the actor carry the location.
    if arch == "stacks":
        for x in (-4.8, 0, 4.8):
            prop("bookcase", x, -10.6, 0, 0, 1.22)
    if arch in (
        "shop",
        "diner",
        "lab",
        "study",
        "clinic",
        "store",
        "tile",
        "lounge",
        "cozy",
        "cabin",
        "platform",
        "cellar",
    ):
        motif = {
            "shop": "pantry",
            "diner": "menu_board",
            "lab": "potion_shelf",
            "study": "notice_board",
            "clinic": "supply_shelf",
            "store": "storage_locker",
            "tile": "mirror",
            "lounge": "houseplant",
            "cozy": "notice_board",
            "cabin": "route_map",
            "platform": "timetable",
            "cellar": "crate_rack",
        }[arch]
        prop(
            motif,
            -3.6,
            -10.7,
            4.25 if motif.endswith("board") or motif in ("route_map", "timetable") else 0,
            0,
            0.97,
        )
        if arch == "diner":
            for x in (1.8, 4.2):
                S.box("Cable", (x, -7, 9.88), (0.08, 0.08, 4), ink)
                S.box("Pendant", (x, -7, 7.77), (1.38, 1.38, 0.81), light, bevel=0.32)
                S.point((x, -7, 7.2), "#ffb969", 130, 1)
            prop("pantry", 3.4, -10.6)
        elif arch == "lab":
            prop("time_machine" if name == "secret_lab" else "server_rack", 3.5, -10.8, 0, 0, 1.52)
            for j in range(4):
                S.box("Strip", (-3.55, -9.81, 1.2 + j * 1.8), (3.8, 0.12, 0.09), light, bevel=0.01)
    if name == "bus_stop":
        for x in (-4, 4):
            S.box("Shelter", (x, -10, 3.8), (0.24, 0.36, 7.6), ink)
        S.box("Shelter", (0, -9.2, 7.78), (9.3, 3, 0.43), accent)
        S.box("ShelterLight", (0, -9.1, 7.49), (7.3, 0.22, 0.13), light)
        prop("route_map", -2.3, -9.8, 3.55, 0, 0.69)
        prop("bus_sign", 3.6, -7, 0, 0, 1.16)
    if name == "campsite":
        prop("scout_tent", 3.85, -6, 0, 18, 1.2)
    if name == "beach":
        prop("beach_ball", -3.3, -3, 0, 0, 1.6)
        prop("beach_tent", 4.9, -7, 0, 20, 1.3)
    if "address" in spec:
        # Reuse already converted, data-only scenery with its original materials.
        models={"school":15077805709,"mall":10904552162,"dining":10904552162,
                "city":15077974482,"home":16368315268 if outside else 15077805709,
                "nature":9053621191,"transport":9523877223,"police":15077805709,
                "hospital":10904552162,"industry":9523877223}
        model=models.get(spec["district"])
        if model:
            lib=S._models()
            scale=min(1,5.9/max(lib.size(model)))
            x=6.2 if spec["address"]%2==0 else -6.2
            roots.append(lib.place(model,(x,-6.4,0),yaw=15 if x>0 else -15,scale=scale))
    # Interaction furniture is requested by the planner or replaced by location-specific scenery.
    style = table_style(name)
    if cfg.get("seat", bool(style)):
        prop("chair", *CHAIR[:2])
    if cfg.get("table", bool(style)):
        prop(
            style or ("picnic_table" if wild else "writing_desk"), 0, -8
        )
    for j, item in enumerate(cfg.get("details", spec["details"][:3])):
        z = 3 if layout != "floating" else 4 + j * 0.42
        if not cfg.get("table", bool(style)) and layout != "floating":
            prop(item, (-5, 5, -6)[j], -4 - j * 0.78, 0, rng.randint(-30, 30), 0.86)
            continue
        obj = prop(
            item, [-1.74, 1.74, -0.87][j], -8.45 if j == 2 else -7.56, z, rng.randint(-19, 19), 0.58
        )
        if layout == "floating":
            for f in range(1, n + 6, 5):
                key(obj, "location", f, (*obj.location[:2], z + 0.24 * math.sin(f * 0.09 + j)))
    if not outside or name == "bus_stop":
        sign = bpy.data.curves.new("Location", "FONT")
        label_words=address.split("_")
        if "address" in spec and label_words[1]==label_words[2]:
            label_words.pop(1)
        sign.body = " ".join(label_words).upper()
        sign.align_x = "CENTER"
        sign.align_y = "CENTER"
        sign.size = min(1.15, 14 / len(sign.body))
        sign.extrude = 0.016
        sign.materials.append(light)
        label = bpy.data.objects.new("Location", sign)
        bpy.context.scene.collection.objects.link(label)
        label.rotation_euler = (math.pi / 2, 0, math.pi)
        height = 8.6 if name == "bus_stop" else 9.1
        label.location = (0, -9.18, height)
        S.box("Marquee", (0, -9.42, height), (10, 0.3, 1.57), ink if name == "bus_stop" else accent)
    for i, item in enumerate(spec["landmarks"]):
        side = (-1, 1)[i ^ int(cfg.get("mirrored", False))]
        x = {"clusters": 6.6, "rows": 10, "exam": 12, "festival": 9, "messy": 8}.get(layout, 8)
        obj = prop(
            item,
            side * x,
            -8.65 if layout != "messy" else -7.7,
            0,
            side * (22 if layout == "clusters" else 6),
            0.83 if item == "airport_bus" else 1,
        )
        for o in obj.children:
            if o.get("channel") == "leaves":
                for f in range(1, n + 6, 5):
                    key(o, "rotation_euler", f, (0, math.sin(f * 0.13) * 0.13, 0))
    if arch in ("stacks", "shop", "store", "cabin", "platform", "lab", "diner"):
        for side in (-1, 1):
            for j in range(2):
                prop(
                    {
                        "cabin": "cabin_seat",
                        "platform": "waiting_bench",
                        "diner": "diner_booth",
                        "lab": "lab_table",
                    }.get(arch, spec["landmarks"][0]),
                    side * 14,
                    -2 + j * 6,
                    0,
                    side * 90,
                    0.81,
                )
    bpy.context.view_layer.update()
    for obj in roots:
        # These are set dressing, separate from the interactive prop collection.
        if not obj.animation_data and not obj.parent:
            for part in obj.children:
                if part.type == "MESH" and not part.animation_data:
                    part["decor55"] = True
        S.occluder(list(obj.children), update=False)


def traffic(b, n, fps, ink, cream, arch, name):
    b.box((0, -16, 0.01), (85, 9, 0.02), ink)
    for x in range(-36, 37, 6):
        b.box((x, -16, 0.035), (3, 0.15, 0.02), cream)
    if arch == "ruins":
        return
    b.box((5, -11, 3), (0.22, 0.22, 6), ink)
    b.box((5, -11, 6), (1, 0.65, 2.7), ink)
    for j, tint in enumerate(("#ff3724", "#ffb224", "#43ff71")):
        lamp = S.box(
            "Signal", (5, -10.63, 6.75 - 0.75 * j), (0.58, 0.09, 0.55), S.mat("Signal", tint, emit=2)
        )
        for f in range(1, n + 1):
            phase = (f - 1) / fps % 6
            active = 0 if phase < 2 else 2 if phase < 5.3 else 1
            key(lamp, "hide_render", f, j != active)
    car = place("city_bus" if name == "bus_stop" else "taxi", 0, -14)
    for f, x in [(1, -11), (fps * 0.8, -3), (fps * 2, -3), (fps * 5, 28)]:
        key(car, "location", f, (x, -14, 0.05))
        for wheel in car.children:
            if wheel.get("channel")=="wheel":
                key(wheel,"rotation_euler",f,(math.pi/2,(x+11)/.65,0))
    other = place("compact_car", 0, -18, 0, 180)
    for f, x in [(1, 23), (fps * 5, -29)]:
        key(other, "location", f, (x, -18, 0.05))
        for wheel in other.children:
            if wheel.get("channel")=="wheel":
                key(wheel,"rotation_euler",f,(math.pi/2,(23-x)/.65,0))
