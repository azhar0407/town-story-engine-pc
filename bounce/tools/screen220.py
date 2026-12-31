"""Decode-time measurements of a graded MP4, independent of Blender."""

import cv2
import numpy as np


class Monitor:
    def __init__(self):
        self.last = None
        self.pairs = []
        self.flashes = []
        self.dark = []
        self.flat = []
        self.faces = 0
        self.luma = []
        self.clipped = 0
        self.compared = 0

    def observe(self, tiny, beat, frame, clock, face):
        # Ignore the caption region. Compare three samples within one continuous camera cut.
        gray = cv2.cvtColor(tiny[:134], cv2.COLOR_BGR2GRAY)
        blocks = cv2.resize(gray, (8, 8), interpolation=cv2.INTER_AREA).astype(
            np.float32
        )
        cut = (beat, frame.get("cut"))
        if cut != self.last or frame.get("burst110") or frame.get("flash"):
            self.pairs.clear()
        self.last = cut
        self.luma.append(round(float(gray.mean()), 2))
        self.clipped += int(np.mean(gray >= 252) > 0.16)
        if len(self.pairs) == 2:
            (a, _), (b, index) = self.pairs
            self.compared += 1
            same = np.abs(blocks - a) < 8
            spike = (np.abs(b - a) > 18) & (np.abs(b - blocks) > 18)
            if np.mean(same & spike) > 0.45:
                self.flashes.append(index)
            self.pairs.pop(0)
        if not frame.get("burst110") and not frame.get("flash"):
            self.pairs.append((blocks, clock))
        if face is None:
            return
        u, v, _, r, _ = face
        h, w = tiny.shape[:2]
        x, y, r = round(w * u), round(h * v), max(3, round(h * r * 0.78))
        patch = tiny[max(0, y - r) : y + r, max(0, x - r) : x + r]
        if not patch.size:
            return
        self.faces += 1
        tone = cv2.cvtColor(patch, cv2.COLOR_BGR2GRAY)
        if tone.mean() < 33:
            self.dark.append(clock)
        if tone.std() < 7:
            self.flat.append(clock)

    def finish(self, fps):
        result = dict(
            frames=len(self.luma),
            comparisons=self.compared,
            hero_samples=self.faces,
            median_luma=float(np.median(self.luma)) if self.luma else None,
            highlight_frames=self.clipped,
            review=[],
        )
        for key, indices in [
            ("flicker", self.flashes),
            ("dark_hero", self.dark),
            ("flat_hero", self.flat),
        ]:
            result[key] = dict(
                count=len(indices),
                frames=indices[:24],
                seconds=[round((i - 1) / fps, 3) for i in indices[:24]] if fps else [],
            )
            if len(indices) >= (1 if key == "flicker" else max(3, self.faces * 0.12)):
                result["review"].append(f"V220 inspect {key} at frame {indices[0]}")
        if self.clipped >= max(5, len(self.luma) * 0.12):
            result["review"].append("V220 inspect sustained highlight clipping.")
        return result
