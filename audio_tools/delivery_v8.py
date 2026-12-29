"""Shape recorded English narration only at measured phrase boundaries."""
import re
import subprocess
import numpy as np


def delivery(text):
    line = text.lower().strip().rstrip('"”')
    if re.search(r"\b(apparently|actually|instead|nobody|kidding|except|definitely not|punchline)\b", line):
        return "punch", .955, .14, .18
    if re.search(r"\b(whispered|scared|sorry|quiet|i like you|i love you|sad|embarrassed)\b", line):
        return "soft", .96, .06, .09
    if line.endswith("!"):
        return "burst", 1.065, .035, .11
    if line.endswith("?"):
        return "question", .975, 0., .09
    return "plain", 1., 0., 0.


def tempo(a,sr,rate):
    if rate==1 or len(a)<sr*.35:
        return a
    cmd = ["ffmpeg","-v","error","-f","f32le","-ar",str(sr),"-ac","1","-i","pipe:0",
           "-af",f"atempo={rate}","-f","f32le","pipe:1"]
    raw = subprocess.run(cmd, input=np.asarray(a,dtype="<f4").tobytes(),
                         stdout=subprocess.PIPE,check=True).stdout
    return np.frombuffer(raw,dtype="<f4")


def shape(a,sr,words,times,studio=False):
    # A word timestamp may extend well into the silence. Find actual low-energy runs.
    hop = sr//100
    blocks = a[:len(a)//hop*hop].reshape(-1,hop)
    rms = np.sqrt(np.mean(blocks**2,axis=1))
    quiet = rms < max(.0003, np.percentile(rms,95)*.012)
    edges = np.flatnonzero(np.diff(np.r_[False,quiet,False].astype(int)))
    gaps = [(x+y)*hop//2 for x,y in zip(edges[::2],edges[1::2]) if y-x>=7]
    groups = []
    last = start = 0
    for i, word in enumerate(words[:-1]):
        if not re.search(r'[.?!]["”]?$',word) or times[i] is None or times[i+1] is None:
            continue
        lo,hi = times[i][0]+.065,times[i+1][0]+.04
        eligible = [g for g in gaps if lo<g/sr<hi and g-last>.32*sr and hi-g/sr<.34]
        if eligible:
            cut = eligible[-1]
            groups.append((last,cut," ".join(words[start:i+1])))
            last,start = cut,i+1
    groups.append((last,len(a)," ".join(words[start:])))
    pieces, report = [], []
    after = 0.
    for start,end,text in groups:
        style,rate,before,tail = delivery(text)
        if studio:
            if re.search(r"\b(but then|suddenly|until|the truth|realized|discovered)\b",text,re.I):
                style,rate,before,tail="reveal",.965,.12,.08
            elif not start and style=="plain" and len(text.split())<=22:
                style,rate="opening",1.045
            elif re.search(r"\b(ran|raced|chased|faster|escaped)\b",text,re.I):
                style,rate,tail="chase",1.055,.045
        pause = max(before,after) if start else 0.
        pieces.extend([np.zeros(round(pause*sr),np.float32),tempo(a[start:end],sr,rate)])
        report.append(dict(style=style,rate=rate,pause=pause,source_sample=int(start)))
        after = tail
    return np.concatenate(pieces),report


def duck(music,sfx,sr,cues):
    for t,kind in cues:
        a,b = max(0,round((t-.18)*sr)),min(len(music),round((t+.45)*sr))
        if b<=a:
            continue
        u = np.arange(a,b)/sr-t
        curve = np.clip(np.minimum((u+.18)/.14,(.45-u)/.33),0,1)
        music[a:b] *= 1-{"comic":.64,"reveal":.7,"contact":.29}.get(kind,.38)*curve
        if kind=="comic":
            sfx[a:b] *= 1-.25*(curve[:,None] if sfx.ndim==2 else curve)
