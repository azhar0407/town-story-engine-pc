"""Production direction pass. Input plans stay immutable on disk; all clocks are beat local."""

import re
from pathlib import Path

FEATURES = ("life", "face", "body", "camera", "lighting", "world", "interaction", "audio", "story", "qc")
PRESETS = (
    "morning",
    "school_day",
    "sunset",
    "romantic",
    "mystery",
    "horror",
    "sad",
    "comedy",
    "night",
    "dramatic",
)
MOTIVES = {
    "hide": ("secret secretly hide hid hiding blush blushed", "romantic", "blushing"),
    "flee": ("scared afraid panic screamed terror terrified", "horror", "terror"),
    "discover": ("realized discovered saw suddenly revealed", "mystery", "shock"),
    "challenge": ("angry yelled shouted furious", "dramatic", "angry"),
    "comfort": ("lost lonely cried sad tears", "sad", "sad"),
    "celebrate": ("laughed funny won smiled", "comedy", "happy"),
    "listen": ("", "school_day", "neutral"),
}
CONTACTS = {"handshake", "pat", "hug", "push", "pull", "two_hands", "reach", "door", "locker"}


def dependencies():
    root = Path(__file__).resolve().parents[1]
    for folder in ("core", "camera", "tools", "moves", "render", "../audio_tools"):
        yield from sorted((root / folder).glob("*.py"))


def enabled(p):
    return p.get("cinematic") is True or isinstance(p.get("cinematic"), dict)


def features(p):
    if not enabled(p):
        return set()
    opts = p["cinematic"] if isinstance(p["cinematic"], dict) else {}
    unknown = set(opts) - set(FEATURES)
    if unknown or any(type(v) is not bool for v in opts.values()):
        raise ValueError("cinematic accepts boolean switches only: " + ", ".join(FEATURES))
    return {f for f in FEATURES if opts.get(f, True)}


def prepare(plan):
    p = plan.p
    flags = features(p)
    if not flags:
        return
    if not plan.v10:
        raise ValueError("cinematic needs expressive crush_jumps V10 or V11")
    seed = p.get("episode_state", {})
    memory = {n: [mood, 0] for n, mood in seed.get("emotions", {}).items()}
    props = {(s, k): v for s, items in seed.get("props", {}).items() for k, v in items.items()}
    bonds = dict(seed.get("affinity", {}))
    for index, b in enumerate(p["beats"]):
        if not p.get("continuity", True) or b.get("reset_memory"):
            memory.clear()
            props.clear()
            bonds.clear()
        if b.get("manual_direction"):
            memory.clear()
            props.clear()
            continue
        cast = p["cast"]
        names = list(b.get("place", {}))
        hero = next((n for n in names if cast.get(n, n) == "noir"), None)
        words = re.findall(r"[a-z’']+", b["text"].lower())
        motive = "listen"
        if "story" in flags:
            for j, w in enumerate(words):
                if set(words[max(0, j - 3) : j]) & {
                    "not",
                    "never",
                    "no",
                    "didn't",
                    "didn’t",
                    "wasn't",
                    "wasn’t",
                }:
                    continue
                found = next((m for m, (keys, _, _) in MOTIVES.items() if w in keys.split()), None)
                if found:
                    motive = found
                    break
        cue = b.get("direction_cue", {}) if "story" in flags else {}
        if not isinstance(cue, dict) or cue.get("intent", "listen") not in MOTIVES:
            raise ValueError(f"beat {index}: unknown direction cue")
        motive = cue.get("intent", motive)
        _, light, emotion = MOTIVES[motive]
        subject = cue.get("who") or next(
            (n for n in names if cast.get(n, n).split("_")[-1] in words), hero or next(iter(names), None)
        )
        if subject and subject not in names:
            raise ValueError(f"beat {index}: unplaced subject {subject}")
        peak = cue.get("at")
        if peak is None:
            peak = "w%d" % next(
                (
                    j
                    for j, w in enumerate(b["text"].lower().split())
                    if w.strip('.,!?"') in MOTIVES[motive][0].split()
                ),
                0,
            )
        partner = cue.get(
            "other", hero if hero != subject else next((n for n in names if n != subject), None)
        )
        if partner and (partner not in names or partner == subject):
            raise ValueError(f"beat {index}: invalid listener {partner}")
        pair = "|".join(sorted(cast.get(n, n) for n in (subject, partner) if n))
        if "story" in flags:
            bonds[pair] = max(-3, min(3, bonds.get(pair, 0) + cue.get("affinity", 0)))
        light = b.get("lighting", light)
        if light not in PRESETS:
            raise ValueError(f"beat {index}: unknown lighting {light}")
        if b.get("interactions") and "interaction" in flags:
            for event in b["interactions"]:
                if (
                    event["kind"] in ("pat", "hug", "handshake", "push", "pull")
                    and event.get("other") in names
                ):
                    a, b_name = event["who"], event["other"]
                    key = "|".join(sorted(cast.get(n, n) for n in (a, b_name)))
                    if "story" in flags:
                        sign = -1 if event["kind"] in ("push", "pull") else 1
                        bonds[key] = max(-3, min(3, bonds.get(key, 0) + sign))
        b["_cine"] = dict(
            acting_version=p["acting_version"],
            features=sorted(flags),
            intent=motive,
            subject=subject,
            partner=partner,
            affinity=bonds.get(pair, 0),
            peak=peak,
            emotion=emotion,
            lighting=light,
            memory={n: memory[cast.get(n, n)] for n in names if cast.get(n, n) in memory},
            manual_camera=bool(b.get("shots")),
            authored=[dict(a) for a in b.get("do", [])],
        )
        if "story" in flags:
            if subject and emotion != "neutral":
                memory[cast.get(subject, subject)] = [emotion, b["_t1"]]
            for a in b.get("do", []):
                if a.get("face") and a.get("who"):
                    memory[cast.get(a["who"], a["who"])] = [a["face"], b["_t1"]]
        if "world" in flags:
            location = b.get("set", "baseplate")
            for prop in b.get("props", []):
                if "persistent_id" not in prop:
                    continue
                key = (location, prop["persistent_id"])
                if key in props and not ("pos" in prop or "on" in prop):
                    prior = props[key]
                    prop.update(pos=prior["pos"], yaw=prior.get("yaw", 0))
                if prop.get("path"):
                    t, x, y, yaw, *z = prop["path"][-1]
                    props[key] = dict(
                        pos=[x, y, z[0] if z else (prop.get("pos", []) + [0] * 3)[2]], yaw=yaw
                    )
                elif "pos" in prop:
                    props[key] = dict(pos=prop["pos"], yaw=prop.get("yaw", 0))

        continuity = dict(
            emotions={n: entry[0] for n, entry in memory.items()}, affinity=dict(bonds), props={}
        )
        for (location, key), record in props.items():
            continuity["props"].setdefault(location, {})[key] = record
        b["_cine"]["episode_state"] = continuity


def coverage(beat, shots, lines, duration):
    # Refine just one available reaction cut after the reveal. Never steal
    # dialogue, timed action, protected faces, the opening or the last shot.
    cfg = beat.get("_cine")
    if not cfg or not {"story", "camera"} <= set(cfg["features"]) or cfg["manual_camera"]:
        return
    if (
        cfg["intent"] == "listen"
        or not cfg["partner"]
        or beat.get("interactions")
        or beat.get("_actions9")
    ):
        return
    from plan_story import _at

    peak = _at(beat, cfg["peak"], beat["_t0"])
    for j, shot in enumerate(shots[1:-1], 1):
        start, end = shot["at"], shots[j + 1]["at"]
        if not peak + 0.13 <= start <= peak + 0.89 or end - start < 0.46:
            continue
        if any(shot.get(k) for k in ("phase9", "phase10", "over", "follow")) or not shot.get("repair10"):
            continue
        if any(x < end and y > start for x, y, _ in lines):
            continue
        if any(c["important"] and c["at"] < end and c["end"] > start for c in beat["_protected"]):
            continue
        shot.update(
            on=cfg["partner"],
            size="close",
            move="push",
            amount=0.032,
            height="shoulder",
            phase24="response",
        )
        break


def bind(scene, beat, actors, at):
    if "_cine" not in beat:
        return
    cfg = dict(beat["_cine"])
    flags = cfg["features"]
    cfg.update(
        start=beat["_t0"],
        key=bool(beat.get("key_beat")),
        protected=beat.get("_protected", []),
        fixed=beat.get("_fixed9", []),
        moves=beat.get("_moves9", []),
        cast=list(actors),
        blink=beat.get("blink", True),
        locked_camera=bool(cfg["manual_camera"] or beat.get("_actions9") or beat.get("_points8")),
        contacts=[],
        world_events=[],
        quiet=[],
        shot=beat.get("cinema_shot", "auto"),
    )
    cfg["authored"] = {a["who"]: a["do"] for a in cfg["authored"] if a.get("who")}
    cfg["held"] = [n for n, a in actors.items() if getattr(a, "held", None)]

    def clock(value):
        if isinstance(value, str) and (
            not re.fullmatch(r"w[0-9]+(?:[+-][.0-9]+)?", value)
            or int(re.match(r"w([0-9]+)", value)[1]) >= len(beat["_wt"])
        ):
            raise ValueError("Invalid cinematic clock " + value)
        return at(value)

    cfg["peak"] = clock(beat["_cine"]["peak"])
    if "interaction" in flags:
        used = []
        for req in beat.get("interactions", []):
            kind, who = req["kind"], req["who"]
            other = req.get("other")
            if kind not in CONTACTS or who not in actors or other == who:
                raise ValueError(f"Invalid interaction {req}")
            if kind in ("pat", "hug", "handshake", "push", "pull") and other not in actors:
                raise ValueError(f"Missing interaction partner: {req}")
            if kind in ("reach", "two_hands") and "prop_name" in req:
                matches = [
                    p
                    for p in scene.props
                    if p.get("name") == req["prop_name"] and p.get("kind") == "lib"
                ]
                if len(matches) != 1:
                    raise ValueError("Expected one named library prop")
                prop = matches[0]
                req = dict(
                    req, prop_path=prop, target=prop["pos"], width=req.get("width", prop["size"][0])
                )
            if kind in ("reach", "two_hands", "door", "locker") and len(req.get("target", [])) != 3:
                raise ValueError("Expected a 3D target for " + kind)
            t, d = clock(req["at"]), float(req.get("duration", 1))
            if not (d >= 0.3 and 0 <= t < t + d <= scene.duration + 0.001):
                raise ValueError(f"Interaction outside beat: {req}")
            members = {n for n in (who, other) if n}
            if members & (set(cfg["fixed"]) | set(cfg["held"]) | set(cfg["authored"])) or any(
                members & names and t < end and t + d > start for names, start, end in used
            ):
                raise ValueError("Overlapping or locked interaction: " + kind)
            used.append((members, t, t + d))
            cfg["contacts"].append(dict(req, at=t, duration=d))
    if "world" in flags:
        for event in beat.get("world_events", []):
            if event["kind"] not in ("sound", "door", "locker"):
                raise ValueError("Unsupported world event " + event["kind"])
            cfg["world_events"].append(
                dict(event, at=clock(event["at"]), duration=event.get("duration", 1.5))
            )
    for event in cfg["world_events"] + cfg["contacts"]:
        if event["kind"] in ("door", "locker"):
            if scene.set != "school_hall" or len(event.get("target", [])) != 3 or event["duration"] <= 0:
                raise ValueError("School panels require a school_hall handle and a positive duration")
    if "audio" in flags:
        cfg["quiet"] = [[clock(a), clock(b)] for a, b in beat.get("silence", [])]
        if any(not 0 <= a < b <= scene.duration for a, b in cfg["quiet"]):
            raise ValueError("Silence must fit in the current beat")
    scene.performance["cinematic"] = cfg
    if "story" in flags and cfg["subject"]:
        cfg["arc"] = dict(
            setup=max(0, cfg["peak"] - 0.28),
            action=cfg["peak"],
            response=min(scene.duration, cfg["peak"] + 0.23),
            payoff=min(scene.duration, cfg["peak"] + 0.96),
        )
    if "body" in flags:
        hair = scene.performance.setdefault("hair", {})
        for n in actors:
            hair.setdefault(n, 0.14)


def apply(scene, frames, fps):
    from direction_cine import direct, inspect
    from performance_cine import animate

    cfg = scene.performance["cinematic"]
    if not frames:
        return
    animate(scene, frames, cfg, fps)
    if "world35" in scene.performance:
        import world35
        world35.animate(scene, frames, cfg)
    studio = scene.performance.get("studio110")
    if studio:
        from choreography110 import perform
        perform(scene,frames,cfg,studio,fps)
    direct(scene, frames, cfg, fps)
    if studio:
        from choreography110 import review
        review(frames,studio,fps)
    if "qc" in cfg["features"]:
        cfg["review"] = inspect(scene, frames, cfg, fps)
