"""Story development and checks. Work in words until a real alignment is available."""

import json
import random
import math
import re
from pathlib import Path
from collections import Counter

if __package__:
    from . import studio110, shorts190
    from . import audience45 as audience
    from .story_cards import CARDS, PILOT, EXTENDED, SHORT_CUTS, combinations
    from .acting_director import sentences
else:
    import studio110, shorts190
    import audience45 as audience
    from story_cards import CARDS, PILOT, EXTENDED, SHORT_CUTS, combinations
    from acting_director import sentences

VERSIONS = list(range(36, 46))
ROLES = (
    "hook",
    "rule",
    "first_problem",
    "consequence",
    "escalation",
    "false_hope",
    "twist",
    "climax",
    "ending",
)
REFERENCE = (0, 3, 8, 15, 23, 32, 40, 50, 57, 60)
WINDOWS = dict(
    premise=50, opening=30, twist=20, conflict=15, ending=20, relationship=10, prop=10, structure=15
)
EMOTIONS = {
    "joy": "happy smile smiled cheerful laughed laughing cheering grin joke fun",
    "jealousy": "jealous envy wanted rival better impress",
    "fear_of_loss": "afraid scared terrified fear danger lost lose losing left vanish vanished disappeared gone",
    "sacrifice": "gave sacrificed surrendered traded cost paid missed saved",
    "regret": "sorry regret regretted apologize apology fault wrong forgave",
    "betrayal": "stole stolen lied lying betrayed cheated tricked broke",
    "loneliness": "lonely alone empty nobody forgotten forgot",
    "friendship": "friend trust trusted together shared helped beside",
    "love": "love heart crush blushed worried worry hugged",
    "courage": "brave courage promised decided despite dared faced climbed rescued",
}
TWISTS = {
    "false_villain": "innocent blamed accused suspect thought stolen",
    "hidden_identity": "identity secretly underneath disguise actually reflection",
    "time_paradox": "tomorrow yesterday backward rewind rewound younger future past",
    "unexpected_sacrifice": "sacrificed offered instead gave traded spent",
    "power_reversal": "reversed swapped back opposite changed",
    "secret_protector": "protected protecting rescued saved warned warn safety",
    "memory_loss": "forgot forgotten erased memory memories remember",
    "unexpected_friendship": "rival friend together shared",
    "double_betrayal": "cheated lied betrayed tricked twice",
    "emotional_revelation": "finally understood realized truth because",
}
ENDINGS = {
    "loop": "Match the final image or sound to the first. Check the cut with playback on repeat.",
    "hidden_clue": "Frame the clue early enough to be noticed on a second viewing.",
    "dilemma": "Let Noir make a costly choice before inviting a response.",
    "emotional": "Hold the listener's reaction after the last line.",
    "comedy_payoff": "Leave room for the reaction after the callback.",
    "mystery_ending": "Resolve the main danger before introducing the last unanswered clue.",
}
MECHANISMS = {
    "time": "time hour minute second clock day yesterday tomorrow future rewind watch countdown",
    "erasure": "forget forgot memory remember memories erase erased vanish disappear missing lost",
    "exchange": "trade swap replace sell sold buy pay price cost exchange gave traded",
    "control": "force must makes made control obey every always whenever",
    "reveal": "secret truth hide hidden lie lies lied reveal knows showed show",
    "copy": "copy double twice identical duplicate reflection switched",
    "connection": "love crush jealous promise trust friend together",
    "rescue": "save saved protect rescue danger escape trapped",
    "contest": "win won lose medal beat race first fastest",
    "fear": "afraid scared fear alone empty lonely haunted",
}
CONCRETE = "door chair table light bell letter mirror cloud clock ticket photo photograph diary key book bus bag shadow window bridge river soup watch rain rose cake hands face name shoe train trophy microphone coin map lunch footsteps pencil gift alarm school".split()
STOP = set(
    "i my me mine the a this town in and an was when is are that to of for on at then but it one we with our his her you your he she they had would could about all as very really just".split()
)
PEOPLE = {"polly", "rex", "finn", "zoe", "mom", "grandma", "hart", "cole", "mayor", "noir"}


def words(line):
    return re.findall("[a-z0-9']+", line.lower().replace("’", "'"))


def tags(text, lex):
    bag = Counter(words(text))
    return sorted(
        (k for k in lex if set(lex[k].split()) & bag.keys()),
        key=lambda k: -sum(bag[x] for x in lex[k].split()),
    )


def simple(line):
    return [w for w in words(line) if w not in STOP | PEOPLE]


def motif(line):
    # Retain causal order, ignoring changes of cast, locations and everyday objects.
    skeleton = []
    for w in simple(line):
        concept = next((k for k, v in MECHANISMS.items() if w in v.split()), None)
        if concept and concept not in skeleton:
            skeleton.append(concept)
    if skeleton:
        return skeleton[:4]
    return [s for s in simple(line) if s not in CONCRETE][:5]


def first(values, default=""):
    return next(iter(values), default)


def kind(line):
    if "?" in line:
        return "question"
    if tags(line, {"x": "never only last first lost gone stopped disappeared forgot stole vanished"}):
        return "consequence"
    if tags(line, {"x": "every whenever always anyone anything makes"}):
        return "rule"
    return "confession" if "i" in words(line) else "discovery"


def signature(text, beats, meta):
    lines = list(sentences(text))
    head = first(lines)
    tail = " ".join(lines[-2:])
    sequence = [first(tags(line, EMOTIONS)) for line in lines]
    cast = sorted(PEOPLE.intersection(words(text)) - {"noir"})
    props = [v.get("prop") for b in beats for v in b.get("props", []) if v.get("prop")]
    props.extend(a["item"] for b in beats for a in b.get("do", []) if a.get("item"))
    prop = meta.get("prop") or first(props) or first(w for w in words(text) if w in CONCRETE)
    ending = meta.get("ending") or (
        "dilemma"
        if tail.endswith("?")
        else "loop"
        if set(simple(head)) & set(simple(first(lines[-1:])))
        else "comedy_payoff"
        if "joy" in tags(tail, EMOTIONS)
        else "hidden_clue"
        if re.search("look closely|notice|clue", tail, re.I)
        else "mystery_ending"
        if "still" in words(tail)
        else "emotional"
    )
    return dict(
        card=meta.get("card"),
        family=meta.get("family", meta.get("card")),
        premise=motif(" ".join(lines[:2])),
        opening=motif(head),
        hook=kind(head),
        twist=meta.get("twist") or first(tags(" ".join(lines[len(lines) // 2 :]), TWISTS)),
        conflict=motif(" ".join(lines[1 : max(3, len(lines) // 2)])),
        ending=ending,
        relationship=" ".join(cast[:3]),
        prop=prop,
        structure=list(dict.fromkeys(x for x in sequence if x))[:5],
    )


def compare(sig, history):
    evidence = {}
    for key, n in WINDOWS.items():
        x = sig.get(key)
        if not x:
            continue
        best = 0
        for row in history[:n]:
            y = row.get(key)
            if not y:
                continue
            if isinstance(x, list):
                match = len(set(x) & set(y)) / len(set(x) | set(y))
                if key == "structure" and x != y:
                    match *= 0.65
            else:
                match = float(x == y)
            if key == "premise" and sig.get("family") and sig["family"] == row.get("family"):
                match = 1
            if match > best:
                best = match
                evidence[key] = dict(clip=row["clip"], similarity=round(match * 100), window=n)
    weights = {"premise": 4, "opening": 3, "conflict": 2, "structure": 2}
    risk = (
        round(
            sum(weights.get(k, 1) * v["similarity"] for k, v in evidence.items())
            / sum(weights.get(k, 1) for k in WINDOWS)
        )
        if history
        else None
    )
    return risk, evidence


def cards():
    for entry in CARDS.strip().split("\n\n"):
        spec, cold, body = entry.splitlines()
        ident, genre, twist, ending, location, prop = spec.split()
        sections = body.split("|")
        yield dict(
            card=ident,
            genre=genre,
            twist=twist,
            ending=ending,
            location=location,
            prop=prop,
            cold=cold,
            parts=sections,
        )


def target_for(genre, slot=None, target=None, recommend=None):
    if genre not in audience.GENRES:
        raise ValueError("Unknown genre " + str(genre))
    if slot is not None and (type(slot) != int or not 1 <= slot <= 12):
        raise ValueError("Experiment slot must be 1–12")
    low, high = audience.experiment()[slot - 1]["range_seconds"] if slot else audience.GENRES[genre]
    if target is not None:
        if isinstance(target, bool) or not 1 <= float(target) <= 150:
            raise ValueError("Target must be between 1 and 150 seconds")
        if slot and not low <= float(target) <= high:
            raise ValueError("Target outside experiment band")
        return float(target)
    a, b = audience.BANDS.get((recommend or {}).get("band"), (low, high))
    if not slot and max(a, low) <= min(b, high):
        return round((max(a, low) + min(b, high)) / 2)
    return round((low + high) / 2)


def speed_for(duration, target):
    return min(1.06, max(1.0, duration / target))


def polish(text):
    """Conservative copy editing. Preserve negation, quantities and quoted lines."""
    out = []
    edits = []
    for line in sentences(text):
        original = line
        if not re.search('["“”]', line):
            line = re.sub(r"(?i)\b(in order to)\b", "to", line)
            line = re.sub(r"(?i)\bat this point in time\b", "now", line)
            line = re.sub(r"(?i)\b(and|then|but|the)\s+\1\b", r"\1", line)
            line = re.sub(r"(?i)^then suddenly,? |^suddenly then,? ", "", line)
            if (
                out
                and re.match(r"(?i)^(then|suddenly|but)\b", line)
                and words(line)[0] == first(words(out[-1]))
            ):
                line = re.sub(r"^\w+,?\s+", "", line)
            if line:
                line = line[0].upper() + line[1:]
            if out and line == out[-1] and len(words(line)) >= 5:
                line = ""
        if line != original:
            edits.append(dict(before=original, after=line))
        if line:
            out.append(line)
    return " ".join(out), edits


def hook_choices(rule, cold, prior, learned):
    prefix = "In this town, "
    rule = re.sub(r"(?i)^in this town[, ]*", "", rule).strip()
    cold = cold or rule

    def lower(s):
        return (
            s
            if re.match(r"^(I\b|[A-Z][a-z]+(?: [A-Z]|'s)|Polly|Rex|Zoe|Finn|Mom)", s)
            else s[:1].lower() + s[1:]
        )

    choices = [
        prefix + lower(rule),
        prefix + lower(cold),
        prefix + "what if " + lower(rule).rstrip(".!?") + "?",
    ]
    if rule == cold:
        choices[1] = prefix + "here's what happened to me. " + rule[:1].upper() + rule[1:]
    result = []
    for sentence in choices:
        opening = motif(sentence)
        old = sum(row.get("opening") == opening for row in prior[:30])
        style_count = sum(row.get("hook") == kind(sentence) for row in prior[:5])
        visual = bool(set(words(sentence)) & set(CONCRETE))
        value = (
            60
            + 14 * visual
            + 12 * bool(tags(sentence, MECHANISMS))
            + 4 * ("?" in sentence)
            - style_count * 5
            + 8 * (kind(sentence) == learned.get("hook"))
            - max(0, len(words(sentence)) - 10) * 3
            - min(30, old * 8)
        )
        frames=studio110.opening(sentence,CONCRETE)
        result.append(dict(text=sentence, style=kind(sentence), staging=frames,score=max(0, min(100, value+frames[0]["score"]))))
    return sorted(result, key=lambda h: -h["score"])


def materialize(card, hook, target, short=False):
    edits = []
    sections = list(card["parts"])
    if target <= 45 and card["card"] in SHORT_CUTS:
        sections = SHORT_CUTS[card["card"]].split("|")
        edits.append(dict(reason="Use the short edition while retaining the reveal"))
    if target >= 55:
        budget = target * 2.85
        for i, detail in EXTENDED.get(card["card"], {}).items():
            length = len(" ".join(sections).split())
            if abs(length + len(detail.split()) - budget) < abs(length - budget):
                sections[i] += " " + detail
                edits.append(dict(role=ROLES[i], reason="Develop the clue or consequence"))
    rule = "In this town, " + sections[0]
    intro = hook["text"]
    if intro != rule:
        edits.append(dict(role="hook", before=rule, after=intro, reason="Select stronger opening"))
        if not intro.endswith("?"):
            sections[1] = card["parts"][0][:1].upper() + card["parts"][0][1:] + " " + sections[1]
    sections[0] = intro
    # Cut optional details first. Do not cut clues, character decisions or resolutions.
    budget = min(110,round(2.5 * target)) if short else round(2.85 * target)
    for i, line in enumerate(sections):
        if "{" in line and len(" ".join(sections).split()) > budget:
            sections[i] = re.sub(r"\s*\{[^{}]+\}", "", line)
            edits.append(dict(role=ROLES[i], reason="Trim optional detail to fit word budget"))
        else:
            sections[i] = line.replace("{", "").replace("}", "")
    for i, line in enumerate(sections):
        sections[i], changes = polish(line)
        edits.extend(changes)
    return sections, edits


def rank(snapshot, name, genre="auto", slot=None, target=None, short=False):
    prior = snapshot["history"]
    learned = snapshot["audience"].get("recommend", {})
    requested = audience.experiment()[slot - 1]["genre"] if slot else genre
    rng = random.Random(name)
    pool = []
    # Select one instance per causal model, with unseen objects and partners preferred.
    grouped = {}
    for instance in combinations():
        grouped.setdefault(instance["family"], []).append(instance)
    candidates = list(cards()) + (list(shorts190.cards()) if short else [])
    for cases in grouped.values():
        candidates.append(
            min(
                cases,
                key=lambda x: (
                    any(r.get("card") == x["card"] for r in prior[:50]),
                    any(r.get("prop") == x["prop"] for r in prior[:10]),
                    rng.random(),
                ),
            )
        )
    for card in candidates:
        options = hook_choices(card["parts"][0], card["cold"], prior, learned)
        if short:
            options.sort(key=lambda h:h["text"].lower()!="in this town, "+card["parts"][0].lower())
        goal = target_for(requested, slot, target, learned)
        if requested=="auto" and not slot and target is None and not learned.get("band"):
            goal=studio110.duration(dict(card,parts=[*card["parts"],*EXTENDED.get(card["card"],{}).values()]),goal)
        sections, edits = materialize(card, options[0], goal, short)
        text = " ".join(sections)
        sig = signature(text, [], card)
        risk, _ = compare(sig, prior)
        recent = any(r.get("card") == card["card"] for r in prior[:50])
        length = len(text.split())
        criteria = dict(
            originality=0 if recent else 100 - (risk or 0),
            hook=options[0]["score"],
            emotional_range=min(100, 20 * len(tags(text, EMOTIONS))),
            conflict=min(100, len(tags(" ".join(sections[2:6]), MECHANISMS)) * 25),
            visual=min(100, 20 * len(set(words(text)) & set(CONCRETE))),
            length_fit=max(0, 100 - round(abs(length - 2.85 * goal) / goal * 32)),
        )
        score = round(sum(criteria.values()) / len(criteria), 1)
        priority = score + rng.uniform(0, 9) - 120 * recent
        if short:
            if card["card"] in shorts190.STORIES and not recent:
                priority += 75
            priority -= max(0,90-length,length-110)*2
            priority -= max(0,len(sections[0].split())-7)*3
        if slot and card["card"] == PILOT[slot - 1]:
            priority += 60
        if "family" in card and any(r.get("family") == card["family"] for r in prior[:15]):
            priority -= 100
        # Prefer the least recently used story after exhausting a requested genre.
        if recent:
            priority -= max(
                0, 50 - next(i for i, r in enumerate(prior) if r.get("card") == card["card"])
            )
        priority += sum(6 for k in ("genre", "ending") if card[k] == learned.get(k))
        if requested != "auto" and card["genre"] != requested:
            priority -= 300
        data = {k: v for k, v in card.items() if k not in ("cold", "parts")}
        pool.append(
            (
                priority,
                dict(
                    **data,
                    recommended_seconds=goal,
                    premise=card["parts"][0],
                    hooks=options,
                    criteria=criteria,
                    score=score,
                    rank_weight=round(priority, 2),
                    seen=recent,
                    words=length,
                ),
                sections,
                edits,
            )
        )
    pool.sort(key=lambda t: -t[0])
    return [p[1] for p in pool[:30]], pool[0][2], pool[0][3]


def describe(clip, genre="auto", slot=None, target=None, short=False):
    snap = audience.snapshot(clip)
    ranked, sections, edits = rank(snap, Path(clip).name, genre, slot, target, short)
    winner = ranked[0]
    meta = {k: winner[k] for k in ("card", "twist", "ending", "prop", "location", "genre")}
    meta.update(
        family=winner.get("family", winner["card"]),
        target=winner["recommended_seconds"],
        slot=slot,
        sections=sections,
        edits=edits,
        hooks=winner["hooks"],
        requested_genre=genre,
    )
    return dict(ideas=ranked, selected=meta, script=" ".join(sections))


def speaker(line, quote, previous=""):
    """Only accept explicit speech attribution, leaving unsigned notes with Noir."""
    names = ("grandma rose","miss hart","principal cole","mayor grant",
             "polly","finn","rex","zoe","mom","noir","i")
    subject = r"\b("+"|".join(names)+r")\b"
    verb = r"(?:said|asked|shouted|yelled|whispered|replied|cried|called|warned|told me|was saying)"
    before = line[:quote.start()].strip() or previous
    after = line[quote.end():].strip()
    match = (re.search(subject+r"\s+"+verb+r"\b[.,:!\s]*$",before,re.I)
             or re.match(subject+r"\s+"+verb+r"\b",after,re.I)
             or re.match(verb+r"\s+"+subject,after,re.I))
    role = match[1].lower().replace(" ","_") if match else "hero"
    return "hero" if role in ("i","noir") else role


def valid_timing(tm, total):
    if not isinstance(tm,dict) or total<=0 or any(
        not isinstance(tm.get(k),list) or len(tm[k])!=total for k in ("words","times")
    ) or any(not isinstance(w,str) or not w.strip() for w in tm["words"]):
        return False
    try:
        duration = tm["duration"]
        if type(duration) not in (int,float) or not math.isfinite(duration) or duration<=0:
            return False
        last = 0
        for start, end in tm["times"]:
            if type(start) not in (int,float) or type(end) not in (int,float):
                return False
            if not last <= start < end <= duration:
                return False
            last = end
    except (TypeError,KeyError,ValueError):
        return False
    return True


def stage(meta):
    if __package__:
        from .crush_direction import split_line
    else:
        from crush_direction import split_line
    result = []
    for i, part in enumerate(meta["sections"]):
        for sentence in sentences(part):
            for line in [sentence] if i == 0 else split_line(sentence):
                place = {"hero": [0, 0, 0]}
                for role in (
                    "polly",
                    "finn",
                    "rex",
                    "zoe",
                    "mom",
                    "grandma_rose",
                    "miss_hart",
                    "principal_cole",
                    "mayor_grant",
                ):
                    if re.search(r"\b"+role.replace("_"," ")+r"\b", line, re.I):
                        place[role] = [
                            (-1 if len(place) % 2 else 1) * 3.4 * ((len(place) + 1) // 2),
                            0,
                            0,
                        ]
                beat = dict(
                    text=line,
                    set=meta["location"] if not result else "auto",
                    place=place,
                    do=[],
                    story_role=ROLES[i],
                )
                # The narrator reads written notes. Assign spoken quotes to their actual speaker.
                for quote in re.finditer(r'["“]([^"”]+)["”]', line):
                    actor = speaker(line,quote,result[-1]["text"] if result else "")
                    if actor not in place:
                        place[actor]=[(-1 if len(place)%2 else 1)*3.4*((len(place)+1)//2),0,0]
                    first_word = len(line[: quote.start()].split())
                    beat.setdefault("dialogue", []).append(
                        dict(
                            who=actor,
                            at=f"w{first_word}",
                            until=f"w{first_word + len(quote[1].split())}",
                        )
                    )
                if not result:
                    # The cold open names the actual story prop. Only add physical evidence if a
                    # corresponding noun occurs. Never invent a token action to pass hook checks.
                    prop = meta["prop"]
                    if prop in (
                        "microphone",
                        "trophy",
                        "receipt",
                        "diary",
                        "letter",
                        "rose",
                        "torch",
                        "compass",
                        "umbrella",
                        "photograph",
                        "calculator",
                        "key",
                        "chalk",
                    ) and prop in words(line):
                        beat["props"] = [dict(prop=prop, pos=[-2.5, -1.5, 0])]
                if i in (0, 4, 6, 7, 8):
                    beat["key_beat"] = True
                result.append(beat)
    shorts190.stage(meta,result)
    return result


def outline(beats, tm=None):
    # Percentages classify unmarked drafts only. Never create animation clocks from word counts.
    total = sum(len(b["text"].split()) for b in beats)
    aligned = bool(
        valid_timing(tm,total)
        and words(" ".join(tm.get("words", []))) == words(" ".join(b["text"] for b in beats))
    )
    rows = []
    cursor = 0
    for i, b in enumerate(beats):
        stop = cursor + len(b["text"].split())
        start = float(tm["times"][cursor][0]) if aligned and cursor < total else None
        end = (
            (float(tm["times"][stop][0]) if stop < total else float(tm["duration"])) if aligned else None
        )
        progress = start / tm["duration"] if aligned and start is not None else cursor / max(1, total)
        role = ROLES[max(k for k, t in enumerate(REFERENCE[:-1]) if t <= max(0, 60 * progress))]
        role = "hook" if not i else "ending" if i == len(beats) - 1 else role
        role = b.get("story_role", role)
        if role not in ROLES:
            raise ValueError("Unknown story_role " + str(role))
        emotions = tags(b["text"], EMOTIONS)
        rows.append(
            dict(
                beat=i,
                role=role,
                start=start,
                end=end,
                first_word=cursor,
                words=stop - cursor,
                emotions=emotions,
                location=b.get("set", "auto"),
                key=bool(b.get("key_beat")),
            )
        )
        cursor = stop
    return rows


def analysis(clip, plan, tm=None, *, full=False):
    clip = Path(clip)
    snap = audience.snapshot(clip)
    beats = plan.get("beats", [])
    text = " ".join(b["text"].strip() for b in beats).strip()
    meta = plan.get("story", {})
    if not isinstance(meta, dict):
        raise ValueError("story must be an object")
    generated = bool(meta.get("sections") and " ".join(meta["sections"]).split() == text.split())
    genre = meta.get("genre", "auto")
    slot = meta.get("slot")
    learned = snap["audience"].get("recommend", {})
    target = target_for(genre, slot, meta.get("target"), learned)
    rows = outline(beats, tm)
    sig = signature(text, beats, meta if generated else {})
    prior = snap["history"]
    risk, matches = compare(sig, prior)
    lines = list(sentences(text))
    head = first(lines)
    tail = " ".join(lines[-2:])
    changes, edits = polish(text)
    aligned = bool(rows and rows[0]["start"] is not None)
    actual = tm["duration"] if aligned else None
    notes = []

    def note(code, message, indices=()):
        notes.append(dict(code=code, review=message, beats=list(indices)))

    for i,b in enumerate(beats):
        for quote in re.finditer(r'["“]([^"”]+)["”]', b["text"]):
            actor = speaker(b["text"],quote,beats[i-1]["text"] if i else "")
            at = "w"+str(len(b["text"][:quote.start()].split()))
            if actor!="hero" and not any(d.get("at")==at and plan.get("cast",{}).get(d.get("who"),d.get("who"))==actor
                                         for d in b.get("dialogue",[])):
                note("speaker",f"Check the quoted line by {actor} at {at}.",[i])
    if not text:
        note("script", "Write a script before narration.")
    if not re.match(r"^in this town\b", head, re.I):
        note("hook", "Open with In this town.", [0])
    if len(words(head)) > 15:
        note("hook", "Move the consequence ahead of the explanation.", [0])
    if not set(words(text)) & {"i", "me", "my", "mine", "i'm", "i'd", "i've"}:
        note("voice", "Check Noir's first-person narration.")
    if not aligned:
        note("timing", "Await matching aligned narration for retention and hook timing.")
    if tm and not aligned:
        note("stale", "Timing does not match the current script. Realign before production.")
    lead = " ".join(w for w, t in zip(tm["words"], tm["times"]) if t[0] < 3) if aligned else ""
    if aligned and (
        len(words(lead)) <= 3
        or not (set(words(lead)) & set(CONCRETE) or tags(lead, MECHANISMS) or tags(lead, EMOTIONS))
    ):
        note(
            "hook",
            "Check whether the premise or consequence is visible in the first three seconds.",
            [0],
        )
    if not aligned and text and abs(len(text.split()) - target * 2.85) > target * 0.65:
        note("budget", "Check script length against the target. Confirm with an actual recording.")
    if aligned and actual > target * 1.10:
        note("long", "Trim exposition or optional details before recording again.")
    if aligned and actual < target * 0.78:
        note("short", "Check whether the conflict earns another beat. Avoid padding.")
    if slot and aligned:
        a, b = audience.experiment()[slot - 1]["range_seconds"]
        if not a <= actual <= b:
            note("experiment", f"Actual duration is outside slot range {a}–{b} seconds.")
    for i, line in enumerate(lines):
        if len(words(line)) > 24:
            note("sentence", f"Split sentence {i + 1} at a natural pause.")
        if i and words(line) == words(lines[i - 1]):
            note("repeat", f"Review repeated sentence {i + 1}.")
    for connector in ("then", "suddenly", "but"):
        if sum(first(words(line)) == connector for line in lines) > max(2, len(lines) // 5):
            note("connector", f"Vary sentence openings using {connector}.")
    if len(lines) > 4 and not any('"' in s or "“" in s for s in lines):
        note("dialogue", "Consider letting a character speak at the turning point.")
    if len(lines) > 4 and len(set(simple(head)) & set(simple(tail))) == 0:
        note("callback", "Check that the ending resolves the opening promise.")
    if not sig["twist"]:
        note("twist", "Check for a meaningful reveal or a reversal.")
    clues = set(simple(" ".join(lines[: max(1, len(lines) // 2)]))) & set(
        simple(" ".join(lines[max(1, len(lines) // 2) :]))
    )
    if len(lines) > 4 and not clues:
        note("foreshadow", "Plant a concrete clue before the reveal.")
    # Flag contradictions for review rather than changing character intent.
    for i, line in enumerate(lines[:-1]):
        m = re.search(r"\b(I|Polly|Finn|Rex|Zoe|Mom) (?:can never|cannot|can't) (\w+)", line, re.I)
        if m and re.search(
            r"\b" + re.escape(m[1]) + r" (?:can )?" + re.escape(m[2]) + r"\b",
            " ".join(lines[i + 1 :]),
            re.I,
        ):
            note("rule", f"Explain the exception to the rule introduced in sentence {i + 1}.")
    for key, item in matches.items():
        if item["similarity"] >= 80:
            note("repeat_" + key, f"Similar {key} in {item['clip']} within {item['window']} episodes.")
    for key in snap["audience"].get("review_sections", []):
        note(
            "retention",
            "Past retention drops near " + key,
            [r["beat"] for r in rows if r["role"] == key],
        )
    gaps = []
    if aligned:
        last = 0
        last_role = ""
        for r, b in zip(rows, beats):
            event = (
                r["key"]
                or b.get("prop_actions")
                or b.get("interactions")
                or any(
                    a.get("do") not in ("face", "look", "hold", "alive", "speak", "blink")
                    for a in b.get("do", [])
                )
            )
            if event or r["role"] != last_role and b.get("story_role"):
                if r["start"] - last > 8:
                    gaps.append([last, r["start"]])
                last = r["start"]
            last_role = r["role"]
        if actual - last > 8:
            gaps.append([last, actual])
        if gaps:
            note("pacing", "Check long passages without a marked change of stakes or action.")
    if beats and not (
        beats[0].get("do") or beats[0].get("prop_actions") or beats[0].get("interactions")
    ):
        note("visual", "Stage the opening consequence on screen. Check V7 and V14 evidence.", [0])
    if sig["ending"] not in ENDINGS:
        raise ValueError("Unknown ending")
    counts = Counter(n["code"] for n in notes)

    def measure(*codes):
        return max(0, 100 - 20 * sum(counts[c] for c in codes))

    hook_score = next(
        (
            h["score"]
            for h in hook_choices(head, None, prior, learned)
            if h["text"].lower() == head.lower()
        ),
        0,
    )
    scores = dict(
        hook=min(measure("hook", "visual"), hook_score),
        originality=100 - risk if risk is not None else None,
        emotional_impact=min(100, 25 * len(tags(text, EMOTIONS))),
        visual_potential=min(
            100, 15 * len(set(words(text)) & set(CONCRETE)) + 10 * sum(bool(b.get("do")) for b in beats)
        ),
        pacing=measure("pacing", "long", "short", "sentence", "connector") if aligned else None,
        consistency=measure("voice", "rule", "repeat", "foreshadow"),
        replay=min(100, 20 * len(clues) + 20 * (sig["ending"] in ("loop", "hidden_clue"))),
        ending=measure("callback", "twist", "repeat_ending") if len(lines) > 2 else None,
        repetition_risk=risk,
    )
    result = dict(
        versions=VERSIONS,
        signature=sig,
        genre=genre,
        slot=slot,
        target_seconds=target,
        actual_seconds=actual,
        word_budget=round(target * 2.85),
        words=len(text.split()),
        first_three_seconds=lead or None,
        sections=rows,
        roles_marked=all("story_role" in b for b in beats),
        gaps=gaps,
        emotions=tags(text, EMOTIONS),
        clues=sorted(clues),
        ending_direction=ENDINGS[sig["ending"]],
        scores=scores,
        history_count=len(prior),
        matches=matches,
        audience=snap["audience"],
        review=notes,
        revision=changes,
        edits=edits,
        automatic_edits=meta.get("edits", []) if generated else [],
        generated=generated,
    )
    short=plan.get("shorts_profile")=="short"
    if short:
        result["word_budget"]=round(target*2.5)
    result["retention190"]=shorts190.assess(plan,result,tm,lines,beats)
    if full:
        draft = describe(clip, meta.get("requested_genre", genre), slot, target, short)
        result.update(
            ideas=draft["ideas"],
            suggestion=draft["script"],
            hooks=hook_choices(head, lines[1] if len(lines) > 1 else None, prior, learned)
            if not generated
            else next(
                (v["hooks"] for v in draft["ideas"] if v["card"] == sig["card"]), meta.get("hooks", [])
            ),
        )
    return result


def publish(clip, plan, tm=None):
    clip = Path(clip)
    path = clip / "timings.json"
    if tm is None and path.is_file():
        tm = json.loads(path.read_bytes())
    report = analysis(clip, plan, tm, full=True)
    audience.atomic(clip / "story_report.json", report)
    audience.atomic(clip / "retention190.json",report["retention190"])
    for finding in report["retention190"]["risks"]:
        print("V190 REVIEW",finding["kind"],finding["note"])
    if __package__:
        from . import report45
    else:
        import report45
    report45.story(clip, report, plan["beats"])
    print(
        "STORY V45",
        report["words"],
        "words, target",
        report["target_seconds"],
        "actual",
        report["actual_seconds"],
    )
    for issue in report["review"]:
        print("V45 REVIEW", issue["code"], issue["review"])
    return report


def bind(plan):
    report = analysis(plan.clip, plan.p, plan.tm)
    plan.story_report = report
    for beat, row in zip(plan.p["beats"], report["sections"]):
        beat["_story45"] = dict(versions=VERSIONS, **row)
        if not report["generated"] or not plan.tm or not report["actual_seconds"]:
            continue
        intent = {
            "joy": "celebrate",
            "fear_of_loss": "flee",
            "betrayal": "challenge",
            "regret": "comfort",
            "loneliness": "comfort",
        }.get(first(row["emotions"]))
        if row["role"] == "twist":
            intent = "discover"
        if intent and "hero" in beat.get("place", {}):
            beat.setdefault("direction_cue", dict(intent=intent, who="hero"))


def import_history(paths, clips):
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"core"))
    if __package__:
        from . import world35
    else:
        import world35
    for raw in paths:
        path = Path(raw)
        plan = json.loads((path / "plan.json").read_bytes())
        tm = path / "timings.json"
        beats = plan["beats"]
        stages = outline(beats, json.loads(tm.read_bytes()) if tm.is_file() else None)
        text = " ".join(b["text"] for b in beats)
        if not text.strip():
            raise ValueError("Empty episode " + path.name)
        meta = plan.get("story", {})
        audience.record(
            Path(clips) / path.name,
            dict(
                signature=signature(text, beats, meta),
                genre=meta.get("genre", "auto"),
                slot=meta.get("slot"),
                sections=stages,
                actual_seconds=stages[-1]["end"],
            ),
        )
        # For automatic locations only trust a stored, resolved staging report.
        report_path = path/"world_report.json"
        stored = json.loads(report_path.read_bytes()) if report_path.exists() else {}
        resolved = stored.get("beats",[])
        staged = []
        for i, beat in enumerate(beats):
            stage = resolved[i] if len(resolved)==len(beats) else {}
            location = beat.get("set","auto")
            if location=="auto":
                location=stage.get("location")
            staged.append(dict(beat,set=location,_world=stage))
        if all(b["set"] for b in staged):
            world35.record(Path(clips)/path.name,dict(patterns=world35.patterns(staged)))
        else:
            print("WORLD REVIEW unresolved archive locations, story only",path.name)
        if __package__:
            from . import review110
        else:
            import review110
        review110.import_archive(path,Path(clips)/path.name,stages)
        print("Imported", path.name)
