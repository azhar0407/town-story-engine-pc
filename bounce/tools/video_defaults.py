"""One configuration for new clips, hand-authored plans, dubs and render stamps."""
import os
from pathlib import Path

CLIPS=Path(__file__).resolve().parents[1]/"clips"
# Existing production folders keep their original implicit settings. No files are migrated.
EXISTING=frozenset("""
anim_test_10s demo dont_waste_lunch empty_chair expressive_lab gesture_lab gesture_polish
last_name_spoken letter_s_noir letter_s_noir_id lying_illegal my_name_dollar never_be_last
never_blink off_switch_noir off_switch_noir_id santa_peekers santa_peekers_id shadow_swap
speed_dial_noir speed_dial_noir_id
""".split())

DEFAULTS=dict(anim_style="expressive",gesture_polish=True,auto_idle=True,auto_blink=True,
              dynamic_gaze=True,character_profiles=True,continuity=True,expression_continuity=True,
              auto_lip_sync=True,auto_phonemes=True,hair_sway_default=.10,auto_hair_fit=True)

def style(plan):
    value=os.environ.get("TOWN_ANIM_STYLE") or plan.get("anim_style") or "expressive"
    if value not in ("legacy","natural","expressive"):
        raise ValueError(f"Unknown anim_style: {value}")
    return value

def resolve(plan,clip=None):
    if clip is not None:
        path=Path(clip).resolve()
        if path.parent==CLIPS and path.name.lower() in EXISTING:
            return {"anim_style":"legacy",**plan}
    if plan.get("anim_style") in ("natural","legacy"):
        return dict(plan)
    return {**DEFAULTS,**plan}

def dialogue_file(clip):
    standard=Path(clip)/"audio"/"vo.wav"
    return standard if standard.is_file() else Path(clip)/"vo.wav"
