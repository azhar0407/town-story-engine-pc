"""Offline test inputs. Never used by the narration or production commands."""

import ctypes as C
import json
import wave


def speech(path):
    import espeakng_loader as engine

    lib = engine.load_library()
    rate = lib.espeak_Initialize(2, 0, str(engine.get_data_path()).encode(), 0)
    if rate <= 0 or lib.espeak_SetVoiceByName(b"en-us"):
        raise RuntimeError("Cannot initialize test voice")
    pcm = bytearray()

    @C.CFUNCTYPE(C.c_int, C.c_void_p, C.c_int, C.c_void_p)
    def collect(samples, count, events):
        if samples:
            pcm.extend(C.string_at(samples, 2 * count))
        return 0

    lib.espeak_SetSynthCallback(collect)
    phrase = b"Look over here."
    if lib.espeak_Synth(phrase, len(phrase) + 1, 0, 1, 0, 1, None, None):
        raise RuntimeError("Cannot generate phone fixture")
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", ""))
        out.writeframes(pcm)


def labs(root):
    import performance
    import expression

    def write(name, beats):
        dest = root / name
        dest.mkdir()
        plan = dict(
            anim_style="expressive",
            direction="custom",
            acting_version=1,
            auto_blink=False,
            auto_lip_sync=False,
            cast={"hero": "noir"},
            beats=beats,
            gesture_polish=True,
        )
        timing = dict(
            words=[b["text"] for b in beats],
            times=[[2 * i, 2 * i + 1] for i in range(len(beats))],
            duration=len(beats) * 2,
        )
        for part, data in (("plan", plan), ("timings", timing)):
            (dest / (part + ".json")).write_text(json.dumps(data))

    def beat(text, actions):
        return dict(
            text=text,
            set="school_hall",
            frame_count=48,
            life=[0, 0],
            place=dict(noir=[0, 0, 0], polly=[4, 0, 0]),
            do=actions,
        )

    faces = list(expression.ALIASES) + sorted(
        p.stem for p in (expression.ROOT / "generated/faces").glob("*.png")
    )
    gestures = []
    for i, kind in enumerate(performance.GESTURES):
        action = dict(who="noir", do="gesture", gesture=kind, at=0.05, duration=1.8)
        if kind in ("hand_over", "grab_shoulder"):
            action["target"] = "polly"
        if kind in ("write", "lean_on_desk"):
            action["desk"] = [1.4, 1.2, 2.85]
        gestures.append(beat(kind, [action]))
    for i, face in enumerate(faces):
        gestures[i % len(gestures)]["do"].append(
            dict(do="face", who="noir", at=0.1 + i // len(gestures), face=face)
        )
    write("gesture_lab", gestures)
    speech(root / "gesture_lab/explain.wav")
    express = [beat("hello", []) for _ in range(4)]
    express[1]["do"] = [
        dict(do="speak", who="polly", at=0, visemes=[[0, 0.3, "REST"], [0.3, 0.5, "A"], [0.5, 0.9, "E"]])
    ]
    express[3]["do"] = [dict(do="look_at", who="noir", at=t, xy=[x, 3]) for t, x in ((0, -6), (1, 6))]
    write("expressive_lab", express)
    blinks = []
    for i in range(28):
        b = beat(
            "blink",
            [dict(who="rex", do="blink", at=0.125 + 0.29 * j) for j in range(6 if i == 27 else 1)],
        )
        b["place"] = {"noir": [0, 0, 0], "rex": [4, 0, 0]}
        blinks.append(b)
    write("never_blink", blinks)
