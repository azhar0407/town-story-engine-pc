"""Offline English phoneme timing, with or without a transcript."""
from pathlib import Path
import re
import math

def align(samples,hz,transcript=None):
    import numpy as np
    import pocketsphinx as ps
    from scipy.signal import resample_poly
    g=math.gcd(16000,hz)
    pcm=resample_poly(samples.astype(float),16000//g,hz//g)
    raw=np.clip(pcm,-32768,32767).astype("<i2").tobytes()
    def decode():
        decoder.start_utt()
        decoder.process_raw(raw,False,True)
        decoder.end_utt()
    if transcript:
        decoder=ps.Decoder(loglevel="ERROR")
        text=" ".join(re.findall(r"[a-z']+",transcript.lower()))
        missing=[w for w in text.split() if not decoder.lookup_word(w)]
        if missing:
            raise ValueError("Unknown pronunciation: "+", ".join(missing))
        decoder.set_align_text(text)
        decode()
        decoder.set_alignment()
        decode()
        return [(ph.start/100,(ph.start+ph.duration)/100,ph.name)
                for word in decoder.get_alignment() for ph in word]
    model=Path(ps.get_model_path())/"en-us"/"en-us-phone.lm.bin"
    decoder=ps.Decoder(lm=None,allphone=str(model),lw=2.,pip=.3,loglevel="ERROR")
    decode()
    return [(seg.start_frame/100,(seg.end_frame+1)/100,seg.word) for seg in decoder.seg()]
