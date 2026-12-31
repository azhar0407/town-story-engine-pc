"""Final 3D pose pass. Coordinates are studs, clocks are seconds in the aligned beat."""

import math
from copy import deepcopy

import contact
import shots
from strokes110 import lines
from acting_v8 import world
from performance_cine import look, balance, meeting
from studio110 import change, FORMS

smooth = contact.smooth


def mix(a, b, u):
    return [x + (y - x) * u for x, y in zip(a, b)]


def grip(st, side):
    key = "Right Arm" if side == 1 else "Left Arm"
    return contact.point(st, side, st["joints"][key]).tolist()


def scaled(st, p):
    return mix(st["loc"], p, st.get("scale110", 1))


def reach(st, side, goal, weight):
    target = mix(st["loc"], goal, 1 / st.get("scale110", 1))
    contact.reach(st, side, target, weight, max_nfev=10)
    return scaled(st, grip(st, side))


def pen(op, u):
    path = lines(op)
    x = min(len(path) - 0.0001, u * len(path))
    a, b = path[int(x)]
    return mix(a, b, x % 1)


def animal(track, s, f, dt, obstacles):
    if not s or s["who"] not in f["actors"]:
        return None
    actor = f["actors"][s["who"]]
    x, y, z = actor["loc"]
    goal = (x, y)
    if not track:
        track.update(x=x - 3.6, y=y + 1.4, yaw=0, step=0)
    angle = math.atan2(track["x"] - x, y - track["y"])
    delta = math.remainder(angle - track["yaw"], math.tau)
    track["yaw"] += max(-3 * dt, min(3 * dt, delta))
    speed = min(4, max(0, math.dist((track["x"], track["y"]), goal) - 1.85) * 2) * max(
        0, math.cos(delta)
    )
    for steer in (0, 0.7, -0.7, 1.4, -1.4):
        a = track["yaw"] + steer
        nx = track["x"] - math.sin(a) * speed * dt
        ny = track["y"] + math.cos(a) * speed * dt
        if all(math.dist((nx, ny), (ox, oy)) > r + 0.55 for ox, oy, r in obstacles):
            track.update(x=nx, y=ny, step=track["step"] + speed * dt)
            break
    return dict(
        **track, animal=s["animal"], head=max(-0.6, min(0.6, delta)), speed=speed
    )


def chain(st, form, t, wind, obstacles, aim=None):
    # Fixed-length links. Propagate a travelling bend away from the hip.
    root = scaled(st, world(st, (0, -0.55, -0.58)))
    pts = [root]
    for j in range(12):
        angle = st["yaw"] + math.sin(4 * t - j * 0.39) * 0.55 + 0.46 * wind
        lift = -0.64 + j * 0.084 + 0.2 * math.cos(3 * t - j * 0.25)
        x, y, z = pts[-1]
        if aim:
            dx, dy, dz = [a - b for a, b in zip(aim, pts[-1])]
            turn = math.atan2(dx, -dy) - angle
            angle += max(
                -1.45, min(1.45, math.atan2(math.sin(turn), math.cos(turn)))
            ) * min(1, (j + 1) / 5)
            lift = math.atan2(dz, math.hypot(dx, dy))
        for steer in (0, 0.55, -0.55, 1, -1, 1.55, -1.55):
            a = angle + steer
            zz = max(0.17, z + 0.29 * math.sin(lift))
            d = math.sqrt(max(0, 0.29**2 - (zz - z) ** 2))
            pos = [x + d * math.sin(a), y - d * math.cos(a), zz]
            if all(math.dist(pos[:2], (ox, oy)) > r + 0.15 for ox, oy, r in obstacles):
                pts.append(pos)
                break
        else:
            pts.append([x, y, z + 0.29])
    return pts


def pose_items(f, s, active, cfg):
    items = {}
    people = f["actors"]
    for name, p in s["items"].items():
        if not p["visible"]:
            continue
        owner = p.get("owner")
        pos = p["pos"]
        if p.get("attached"):
            a = people.get(p["attached"])
            if not a or not a["vis"]:
                continue
            pos = scaled(a, world(a, (0, 0.62, 0)))
        if owner:
            a = people.get(owner)
            if not a or not a["vis"]:
                continue
            side = p.get("side", 1)
            if owner not in cfg["locked"] and not any(
                e.get("id") == name and e["op"] == "pass" for e, u in active
            ):
                reach(a, side, scaled(a, world(a, (1.36 * side, 1.58, 0.32))), 0.98)
            pos = scaled(a, grip(a, side))
        item = items[name] = dict(p, pos=list(pos))
        for e, u in active:
            if e.get("id") != name:
                continue
            op = e["op"]
            item.update(op=op, progress=u)
            who = e.get("who")
            if who not in people or who in cfg["locked"]:
                continue
            a = people[who]
            weight = smooth(u / 0.25)
            if op in ("write", "mark", "strike", "draw", "erase", "take"):
                side = -1 if pos[0] < a["loc"][0] else 1
                if owner == who:
                    side = -p.get("side", 1)
                dx, dz = (0, 0) if op == "take" else pen(op, u)
                goal = [pos[0] - dx, pos[1] + 0.10, pos[2] + dz]
                look(a, goal, 0.8)
                hand_goal = (
                    goal
                    if op == "take"
                    else [goal[0] + 0.61 * side, goal[1] - 0.23, goal[2] - 0.16]
                )
                h = reach(a, side, hand_goal, weight)
                if op == "take":
                    item["pos"] = mix(pos, h, smooth((u - 0.65) / 0.35))
                else:
                    item["tool"] = [h, goal]
                if weight > 0.96:
                    f.setdefault("touch_points", []).append(h)
                    item["error"] = round(math.dist(hand_goal, h), 3)
            if op == "pass":
                receiver = people[e["to"]]
                side = 1 if receiver["loc"][0] > a["loc"][0] else -1
                goal = meeting(
                    contact.point(a, side), contact.point(receiver, -side), 0
                )
                left = reach(a, side, goal, smooth(u / 0.4))
                right = reach(receiver, -side, goal, smooth(u / 0.45))
                item["pos"] = mix(left, right, smooth((u - 0.42) / 0.2))
                item["owner"] = who if u < 0.5 else e["to"]
                if 0.45 < u < 0.7:
                    item["error"] = round(math.dist(left, right), 3)
                f.setdefault("touch_points", []).extend([left, right])
    if items:
        f["items110"] = items
    return items


def perform(scene, frames, cine, cfg, fps):
    events = cfg["events"]
    initial = cfg["initial"]
    track = {}
    for f in frames:
        t = f["t"]
        s = deepcopy(initial)
        active = []
        people = f["actors"]
        for e in events:
            u = (t - e["t"]) / e["duration"]
            if u < 0:
                continue
            old = s["forms"].get(e.get("who"), "normal")
            change(s, e)
            if e["op"] in ("take", "pass"):
                p = s["items"][e["id"]]
                if e["op"] == "pass":
                    a = people[e["who"]]
                    p["side"] = 1 if a["loc"][0] > people[e["to"]]["loc"][0] else -1
                    if u < 1:
                        p["owner"] = e["who"]
                else:
                    p["side"] = 1 if p["pos"][0] >= cfg["origins"][e["who"]][0] else -1
                    if u < 1:
                        p["owner"] = None
            if e["op"] == "open":
                inside = s["items"].get(e["id"] + ".inside")
                if inside and not inside.get("owner"):
                    inside["visible"] = u >= 0.3
                    inside["pos"][2] -= 0.8 * (1 - smooth((u - 0.3) / 0.7))
            if e["op"] == "draw":
                k = s["items"][e["id"] + ".key"]
                k["visible"] = u >= 1
                # First emerge towards the viewer, then settle below the stroke.
                v = smooth((t - e["t"] - e["duration"]) / 0.44)
                k["pos"][1] -= 0.42 * (1 - v)
                k["pos"][2] += 0.78 * (1 - v) + 0.28 * math.sin(v * math.pi)
            if u <= 1:
                active.append((e, u))
                if e["op"] == "transform":
                    start=FORMS[old]
                    if cfg.get("beat")==0 and old==e["form"] and e["at"]=="w0" and old in ("giant","tiny"):
                        start=(1+start)/2
                    people[e["who"]]["scale110"] = start + (FORMS[e["form"]] - start)*smooth(u)
        clock = t + cfg["start"]
        wind = s["wind"]
        if wind or s["palette"] != "normal":
            f["weather110"] = dict(wind=wind, palette=s["palette"])
        for who, st in people.items():
            form = s["forms"].get(who, "normal")
            if form != "normal":
                st.setdefault("scale110", FORMS[form])
                st["form110"] = form
                if form in ("tail", "ribbon", "cable"):
                    st["chain110"] = chain(
                        st,
                        form,
                        clock,
                        wind,
                        cfg["obstacles"],
                        s.get("aim", {}).get(who),
                    )
            if wind and who not in cfg["locked"] and who in cine["cast"]:
                balance(st, 0, wind * (0.07 + 0.015 * math.sin(8 * clock)))
        pet = animal(track, s["pet"], f, 1 / fps, cfg["obstacles"])
        if pet:
            f["pet110"] = pet
        for e in events:
            who = e.get("who") or cine["subject"]
            if who not in people:
                continue
            dt = t - e["t"]
            a = people[who]
            if not -0.28 <= dt <= e["duration"] + 0.7:
                continue
            if who not in cfg["locked"]:
                weight = smooth((dt + 0.28) / 0.26) * smooth(
                    (e["duration"] + 0.34 - dt) / 0.34
                )
                balance(a, 0.065 * weight * math.cos(dt * 6), 0)
                if e["op"] in ("open", "close", "gauge", "damage"):
                    target = s["items"][e["id"]]["pos"]
                    look(a, target, weight)
                    reach(
                        a,
                        1 if target[0] > a["loc"][0] else -1,
                        [target[0], target[1] + 0.44, target[2] + 0.54],
                        weight,
                    )
                if e["op"] == "attempt":
                    reach(a, 1, world(a, (1.4, 1.63, 0.33)), weight)
            for k, n in enumerate(other for other in cine["cast"] if other != who):
                if (
                    n in cfg["locked"]
                    or n == e.get("to")
                    or n not in e.get("witnesses", cine["cast"])
                ):
                    continue
                delay = dt - 0.1 - 0.085 * k
                if not 0 < delay < 0.8:
                    continue
                reaction = math.sin(math.pi * delay / 0.8) ** 2
                response = e.get("reactions", {}).get(n, "watch")
                if response == "ignore":
                    continue
                target = world(a, (0, 0.6, 0.4))
                if response == "help":
                    reach(
                        people[n],
                        1 if target[0] > people[n]["loc"][0] else -1,
                        target,
                        reaction,
                    )
                if response == "recoil":
                    balance(people[n], -0.23 * reaction, 0)
                look(people[n], target, reaction)
                balance(people[n], (0.1 if k % 2 == 0 else -0.06) * reaction, 0)
            if (
                dt >= 0
                and dt < 0.42
                and e["op"]
                in ("burst", "transform", "palette", "reveal", "bridge", "draw")
            ):
                f["burst110"] = dict(
                    pos=e.get("pos", world(a, (0, 0, 0.42))), u=dt / 0.42
                )
        items = pose_items(f, s, active, cfg)
        for e in events:
            dt = t - e["t"]
            if not -0.22 <= dt <= e["duration"] + 0.26 or f.get("focus110", {}).get(
                "detail"
            ):
                continue
            who = e.get("who") or cine["subject"]
            if who not in people:
                continue
            item = items.get(e.get("id"))
            pos = (
                item["pos"]
                if item
                else scaled(people[who], world(people[who], (0, 0, 0.25)))
            )
            f["focus110"] = dict(pos=pos, who=who, detail=item is not None)
        if cfg.get("beat")==0 and initial["forms"].get("hero") and "hero" in people:
            hero=people["hero"]
            f["focus110"]=dict(pos=scaled(hero,world(hero,(0,0,0))),who="hero",
                               detail=False,opening=initial["forms"]["hero"])
    # Protect an ongoing stroke from a mid-action angle change.
    if not cine["locked_camera"]:
        for e in events:
            if e["op"] not in ("mark", "draw", "write", "strike", "pass", "take"):
                continue
            start = round(max(0, e["t"] - 0.12) * fps)
            end = round((e["t"] + e["duration"] + 0.14) * fps)
            if start >= len(frames):
                continue
            first = frames[start]
            for f in frames[start:end]:
                if f["cut"] != first["cut"]:
                    f.update(cut=first["cut"], cam=dict(first["cam"]))


def frame_action(f, cam, event, who):
    a = f["actors"][who]
    head = scaled(a, world(a, (0, 0, 1.5)))
    pos = event["pos"]
    target = mix(head, pos, 0.5)
    # Preserve the original side of the line. Allow room for object and face.
    delta = [x - y for x, y in zip(cam["pos"], cam["target"])]
    half = max(1.68, abs(head[0] - pos[0]) * 0.5 + 1.24)
    opening=event.get("opening")
    if opening:
        # Leave room for the silhouette and size reference in the vertical frame.
        half=3.35 if opening in ("wings","tail","ribbon","giant") else 2.78
        target=list(a["loc"])
        target[2]+=3.75 if opening=="giant" else 2.65
        if opening in ("tail","ribbon"):
            target[0]+=.56
    dist = max(4.5, half / (0.48 * math.tan(math.radians(cam["fov"] * 0.5))))
    eye = [x + d * dist / max(0.01, math.hypot(*delta)) for x, d in zip(target, delta)]
    return dict(cam, pos=eye, target=target, sx=0, sy=0, focus=dist)


def review(frames, cfg, fps):
    evidence = []
    for e in cfg["events"]:
        ids = [
            min(len(frames) - 1, max(0, round(t * fps)))
            for t in (
                e["t"] - 0.2,
                e["t"] + e["duration"] * 0.5,
                e["t"] + e["duration"] + 0.12,
            )
        ]
        samples = []
        for i in ids:
            f = frames[i]
            item = f.get("items110", {}).get(e.get("id"))
            # Simultaneous cues share a camera, never a visibility measurement.
            actor = f["actors"].get(e.get("who"))
            if item:
                pos = item["pos"]
            elif e["op"] == "follow" and f.get("pet110"):
                pet = f["pet110"]
                pos = [pet["x"], pet["y"], 1.8 if pet["animal"] == "firefly" else 0.68]
            elif e["op"] in ("wind", "palette"):
                pos = f["cam"]["target"]
            elif actor and actor["vis"]:
                pos = scaled(actor, world(actor, (0, 0, 0.25)))
            else:
                pos = e.get("pos") or f.get("focus110", {}).get("pos")
            x, y, d = shots.project(f["cam"], pos) if pos is not None else (-1, -1, 0)
            samples.append(
                dict(
                    frame=i + 1,
                    visible=bool(d > 0 and 0.03 < x < 0.97 and 0.03 < y < 0.97),
                    error=(item or {}).get("error"),
                )
            )
        if not samples[1]["visible"]:
            cfg["notes"].append(f"{e['op']} outside camera at contact")
        if (samples[1]["error"] or 0) > 0.38:
            cfg["notes"].append(f"{e['op']} check reach")
        evidence.append(
            dict(
                op=e["op"],
                at=e["at"],
                who=e.get("who"),
                id=e.get("id"),
                samples=samples,
            )
        )
    cfg.update(evidence=evidence, frames=len(frames))
