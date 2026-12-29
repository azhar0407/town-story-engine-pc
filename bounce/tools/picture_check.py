"""Picture check: does each beat STAGE what its line names? (user rule 2026-11-19)

The vocabulary is bounce/core/picture_words.json. For every word of a beat's text that is in it, the beat must carry
one of the listed kinds of evidence (a set, a named prop, a held item, a verb, a face, a creature, a bus, a crowd).
Waivers: "not_shown": {"word": "why"} in the beat; every waiver is printed so the user sees it.

check_plan also appends staging-discipline WARNINGS (sign budget, repeated poses, jump/wave
overuse, face-swaps with no body change, and -- under plan "continuity" -- teleports). Those are
advice only: they never add to the missing/problem count, so old plans stay at 0 problems.

    problems, waivers, warnings = check_plan(plan_dict)
"""
import json
import math
import os
import re
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "..", "core", "picture_words.json"), encoding="utf8") as source:
    VOCAB = json.load(source)["entries"]
import sys  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "core"))
import propinfo  # noqa: E402
RENDERABLE_HELD = set(propinfo.HAND)            # hand items the renderer builds (proplib + phone/camera)


def _evidence(b, cast=None):
    ev = set()
    ev.add("set:" + b.get("set", ""))
    placed = set(b.get("place", {})) | {d["who"] for d in b.get("do", []) if "who" in d}
    for role in placed:                          # cast:<role> and cast:<avatar> for actors actually in the beat
        ev.add("cast:" + role.lower())
        if cast and cast.get(role):
            ev.add("cast:" + str(cast[role]).lower())
    for _who, items in (b.get("wear") or {}).items():   # wearables worn in this beat
        for it in items if isinstance(items, list) else [items]:
            prop = it if isinstance(it, str) else it.get("prop")
            if prop:
                ev.add("wear:" + prop.lower())
                ev.add("prop:" + prop.lower())
    for e in b.get("events110",[]):
        if e.get("op") in ("draw","mark","write","strike"): ev.add("verb:draw")
        if e.get("op")=="follow": ev.add("creature:"+e["animal"])
        if e.get("op")=="transform" and e.get("form")=="wings": ev.add("bug:wings")
        if e.get("op")=="pass": ev.add("verb:give")
        if e.get("op")=="attempt": ev.add("prop:door")
    for p in b.get("props", []):
        for nm in {p.get("name"), p.get("prop")} - {None}:
            ev.add("prop:" + nm.lower())
            if p.get("prop") or p.get("kind") == "model" or p.get("model"):
                ev.add("model:" + nm.lower())
        if p.get("prop") in ("homework", "homework_desk"):
            ev.add("prop:homework")
    for d in b.get("do", []):
        v = d.get("do")
        ev.add("verb:" + str(v))
        if v == "shadow":
            ev.add("verb:" + d.get("motion","point"))
        if v == "grab_sleeve" or d.get("gesture") == "grab_sleeve":
            ev.add("verb:grab")
        if v == "cap_pull":
            ev.update({"verb:pull","held:hat","held:*"})
        if v=="gesture" and d.get("gesture")=="hand_over" and d.get("target"):
            ev.update({"verb:give","held:"+d.get("item","phone"),"held:*"})
        if v == "hold":
            ev.add("held:" + d.get("item", "phone"))
            ev.add("held:*")
        if v == "selfie":
            ev.add("held:phone")
            if d.get("sink", 0.3):
                ev.add("verb:sink")
        if v == "photo":
            ev.add("held:" + d.get("item", "camera"))
        if d.get("face"):
            ev.add("face:" + d["face"])
        ev.update({"cry": {"face:cry", "face:sob"}, "laugh": {"face:joy", "face:grin"},
                   "celebrate": {"face:joy", "face:happy"}, "tremble": {"face:terror", "face:worried"},
                   "push": {"verb:push"}, "grab_pull": {"verb:grab"}}.get(v, set()))
        if v == "sit" and str(d.get("on", "")).startswith("swing"):
            ev.update({"verb:swing", "prop:swing"})
        if v == "sleep":
            ev.update({"verb:lie", "face:sleep"})
        if v in ("eat", "give") and d.get("item"):
            ev.add("held:" + d["item"])
            ev.add("held:*")
        if v == "ride":
            ev.add("prop:bike")
        if v == "bug":                                   # cooties stages: 0-1 spots, 2 antennae, 3 wings
            st = float(d.get("to", 1))
            ev.update({"bug:spots"} | ({"bug:antennae"} if st >= 2 else set()) | ({"bug:wings"} if st >= 3 else set()))
        if v == "draw":
            ev.update({"held:" + d.get("item", "marker"), "held:*"})
        if v == "scoop":
            ev.update({"verb:carry", "held:*"})
    for _n, st in (b.get("bugs") or {}).items():
        st = float(st)
        if st > 0:
            ev.update({"bug:spots"} | ({"bug:antennae"} if st >= 2 else set()) | ({"bug:wings"} if st >= 3 else set()))
    if b.get("flying"):
        ev.add("verb:fly")
    if b.get("signs"):
        ev.add("sign")
    for tk in b.get("turkeys", []):
        style = str(tk.get("style", "turkey"))
        ev.add("creature:" + style)
        ev.add("creature:" + style.partition(":")[0])
        if tk.get("walk"):                               # a creature walking counts as walking (the Gatekeeper)
            ev.update({"verb:walk", "verb:run"} if tk.get("speed", 5.5) > 7 else {"verb:walk"})
        if style.partition(":")[0] in ("beetle", "ladybug", "firefly", "cootie", "queen"):  # (dog is not a bug)
            ev.add("creature:bug")
    if b.get("bus") is not None:
        ev.add("bus")
    life = b.get("life", [0, 0])
    if b.get("followers") or (life and sum(life) >= 6):
        ev.add("crowd")
    return ev


def _words(text):
    return [w for w in re.findall(r"[a-z][a-z'\-]*", text.lower())]


def check_beat(b, cast=None):
    """-> (missing [(word, need)], waived [(word, why)], warnings [str])"""
    ev = _evidence(b, cast)
    words = set(_words(b["text"]))
    waive = {k.lower(): v for k, v in (b.get("not_shown") or {}).items()}
    missing, waived, warn = [], [], []
    for e in VOCAB:
        hit = next((w for w in e["words"] if w in words), None)
        if hit is None:
            continue
        ok = any(all(part in ev for part in need.split("+")) for need in e["need"])
        if hit in ("bell","bells") and ev & {"prop:bell","held:bell"}: ok=True
        if hit=="door" and "prop:front_door" in ev: ok=True
        if hit=="clock" and ev & {"prop:alarm_clock","held:alarm_clock"}: ok=True
        if ok:
            continue
        key = next((w for w in e["words"] if w in waive), None)
        if key:
            waived.append((hit, waive[key]))
        else:
            missing.append((hit, " or ".join(e["need"])))
    for d in b.get("do", []):
        if d.get("do") == "hold" and d.get("item", "phone") not in RENDERABLE_HELD:
            warn.append("held item %r is not built in the renderer yet (only %s)" % (d.get("item"), sorted(RENDERABLE_HELD)))
    for p in b.get("props", []):
        if p.get("name") and not (p.get("prop") or p.get("kind") == "model" or p.get("model")):
            warn.append("prop %r is a plain box (looks like a placeholder)" % p["name"])
    for _who, items in (b.get("wear") or {}).items():
        for it in items if isinstance(items, list) else [items]:
            prop = it if isinstance(it, str) else it.get("prop")
            if prop not in propinfo.WEAR:
                warn.append("wearable %r is not built in the renderer yet (only %s)"
                            % (prop, sorted(propinfo.WEAR)))

    # camera/staging glitch warnings (Never Blink review 2026-12-17): warnings only
    for sh in b.get("shots", []) or []:
        if sh.get("size") in ("close", "xclose"):
            warn.append("camera: %s shot risks head crop / chair-back occlusion; prefer medium" % sh["size"])
        on = sh.get("on")
        if isinstance(on, str) and on.startswith("prop:"):
            warn.append("camera: shot framed on %s (prop) risks blank/clipped frame; frame an actor" % on)
        # foreground-occlusion / edge-crop risks (Never Blink fix round 2, 2026-12-17)
        place = b.get("place") or {}
        names = on if isinstance(on, list) else [on]
        pts = [place[n] for n in names if isinstance(n, str) and n in place]
        if b.get("set") == "classroom" and abs(sh.get("az", 0)) >= 40 and pts:
            warn.append("camera: classroom shot az %s risks foreground chair-back slab "
                        "covering >15%% of frame; occluder hide must catch it, eyeball first render"
                        % sh.get("az"))
        if len(pts) >= 2:
            spread = max(math.hypot(a[0] - c[0], a[1] - c[1]) for a in pts for c in pts)
            if spread > 7:
                warn.append("camera: group shot subjects %.1f studs apart risks edge cropping; "
                            "frame one subject" % spread)
    for who, h in (b.get("flying") or {}).items():
        pl = (b.get("place") or {}).get(who)
        surfaces = propinfo.SURFACES.get(b.get("set", ""), {})
        if pl and surfaces and not any(x0 <= pl[0] <= x1 and y0 <= pl[1] <= y1
                                       for x0, y0, x1, y1, _z in surfaces.values()):
            warn.append("staging: %s flying at %s with no furniture surface under them on set %r"
                        % (who, pl[:2], b.get("set")))
    # sign/prop camera-clipping risks (empty_chair review 2026-12-17): a sign faces +y;
    # over an actor facing -y (yaw~180) the camera sees its solid coloured back as a slab,
    # and a wide sign (w=0.85*len*size+1) at the subject plane can fill/clip the frame.
    for sg in b.get("signs", []) or []:
        txt, sz = str(sg.get("text", "")), float(sg.get("size", 1.0))
        w = max(2.0, 0.85 * len(txt) * sz + 1.0)
        if w > 8:
            warn.append("camera: sign %r is %.1f studs wide (size %s); shrink it or move it "
                        "behind the subject, it can fill/clip the frame" % (txt, w, sz))
        over = sg.get("over")
        pl = (b.get("place") or {}).get(over) if over else None
        if pl and len(pl) > 2 and abs((float(pl[2]) + 180) % 360 - 180) > 90:
            warn.append("camera: sign %r over %s who faces away from +y; camera sees the "
                        "sign's solid back slab -- drop it or move it behind the subject" % (txt, over))
        if sg.get("pos"):
            sx, sy = float(sg["pos"][0]), float(sg["pos"][1])
            for who, pl in (b.get("place") or {}).items():
                if len(pl) >= 2 and math.hypot(sx - pl[0], sy - pl[1]) < 1.5:
                    warn.append("camera: sign %r sits at %s's plane; offset it behind the "
                                "subject so the camera cannot clip inside it" % (txt, who))
    if "red" in words and "face:blushing" not in ev:
        warn.append("staging: line says red/blush but no blushing face staged")
    return missing, waived, warn


LOCOMOTION = {"walk", "run", "scurry", "carry", "backwards", "fly"}


def _staging_warnings(plan, out):
    """Plan-level staging discipline, appended to beat warn lists. Warnings only, never problems."""
    beats = plan["beats"]
    n = len(beats)
    if not n:
        return

    # series hook: the first line must carry "in this town" (Azhar, 2026-12-17,
    # after Empty Chair / Last Name shipped without it). Warning, not a problem,
    # so old plans still check at 0 problems.
    first = str(beats[0].get("text") or "")
    if "in this town" not in first.lower():
        out[0][3].append(
            "staging: first line %r has no 'in this town' hook; "
            "open with 'In this town, ...' before making the voice" % first[:70])

    # sign budget: signs should punctuate, not narrate (budget 0.4 signs per beat)
    per_beat_signs = [len(b["signs"]) if isinstance(b.get("signs"), (list, tuple))
                      else (1 if b.get("signs") else 0) for b in beats]
    total_signs = sum(per_beat_signs)
    if total_signs / n > 0.4:
        heavy = sum(1 for c in per_beat_signs if c > 1)
        out[0][3].append(
            "staging: sign budget %d signs / %d beats = %.2f/beat > 0.40 budget "
            "(%d beat(s) carry >1 sign); cut signs and stage it instead"
            % (total_signs, n, total_signs / n, heavy))

    # repeated identical poses: same raw dict >3 uses, same named pose >6 uses
    dict_poses, named_poses = Counter(), Counter()
    jump_beats = wave_beats = 0
    for b in beats:
        verbs = set()
        for d in b.get("do", []):
            verbs.add(d.get("do"))
            if "pose" in d:
                pose = d["pose"]
                if isinstance(pose, dict):
                    dict_poses[json.dumps(pose, sort_keys=True, separators=(",", ":"))] += 1
                elif pose:
                    named_poses[str(pose)] += 1
        jump_beats += bool(verbs & {"jump", "hop"})
        wave_beats += "wave" in verbs
    for counter, budget, kind in ((dict_poses, 3, "identical pose dict(s)"),
                                  (named_poses, 6, "named pose(s)")):
        over = sorted(((c, label) for label, c in counter.items() if c > budget), reverse=True)
        if over:
            shown = "; ".join("%dx %s" % (c, label if len(label) <= 70 else label[:67] + "...")
                              for c, label in over[:6])
            if len(over) > 6:
                shown += "; (+%d more)" % (len(over) - 6)
            out[0][3].append("staging: repeated %s over %d-use budget: %s; vary the pose"
                             % (kind, budget, shown))

    # jump/wave overuse (share of beats, not raw verb count)
    if jump_beats / n > 0.25:
        out[0][3].append("staging: jump/hop in %d/%d beats = %.0f%% > 25%% budget; "
                         "find another reaction" % (jump_beats, n, 100 * jump_beats / n))
    if wave_beats / n > 0.15:
        out[0][3].append("staging: wave in %d/%d beats = %.0f%% > 15%% budget; "
                         "find another greeting/reaction" % (wave_beats, n, 100 * wave_beats / n))

    # face-swap with no body change for the same actor in the same beat (one warning per beat)
    for i, b in enumerate(beats):
        faced, bodied = [], set()
        for d in b.get("do", []):
            who = d.get("who")
            if not who:
                continue
            if d.get("do") == "face" or d.get("face"):
                if who not in faced:
                    faced.append(who)
            if d.get("do") and d.get("do") != "face":   # pose/walk/point/...: the body does something
                bodied.add(who)
        bare = [who for who in faced if who not in bodied]
        if bare:
            out[i][3].append("staging: face-swap without body change for %s; "
                             "add a pose/walk/etc for the same actor" % ", ".join(bare))

    # teleport under continuity: same set as the previous beat, place jumps >3 studs,
    # and the later beat gives that actor no locomotion verb to get there
    if plan.get("continuity"):
        for i in range(1, n):
            prev, b = beats[i - 1], beats[i]
            if not b.get("set") or b.get("set") != prev.get("set"):
                continue
            moving = {d["who"] for d in b.get("do", [])
                      if d.get("who") and d.get("do") in LOCOMOTION}
            jumps = []
            for who, here in (b.get("place") or {}).items():
                there = (prev.get("place") or {}).get(who)
                if who in moving or not there or len(here) < 2 or len(there) < 2:
                    continue
                try:   # place is [x, y, yaw]: distance over x/y only, yaw is not movement
                    dist = math.hypot(float(here[0]) - float(there[0]),
                                      float(here[1]) - float(there[1]))
                except (TypeError, ValueError):
                    continue
                if dist > 3:
                    jumps.append("%s moved %.1f studs" % (who, dist))
            if jumps:
                out[i][3].append("staging: teleport under continuity on set %r: %s from beat %d "
                                 "with no locomotion verb; walk/run there or keep the place"
                                 % (b["set"], ", ".join(jumps), i - 1))


def check_plan(plan):
    out = []
    for i, b in enumerate(plan["beats"]):
        if plan.get("wear"):                     # top-level wear dresses actors in the beat (beat wins per actor)
            placed = set(b.get("place", {})) | {d["who"] for d in b.get("do", []) if "who" in d}
            b = dict(b, wear={**{k: v for k, v in plan["wear"].items() if k in placed},
                              **(b.get("wear") or {})})
        m, w, x = check_beat(b, plan.get("cast"))
        out.append((i, m, w, x))
    _staging_warnings(plan, out)
    return out


if __name__ == "__main__":
    import sys
    p = json.load(open(sys.argv[1], encoding="utf8"))
    bad = 0
    for i, m, w, x in check_plan(p):
        for word, need in m:
            bad += 1
            print("beat %2d PICTURE: line says %r but the beat stages none of: %s" % (i, word, need))
        for word, why in w:
            print("beat %2d waived %r: %s" % (i, word, why))
        for s in x:
            print("beat %2d warn: %s" % (i, s))
    print(bad, "picture problem(s)")
