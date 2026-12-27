"""Bind the approved generator, script, take, PCM and alignment. Local provenance only."""

from pathlib import Path

if __package__:
    from . import render55 as R
else:
    import render55 as R

VOICE = "en-US-AndrewNeural"


def evidence(clip, prepared=False):
    root = Path(clip)
    audio = root / "audio"
    paths = {"script": root / "script.txt", "raw": audio / "vo_raw.mp3"}
    if prepared:
        paths.update(pcm=audio / "vo.wav", timing=root / "timings.json")
    if any(not p.is_file() or not p.stat().st_size for p in paths.values()):
        raise ValueError("Missing narration evidence. Run voice with --redo.")
    return dict(
        provider="edge-tts",
        voice=VOICE,
        revision="55.2",  # The audio evidence schema is independent of render upgrades.
        **{key: R.sha(p) for key, p in paths.items()},
    )


def receipt(clip):
    return Path(clip) / "audio" / "voice55.json"


def verify(clip, prepared=False):
    record = R.read(receipt(clip))
    expected = evidence(clip, prepared)
    if not isinstance(record, dict) or any(record.get(k) != v for k, v in expected.items()):
        raise ValueError("Unverified or changed Andrew take. Run voice with --redo.")
    return expected


def publish_take(clip, path, text):
    import shutil

    root = Path(clip)
    if (root / "script.txt").read_text(encoding="utf8").strip() != text:
        raise ValueError("Script changed during voice generation")
    dest = root / "audio/vo_raw.mp3"
    if dest.exists():
        backup = dest.parent / "takes" / (R.sha(dest) + ".mp3")
        backup.parent.mkdir(exist_ok=True)
        if not backup.exists():
            shutil.copyfile(dest, backup)
    Path(path).replace(dest)
    R.atomic(receipt(root), evidence(root))


def measure(waveform, tokens):
    import narrate

    if __package__:
        from .story45 import valid_timing
    else:
        from story45 import valid_timing
    duration = round(len(waveform) / narrate.SR, 3)
    for strict in (False, True):
        values = narrate.aligner(strict=strict)(waveform, tokens)
        if any(pair is None for pair in values):
            continue
        tm = dict(duration=duration, words=tokens, times=[[round(a, 3), round(b, 3)] for a, b in values])
        if valid_timing(tm, len(tokens)):
            return tm
    raise ValueError("Could not align every word. Check the recording and transcript.")
