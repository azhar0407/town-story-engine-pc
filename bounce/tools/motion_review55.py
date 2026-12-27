"""World-space observations for inspection. Do not automatically rewrite poses."""

import math
import anim


def foot(actor, leg):
    torso = anim.euler_matrix(actor["joints"]["Torso"])
    joint = anim.joint_matrix(leg, actor["joints"][leg])
    pivot = anim.PARTS[leg][0]
    local = anim._mv(torso, [p - 2 * row[2] for p, row in zip(pivot, joint)])
    q = actor["squash"]
    position = anim._mv(
        anim._rz(actor["yaw"]), [local[0] / math.sqrt(q), local[1] / math.sqrt(q), (local[2] + 3) * q]
    )
    return [x + y for x, y in zip(position, actor["loc"])]


def observe(data, beat, prior, notes):
    feet, runs, slides = {}, {}, {}
    jumps, last = {}, {}
    for j, frame in enumerate(data["frames"]):
        active = {}
        for name, actor in frame["actors"].items():
            if not actor["vis"] or name not in data["actors"]:
                continue
            active[name] = actor
            if not j and name in prior and math.dist(actor["loc"], prior[name]["loc"]) < 0.15:
                delta = max(
                    abs(math.remainder(x - y, math.tau))
                    for limb, angles in actor["joints"].items()
                    for x, y in zip(angles, prior[name]["joints"][limb])
                )
                if delta > math.pi / 2:
                    jumps[name] = round(math.degrees(delta))
            for leg in ("Left Leg", "Right Leg"):
                k = name, leg
                p = foot(actor, leg)
                prev = feet.get(k)
                moving = (
                    prev
                    and prev[0] == j - 1
                    and max(abs(p[2]), abs(prev[1][2])) < 0.09
                    and math.dist(p[:2], prev[1][:2]) * data["fps"] > 1.5
                )
                runs[k] = runs.get(k, 0) + 1 if moving else 0
                if runs[k] >= max(3, round(0.2 * data["fps"])):
                    slides.setdefault(name, j + 1)
                feet[k] = (j, p)
        last = active
    for n, f in slides.items():
        notes.append(f"beat {beat} frame {f}: check {n} for sliding feet near ground")
    for n, angle in jumps.items():
        notes.append(f"beat {beat}: check {n} pose change of {angle} degrees at cut")
    return dict(beat=beat, possible_slide=slides, pose_change=jumps), last
