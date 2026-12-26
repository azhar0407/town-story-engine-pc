"""School hall panel geometry shared by Blender and the contact solver."""

import math


def amount(event, t):
    u = (t - event["at"]) / event["duration"]
    w = max(0, min(1, (u - 0.29) / 0.22, (0.74 - u) / 0.18))
    return w * w * (3 - 2 * w)


def angle(event, t):
    facing = 1 if event["target"][1] < 0 else -1
    return (
        facing
        * amount(event, t)
        * math.radians(event.get("degrees", 18 if event["kind"] == "door" else 48))
    )


def pivot(event):
    x, y, z = event["target"]
    facing = 1 if y < 0 else -1
    if event["kind"] == "door":
        return x - 3.55, y - facing * 0.18, z
    return x - 0.976, y - facing * 0.08, z


def handle(event, t):
    a = angle(event, t)
    x, y, z = pivot(event)
    dx, dy = event["target"][0] - x, event["target"][1] - y
    return x + dx * math.cos(a) - dy * math.sin(a), y + dy * math.cos(a) + dx * math.sin(a), z
