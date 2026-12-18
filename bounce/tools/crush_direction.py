"""Stage reaction cuts in memory after word alignment. Never rewrite the source plan."""
import math
import re


def split_line(text):
    if '"' in text or '“' in text:
        yield text
        return
    words = text.split()
    while len(words) > 7:
        end = next((i for i in range(6, 2, -1) if words[i-1].endswith((",", ":", ";"))), 5)
        yield " ".join(words[:end])
        words = words[end:]
    if words:
        yield " ".join(words)


EMOTIONS = [
    ("danger crash screamed stop help horror scared terrified", "double_take", "terror"),
    ("crush love kiss blushed date", "awkward_pause", "blushing"),
    ("angry furious shouted hate", "interrupt", "angry"),
    ("lost sad cried tears sorry", "slump", "sad"),
    ("lie lied lying secret nervous worried", "awkward_pause", "nervous"),
    ("suddenly jumped vanished froze shock", "double_take", "shock"),
    ("why what how confused", "shrug", "confused"),
    ("plan idea knew thought think", "chin_touch", "thinking"),
    ("won saved safe smiled happy laughed", "lean_forward", "happy"),
    ("decided must promised tried brave", "fist_clench", "determined"),
]
FALLBACK = [("explain", "thinking"), ("lean_forward", "determined"),
            ("chin_touch", "thinking"), ("shrug", "confused")]


def cue(beat, start, end, index):
    words = {word.lower().strip(".,!?'\"") for word, t in zip(beat["text"].split(), beat["_wt"])
             if start <= t - beat["_t0"] < end}
    for keys, gesture, face in EMOTIONS:
        if words.intersection(keys.split()):
            return gesture, face
    return FALLBACK[index % len(FALLBACK)]


def stage(beats, at, leads=(), settings=None):
    if settings:
        from acting_director import Director
        director = Director(settings, at)
    issues = []
    gestures = expressions = reactions = groups = slot = 0
    sizes = set()
    for i, b in enumerate(beats):
        duration = b["_t1"] - b["_t0"]
        actions = b.setdefault("do", [])
        names = list(b.get("place", {}))
        for action in actions:
            for key in ("who", "target", "to"):
                name = action.get(key)
                if isinstance(name, str) and name not in names:
                    names.append(name)
        if not names:
            if not b.get("props") and not b.get("shots"):
                issues.append(f"beat {i}: missing cast or prop staging")
            continue
        lead = next((a["who"] for a in actions if a.get("who") in names
                     and a["do"] not in ("face", "blink")), names[0])
        lead = next((name for name in names if name in leads), lead)
        names.remove(lead)
        names.insert(0, lead)
        locked = set(b.get("no_reaction", []))
        locked.update(a["who"] for a in actions if "who" in a and
                      a["do"] in ("sleep", "hide", "freeze", "dead", "disappear"))
        listeners = [n for n in names[1:] if n not in locked]
        groups += bool(listeners)
        moving = {a.get("who") for a in actions if a["do"] in
                  ("run", "walk", "jump", "fall", "fly", "scurry", "carry", "teleport")}
        shots = b.get("shots", [])
        # Replace repetitive medium coverage only. Keep object inserts and custom choreography.
        auto = not shots or all(s.get("size", "medium") == "medium" and
                                isinstance(s.get("on"), str) and s["on"] in names and
                                not (set(s) - {"on", "size", "at", "height", "az", "follow"})
                                for s in shots)
        count = max(1, round(duration / 1.55), math.ceil(duration / 2))
        step = duration / count
        generated = []
        original = list(actions)
        for j in range(count):
            t = j * step
            index = slot + j
            other = listeners[(i + j // 2) % len(listeners)] if listeners else None
            actor = other if other and (j % 2 or lead in locked) else lead
            gesture, face = cue(b, t, t + step, index)
            if actor != lead:
                gesture = "double_take" if face in ("shock", "terror") else "lean_forward"
            wide = (j == 0 and (i == 0 or lead in moving or index % 3 == 0))
            size = "medium" if wide or actor in moving else ("xclose" if index % 4 == 2 else "close")
            subject = [lead, other] if wide and other and lead not in moving else actor
            generated.append(dict(at=t, on=subject, size=size, az=0 if wide else (-14 if index % 2 else 10),
                                  height="chest" if size == "medium" else "shoulder",
                                  follow=actor in moving, amount=.10))
            if b.get("manual_direction") or step < .45:
                continue
            targets = [actor]
            if j == 0 and other and actor != other and (count == 1 or wide):
                targets.append(other)
            for name in targets:
                when = t + (.20 if name != actor else .06)
                length = min(1.05, t + step - when - .04)
                if name in locked or length < .35:
                    continue
                nearby = [a for a in actions if a["do"] not in ("speak", "blink", "look", "sfx")
                          and (name in (a.get("who"), a.get("target")) or
                               (settings and a["do"]=="give" and name==a.get("to")))
                          and at(b, a.get("at", 0), b["_t0"]) < when + length
                          and at(b, a.get("at", 0), b["_t0"]) +
                          float(a.get("duration", a.get("dur", 1.05))) > when]
                if any(a.get("face") or a["do"] in ("react", "gesture", "face", "shock",
                       "celebrate", "hug", "tremble", "high_five") for a in nearby):
                    continue
                event = dict(at=when, who=name, do="face", face=face)
                if name != lead:
                    event["face"] = {"nervous": "confused", "blushing": "surprised",
                                     "terror": "shock", "angry": "worried",
                                     "determined": "thinking"}.get(face, face)
                if name not in moving and not nearby:
                    event.update(do="gesture", gesture=gesture if name == actor else "double_take",
                                 duration=length, intensity=.86 if name == lead else .65)
                    if name != lead:
                        event["target"] = lead
                actions.append(event)
        if settings and not b.get("manual_direction"):
            director.direct(b, i, names, locked, moving, original, generated, auto)
        if auto and not b.get("manual_direction"):
            b["shots"] = generated
        slot += count
        if not b.get("manual_direction"):
            actions.sort(key=lambda a: at(b, a.get("at", 0), b["_t0"]))
        sizes.update(s.get("size", "medium") for s in b.get("shots", []))
        gestures += sum(a["do"] in ("gesture", "react") for a in actions)
        expressions += sum(bool(a.get("face")) or a["do"] == "react" for a in actions)
        reactions += any(a.get("who") in listeners and a["do"] in ("face","gesture","react")
                         for a in actions)
        times = sorted({0, duration, *b.get("_rests", []), *(at(b, a.get("at", 0), b["_t0"]) for a in actions
                                       if a["do"] not in ("blink", "sfx") and not a.get("_detail"))})
        cuts = sorted({0, duration, *(at(b, s.get("at", 0), b["_t0"]) for s in b.get("shots", []))})
        if any(y-x > 3.05 for x,y in zip(cuts, cuts[1:]) if y <= duration):
            issues.append(f"beat {i}: add a reaction cut or an insert")
        if any(y-x > 2.05 for x,y in zip(times, times[1:]) if x < duration and y <= duration):
            issues.append(f"beat {i}: over 2 seconds without an action or reaction")
    if slot >= 4:
        if gestures < slot * .45:
            issues.append("Add more character gestures")
        if expressions < slot * .6:
            issues.append("Add more facial reactions")
        if len(sizes) < 2 or not sizes.intersection({"close", "xclose"}):
            issues.append("Vary shot sizes and include close reactions")
        elif slot >= 10 and not {"medium", "close", "xclose"}.issubset(sizes) and not any(
                isinstance(size, (int, float)) for size in sizes):
            issues.append("Include medium, close and extreme close shots")
        if groups and reactions < groups * .5:
            issues.append("Stage more listener reactions")
    if settings:
        issues.extend(director.review(beats))
    return issues
