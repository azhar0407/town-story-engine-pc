"""V23. Equal-power panning with short, decorrelated early reflections."""

import math

import numpy as np


def image(cam, location, room):
    x, y, _ = cam["pos"]
    dx, dy = cam["target"][0] - x, cam["target"][1] - y
    u, v = location[0] - x, location[1] - y
    pan = (dy * u - dx * v) / max(0.001, math.hypot(dx, dy) * math.hypot(u, v))
    return {"pan": max(-0.85, min(0.85, pan * 1.5)), "room": room}


def add(track, start, samples, sr, meta):
    angle = math.pi / 4 * (1 + meta.get("pan", 0))
    gains = np.array([math.cos(angle), math.sin(angle)]) * math.sqrt(2)

    def put(delay, gain):
        j = start + round(delay * sr)
        count = min(len(samples), len(track) - j)
        if count > 0:
            track[j : j + count] += samples[:count, None] * gain

    put(0, gains)
    room = meta.get("room", "open")
    if room == "open":
        return
    decay = {"hall": 0.22, "room": 0.10, "large": 0.36}[room]
    for i in range(1, 15):
        delay = 0.009 * i**1.28 * (1 + decay)
        put(delay, (gains if i % 2 else gains[::-1]) * 0.135 * math.exp(-3 * delay / decay))


def silence(tracks, windows, sr):
    for a, b in windows:
        start, end = max(0, round(a * sr)), min(len(tracks[0]), round(b * sr))
        if end <= start:
            continue
        ramp = min(round(0.045 * sr), (end - start) // 2)
        gain = np.zeros(end - start)
        if ramp:
            gain[:ramp] = np.linspace(1, 0, ramp)
            gain[-ramp:] = gain[:ramp][::-1]
        for x in tracks:
            x[start:end] *= gain if x.ndim == 1 else gain[:, None]


def beds(entries):
    # Merge continuous identical ambiences; overlap different environments.
    result = []
    for start, end, name, db in entries:
        if result and abs(result[-1][1] - start) < 0.005:
            if result[-1][2:] == [name, db]:
                result[-1][1] = end
                continue
            result[-1][1] += 0.075
            start = max(0, start - 0.075)
        result.append([start, end, name, db])
    return result
