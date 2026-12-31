"""Short-form experiments. Do not modify an authored script or guess word clocks."""

import re

if __package__:
    from . import retention190
else:
    import retention190

# Each short opens on a consequence and resolves the main question before the last turn.
STORIES = {
    "gold_bell": (
        "horror",
        "false_villain",
        "school_hall",
        "bell",
        "gold",
        "1 Bell Turned Me to Gold",
        "Who Broke the Golden Curse?",
        """bells petrify.|My hands turned to solid gold. The school bell rang again.|Every student in the hall became a statue.|Only Rex could move. He was running straight at me.|I wanted to scream. Then I saw the note in his hand.|It said we needed one sound louder than the bell.|Rex screamed. My hands moved again.|Everyone turned back to normal except Rex. He was gold now. I took a deep breath and screamed until he laughed.|Nobody ever rang that school bell again. We knew that""",
    ),
    "ribbon": (
        "drama",
        "emotional_revelation",
        "park",
        "letter",
        "ribbon",
        "My Ribbon Led Me to Mom",
        "Why Did Mom Keep My Ribbon?",
        """promises bind.|My ribbon appeared the day Mom missed my school play.|I thought she had forgotten me again.|I followed that pink ribbon all the way through the park.|It stopped at a letter on an empty bench.|Inside was a ticket for a seat in the back row.|Mom had been there. She knew every line.|She had stayed behind the curtain so I could sing without getting nervous. I hugged her and promised to save her a front seat next time.|That's when I remembered that""",
    ),
    "thief": (
        "betrayal",
        "double_betrayal",
        "classroom",
        "key",
        "tiny",
        "1 Stolen Key Made Me Shrink",
        "Who Hid the Key in My Bag?",
        """thieves shrink.|I was shorter than my own school bag.|Somebody had slipped a stolen key inside it.|Rex pointed at me. Even my best friend Finn looked away.|I emptied the bag. The key fell at his feet.|He picked it up and tried to hide it.|Finn shrank. He admitted stealing it. I grew back.|But he said Rex had paid him. Rex laughed and tried to run. Then he shrank too. They had stolen the key together.|I finally understood why our teacher always said that""",
    ),
    "cave_light": (
        "adventure",
        "unexpected_friendship",
        "cave",
        "map_pile",
        "wings",
        "1 Fall Gave Me Wings",
        "Who Caught Me in the Cave?",
        """wings sprout.|My wings opened just before I hit the cave floor.|High above me, Rex was hanging from a narrow ledge.|He had stolen my map and left me behind.|Now he was begging me to catch him.|I flew up and told him to let go.|He fell. His wings opened too.|We flew home together. He gave me back my map. The next morning I found a new route drawn on it and two names at the top.|I smiled. We both knew that""",
    ),
    "wing_secret": (
        "romance",
        "hidden_identity",
        "school_hall",
        "letter",
        "wings",
        "My Crush Gave Me Wings",
        "Why Did My Crush Grow Wings?",
        """love lifts.|My wings appeared at school, in front of everyone.|Rex laughed. I wanted to disappear.|Polly hid a letter behind her back. My wings grew still.|I thought I knew her secret, until Finn showed me his letter.|Both letters were invitations to the school dance.|But mine had a tiny heart inside. Polly drew it herself.|Polly blushed. I smiled. Polly had wings too.|All morning I thought those wings gave away my secret. Now I know they gave away hers. That's how I learned that""",
    ),
    "tiny_lie": (
        "comedy",
        "power_reversal",
        "classroom",
        "trophy",
        "tiny",
        "1 Lie Made Me Tiny",
        "Why Did My Rival Shrink Too?",
        """liars shrink.|My enormous school trophy towered over me.|I lied about winning it. Rex wanted his prize back.|I tried to hide behind the trophy, but everyone laughed.|Rex said he won it alone. He shrank too.|Then I remembered who actually crossed the finish line first.|It was Polly. We both admitted it. I grew back.|Rex stayed tiny. He had one more secret. The trophy was chocolate, and he had already eaten half of it.|He promised he hadn't touched it. And that's how I found out that""",
    ),
    "giant_wish": (
        "mystery",
        "unexpected_sacrifice",
        "library",
        "diary",
        "giant",
        "1 Wish Made Me a Giant",
        "Who Spent a Wish to Save Me?",
        """wishes grow.|I wished for a friend and hit the ceiling.|Everyone ran outside except Finn.|He found my diary open at the last page.|A warning said only another wish could set me free.|I tried to stop him. Finn smiled and closed his eyes.|Finn wished me free. My size returned to normal.|Then I saw Finn grow taller than the shelves. He had spent his only wish on me. Now it was my turn to save him.|There was just one problem. I knew that""",
    ),
    "tail_trick": (
        "weird",
        "secret_protector",
        "town_square",
        "letter",
        "tail",
        "My Tail Knows Who Lied",
        "Why Did My Tail Point at Me?",
        """tails snitch.|Mine pointed straight at my best friend.|Finn swore he hadn't taken my letter. I was furious.|Then my tail turned toward Polly. She looked scared too.|They both said my letter was safe. My tail wouldn't move.|I opened my pocket. The letter was still there.|My tail was pointing at me. I had lied about what was inside.|It was my apology to Finn. He had kept my secret so nobody would laugh. I finally said sorry.|Finn smiled and reminded me that""",
    ),
}


def cards():
    for key, (
        genre,
        twist,
        location,
        prop,
        form,
        title,
        backup,
        story,
    ) in STORIES.items():
        parts = story.strip().split("|")
        yield dict(
            card=key,
            genre=genre,
            twist=twist,
            ending="loop",
            location=location,
            prop=prop,
            parts=parts,
            cold=parts[0],
            family=key,
        )


def stage(meta, beats):
    key = meta.get("card")
    if key not in STORIES:
        return
    first = beats[0]
    form = STORIES[key][4]
    first["opening_form190"] = form
    first["events110"] = [
        dict(op="transform", who="hero", form=form, at="w0", duration=0.55)
    ]
    if key == "tiny_lie":
        first["props"] = [dict(prop="trophy", pos=[-1.9, 0.35, 0], scale=2.7)]
    elif key in ("gold_bell", "thief", "cave_light"):
        first["props"] = [dict(prop=meta["prop"], pos=[-1.9, 0, 0])]
    if form in ("ribbon", "tail"):
        first["events110"][0]["aim"] = [3.2, -0.35, 1.35]
    # Only animate literal transformations in the selected script.
    cues = {
        "gold_bell": [
            ("hands moved", "hero", "normal", "moved"),
            ("he was gold", "rex", "gold", "gold"),
            ("he laughed", "rex", "normal", "laughed"),
        ],
        "thief": [
            ("finn shrank", "finn", "tiny", "shrank"),
            ("grew back", "hero", "normal", "grew"),
            ("he shrank", "rex", "tiny", "shrank"),
        ],
        "cave_light": [("his wings", "rex", "wings", "wings")],
        "wing_secret": [("polly had wings", "polly", "wings", "wings")],
        "tiny_lie": [
            ("he shrank", "rex", "tiny", "shrank"),
            ("grew back", "hero", "normal", "grew"),
        ],
        "giant_wish": [
            ("size returned", "hero", "normal", "returned"),
            ("finn grow", "finn", "giant", "grow"),
        ],
    }
    marked = False
    for b in beats:
        line = b["text"].lower()
        if key == "cave_light" and line.startswith("we flew"):
            b["place"]["rex"] = [3.4, 0, 0]
            b["do"].extend(
                dict(who=who, do="fly", at="w1", peak_at="w1")
                for who in ("hero", "rex")
            )
        for phrase, who, form, word in cues.get(key, []):
            if phrase in line:
                b["place"].setdefault(who, [-3.6, 0, 0] if who != "hero" else [0, 0, 0])
                i = next(
                    j for j, w in enumerate(line.split()) if w.strip(".,!?") == word
                )
                b.setdefault("events110", []).append(
                    dict(op="transform", at=f"w{i}", form=form, who=who)
                )
        trigger = {
            "gold_bell": "moved",
            "wing_secret": "heart",
            "ribbon": "there",
            "tiny_lie": "polly",
            "thief": "shrank",
            "cave_light": "opened",
            "giant_wish": "free",
            "tail_trick": "me",
        }[key]
        tokens = [w.strip(".,!?") for w in line.split()]
        if not marked and b["story_role"] == "twist" and trigger in tokens:
            b["payoff190"] = "w" + str(tokens.index(trigger))
            marked = True


def profile(generated, genre, slot, target, choice, snapshot):
    signal = snapshot.get("audience", {}).get("performance190", {})
    band = signal.get("recommend", {}).get("band")
    if choice == "short" and (slot or target is not None and not 35 <= target <= 45):
        raise ValueError("The short experiment requires 35–45 seconds without a slot")
    if choice == "short":
        return "short", target or 40
    if (
        slot
        or target is not None
        or choice == "standard"
        or not generated
        or genre != "auto"
    ):
        return "standard", target
    if band in ("B", "C", "D"):
        return "adaptive", {"B": 58, "C": 80, "D": 128}[band]
    return "short", 40


def title_check(title):
    emoji = sum(
        1 for c in title if 0x1F300 <= ord(c) <= 0x1FAFF or 0x2600 <= ord(c) <= 0x27BF
    )
    return dict(
        text=title,
        characters=len(title),
        one_emoji=emoji == 1,
        mobile=len(title) <= 40 and emoji == 1 and bool(re.search(r"\w", title)),
        front=title[:24],
        number_first=bool(re.search(r"\d", title[:15])),
    )


def titles(first, meta):
    key = meta.get("card")
    if key in STORIES:
        a, b = STORIES[key][5:7]
    else:
        rule = re.sub(r"(?i)^in this town[, ]*", "", first).strip(' .!?"')
        a = rule[:1].upper() + rule[1:]
        if len(a) > 38:
            a = " ".join(a.split()[:6])
            if len(a) > 36:
                a = a[:36].rsplit(" ", 1)[0]
            a += "…"
        if not a:
            a = "What Happened to Noir?"
        b = "What Would You Do in This Town?"
    a = re.sub(r"[^a-zA-Z0-9 ,.?!’–…\x27-]", "", a).strip() or "What Happened to Noir?"
    return [title_check(a + " 😱"), title_check(b + " 😳")]


def assess(plan, report, tm, lines, beats):
    short = plan.get("shorts_profile") == "short"
    timed = report["actual_seconds"] is not None
    sections = report["sections"]
    first = lines[0] if lines else ""
    last = lines[-1] if lines else ""
    rule_end = None
    if timed and first:
        count = len(first.split())
        if 0 < count <= len(tm["times"]):
            rule_end = tm["times"][count - 1][1]
    tagged = next((i for i, b in enumerate(beats) if b.get("payoff190")), None)
    explicit = tagged is not None
    if not explicit:
        tagged = next(
            (
                i
                for i, b in enumerate(beats)
                if b.get("story_role") in ("twist", "climax")
            ),
            None,
        )
    payoff = sections[tagged]["start"] if tagged is not None else None
    if tagged is not None and timed:
        marker = beats[tagged].get("payoff190")
        if re.fullmatch(r"w[0-9]+", str(marker)):
            offset = int(marker[1:])
            if offset >= len(beats[tagged]["text"].split()):
                raise ValueError("payoff190 outside beat")
            payoff = tm["times"][sections[tagged]["first_word"] + offset][0]
    visual = []
    for i, b in enumerate(beats):
        cues = [
            k
            for k in (
                "opening_form190",
                "flying",
                "props",
                "do",
                "events110",
                "prop_actions",
                "interactions",
                "story_cues",
            )
            if b.get(k)
        ]
        visual.append(
            dict(
                beat=i,
                cues=cues,
                emotions=sections[i]["emotions"],
                role=sections[i]["role"],
                start=sections[i]["start"],
            )
        )
    risks = []

    def flag(kind, note, beat=0):
        risks.append(dict(kind=kind, beat=beat, note=note))

    if beats and not visual[0]["cues"]:
        flag("frame_one", "Show the actual rule or consequence on the first frame.")
    if short:
        if not 90 <= report["words"] <= 110:
            flag("budget", "Try 90–110 words and verify the actual recording.")
        if timed and not 35 <= report["actual_seconds"] <= 45:
            flag("duration", "Review the recorded duration against the short trial.")
        if rule_end is not None and rule_end > 2:
            flag(
                "rule",
                "Shorten the first sentence or make the effect clearer immediately.",
            )
        if not explicit:
            flag("payoff", "Mark the first visible resolution with payoff190.")
        elif payoff is not None and payoff >= 30:
            flag("payoff", "Move the resolution earlier.", tagged)
        if not any(b.get("story_role") == "escalation" for b in beats):
            flag("conflict", "Check how the initial problem becomes more costly.")
        if len(report["emotions"]) < 2:
            flag("emotion", "Check for a visible emotional turn.")
    if timed:
        prev = 0
        for r in visual:
            if r["cues"]:
                prev = r["start"]
            elif r["start"] - prev >= 5:
                flag("rhythm", "Review this stretch without a staged cue.", r["beat"])
                prev = r["start"]
    for key in ["premise", "ending", "conflict"]:
        if report["matches"].get(key, {}).get("similarity", 0) >= 80:
            flag(
                "repeat",
                "Compare " + key + " against " + report["matches"][key]["clip"],
            )
    if short and not (
        re.search(r"\b(that|because|when|why)$", last, re.I)
        or report["signature"]["ending"] == "loop"
    ):
        flag("loop", "Read the last line into the opening aloud.", len(beats) - 1)
    return dict(
        versions=retention190.VERSIONS,
        profile=plan.get("shorts_profile", "standard"),
        aligned=timed,
        target=report["target_seconds"],
        seconds=report["actual_seconds"],
        rule_sentence_end=rule_end,
        first_two_seconds=" ".join(
            w for w, p in zip(tm["words"], tm["times"]) if p[0] < 2
        )
        if timed
        else None,
        payoff_explicit=explicit,
        payoff_start=payoff,
        loop_readback=last + " → " + first,
        candidates=titles(first, plan.get("story", {}) if report["generated"] else {}),
        beats=visual,
        risks=risks,
        learning=report["audience"].get("performance190", {}).get("recommend", {}),
    )
