"""V11: stagger listener reactions by character, without changing authored actions."""
import math

from acting_v3 import PERSONALITY
def smooth(x):
    x = max(0., min(1., x))
    return x * x * (3. - 2. * x)


def direct(beat, names, lines, duration, cast):
    """Give each free listener a character-specific latency after each spoken line."""
    listeners = []
    for start, end, speaker in lines:
        eligible = [name for name in names if name != speaker and name not in beat.get("_fixed9", ())]
        eligible.sort(key=lambda name: (PERSONALITY[cast.get(name, name)][2], name))
        for rank, name in enumerate(eligible):
            latency = PERSONALITY[cast.get(name, name)][2] + .045 * rank
            at = start + latency
            if end - at < .18:
                continue
            listeners.append((name, speaker, at, min(duration, end + .14), latency))
    beat["_listen11"] = listeners
    return listeners


def perform(scene, beat):
    """Add a small, delayed head/body response on top of V9's gaze tracking."""
    listeners = beat.get("_listen11", ())
    if not listeners:
        return
    original = scene.finish_frame

    def finish(frame, t, fps):
        original(frame, t, fps)
        for name, _, start, end, latency in listeners:
            if not start <= t < end or name not in frame["actors"]:
                continue
            weight = smooth((t - start) / .10) * smooth((end - t) / .14)
            if not weight:
                continue
            phase = (t - start) / max(.18, min(.36, end - start))
            state = frame["actors"][name]
            joints = state["joints"]
            # A short, low-amplitude head dip and torso settle; eye tracking stays V9-owned.
            impulse = math.sin(math.pi * min(1., phase))
            joints["Head"][0] -= .018 * impulse * weight
            joints["Head"][1] += .010 * impulse * weight
            joints["Torso"][0] -= .006 * impulse * weight

    scene.finish_frame = finish
    scene.performance["v11"] = True
    scene.performance["listeners11"] = [dict(who=n, speaker=s, at=round(at, 3),
                                               until=round(end, 3), latency=round(latency, 3))
                                          for n, s, at, end, latency in listeners]
