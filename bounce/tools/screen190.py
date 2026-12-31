"""Advisory first-frame and loop measurements on the encoded delivery file."""

import subprocess

import cv2
import numpy as np


def check(path, opening, last, fps, first):
    review = []
    out = dict(first=first, review=review, visual_mae=None, audio=None)
    if opening and last is not None:
        frame = opening[0]
        top = frame[:180]
        first["contrast"] = round(float(cv2.cvtColor(top, cv2.COLOR_BGR2GRAY).std()), 2)
        first["motion_half_second"] = round(
            max(
                (
                    float(cv2.absdiff(top, x[:180]).mean())
                    for x in opening[: 1 + round((fps or 24) / 2)]
                ),
                default=0,
            ),
            2,
        )
        if (
            first["contrast"] < 12
            or first["motion_half_second"] < 1
            or first.get("hero_readable") is False
        ):
            review.append(
                "V190 watch the opening muted at phone size and check the hero and action."
            )
        if first.get("expected") and first.get("form") != first["expected"]:
            review.append("V190 first frame lacks the planned transformation.")
        out["visual_mae"] = round(float(cv2.absdiff(frame, last).mean()), 2)
        if out["visual_mae"] > 55:
            review.append("V190 check the visual cut from the last frame to the first.")
    else:
        review.append("V190 opening or closing frame unavailable.")
    proc = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "8000",
            "-f",
            "f32le",
            "pipe:1",
        ],
        capture_output=True,
    )
    samples = np.frombuffer(proc.stdout, dtype="<f4")
    if not proc.returncode and len(samples) >= 3200 and np.isfinite(samples).all():

        def db(x):
            return round(
                float(20 * np.log10(max(1e-6, np.sqrt(np.mean(x.astype(float) ** 2))))),
                2,
            )

        a, b = db(samples[:1600]), db(samples[-1600:])
        step = round(float(abs(samples[0] - samples[-1])), 4)
        out["audio"] = dict(first_200ms_dbfs=a, last_200ms_dbfs=b, boundary_step=step)
        if abs(a - b) > 18 or step > 0.12:
            review.append(
                "V190 listen across the audio cut for a click, silence or level jump."
            )
    else:
        review.append("V190 audio seam unavailable.")
    return out
