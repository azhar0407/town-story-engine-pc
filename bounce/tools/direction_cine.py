"""Cinematic shot refinements, per-cut protection and bake diagnostics."""

import math
from collections import Counter
from itertools import combinations, groupby
from statistics import mean

import shots
from acting_v8 import limb, world
from camera_v10 import eyes
from contact import smooth
from shot_check import _prop_at, _prop_boxes, _seg_box, _visible_prop

STYLES = dict(
    hide="push",
    discover="reveal",
    flee="handheld",
    challenge="low",
    comfort="wide",
    celebrate="snap",
    listen="hold",
)


def axis(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def mix(a, b, w):
    return tuple(x + (y - x) * w for x, y in zip(a, b))


def candidate(frame, style, u, who, other, first, ahead):
    cam = dict(frame["cam"])
    pos, target = cam["pos"], cam["target"]
    t = frame["t"]
    actor = frame["actors"][who]
    head = world(actor, (0, 0, 1.5))
    delta = 0.0
    if style == "hold":
        cam = dict(first)
        pos, target = cam["pos"], cam["target"]
    elif style=="establish":
        x,y,z=actor["loc"]
        angle=math.atan2(pos[0]-x,pos[1]-y)
        distance=14.5-1.1*smooth(u)
        pos=(x+distance*math.sin(angle),y+distance*math.cos(angle),z+5.6)
        target=(x,y,z+3.2)
        cam.update(sx=0,sy=.025,fov=48)
    elif style in ("push", "reveal", "snap"):
        delta = dict(push=0.061, reveal=0.105, snap=0.14)[style] * smooth(
            u * (4 if style == "snap" else 1)
        )
    elif style in ("wide", "high", "low"):
        delta = -0.095 if style == "wide" else -0.025
        pos = (*pos[:2], max(0.35, pos[2] + dict(high=0.85, low=-0.74, wide=0.31)[style]))
    elif style == "handheld":
        pos = (pos[0] + 0.026 * math.sin(t * 21), pos[1], pos[2] + 0.017 * math.cos(t * 26))
        cam["roll"] += 0.22 * math.sin(t * 13)
    elif style == "track":
        target = mix(target, world(ahead["actors"][who], (0, 0, 1)), 0.21)
    elif style == "shoulder" and other:
        shoulder = world(frame["actors"][other], (1.38, 0, 1.12))
        pos = mix(pos, shoulder, 0.46)
        target = mix(target, head, 0.68)
        cam["fov"] = min(60, cam["fov"] + 6)
    if style in ("reveal", "wide", "snap"):
        cam["fov"] *= 1.045 if style == "wide" else 0.97
    pos = mix(pos, target, delta)
    cam.update(pos=pos, target=target)
    if other and style in ("shoulder", "rack"):
        source = world(frame["actors"][other], (0, 0, 1.5))
        cam["focus"] = math.dist(pos, mix(source, head, smooth((u - 0.12) / 0.52)))
    return cam


def two_shot(group, event):
    # Keep faces and hands together for the entire cut. Reuse the
    # original camera side and reject candidates behind either actor.
    a, b = event["who"], event["other"]
    actors = group[len(group) // 2]["actors"]
    left, right = actors[a]["loc"], actors[b]["loc"]
    span = max(0.5, math.dist(left, right))
    centre = mix(left, right, 0.5)
    x, y, z = centre
    nx, ny = (left[1] - right[1]) / span, (right[0] - left[0]) / span
    cam = group[0]["cam"]
    if (cam["pos"][0] - x) * nx + (cam["pos"][1] - y) * ny < 0:
        nx, ny = -nx, -ny
    if any(math.cos(actors[n]["yaw"]) * ny - math.sin(actors[n]["yaw"]) * nx < -0.36 for n in (a, b)):
        return None
    distance = max(8.4, (span + 2.35) * 1.82)
    return dict(
        cam,
        pos=(x + nx * distance, y + ny * distance, z + 4.9),
        target=(x, y, z + 3.66),
        fov=53,
        roll=0,
        sx=0,
        sy=0,
    )


def direct(scene, frames, cfg, fps):
    flags = cfg["features"]
    subject, partner = cfg["subject"], cfg["partner"]
    mode = cfg["shot"]
    if mode not in {"auto", "rack", "shoulder", "track", "high", "static"} | set(STYLES.values()):
        raise ValueError("Unknown cinema_shot " + mode)
    rows = []
    cfg["cuts"] = []
    side = 0
    for cut, items in groupby(frames, key=lambda f: f["cut"]):
        group = list(items)
        t0 = group[0]["t"]
        who = next(
            (
                c["on"]
                for c in scene.performance.get("camera10", [])
                if abs(c["at"] - t0) < 0.043 and c["on"] in cfg["cast"]
            ),
            subject,
        )
        other = partner if who == subject else subject
        style = mode
        if mode == "auto":
            style = STYLES[cfg["intent"]]
            if not cfg["cuts"] and cfg["intent"]=="listen":
                style=scene.performance.get("world35",{}).get("camera",style)
            if cfg["authored"].get(who) in ("walk", "run", "scurry"):
                style = "track"
            elif style == "hold" and other and len(group) > fps and cut % 2 == 0:
                style = "shoulder"
            if not cfg["cuts"] and scene.performance.get("world35",{}).get("establish"):
                style="establish"
        if style == "static":
            style = "hold"
        safe = bool("camera" in flags and not cfg["locked_camera"] and who)
        pair = next(
            (
                e
                for e in cfg["contacts"]
                if e.get("other") and e["at"] < group[-1]["t"] and e["at"] + e["duration"] > t0
            ),
            None,
        )
        if not pair:
            pair=next((dict(who=e["who"],other=e["to"])
                       for e in scene.performance.get("studio110",{}).get("events",[])
                       if e["op"]=="pass" and e["t"]<=group[-1]["t"] and e["t"]+e["duration"]>=t0),None)
        if not pair:
            turns=list(dict.fromkeys(e["who"] for e in scene.performance.get("studio110",{}).get("events",[])
                      if e["op"]=="transform" and e["t"]<=group[-1]["t"] and e["t"]+e["duration"]>=t0))
            if len(turns)==2:
                pair=dict(who=turns[0],other=turns[1])
        shared = two_shot(group, pair) if safe and pair else None
        if shared:
            who, other = pair["who"], pair["other"]
            style = "interaction"
        event=max((f["focus110"] for f in group if f.get("focus110")),key=lambda e:e["detail"],default=None)
        if event and not shared and safe and event["who"] in cfg["cast"]:
            who=event["who"]
            style="reveal" if event["detail"] else "wide"
        city=scene.performance.get("city160")
        if city and city["residents"] and mode=="auto" and not cfg["cuts"] and not (shared or event or cfg["key"]) and style=="hold":
            style="establish"
        proposals = []
        for i, f in enumerate(group):
            if not safe:
                break
            s = f["actors"][who]
            c = (
                dict(shared)
                if shared
                else candidate(
                    f,
                    style,
                    i / max(1, len(group) - 1),
                    who,
                    other,
                    group[0]["cam"],
                    group[min(len(group) - 1, i + round(0.16 * fps))],
                )
            )
            if event and not shared and who==event["who"]:
                from choreography110 import frame_action
                c=frame_action(f,c,event,who)
            if not s["vis"] or math.dist(c["pos"], c["target"]) < 1:
                safe = False
                break
            if subject and partner:
                line = axis(f["actors"][subject]["loc"], f["actors"][partner]["loc"], c["pos"])
                if side * line < -0.01:
                    safe = False
                    break
            if shared:
                for eye in eyes(f["actors"][other], width=0.4):
                    x, y, d = shots.project(c, eye)
                    if d < 0.1 or not (0.07 < x < 0.93 and 0.07 < y < 0.90):
                        safe = False
            for eye in eyes(s, width=0.4):
                x, y, d = shots.project(c, eye)
                if d <= 0.1 or not (0.07 < x < 0.93 and 0.07 < y < 0.90):
                    safe = False
                if any(
                    _seg_box(c["pos"], eye, lo, hi) is not None
                    for _, lo, hi in _prop_boxes(scene, f["t"])
                ):
                    safe = False
                for n, o in f["actors"].items():
                    if n != who and o["vis"]:
                        ox, oy, oz = o["loc"]
                        if (
                            _seg_box(c["pos"], eye, (ox - 1, oy - 0.7, oz), (ox + 1, oy + 0.7, oz + 5))
                            is not None
                        ):
                            safe = False
            proposals.append(c)
        if safe:
            for f, c in zip(group, proposals):
                f["cam"] = c
        if subject and partner:
            side = axis(
                group[-1]["actors"][subject]["loc"],
                group[-1]["actors"][partner]["loc"],
                group[-1]["cam"]["pos"],
            )
        cfg["cuts"].append(dict(at=t0, on=who, style=style if safe else "inherited"))
        if "qc" not in flags:
            continue
        scores = dict.fromkeys((0.62,0.68,0.73,0.28,0.21) if "studio110" in scene.performance else (0.68, 0.73, 0.61, 0.28, 0.21), 0)
        for f in group:

            def protect(pos, radius):
                x, y, d = shots.project(f["cam"], pos)
                if d > 0.1 and -0.02 < x < 1.02:
                    r = abs(shots.project(f["cam"], (*pos[:2], pos[2] + radius))[1] - y)
                    for row in scores:
                        scores[row] += max(0, min(row + 0.04, y + r) - max(row - 0.08, y - r))

            for n in cfg["cast"]:
                s = f["actors"][n]
                if s["vis"]:
                    protect(world(s, (0, 0, 1.5)), 0.79)
                    for arm in ("Left Arm", "Right Arm"):
                        protect(limb(s, arm, 1), 0.36)
            for point in f.get("touch_points",[]):
                protect(point,.43)
            for item in f.get("items110",{}).values():
                protect(item["pos"],.76)
            for prop in scene.props:
                if "pos" in prop and _visible_prop(prop, f["t"]):
                    protect(_prop_at(prop, f["t"])[:3], 0.52)
        rows.extend([min(scores, key=scores.get)] * len(group))
    if rows:
        scene.performance["caption_rows"] = rows


def inspect(scene, frames, cfg, fps):
    counts, first = Counter(), {}
    distances = []

    def flag(code):
        counts[code] += 1
        first.setdefault(code, f["t"])

    for i, f in enumerate(frames):
        view = {n: s for n, s in f["actors"].items() if s["vis"] and n in cfg["cast"]}
        for a, b in combinations(view, 2):
            if math.dist(view[a]["loc"], view[b]["loc"]) < 1.32 and not any(
                {e["who"], e.get("other")} == {a, b} and e["at"] <= f["t"] <= e["at"] + e["duration"]
                for e in cfg["contacts"]
            ):
                flag("overlap/" + a + "/" + b)
        for cue in cfg["protected"]:
            n = cue["who"]
            if cue["at"] <= f["t"] < cue["end"] and (n not in view or view[n]["face"] != cue["face"]):
                flag("expression/" + n)
        if "reach_error" in f:
            for pos in f.get("touch_points", []):
                x, y, d = shots.project(f["cam"], pos)
                if d <= 0 or not (0.065 < x < 0.935 and 0.07 < y < 0.87):
                    flag("contact_frame")
                    break
        if f.get("reach_error", 0) > 0.32:
            flag("unreachable")
        if not i:
            continue
        for n, s in view.items():
            prev = frames[i - 1]["actors"][n]
            if not prev["vis"]:
                continue
            part = s.get("stance")
            if part and prev.get("stance") == part:
                d = math.dist(limb(s, part, 1)[:2], limb(prev, part, 1)[:2])
                distances.append(d)
                if d * fps > 2.1:
                    flag("slide/" + n)
            if i > 1:
                old = frames[i - 2]["actors"][n]
                if (
                    max(
                        abs(math.remainder(x - y, math.tau) - math.remainder(y - z, math.tau))
                        for part in ("Head", "Torso")
                        for x, y, z in zip(s["joints"][part], prev["joints"][part], old["joints"][part])
                    )
                    > 0.42
                ):
                    flag("jerk/" + n)
    return dict(
        counts=dict(counts),
        first_seconds=first,
        mean_slide=mean(distances) if distances else None,
        frames=len(frames),
        stance_samples=len(distances),
    )
