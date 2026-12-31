"""One configuration for new clips, hand-authored plans, dubs and render stamps."""
import os
import json
from pathlib import Path

CLIPS=Path(__file__).resolve().parents[1]/"clips"
OFFICIAL = {
    "noir": "Noir - protagonist and narrator",
    "polly": "Polly - best friend, secretly likes Noir",
    "rex": "Rex - arrogant rival",
    "finn": "Finn - loyal, timid friend",
    "zoe": "Zoe - smartest girl, lavender bob",
    "miss_hart": "Miss Hart - teacher",
    "principal_cole": "Principal Cole - strict principal, grey mustache",
    "mom": "Mom - Noir's mother",
    "grandma_rose": "Grandma Rose - wise grandmother",
    "mayor_grant": "Mayor Grant - mayor",
}


def cast_issues(plan):
    """Inspect raw roles before defaults could conceal a retired hero."""
    cast = {"hero": "noir", **plan.get("cast", {})}
    errors = []
    def check(avatar, where):
        if avatar not in OFFICIAL:
            errors.append(f"{where}: {avatar!r} is retired or outside the official cast")

    for role, avatar in cast.items():
        check(avatar, f"cast.{role}")
    for field in ("requested_lead", "lead", "protagonist", "narrator"):
        role = plan.get(field, "noir")
        if cast.get(role, role) != "noir":
            errors.append(f"{field} must be Noir, got {role!r}")
    if cast["hero"] != "noir" or cast.get("noir", "noir") != "noir":
        errors.append("Noir must be the protagonist (hero)")
    beats = plan.get("beats", [])
    for i, b in enumerate(beats):
        names = set(b.get("place", {})) | set(b.get("wear", {}))
        for a in b.get("do", []):
            names.update(a[k] for k in ("who", "target", "to", "on") if isinstance(a.get(k), str))
        for role in sorted(names):
            check(cast.get(role, role), f"beat {i} role {role}")
        for shot in b.get("shots", []):
            on = shot.get("on")
            for role in on if isinstance(on, list) else [on]:
                if isinstance(role, str) and not role.startswith("prop:"):
                    check(cast.get(role, role), f"beat {i} shot")
        for group in b.get("followers", []):
            leader = group["leader"]
            check(cast.get(leader, leader), f"beat {i} leader")
            for avatar in group.get("avatars") or []:
                check(avatar, f"beat {i} follower")
        if "narrator" in b and cast.get(b["narrator"], b["narrator"]) != "noir":
            errors.append(f"beat {i}: narrator must be Noir")
        if i in (0, len(beats)-1) or b.get("key") or b.get("key_beat") or b.get("climax"):
            if not any(cast.get(n, n) == "noir" for n in names):
                errors.append(f"beat {i}: Noir absent from key beat")
    return errors


def check_cast(plan):
    errors = cast_issues(plan)
    for name, accessory in (("zoe", 125802607993568), ("principal_cole", 12682701306)):
        path = CLIPS.parents[1]/"assets"/"avatars_classic"/name/"avatar.json"
        if not path.exists() or not any(a.get("id") == accessory for a in
                                        json.loads(path.read_text(encoding="utf8"))["accessories"]):
            errors.append(f"{name}: required accessory {accessory} missing")
    if errors:
        raise ValueError("CAST: " + "\nCAST: ".join(errors))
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

ARCHIVED = {"crush_jumps", "every_lie_spots", "birthday_key", "noon_bell_freeze",
            "job_badge_messenger", "future_shadow_doctor"}


def archived_clip(clip):
    if clip is None:
        return False
    path = Path(clip).resolve()
    return path.parent == CLIPS and path.name.lower() in EXISTING | ARCHIVED


PRIOR_VERSIONS = {"crush_gravity": 2, "heartbeat_crush": 3, "lie_closer": 4,
                  "blush_flight": 5, "say_name_behind": 5, "im_fine": 6, "secret_hands": 7,
                  "shadow_tells_truth": 8, "my_reflection_knocked_first": 9,
                  "my_reflection_knocked_first_qcwork": 9, "finish_twice": 9,
                  "bell_hidden_classroom": 9, "bell_hidden_classroom_final": 9, "walking_feet": 9}

CURRENT_ACTING = 11


def historical(clip):
    """Only original archive paths qualify. A same-named copy is a production."""
    if clip is None:
        return False
    path = Path(clip).resolve()
    return archived_clip(path) or (
        path.parent == CLIPS and path.name.lower() in (PRIOR_VERSIONS.keys() | {"lunch_lie"})
    )


def resolve(plan,clip=None):
    if clip is not None:
        path=Path(clip).resolve()
        if path.parent==CLIPS and path.name.lower() in EXISTING:
            return {"anim_style":"legacy",**plan}
    expressive = plan.get("anim_style") not in ("natural","legacy")
    settings = {**DEFAULTS, **plan} if expressive else dict(plan)
    if not archived_clip(clip):
        if expressive:
            settings.setdefault("direction", "crush_jumps")
            if clip is None or path != CLIPS / "lunch_lie":
                prior = PRIOR_VERSIONS.get(path.name.lower()) if clip is not None and path.parent == CLIPS else None
                settings.setdefault("acting_version", prior or CURRENT_ACTING)
                if not prior and settings["acting_version"] == CURRENT_ACTING:
                    settings.setdefault("cinematic", True)
                    settings.setdefault("world_version", 35)
                    settings.setdefault("story_version", 45)
                    settings.setdefault("studio_version", 110)
                    settings.setdefault("city_version", 160)
                    settings.setdefault("retention_version",190)
                    settings.setdefault("visual_version",220)
                    if settings.get("render_version", 55) in (55,65):
                        settings["render_version"] = 80
        if "beats" in plan:
            settings["cast"] = {"hero": "noir", **plan.get("cast", {})}
            settings.setdefault("narrator", "noir")
    return settings


def production_requirements(plan):
    """Check resolved settings. Kept separate from low-level archival/test bakes."""
    if plan.get("acting_version") != CURRENT_ACTING:
        yield "acting_version", f"use acting_version {CURRENT_ACTING}"
    if style(plan) != "expressive" or plan.get("anim_style") != "expressive":
        yield "anim_style", "use expressive and clear any conflicting TOWN_ANIM_STYLE"
    if plan.get("direction") != "crush_jumps":
        yield "direction", "use crush_jumps"
    if __package__:
        from .cinematic import FEATURES, features
    else:
        from cinematic import FEATURES, features
    try:
        active = features(plan)
    except ValueError:
        active = set()
    if __package__:
        from .visual220 import validate
    else:
        from visual220 import validate
    try:
        validate(plan)
    except ValueError as exc:
        yield "visual_version",str(exc)
    if plan.get("retention_version")!=190 or plan.get("shorts_profile","standard") not in ("standard","short","adaptive"):
        yield "retention_version","use V190 with short, standard or adaptive profile"
    if plan.get("city_version") != 160:
        yield "city_version", "use catalog and residents V111–V160"
    if plan.get("studio_version") != 110:
        yield "studio_version", "use Studio V81–V110"
    if __package__:
        from .output110 import output
    else:
        from output110 import output
    try:
        output(plan)
    except ValueError as error:
        yield "delivery", str(error)
    if plan.get("render_version") != 80:
        yield "render_version", "use Render Intelligence V46–V80"
    if plan.get("story_version") != 45:
        yield "story_version", "use Story V36–V45"
    if plan.get("world_version") != 35:
        yield "world_version", "use World Expansion V26–V35"
    if active != set(FEATURES):
        yield "cinematic", "set cinematic to true to enable all V16–V25 modules"
    for i, beat in enumerate(plan.get("beats", [])):
        if beat.get("manual_direction"):
            yield f"b{i}.manual_direction", "remove manual_direction to run cinematic staging"


def production_plan(raw, clip):
    plan = resolve(raw, clip)
    if not historical(clip):
        errors = [f"{key}: {message}" for key, message in production_requirements(plan)]
        if errors:
            raise ValueError("PRODUCTION " + " | ".join(errors))
    return plan


def lead_roles(plan, clip):
    """Support plans using an actor name directly as well as the hero role."""
    if archived_clip(clip):
        return set()
    avatar = "noir"
    cast = plan.get("cast", {})
    roles = {name for name, value in cast.items() if value == avatar}
    if avatar not in cast:
        roles.add(avatar)
    return roles

def dialogue_file(clip):
    standard=Path(clip)/"audio"/"vo.wav"
    return standard if standard.is_file() else Path(clip)/"vo.wav"
