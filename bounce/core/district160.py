"""Neighborhood addresses and structured editions of interactive prop designs."""

from collections import defaultdict

# Every address has an existing staging contract and distinct architecture.
DISTRICTS = {
    "school": (
        25,
        "library science_lab teachers_lounge principal_office nurse_room auditorium music_room sports_storage school_rooftop",
    ),
    "home": (
        30,
        "living_room kitchen bathroom garage backyard basement attic polly_room rex_room finn_room",
    ),
    "city": (25, "town_square bank town_hall bridge parking bus_stop garden"),
    "mall": (20, "mall toy_store electronics_store minimarket supermarket"),
    "dining": (23, "restaurant cafe kitchen"),
    "hospital": (19, "nurse_room science_lab principal_office teachers_lounge"),
    "police": (14, "police_station principal_office garage basement"),
    "industry": (15, "garage gas_station harbor sports_storage"),
    "nature": (25, "forest mountains beach garden lake river campsite soccer_field"),
    "transport": (5, "bus_stop terminal train_station airport harbor"),
    "fantasy": (12, "castle shadow_dimension dream_world time_room upside_down_world"),
    "secret": (7, "secret_lab abandoned_house abandoned_city cave tunnel"),
}
STREETS = "cedar maple willow birch juniper coral blossom oak copper maplewood".split()
PROFILES = ("studio", "heritage", "metro", "coastal", "summit", "orchard")
VARIANTS = defaultdict(list)
BRANCHES = defaultdict(list)


def extend(items, locations):
    # Preserve canonical interaction dimensions, mass and moving channels.
    for index, (name, source) in enumerate(
        [(k, v) for k, v in items.items() if not v["wear"]]
    ):
        for style, edition in enumerate(PROFILES[: 6 if index < 200 else 5]):
            key = edition + "_" + name
            if key in items:
                raise ValueError(key)
            items[key] = dict(source, base160=name, style160=style)
            VARIANTS[name].append(key)
    for district, (n, bases) in DISTRICTS.items():
        bases = bases.split()
        for i in range(n):
            parent = bases[i % len(bases)]
            street = STREETS[i // len(bases)]
            name = f"{street}_{district}_{parent}"
            if name in locations:
                raise ValueError(name)
            spec = locations[parent]
            details = [VARIANTS[k][i % len(VARIANTS[k])] for k in spec["details"]]
            locations[name] = dict(
                spec, base160=parent, district=district, address=i, details=details
            )
            if spec["group"] == district or district in (
                "dining",
                "mall",
                "transport",
                "city",
                "nature",
                "fantasy",
                "secret",
            ):
                BRANCHES[parent].append(name)
