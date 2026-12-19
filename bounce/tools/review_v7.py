"""Screen-space V7 checks. Projected occlusions are candidates for human review."""
from collections import Counter
import math

import anim
import shots


def arm_over_face(frame, view, cast):
    for name in cast:
        if name not in view:
            continue
        st = frame["actors"][name]
        x, y, z = st["loc"]
        c, s = math.cos(st["yaw"]), math.sin(st["yaw"])
        points = anim.body_points(st["joints"])[0]
        for i, part in enumerate(anim.PARTS, 1):
            if not part.endswith("Arm"):
                continue
            corners = points[8*i:8*i+8]
            # Project the distal half of each block arm, including the hand.
            for a in (.0, .35):
                hx, hy, hz = [sum((1-a)*lo+a*hi for lo, hi in zip(axis[::2], axis[1::2]))/4
                              for axis in zip(*corners)]
                u, v, depth = shots.project(frame["cam"], (x+c*hx-s*hy, y+s*hx+c*hy, z+hz*st["squash"]))
                for target in cast:
                    if target not in view:
                        continue
                    tx, ty, d, r, angle = view[target]
                    if 0 < depth < d and angle < 65 and abs(u-tx)<1.7*r and abs(v-ty)<r:
                        return target


def hair_risk(im, region):
    """Detect a saturated fringe matching the crown across most of the eye strip."""
    import numpy as np
    u, v, _, r, angle = region
    h, w = im.shape[:2]
    x, y, radius = round(u*w), round(v*h), round(r*h)
    if angle > 35 or radius < 12 or y-radius < 0 or x-radius < 0 or x+radius >= w:
        return False
    crown = im[y-radius:y-radius//2, x-radius:x+radius]
    eyes = im[y-radius//5:y+radius//5, x-radius:x+radius]
    if not crown.size or not eyes.size:
        return False
    color = np.median(crown.reshape(-1, 3), axis=0)
    return np.ptp(color)>45 and (np.abs(eyes-color).max(axis=2)<32).mean()>.70


def inspect(data, views, beat, notes):
    perf = data["performance"]
    cast = perf["cast_v4"]
    frames = data["frames"]
    fps = data["fps"]
    counts = Counter()
    runs = Counter()
    last = None
    for i, (frame, view) in enumerate(zip(frames, views)):
        target = arm_over_face(frame, view, cast)
        if target:
            counts[target] += 1
            runs[target] = runs[target]+1 if last == target else 1
            if runs[target] == 4:
                notes.append(f"beat {beat} frame {i-2}: check arm across {target} face")
        last = target
    moving = compared = 0
    for prev, cur in zip(frames, frames[1:]):
        if prev["cut"] != cur["cut"]:
            continue
        compared += 1
        moving += any(abs(a-b)*fps > .96 for n, s in cur["actors"].items()
                      if s["vis"] and n in prev["actors"] for part in ("Head", "Torso")
                      for a, b in zip(s["joints"][part], prev["actors"][n]["joints"][part]))
    problems = []
    if beat == 0:
        events = perf.get("hook7") or []
        if events:
            visible = False
            for kind, peak, name in events:
                if not name or name not in frames[0]["actors"]:
                    continue
                path = [(j, f["actors"][name]["loc"]) for j, f in enumerate(frames[:int(2*fps)])
                        if name in views[j] and views[j][name][3] >= .018]
                if path and peak < 2 and any(math.dist(path[0][1], pos) >= .65 for _, pos in path):
                    visible = True
            if not visible:
                problems.append(("b0.hook7", "no clear displacement of opening actor within 2 seconds"))
        else:
            notes.append("beat 0: verify opening effect manually (no tracked physical action)")
    return dict(beat=beat, arm_overlap_frames=dict(counts), issues=problems,
                moving=moving, compared=compared)


class Pixels:
    """Sample greyscale contrast and within-shot changes at 6 Hz on ungraded frames."""
    def __init__(self):
        self.deltas = []
        self.contrast = []

    def add(self, image, index, cut):
        import cv2
        if index % 4:
            return
        small = cv2.resize(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), (54, 96), interpolation=cv2.INTER_AREA)
        self.contrast.append(float(small.std()))
        if index and self.last_cut == cut:
            self.deltas.append(float(cv2.absdiff(small, self.previous).mean()))
        self.previous, self.last_cut = small, cut

    def report(self):
        import statistics
        return dict(change=statistics.median(self.deltas) if self.deltas else 0.,
                    contrast=statistics.median(self.contrast) if self.contrast else 0.)


def regression(result, pixels=None):
    # Reference measured on the 35 shots of crush_jumps, 729 frames at 24 fps.
    reference = dict(seconds_per_shot=729/24/35, motion=342/694, change=10.05, contrast=48.61)
    current = dict(seconds_per_shot=result["seconds"]/max(result["shots"], 1),
                   motion=sum(b["moving"] for b in result["v7"]) /
                   max(1, sum(b["compared"] for b in result["v7"])))
    if pixels and pixels.contrast:
        current.update(pixels.report())
    for key, value in current.items():
        ratio = value/reference[key]
        if not .60 <= ratio <= 1.65:
            result["warnings"].append(f"check {key} against crush_jumps: {value:.3f} vs {reference[key]:.3f}")
    result["regression_v7"] = dict(reference=reference, current=current)
