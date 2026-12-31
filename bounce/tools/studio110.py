"""Compile word-linked events to a deterministic per-beat state. No voice or file I/O here."""

import math
import re
from copy import deepcopy

VERSIONS = list(range(81, 111))
PALETTE = dict(
    blue="#1276ef",
    pink="#fb4b99",
    purple="#9232d6",
    green="#119452",
    gold="#ffb20a",
    red="#e02626",
    normal=None,
)
FORMS = {
    "normal": 1,
    "giant": 1.45,
    "tiny": 0.62,
    "wings": 1,
    "tail": 1,
    "ribbon": 1,
    "cable": 1,
    "gold": 1,
}
OPS = {
    "write",
    "strike",
    "mark",
    "erase",
    "draw",
    "take",
    "pass",
    "reveal",
    "hide",
    "transform",
    "palette",
    "wind",
    "follow",
    "stop",
    "gauge",
    "bridge",
    "open",
    "close",
    "damage",
    "attempt",
    "burst",
}
PROPS = {"note", "key", "board", "gauge", "bridge", "crate", "badge"}
NEG = {
    "didn't",
    "never",
    "no",
    "not",
    "cannot",
    "can't",
    "couldn't",
    "without",
    "failed",
    "wouldn't",
    "might",
    "imagined",
    "if",
    "wish",
    "wished",
    "almost",
    "tried",
    "dreamed",
    "would",
    "don't",
    "won't",
    "pretended",
    "could",
}
FACES = {
    "smiled": "happy",
    "cried": "sad",
    "blushed": "blushing",
    "gasped": "shock",
    "confessed": "worried",
    "frowned": "angry",
}
ACTS = {
    "jumped": "jump",
    "waved": "wave",
    "nodded": "nod",
    "laughed": "laugh",
    "trembled": "tremble",
    "flew": "fly",
    "landed": "land",
}
NAMES = (
    "polly",
    "rex",
    "finn",
    "zoe",
    "miss_hart",
    "principal_cole",
    "mom",
    "grandma_rose",
    "mayor_grant",
)


def tokens(text):
    return [re.sub("[^a-z0-9']", "", w.lower().replace("’", "'")) for w in text.split()]


def blocked(ws, j):
    return bool(NEG.intersection(ws[max(0, j - 5) : j]))


def actor(ws, j, place):
    roles = {k.split("_")[-1]: k for k in place}
    roles.update(i="hero", noir="hero")
    return next(
        (roles[w] for w in reversed(ws[:j]) if w in roles and roles[w] in place), None
    )


def opening(text, concrete):
    """Score three physical staging choices independently of wording."""
    ws = tokens(text)[:11]
    obj = next((x for x in ws if x in concrete), None)
    moving = bool(
        set(ws)
        & {
            "fell",
            "ran",
            "chased",
            "flew",
            "vanished",
            "jumped",
            "escaped",
            "exploded",
            "changed",
            "grew",
        }
    )
    angles = [("reveal", 4 if obj else 0), ("track", 5 if moving else 0), ("push", 2)]
    return sorted(
        (
            dict(camera=c, focus=obj if c == "reveal" else "hero", score=n)
            for c, n in angles
        ),
        key=lambda v: -v["score"],
    )


def duration(card, base):
    """Allow a long edition only if the card has enough original material."""
    expanded = " ".join(card["parts"])
    turns = len(
        re.findall(
            r"\b(?:but|instead|until|suddenly|except|when|because|then)\b",
            expanded,
            re.I,
        )
    )
    count = len(expanded.split())
    proposed = min(125, round(count / 2.85 + min(8, turns)))
    return proposed if turns >= 3 and proposed >= 90 else base


def stage(beats):
    """Only used on newly created skeletons. Preserve quoted dialogue and authored plans."""
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core"))
    import propinfo

    for i, b in enumerate(beats):
        ws = tokens(b["text"])
        p = b.setdefault("place", {})
        p.setdefault("hero", [0, 0, 0])
        for name in NAMES:
            if name not in p and re.search(
                r"\b" + name.replace("_", " ") + r"\b", b["text"], re.I
            ):
                p[name] = [(-1 if len(p) % 2 else 1) * 3.6 * ((len(p) + 1) // 2), 0, 0]
        if i in (0, len(beats) - 1) or set(ws) & {
            "suddenly",
            "instead",
            "realized",
            "finally",
        }:
            b["key_beat"] = True
        if b.get("do"):
            continue
        if b.get("set", "auto") == "auto":
            for nouns, location in (
                ("street road sidewalk", "school_front"),
                ("home house", "driveway"),
                ("lunch", "cafeteria"),
                ("class classroom", "classroom"),
                ("library", "library"),
            ):
                if any(v in ws for v in nouns.split()):
                    b["set"] = location
                    break
        for nouns, model in (
            ("bell bells", "bell"),
            ("clock", "alarm_clock"),
            ("photo picture photos", "shelf_photo"),
            ("map maps", "map_pile"),
        ):
            if (
                any(v in ws for v in nouns.split())
                and not b.get("props")
                and not NEG.intersection(ws)
            ):
                b["props"] = [dict(prop=model, pos=[-2.4, 0.7, 0])]
        quoted = False
        for j, (word, raw) in enumerate(
            zip(ws, b["text"].replace("“", '"').replace("”", '"').split())
        ):
            inside = quoted or '"' in raw
            quoted ^= raw.count('"') % 2 == 1
            who = actor(ws, j, p)
            if not who or inside or blocked(ws, j):
                continue
            at = "w%d" % j
            if word in FACES:
                b.setdefault("story_cues", []).append(
                    dict(at=at, who=who, face=FACES[word], min_hold=0.72)
                )
            if word in ACTS and j and ws[j - 1] in ("i", who, "noir"):
                b.setdefault("do", []).append(
                    dict(who=who, do=ACTS[word], at=at, peak_at=at)
                )
            if (
                word in ("ran", "walked", "teleported")
                and j
                and ws[j - 1] in ("i", who, "noir")
            ):
                x, y, _ = p[who]
                b.setdefault("do", []).append(
                    dict(
                        who=who,
                        do={"ran": "run", "walked": "walk", "teleported": "teleport"}[
                            word
                        ],
                        at=at,
                        to=[x, y + (3.6 if word == "ran" else 2.15)],
                    )
                )
            if word in ("ate", "eating") and j and ws[j - 1] in ("i", who, "noir"):
                food = next(
                    (
                        v
                        for v in ws[j + 1 : j + 5]
                        if v in {"sandwich", "apple", "cookie", "pizza_slice", "donut"}
                        and v in propinfo.HAND
                    ),
                    None,
                )
                if food:
                    b.setdefault("do", []).append(
                        dict(who=who, do="eat", item=food, at=at)
                    )
            if word == "pointed":
                target = next(
                    (n for n in p if n != who and n in ws[j + 1 : j + 5]), None
                )
                if target:
                    b.setdefault("do", []).append(
                        dict(who=who, do="point", target=target, peak_at=at)
                    )
            if word in ("held", "grabbed", "carried", "gave", "handed", "passed"):
                nouns = [
                    {"paper": "homework", "map": "map_paper"}.get(x, x)
                    for x in ws[j + 1 : j + 6]
                ]
                item = next((x for x in nouns if x in propinfo.HAND), None)
                if not item:
                    continue
                target = next(
                    (n for n in p if n != who and n in ws[j + 1 : j + 7]), None
                )
                if who != "hero" and "me" in ws[j + 1 : j + 7]:
                    target = "hero"
                if word in ("gave", "handed", "passed") and not target:
                    continue
                a = dict(who=who, do="hold", item=item, at=at)
                if target and word in ("gave", "handed", "passed"):
                    a.update(do="give", to=target, peak_at=at)
                b.setdefault("do", []).append(a)
                b["props"] = [pr for pr in b.get("props", []) if pr.get("prop") != item]
    return beats


def infer(b):
    ws = tokens(b["text"])
    p = b.get("place", {})
    if b.get("prop_actions") or b.get("interactions"):
        return []
    events = []
    for j, w in enumerate(ws):
        who = actor(ws, j, p)
        after = ws[j + 1 : j + 6]
        prev = ws[max(0, j - 3) : j]
        e = dict(at=f"w{j}", who=who)
        if quoted(b["text"], j):
            continue
        if blocked(ws, j):
            if (
                w == "open"
                and who
                and "door" in after
                and set(prev) & {"tried", "failed", "couldn't"}
            ):
                events.append(dict(e, op="attempt"))
            continue
        prefix = " ".join(b["text"].split()[:j]).replace("“", '"').replace("”", '"')
        if prefix.count('"') % 2 or b["text"].split()[j].startswith(('"', "“")):
            continue
        if w in ("wrote", "scribbled") and "note" in after and who:
            text = re.search(r'["“]([^"”]+)["”]', b["text"])
            if not text:
                continue
            e.update(op="write", id="note", text=text[1])
        elif w == "crossed" and "out" in after and "note" in after and who:
            e.update(op="strike", id="note")
        elif (
            w in ("turned", "became")
            and after
            and after[0] in PALETTE
            and set(prev) & {"town", "city", "sky", "world"}
        ):
            e.update(op="palette", color=after[0])
        elif w in ("wind", "gust") and (
            set(after) & {"blew", "howled", "rushed", "swept", "stopped"}
        ):
            e.update(
                op="wind",
                strength=0 if "stopped" in after else -1 if "left" in after else 1,
            )
        elif w in ("chased", "followed") and "dog" in prev and "dog" not in after:
            e.update(
                op="follow",
                who=next((n for n in p if n in after), "hero"),
                animal="dog",
            )
        elif not who:
            continue
        elif w in ("grew", "became", "sprouted", "turned", "shrank") and (
            w == "shrank" or set(after) & set(FORMS)
        ):
            e.update(
                op="transform",
                form="tiny" if w == "shrank" else next(v for v in after if v in FORMS),
            )
        elif w in ("painted", "drew", "marked") and "x" in after:
            e.update(
                op="mark", id="sign", model="badge" if "chest" in after else "board"
            )
        elif w in ("drew", "sketched") and "key" in after:
            e.update(op="draw", id="drawing", model="board")
        elif w == "erased" and "drawing" in after:
            e.update(op="erase", id="drawing", model="board")
        else:
            continue
        events.append(e)
    return events


def quoted(text, j):
    words = text.replace("“", '"').replace("”", '"').split()
    return "".join(words[:j]).count('"') % 2 or words[j].startswith('"')


def rule_events(rules, b, used):
    ws = tokens(b["text"])
    for name, r in rules.items():
        phrase = tokens(r["trigger"])
        if not phrase:
            raise ValueError("Empty rule trigger")
        stop = tokens(r.get("until", ""))
        for j in range(len(ws)):
            if used.get(name + ".ended"):
                break
            if (
                stop
                and ws[j : j + len(stop)] == stop
                and not blocked(ws, j)
                and not quoted(b["text"], j)
            ):
                used[name + ".ended"] = True
                for effect in r.get("restore", []):
                    yield dict(effect, at=f"w{j + len(stop) - 1}", rule=name)
                break
            if (
                ws[j : j + len(phrase)] != phrase
                or blocked(ws, j)
                or quoted(b["text"], j)
            ):
                continue
            if (
                r.get("except")
                and tokens(r["except"])
                == ws[j + len(phrase) : j + len(phrase) + len(tokens(r["except"]))]
            ):
                continue
            if used.get(name, 0) >= r.get("limit", math.inf):
                continue
            used[name] = used.get(name, 0) + 1
            for effect in r["effects"]:
                row = dict(effect, at=f"w{j + len(phrase) - 1}", rule=name)
                if "witnesses" in r:
                    row.setdefault("witnesses", r["witnesses"])
                yield row


def change(s, e):
    op = e["op"]
    who = e.get("who")
    if op == "transform":
        if e["form"] not in FORMS:
            raise ValueError("Unknown transformation")
        s["forms"][who] = e["form"]
        s.setdefault("aim", {})[who] = e.get("aim")
    elif op == "palette":
        if e["color"] not in PALETTE:
            raise ValueError("Unknown palette")
        s["palette"] = e["color"]
    elif op == "wind":
        if not -1 <= e["strength"] <= 1:
            raise ValueError("Wind outside -1..1")
        s["wind"] = e["strength"]
    elif op == "follow":
        if e["animal"] not in ("dog", "firefly", "ladybug", "beetle"):
            raise ValueError("Unsupported animal")
        s["pet"] = dict(animal=e["animal"], who=who)
    elif op == "stop":
        s["pet"] = None
    elif op not in ("burst", "attempt"):
        ident = e["id"]
        if not isinstance(ident, str) or not ident.strip():
            raise ValueError("Missing item identity")
        default = {
            "mark": "board",
            "draw": "board",
            "gauge": "gauge",
            "bridge": "bridge",
            "open": "crate",
            "close": "crate",
            "damage": "crate",
        }.get(op, "note")
        prop = s["items"].setdefault(
            ident,
            dict(
                model=e.get("model", default),
                pos=e.get("pos", [1.34, 1.42, 3.25]),
                owner=None,
                visible=True,
            ),
        )
        if prop["model"] not in PROPS or prop["model"] != e.get("model", prop["model"]):
            raise ValueError(f"Invalid model for {ident}")
        if op in {
            "open",
            "close",
            "damage",
            "bridge",
            "gauge",
            "draw",
            "write",
            "strike",
            "mark",
            "erase",
        }:
            models = {
                "open": {"crate"},
                "close": {"crate"},
                "damage": {"crate"},
                "bridge": {"bridge"},
                "gauge": {"gauge"},
                "draw": {"board"},
                "mark": {"note", "badge", "board"},
                "write": {"note", "board"},
                "strike": {"note", "board"},
                "erase": {"note", "board", "badge"},
            }
            if prop["model"] not in models[op]:
                raise ValueError(f"{op} incompatible with {ident}")
        if op == "take" and prop.get("owner") not in (None, who):
            raise ValueError("Use pass to transfer an item")
        if op == "pass" and prop["owner"] != who:
            raise ValueError(f"{who} does not hold {ident}")
        if op in ("take", "pass"):
            prop.update(owner=e["to"] if op == "pass" else who, visible=True)
        elif op in ("open", "close"):
            prop["open"] = op == "open"
            if op == "open" and e.get("contains"):
                if e["contains"] not in ("key", "note"):
                    raise ValueError("Expected key or note inside crate")
                s["items"].setdefault(
                    ident + ".inside",
                    dict(
                        model=e["contains"],
                        visible=True,
                        owner=None,
                        pos=[*prop["pos"][:2], prop["pos"][2] + 1.15],
                    ),
                )
            inside = s["items"].get(ident + ".inside")
            if inside and not inside.get("owner"):
                inside["visible"] = prop["open"]
        elif op == "damage":
            prop["damaged"] = True
        elif op == "write":
            prop.update(text=str(e["text"])[:32], strike=False)
        elif op == "strike":
            prop["strike"] = True
        elif op == "mark":
            prop["mark"] = True
            if prop["model"] == "badge":
                prop["attached"] = who
        elif op == "draw":
            prop["drawing"] = True
            s["items"][ident + ".key"] = dict(
                model="key",
                visible=True,
                owner=None,
                pos=[prop["pos"][0], prop["pos"][1] + 0.72, prop["pos"][2] - 0.78],
            )
        elif op == "erase":
            prop.update(mark=False, text="", strike=False, drawing=False)
            if ident + ".key" in s["items"]:
                s["items"][ident + ".key"]["visible"] = False
        elif op == "gauge":
            prop["value"] = min(1, max(0, e["value"]))
        elif op == "bridge":
            prop["deployed"] = True
        else:
            prop["visible"] = op != "hide"


def compile_plan(plan, at):
    p = plan.p
    from story45 import CONCRETE, valid_timing, words

    text = " ".join(b["text"] for b in p["beats"])
    aligned = valid_timing(plan.tm, len(text.split())) and words(text) == words(
        " ".join(plan.tm["words"])
    )
    used = {}
    rows = []
    s = dict(forms={}, items={}, wind=0, palette="normal", pet=None)
    fresh = deepcopy(s)
    for i, b in enumerate(p["beats"]):
        if b.get("reset_memory") or not p.get("continuity", True):
            s = deepcopy(fresh)
        place = b.get("place", {})
        base = round(b["_t0"] * plan.fps) / plan.fps
        length = round(b["_t1"] * plan.fps) / plan.fps - base
        events = []
        notes = []
        if not i and b.get("opening_form190"):
            form=b["opening_form190"]
            if form not in FORMS or "hero" not in place:
                raise ValueError("Unknown opening transformation or missing hero")
            s["forms"]["hero"]=form
            if form in ("ribbon", "tail"):
                s.setdefault("aim", {})["hero"]=[3.2,-.35,1.35]
        initial = deepcopy(s)
        if aligned:
            pending = b["events110"] if "events110" in b else infer(b)
            rules = list(rule_events(p.get("rules110", {}), b, used))
            authored = (
                {(e["op"], e["at"], e.get("who")) for e in pending}
                if "events110" in b
                else set()
            )
            rules = [
                e for e in rules if (e["op"], e["at"], e.get("who")) not in authored
            ]
            if "events110" not in b:
                pending = [
                    e
                    for e in pending
                    if not any(
                        e["op"] == r["op"]
                        and e.get("who") == r.get("who")
                        and e["at"] == r["at"]
                        for r in rules
                    )
                ]
            for raw in [*pending, *rules]:
                for field in ("aim", "pos"):
                    if field in raw and (
                        len(raw[field]) != 3
                        or not all(math.isfinite(x) for x in raw[field])
                    ):
                        raise ValueError("Expected three finite coordinates")
                ref = raw["at"]
                if (
                    not isinstance(ref, str)
                    or not re.fullmatch(r"w[0-9]+", ref)
                    or int(ref[1:]) >= len(b["_wt"])
                ):
                    raise ValueError(f"Beat {i}: expected word reference in events110")
                who = raw.get("who")
                if (
                    raw["op"] not in OPS
                    or (who and who not in place)
                    or (
                        raw["op"]
                        in {
                            "pass",
                            "take",
                            "transform",
                            "follow",
                            "attempt",
                            "draw",
                            "mark",
                            "write",
                            "strike",
                            "erase",
                        }
                        and who not in place
                    )
                ):
                    raise ValueError(
                        f"Beat {i}: unsupported event or missing actor {raw}"
                    )
                if (
                    who
                    and any(a.get("who") == who for a in b.get("do", []))
                    and raw["op"]
                    in {"pass", "draw", "take", "write", "strike", "erase", "mark"}
                ):
                    notes.append(f"review authored hand animation for {who}")
                if raw["op"] == "pass" and (
                    raw.get("to") not in place or who == raw["to"]
                ):
                    raise ValueError("Invalid handoff")
                t = at(b, ref, base)
                dur = raw.get("duration", 0.52)
                if not 0.08 <= dur <= 8:
                    raise ValueError("Invalid event duration")
                if length - t < 0.24:
                    notes.append(f"short window for {raw['op']}")
                if t >= length:
                    raise ValueError(f"Beat {i}: event outside visible span")
                t = min(t, max(0, length - 1 / plan.fps))
                events.append(
                    dict(
                        raw,
                        t=t,
                        duration=max(0.01, min(dur, length - t - 1 / plan.fps)),
                    )
                )
            busy = {}
            for e in sorted(events, key=lambda e: e["t"]):
                ident = e.get("id")
                if ident:
                    if busy.get(ident, 0) > e["t"] + 1e-6:
                        raise ValueError(f"Beat {i}: overlapping changes on {ident}")
                    busy[ident] = e["t"] + e["duration"]
                change(s, e)
                if e["op"] == "take":
                    item = s["items"][e["id"]]
                    item["side"] = 1 if item["pos"][0] >= place[e["who"]][0] else -1
                if e["op"] == "pass":
                    s["items"][e["id"]]["side"] = (
                        1 if place[e["who"]][0] > place[e["to"]][0] else -1
                    )
        role = b.get("story_role", b.get("_story45", {}).get("role"))
        if events:
            cue = events[0]
            who = cue.get("who") or next(iter(place), None)
            if who:
                b.setdefault(
                    "direction_cue",
                    dict(
                        who=who,
                        intent="challenge" if cue["op"] == "attempt" else "discover",
                        at=cue["at"],
                    ),
                )
        if not i:
            choices = opening(b["text"], CONCRETE)
            if aligned:
                b.setdefault("cinema_shot", choices[0]["camera"])
        if any(e["op"] == "attempt" for e in events) and not b.get("props"):
            b["props"] = [dict(prop="front_door", pos=[3.0, 1.65, 0], name="door")]
        if b.get("prop_actions"):
            b.setdefault("cinema_shot", "reveal")
        if (
            not events
            and not b.get("do")
            and not b.get("prop_actions")
            and role in ("climax", "twist")
        ):
            notes.append("check visible cause and consequence")
        cfg = b["_studio110"] = dict(
            beat=i,
            versions=VERSIONS,
            role=role,
            text=b["text"],
            origins=deepcopy(place),
            initial=initial,
            events=sorted(events, key=lambda e: e["t"]),
            after=deepcopy(s),
            notes=notes,
            locked=sorted(
                {a["who"] for a in b.get("do", []) if a.get("who")}
                | {a["who"] for a in b.get("interactions", []) if a.get("who")}
            ),
            focus=b.get("cinema_shot"),
            obstacles=b.get("obstacles110", []),
            start=base,
        )
        rows.append(cfg)
    plan.studio_report = dict(
        versions=VERSIONS,
        beats=rows,
        rules_used=used,
        opening=choices if rows else [],
        aligned=aligned,
    )


def queue(errors, warnings, beats):
    rows = []
    for severity, issues in enumerate((errors, warnings)):
        for message in dict.fromkeys(map(str, issues)):
            match = re.search(r"\b(?:b|beat\s*)(\d+)\b", message, re.I)
            i = int(match[1]) if match else None
            beat = beats[i] if i is not None and i < len(beats) else {}
            key = message.lower()
            category, hint = next(
                (
                    (k, h)
                    for k, h in (
                        (
                            "voice",
                            "Align the approved narration again before editing clocks.",
                        ),
                        (
                            "alignment",
                            "Compare script, beat text and the recorded words.",
                        ),
                        ("hook", "Show a visible change during the first second."),
                        ("noir", "Keep the hero in frame and clear of occluders."),
                        ("picture", "Stage the named object or action at its word."),
                        ("overlap", "Separate blocking or adjust the path."),
                        (
                            "reach",
                            "Move the object or actor closer and review contact.",
                        ),
                        (
                            "camera",
                            "Check framing at the cue and both sides of the cut.",
                        ),
                        ("similar", "Vary blocking, action or camera."),
                    )
                    if k in key
                ),
                ("plan", "Review this cue and its neighbouring beats."),
            )
            rows.append(
                dict(
                    priority=severity,
                    beat=i,
                    category=category,
                    message=message,
                    text=beat.get("text"),
                    key=bool(beat.get("key_beat")),
                    hint=hint,
                )
            )
    return sorted(
        rows,
        key=lambda r: (
            r["priority"],
            not r["key"],
            r["beat"] if r["beat"] is not None else -1,
        ),
    )
