"""Automatic foley + ambience from a baked segment (events, actor positions, camera, set).

    import foley
    fx, amb = foley.segment(bake, t_base, set_name, prev_set)
    fx  -> [[t, name, gain], ...]   (sample names from assets/sfx, mixed by audio_tools/mix.py)
    amb -> [t0, t1, name, db_under_voice]

Rules (what makes it feel produced, not sloppy):
- every foot contact of a VISIBLE actor makes a step on the surface under it (core/setinfo.py surface map):
  grass / concrete / tile / wood / carpet. Runs louder, scurries softer, extras quieter.
- loudness falls off with distance to the camera (9 studs = full, never below 0.15 x), so the hero in a
  close-up is crisp and a crowd far back is a texture.
- body impacts: a body fall + a soft punch; legs flopping, sitting, getting up: cloth / soft hits;
  jumps: cloth on take-off, a soft hit + step on landing.
- story-placed effects (sparkle, ding, boing, ...) pass through untouched.
- a whoosh only when the PLACE changes at a cut (not on every cut).
- one ambience bed per segment from the set (amb_* in setinfo), crossfaded at the cuts.
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "core"))
import setinfo  # noqa: E402

STEP_GAIN = {"walk": 0.14, "carry": 0.14, "stagger": 0.16, "run": 0.22, "scurry": 0.11}
EXTRA = 0.4


def _frame(bake, t):
    fps = bake["fps"]
    i = max(0, min(len(bake["frames"]) - 1, int(round(t * fps))))
    return bake["frames"][i]


def _att(fr, actor):
    st = fr["actors"].get(actor)
    if not st or not st.get("vis", True):
        return 0.0, None
    loc = st["loc"]
    c = fr["cam"]["pos"]
    d = math.dist(loc, c)
    return max(0.15, min(1.0, 9.0 / max(1e-3, d))), loc


def segment(bake, base, set_name, prev_set=None):
    fx = []
    dur = len(bake["frames"]) / bake["fps"]
    residents=bake.get("performance",{}).get("city160",{}).get("residents",{})
    for e in bake.get("events", []):
        t = e["t"]
        if t < 0 or t >= dur:
            continue
        fr = _frame(bake, t)
        a, loc = _att(fr, e["actor"])
        if not a:
            continue
        g = a * (EXTRA if e["actor"].startswith("x") and e["actor"][1:].isdigit() else 1.0)
        role=residents.get(bake.get("actors",{}).get(e["actor"]))
        if role:
            # Keep aggregate crowd energy bounded and soften indoor steps.
            g *= (0.62 if role in ("medical","retired") else 1) / max(1,len(residents)/5)**.5
        surf = setinfo.surface(set_name, loc[0], loc[1])
        T = round(base + t, 3)
        mark=len(fx)
        n = e["name"]
        if n == "step":
            gg = STEP_GAIN.get(e.get("gait", "walk"), 0.2) * g
            if gg >= 0.04:
                fx.append([T, "step_" + surf, round(gg, 3)])
        elif n == "impact":
            if e.get("what") == "butt":
                fx.append([T, "hit_soft_light", round(0.5 * g, 3)])
            else:
                fx.append([T, "bodyfall", round(0.85 * g, 3)])
                fx.append([T, "punch_light", round(0.25 * g, 3)])
        elif n == "flop":
            fx.append([T, "hit_soft_light", round(0.3 * g, 3)])
        elif n in ("hit", "up", "sit"):
            fx.append([T, "cloth", round(0.35 * g, 3)])
        elif n == "takeoff":
            fx.append([T, "cloth", round(0.3 * g, 3)])
        elif n == "land":
            fx.append([T, "step_" + surf, round(0.35 * g * e.get("heavy", 1.0), 3)])
            fx.append([T, "hit_soft_light", round(0.35 * g * e.get("heavy", 1.0), 3)])
        if "audio" in bake.get("performance",{}).get("cinematic",{}).get("features",[]):
            import sys
            from pathlib import Path
            folder=str(Path(__file__).resolve().parents[2]/"audio_tools")
            if folder not in sys.path:
                sys.path.insert(0,folder)
            from spatial_cine import image
            room=next((v for k,v in (("hall","hall"),("gym","large"),("room","room"),
                                      ("kitchen","room"),("office","room")) if k in set_name),"open")
            for effect in fx[mark:]:
                effect.extend([None,image(fr["cam"],loc,room)])
    for e in bake.get("performance",{}).get("studio110",{}).get("events",[]):
        sounds={"open":"metal","close":"metal","damage":"hit_soft","pass":"cloth","take":"cloth","attempt":"ui_error","transform":"ui_pop",
                "palette":"ui_confirm","write":"cloth","draw":"ui_confirm","mark":"cloth",
                "strike":"cloth","erase":"cloth","gauge":"ui_toggle","bridge":"metal","reveal":"ui_pop","burst":"hit_soft"}
        name=sounds.get(e["op"])
        at=e["t"]+e["duration"]*({"draw":1,"take":.8,"pass":.5}.get(e["op"],0))
        if name and at<dur and not any(abs(r[0]-base-at)<.1 and r[1]==name for r in fx):
            fx.append([round(base+at,4),name,.26])
    if prev_set is not None and _place(prev_set) != _place(set_name):
        fx.append([round(base, 3), "whoosh", 0.2])
    info = setinfo.get(set_name)
    amb = None
    if info.get("ambience"):
        name, db = info["ambience"]
        amb = [round(base, 3), round(base + dur, 3), name, db]
    return fx, amb


def _place(set_name):
    return set_name[:-6] if set_name.endswith("_night") else set_name
