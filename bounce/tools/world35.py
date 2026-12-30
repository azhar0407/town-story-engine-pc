"""V34–35. Episode-local decisions, history of completed productions and literal staging."""

import json
import math
from copy import deepcopy
import os
import random
import re
import sqlite3
import tempfile
from pathlib import Path
from zlib import crc32

if __name__ == "__main__":
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core"))

import propinfo
import setinfo
from world_catalog import table_style, ITEMS, LOCATIONS, OUTFITS, WEATHER, LAYOUTS, PALETTE
from world_motion import compile_events
from district160 import BRANCHES,VARIANTS
PROP_INDEX={}
for _key,_value in ITEMS.items():
    if not _value["wear"]:
        PROP_INDEX.setdefault(_key.split("_")[0],[]).append((_key,_key))

VERSIONS = list(range(26, 36))
CAMERAS = "wide push reveal high low hold".split()
RAIN = {"light_rain", "heavy_rain", "thunderstorm"}
ALIASES = {
    "school": ["school_front", "school_hall", "classroom"],
    "home": ["living_room", "kitchen", "bedroom"],
    "road": ["town_square", "bus_stop", "driveway"],
    "gift shop": ["toy_store", "mall"],
    "alarm clock": ["bedroom"],
    "woke up": ["bedroom"],
    "breakfast": ["dining_room", "kitchen"],
    "polly's room": ["polly_room"],
    "rex's room": ["rex_room"],
    "finn's room": ["finn_room"],
    "house": ["living_room", "driveway", "kitchen"],
    "soccer practice": ["soccer_field"],
    "principal's office": ["principal_office"],
    "coffee shop": ["cafe"],
    "music class": ["music_room"],
    "restroom": ["school_restroom"],
    "lab": ["science_lab"],
    "rooftop": ["school_rooftop"],
    "station": ["train_station"],
    "bus": ["bus_interior"],
    "train": ["train_interior"],
    "plane": ["plane_interior"],
    "dining table": ["dining_room"],
    "town": ["town_square", "garden", "park", "cafe", "mall", "bridge", "library", "bus_stop"],
}
NEG = {
    "no",
    "never",
    "without",
    "not",
    "didn't",
    "wasn't",
    "don't",
    "couldn't",
    "wouldn't",
    "cant",
    "can't",
}
NOUNS = {
    "book": "textbook",
    "bag": "school_bag",
    "bottle": "water_bottle",
    "present": "gift",
    "balloon": "party_balloon",
    "door": "front_door",
    "phone": "smartphone",
    "ball": "basketball",
    "car": "compact_car",
    "cake": "chocolate_cake",
}
VERBS = {
    "opened": "open",
    "closed": "close",
    "locked": "lock",
    "unlocked": "unlock",
    "unzipped": "unzip",
    "flipped": "flip",
    "read": "read",
    "ate": "eat",
    "bit": "bite",
    "drank": "drink",
    "poured": "pour",
    "pushed": "push",
    "pulled": "pull",
    "cracked": "crack",
    "shattered": "shatter",
    "popped": "pop",
    "threw": "throw",
    "rolled": "roll",
    "dropped": "drop",
    "unwrapped": "unwrap",
    "bounced": "bounce",
}


def atomic(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False, encoding="utf8") as out:
        json.dump(value, out, indent=2)
    os.replace(out.name, path)


def dbfile(clip):
    return Path(clip).resolve().parent / "production_history" / "world35.sqlite"


def history(clip):
    db = dbfile(clip)
    if not db.exists():
        return []
    with sqlite3.connect(db) as con:
        return [
            json.loads(r[0])
            for r in con.execute(
                "SELECT data FROM episodes WHERE name != ? ORDER BY rowid DESC LIMIT 40",
                (Path(clip).name,),
            )
        ]


def record(clip, report):
    db = dbfile(clip)
    db.parent.mkdir(exist_ok=True)
    with sqlite3.connect(db, timeout=30) as con:
        con.execute("CREATE TABLE IF NOT EXISTS episodes(name TEXT UNIQUE,data TEXT NOT NULL)")
        con.execute(
            "INSERT OR REPLACE INTO episodes VALUES(?,?)",
            (Path(clip).name, json.dumps(report["patterns"])),
        )


def snapshot(clip):
    path = Path(clip) / "world_snapshot.json"
    if not path.exists():
        atomic(path, history(clip))
    return json.loads(path.read_bytes())


def tokens(line):
    return [re.sub("[^a-z0-9']", "", w.lower().replace("’", "'")) for w in line.split()]


def occurrences(words, phrase):
    key = phrase.replace("_", " ").split()
    for i in range(len(words) - len(key) + 1):
        if words[i : i + len(key)] == key and not NEG.intersection(words[max(0, i - 4) : i]):
            yield i


def pick(options, avoid, rng):
    return rng.choice([v for v in options if v not in avoid] or list(options))


def setting(words, last, avoid, rng):
    matches = []
    for key, options in [*ALIASES.items(), *((n, [n]) for n in setinfo.SETS)]:
        if key == "town":
            continue
        for i in occurrences(words, key):
            matches.append((len(key.replace("_", " ").split()), i, options))
    if matches:
        opts = max(matches, key=lambda x: x[:2])[2]
        return last if last in opts else pick(opts, avoid, rng)
    return last or pick(ALIASES["town"], avoid, rng)


def dressing(spec, recent, rng):
    """Keep one landmark detail. Rotate compatible secondary pieces within the same context."""
    if not spec:
        return []
    defaults = spec["details"]
    anchors = [pick(defaults, recent, rng)]
    related = {
        "book": "diary atlas comic workbook sketchbook yearbook textbook novel journal",
        "fruit": "apple green_apple orange peach pear lemon plum lime",
        "cup": "mint_tea coffee berry_tea cola matcha mango_tea taro_tea iced_latte cocoa milkshake",
        "cake": "carrot_cake strawberry_cake blueberry_cake pistachio_cake cheesecake chocolate_cake",
        "donut": "honey_donut berry_donut matcha_donut sugar_donut cherry_donut chocolate_donut",
        "bottle": "water_bottle orange_juice strawberry_milk sports_drink smoothie lemonade mineral_water",
        "flask": "potion serum antidote test_tube elixir medicine vial",
        "bag": "school_bag suitcase purse shoulder_bag satchel camera_bag briefcase",
        "ball": "volleyball basketball dodgeball tennis_ball rubber_ball baseball",
        "pen": "pencil fountain_pen highlighter paintbrush crayon gel_pen",
        "tool": "hammer mallet wrench crowbar",
        "optic": "binoculars field_glasses rangefinder",
        "phone": "smartphone pager music_player radio stopwatch",
    }
    pool = list(defaults)
    for name in defaults:
        pool.extend(related.get(ITEMS[name]["shape"], "").split())
    pool = list(dict.fromkeys(pool))
    while len(anchors) < min(3, len(pool)):
        choices = [v for v in pool if v not in anchors]
        fresh = [v for v in choices if v not in recent] or choices
        shapes = {ITEMS[v]["shape"] for v in anchors}
        anchors.append(rng.choice([v for v in fresh if ITEMS[v]["shape"] not in shapes] or fresh))
    return anchors


def patterns(beats):
    def unique(values):
        return list(dict.fromkeys(v for v in values if v))

    return dict(
        opening=[beats[0].get("set")],
        hook=[" ".join(tokens(beats[0]["text"])[3:9])],
        climax=[
            next((b["set"] for b in reversed(beats) if b.get("story_role")=="climax" and b.get("set")), None)
            or next((b.get("set") for b in reversed(beats[:-1]) if b.get("key_beat")), beats[-1].get("set"))
        ],
        locations=unique(b.get("set") for b in beats),
        props=unique(
            v
            for b in beats
            for v in [
                *[p.get("prop") for p in b.get("props", [])],
                *[a.get("item") for a in b.get("do", [])],
                *b.get("_world", {}).get("details", []),
            ]
        ),
        camera=unique(b.get("_world", {}).get("camera", b.get("cinema_shot")) for b in beats),
        actions=unique(
            a.get("gesture", a.get("do", a.get("action")))
            for b in beats
            for a in b.get("do", []) + b.get("prop_actions", [])
        ),
        weather=unique(b.get("_world", {}).get("weather", b.get("weather")) for b in beats),
        layouts=unique(b.get("_world", {}).get("layout", b.get("layout")) for b in beats),
    )


def report(beats, prior):
    return score(patterns(beats), prior, [b["_world"] for b in beats])


def score(current, prior, stages):
    scores = {}
    for key, values in current.items():
        old = {v for row in prior[: 10 if key == "props" else 5] for v in row.get(key, [])}
        known = set(values) - {None, ""}
        scores[key] = round(100 * len(known - old) / len(known)) if known and old else None
    valid = [s for s in scores.values() if s is not None]
    risk = round(100 - sum(valid) / len(valid)) if valid else None
    notes = []
    if scores["hook"] == 0:
        notes.append("Opening line repeated in last five episodes")
    if scores["climax"] == 0:
        notes.append("Climax location repeated in last five episodes")
    if scores["opening"] == 0:
        notes.append("Opening location repeated in last five episodes")
    if current["props"] and any(current["props"][0] in e["props"] for e in prior[:10]):
        notes.append("First prop repeated in last ten episodes")
    if len(stages) >= 6 and not 3 <= len(current["locations"]) <= 6:
        notes.append("Review location variety and continuity")
    if prior and len(set(current["props"]) - {p for row in prior[:10] for p in row["props"]}) < 3:
        notes.append("Fewer than three fresh props")
    return dict(
        versions=VERSIONS,
        episodes_compared=len(prior),
        patterns=current,
        novelty_percent=scores,
        repetition_risk_percent=risk,
        review=notes,
        beats=stages,
    )


def evidence(plan, folder):
    """Resolve the same static set and prop evidence for preflight without creating any timed actions."""
    plan = deepcopy(plan)
    prior = snapshot(folder) if Path(folder).is_dir() else []
    rng = random.Random(crc32(str(plan.get("world_seed", Path(folder).name)).encode()))
    last = None
    if __package__:
        from . import studio110
    else:
        import studio110
    for i, b in enumerate(plan["beats"]):
        b.setdefault("events110",studio110.infer(b))
        if b.get("set", "auto") == "auto":
            words = tokens(b["text"])
            avoid = {v for row in prior[:5] for v in row.get("locations" if i else "opening", [])}
            b["set"] = setting(words, last, avoid, rng)
            infer_props(b, words, static=True)
        last = b["set"]
    return plan


def infer_props(b, words, static=False):
    if any(e["op"] in ("write","draw","strike","mark","attempt") for e in b.get("events110",b.get("_studio110",{}).get("events",[]))):
        return
    if b.get("props") or b.get("prop_actions") or b.get("do") or b.get("interactions"):
        return
    matches = []
    for key, name in [*NOUNS.items(), *(entry for token in dict.fromkeys(words) for entry in PROP_INDEX.get(token,()))]:
        for i in occurrences(words, key):
            if words[i : i + 2] in (["gift", "shop"], ["coffee", "shop"]):
                continue
            matches.append((i, -len(key), name))
    if not matches:
        return
    i, _, name = min(matches)
    info = ITEMS[name]
    prop = dict(prop=name, name=name)
    if info["hand"] and b["set"] in LOCATIONS:
        prop.update(on="world_table", x=0)
    else:
        prop["pos"] = [-5, -2, 0]
    b["props"] = [prop]
    if static:
        return
    for j in range(max(i - 4, 0), i):
        verb = VERBS.get(words[j])
        if verb not in info["interactions"] or NEG.intersection(words[max(0, j - 4) : j]):
            continue
        if b["_t1"] - b["_wt"][j] < 0.72:
            continue
        e = dict(target=name, action=verb, at=f"w{j}")
        role = next(
            (n for n in b.get("place", {}) if j and words[j - 1] in (n, "i" if n == "hero" else n)), None
        )
        if verb in ("throw", "bounce", "roll", "drop"):
            prop.pop("on", None)
            prop["pos"] = [-3, -1, 3.25 if verb in ("throw", "drop") else 0]
        if role and info["hand"] and verb not in ("throw", "bounce", "roll", "drop"):
            x, y, yaw = b["place"][role][:3]
            a = math.radians(yaw)
            pos = [
                x + 1.5 * math.cos(a) - 1.46 * math.sin(a),
                y + 1.5 * math.sin(a) + 1.46 * math.cos(a),
                3.25 - info["size"][2] / 2,
            ]
            prop.pop("on", None)
            prop.update(pos=pos, yaw=yaw)
            b["_world"]["prop_stand"] = pos
            e["who"] = role
        b["prop_actions"] = [e]
        break


def actions(b, memory, clock, fps=24):
    groups = {}
    for event in b.get("prop_actions", []):
        groups.setdefault(event["target"], []).append(event)
    for prop in b.get("props", []):
        name = prop.get("prop")
        if name not in ITEMS:
            continue
        label = prop.get("name", name)
        key = prop.get("persistent_id")
        state = memory.get(key, {})
        if state.get("model", name) != name:
            raise ValueError("Changed persistent prop model")
        if prop.get("on"):
            prop["pos"] = list(propinfo.place_on(b["set"], prop["on"], prop.get("x"), prop.get("y")))
        elif key and "pos" not in prop and "pos" in state:
            prop.update(pos=state["pos"], yaw=state["yaw"])
        if "pos" not in prop:
            raise ValueError(f"First appearance of {name} needs pos or on")
        prop["pos"] = (list(prop["pos"]) + [0])[:3]
        events = groups.pop(label, [])
        if events and sum(p.get("name", p.get("prop")) == label for p in b["props"]) != 1:
            raise ValueError("Ambiguous target " + label)
        result = compile_events(prop, events, state, clock, b["_t1"] - b["_t0"], fps)
        if key:
            x, y, z = prop["pos"]
            yaw = prop.get("yaw", 0)
            if prop.get("path"):
                _, x, y, yaw, *rest = prop["path"][-1]
                if rest:
                    z = rest[0]
            memory[key] = dict(result, pos=[x, y, z], yaw=yaw, model=name)
        for e, event in zip(sorted(events, key=lambda a: clock(a["at"])), prop["events"]):
            who = e.get("who")
            if event["op"] in ("board", "exit"):
                if who not in b.get("place", {}):
                    raise ValueError("Place rider in beat")
                event["who"] = who
            elif event["op"] in ("sit", "stand", "drive", "stop"):
                if who and e["action"] in ("sit", "stand"):
                    b.setdefault("do", []).append(
                        dict(
                            who=who, do="stand" if e["action"] != "sit" else "sit", at=e["at"], on=label
                        )
                    )
            elif who:
                b.setdefault("interactions", []).append(
                    dict(
                        kind="reach",
                        who=who,
                        at=e["at"],
                        duration=e.get("duration", 0.65),
                        prop_name=label,
                        weight=min(1, ITEMS[name]["mass"] / 5),
                    )
                )
            b.setdefault("sfx", []).append(
                ["pop" if event["op"] == "pop" else ITEMS[name]["sound"], e["at"], 0.32]
            )
    if groups:
        raise ValueError("Missing World target " + str(list(groups)))


def prepare(plan, at):
    p = plan.p
    beats = p["beats"]
    if not beats:
        return
    prior = snapshot(plan.clip)

    def recent(key, count=5):
        return {v for row in prior[:count] for v in row.get(key, [])}

    seed = crc32(str(p.get("world_seed", Path(plan.clip).name)).encode())
    rng = random.Random(seed)
    camera_rng = random.Random(seed + 1)
    memory = {}
    places = {}
    addresses = {}
    last = None
    def route(line):
        cues = set(tokens(line))
        if cues & {"ran","chased","chase","escaped","running"}: return "pursuit"
        if cues & {"hid","hidden","secret","hiding"}: return "hide"
        if cues & {"experiment","mixed","lab","drawing","drew"}: return "workbench"
        return None
    for i, b in enumerate(beats):
        words = tokens(b["text"])
        auto = b.get("set", "auto") == "auto"
        if auto:
            b["set"] = setting(words, last, recent("opening") if not i else recent("locations"), rng)
        loc = b["set"]
        if auto and p.get("city_version")==160 and loc in BRANCHES and loc in recent("locations"):
            if loc not in addresses:
                addresses[loc]=pick(BRANCHES[loc],recent("locations"),rng)
            loc=b["set"]=addresses[loc]
        arriving = loc != last
        last = loc
        if loc not in setinfo.SETS and loc.removesuffix("_night") not in setinfo.SETS:
            raise ValueError("Unknown set " + loc)
        spec = LOCATIONS.get(loc, {})
        outside = spec.get(
            "outdoor", loc in ("baseplate", "driveway", "school_front", "park", "playground")
        )
        if loc not in places:
            variant = crc32(loc.encode(), seed)
            local = random.Random(variant)
            layouts = LAYOUTS[:7] if loc == "classroom" else ["rows", "clusters", "messy", "exam"]
            layout = b.get(
                "layout", "festival" if "festival" in words else pick(layouts, recent("layouts"), local)
            )
            path=route(b["text"]) if "_studio110" in b else None
            if path and "layout" not in b and loc=="classroom":
                layout={"pursuit":"exam","hide":"clusters","workbench":"chalkboard"}[path]
            details = dressing(spec, recent("props", 10), local)
            if p.get("city_version")==160:
                details=[local.choice(VARIANTS[k]) if j and k in VARIANTS else k for j,k in enumerate(details)]
            use_table = bool(table_style(loc))
            places[loc] = dict(
                seed=variant,
                route=path,
                layout=layout,
                table=use_table,
                seat=use_table,
                paint="#" + local.choice(PALETTE),
                windows=local.randint(2, 6),
                details=details,
                mirrored=bool(local.randrange(2)),
                outside=outside,
            )
        world = b["_world"] = dict(places[loc], city160=p.get("city_version")==160, versions=VERSIONS, location=loc, auto=auto)
        world.update(
            recent_gestures=sorted(recent("actions", 2)),
            establish=arriving
            and loc in LOCATIONS
            and not b.get("cinema_shot")
            and not b.get("shots")
            and not b.get("interactions")
            and not b.get("prop_actions")
            and not b.get("do"),
        )
        if loc == "classroom":
            world["fixed_desks"] = any(
                a.get("do") == "sit" and a.get("on", "").startswith("desk")
                for beat in beats
                for a in beat.get("do", [])
            )
            if world["fixed_desks"] and world["layout"] == "empty_rain":
                raise ValueError("Cannot sit at empty desks")
        if b.get("layout", world["layout"]) != world["layout"] or world["layout"] not in LAYOUTS:
            raise ValueError("Specify one layout at the first appearance of each set")
        weather = next(
            (
                w
                for w in [*WEATHER, "rain", "snowing", "raining", "windy"]
                if any(True for _ in occurrences(words, w))
            ),
            None,
        )
        weather = {
            "rain": "light_rain",
            "raining": "light_rain",
            "snowing": "snow",
            "windy": "wind",
        }.get(weather, weather)
        default = (
            pick(["clear", "clouds", "wind"], recent("weather"), random.Random(seed))
            if outside
            else "clear"
        )
        world["weather"] = w = b.get(
            "weather",
            weather
            or p.get(
                "weather",
                places[loc].get("weather", "light_rain" if world["layout"] == "empty_rain" else default),
            ),
        )
        places[loc]["weather"] = w
        if w not in WEATHER:
            raise ValueError("Unknown weather " + str(w))
        if w in ("sunrise", "sunset") or world["layout"] == "night" or "night" in words:
            b.setdefault("lighting", {"sunrise": "morning", "sunset": "sunset"}.get(w, "night"))
        elif spec.get("group") == "mystery":
            b.setdefault("lighting", "mystery")
        camera = pick(
            CAMERAS,
            recent("camera") | {v.get("_world", {}).get("camera") for v in beats[:i]},
            camera_rng,
        )
        world["camera"] = b.get("cinema_shot", camera)
        if auto:
            infer_props(b, words)
        if b.get("prop_actions"):
            world["establish"] = False
        if world["establish"]:
            world["camera"] = "establish"
        if b.get("reset_memory") or not p.get("continuity", True):
            memory.clear()

        def clock(ref):
            if isinstance(ref, str) and (
                not re.fullmatch(r"w\d+([+-][\d.]+)?", ref)
                or int(re.match(r"w(\d+)", ref)[1]) >= len(words)
            ):
                raise ValueError("Bad prop action clock")
            return at(b, ref, b["_t0"])

        actions(b, memory, clock, getattr(plan, "fps", 24))
        context = {
            "beach": "beach",
            "mountains": "winter",
            "campsite": "camping",
            "nurse_room": "hospital",
            "soccer_field": "sports",
            "town_hall": "formal",
        }.get(spec.get("base160",loc))
        if spec.get("district",spec.get("group")) == "school":
            context = context or "uniform"
        if "graduation" in words:
            context = "graduation"
        if "sleep" in words or "pajamas" in words:
            context = "sleep"
        if outside and w in RAIN:
            context = "rain"
        if outside and w == "snow":
            context = "winter"
        world["outfits"] = {}
        for actor in b.get("place", {}):
            outfit = b.get("outfits", {}).get(actor, b.get("outfit", p.get("outfit", context)))
            if outfit:
                if outfit not in OUTFITS:
                    raise ValueError("Unknown outfit " + str(outfit))
                world["outfits"][actor] = outfit
        hero = next((n for n in b.get("place", {}) if p["cast"].get(n, n) == "noir"), None)
        if (
            hero
            and outside
            and w in RAIN
            and not b.get("do")
            and not b.get("interactions")
            and not NEG.intersection(words)
            and not any(p.get("prop") == "umbrella" for p in b.get("props", []))
        ):
            b["do"] = [dict(who=hero, do="hold", item="umbrella", at=0)]
    # Reserve the same furniture across visits, including when only a later beat uses a mark.
    tables = {b["set"] for b in beats if any(pr.get("on") == "world_table" for pr in b.get("props", []))}
    chairs = {b["set"] for b in beats if any(a.get("on") == "world_chair" for a in b.get("do", []))}
    for b in beats:
        if b["set"] in tables:
            b["_world"]["table"] = True
        if b["set"] in chairs:
            b["_world"]["seat"] = True
    plan.world_report = report(beats, prior)


def animate(scene, frames, cfg):
    """Passenger pose follows the actual vehicle path. Protect manually staged performances."""
    from shot_check import _prop_at
    import math

    world = scene.performance["world35"]
    if world["outside"] and world["weather"] in RAIN | {"wind", "snow", "lightning"}:
        for f in frames:
            for actor in cfg["cast"]:
                if (
                    actor in cfg["fixed"]
                    or actor in cfg["authored"]
                    or any(e["who"] == actor for e in cfg["contacts"])
                ):
                    continue
                s = f["actors"][actor]
                a = f["t"] + cfg["start"]
                s["joints"]["Head"][0] -= 0.043 + 0.023 * math.cos(4 * a)
                s["joints"]["Torso"][1] += 0.027 * math.sin(3 * a)
    for p in scene.props:
        if ITEMS.get(p.get("prop"), {}).get("shape") not in ("vehicle", "bus"):
            continue
        for f in frames:
            rider = p.get("initial", {}).get("rider")
            amount = float(bool(rider))
            for event in p.get("events", []):
                if f["t"] < event["at"]:
                    break
                if event["op"] not in ("board", "exit"):
                    continue
                u = min(1, (f["t"] - event["at"]) / event["duration"])
                rider = event["who"]
                amount = u if event["op"] == "board" else 1 - u
            if not amount or rider not in f["actors"]:
                continue
            s = f["actors"][rider]
            x, y, z, yaw = _prop_at(p, f["t"])
            a = math.radians(yaw)
            goal = [x - 0.55 * math.cos(a), y - 0.55 * math.sin(a), z + 0.72]
            s["loc"] = [v + (t - v) * amount for v, t in zip(s["loc"], goal)]
            s["yaw"] += (a - math.pi / 2 - s["yaw"]) * amount
            for leg in ("Left Leg", "Right Leg"):
                s["joints"][leg][0] += amount * 1.42


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Import completed clip folders, oldest first")
    parser.add_argument("clips", nargs="+", type=Path)
    for clip in parser.parse_args().clips:
        saved = clip / "world_report.json"
        data = (
            json.loads(saved.read_bytes())
            if saved.exists()
            else dict(patterns=patterns(json.loads((clip / "plan.json").read_bytes())["beats"]))
        )
        record(clip, data)
        print("Imported", clip.name)
