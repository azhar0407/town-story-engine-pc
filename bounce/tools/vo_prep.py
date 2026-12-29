"""Prepare a verified production take or an archived voiceover: tighten pauses, speed to a target length, force-align every word.

    python bounce/tools/vo_prep.py <clip_dir> <script.txt> [target_seconds=auto] [max_pause=0.22]

Reads <clip_dir>/audio/vo_raw.(mp3|wav). Writes <clip_dir>/audio/vo.wav (48 kHz mono) and
<clip_dir>/timings.json = {"words": [...], "times": [[start, end], ...]}.
"""
import json
import os
import subprocess
import sys
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "audio_tools"))
import narrate as N  # noqa: E402
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from video_defaults import resolve, historical

clip, script = sys.argv[1], sys.argv[2]
target = float(sys.argv[3]) if len(sys.argv) > 3 else None
maxp = float(sys.argv[4]) if len(sys.argv) > 4 else 0.22
A = os.path.join(clip, "audio")
from pathlib import Path
import voice55
import render55 as R
current=not historical(clip)
if current:
    if Path(script).resolve()!=(Path(clip)/"script.txt").resolve():
        sys.exit("Use the episode script to align narration")
    receipt=voice55.verify(clip)
    raw=os.path.join(A,"vo_raw.mp3")
else:
    raw=sorted(os.path.join(A,f) for f in os.listdir(A) if f.startswith("vo_raw"))[0]
SR = N.SR


def read(path, sr):
    tmp = os.path.join(A, "_tmp.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-ar", str(sr), "-ac", "1", tmp], check=True)
    f = wave.open(tmp)
    a = np.frombuffer(f.readframes(f.getnframes()), np.int16).astype(np.float32) / 32768
    f.close()
    return a


def write(path, a, sr):
    w = wave.open(path, "w")
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()


a = read(raw, SR)
a = N.tidy(a, SR, maxp)
plan_file = os.path.join(clip,"plan.json")
toks = open(script, encoding="utf8").read().split()
align = N.aligner()
if os.path.isfile(plan_file) and resolve(json.load(open(plan_file,encoding="utf8")),clip).get("acting_version") in (8,9,10,11):
    from delivery_v8 import shape
    a, delivery = shape(a, SR, toks, align(a,toks),studio=current)
    with open(os.path.join(A,"delivery_v8.json"),"w") as log:
        json.dump(delivery,log,indent=2)
d0 = len(a) / SR
if historical(clip):
    speed = min(1.25,max(1.,d0/(target or 145.)))
else:
    from story45 import speed_for, target_for
    story={}
    if os.path.isfile(plan_file):
        with open(plan_file,encoding="utf8") as src:
            story=json.load(src).get("story",{})
    target=target_for(story.get("genre","auto"),story.get("slot"),target if target is not None else story.get("target"))
    speed=speed_for(d0,target)
tight = os.path.join(A, "_tight.wav")
write(tight, a, SR)
out48 = os.path.join(A, "vo.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tight, "-filter:a", "atempo=%.4f" % speed, "-ar", "48000",
                "-ac", "1", out48], check=True)
a = read(out48, SR)
dur = len(a) / SR
if current:
    tm=voice55.measure(a,toks)
    miss=0
else:
    T=align(a,toks)
    miss=sum(x is None for x in T)
    T=N.fill(T,toks,dur)
    tm=dict(words=toks,times=[[round(s,3),round(e,3)] for s,e in T],duration=round(dur,3))
R.atomic(Path(clip)/"timings.json",tm)
if current:
    R.atomic(Path(clip)/"pace110.json",dict(opening_words=sum(t[0]<9 for t in tm["times"]),
        duration=dur,words_per_second=len(toks)/dur,short_words=[j for j,(a0,b0) in enumerate(tm["times"]) if b0-a0<.075]))
    if voice55.verify(clip)!=receipt:
        sys.exit("Narration changed during preparation")
    R.atomic(voice55.receipt(clip),voice55.evidence(clip,prepared=True))

print("raw %.1fs  tidy %.1fs  speed %.3f  final %.1fs  words %d  unaligned %d" % (
    len(read(raw, SR)) / SR, d0, speed, dur, len(toks), miss))
