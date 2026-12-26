# python audio_tools/mix.py [total_seconds]   run inside the clip folder   (reads audio/vo.wav, sfx.json, optional audio/music.(wav|mp3)) -> audio/final_audio.wav
# numpy only. Builds a quiet synth bed if no music file exists (MUSIC_MOOD=playful|tense|triumphant,
# default playful = the original bed; story_render --music-mood / plan.json music_mood set it), places
# sound effects, ducks the bed under the voice,
# then masters to the reference loudness (-14 LUFS, true peak -1 dB).
import json, os, sys, wave, subprocess, glob
import numpy as np
SR = 48000
spatial = os.environ.get("TOWN_SPATIAL")=="1"
if spatial:
    import spatial_cine
variants = {}
def load(p):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p, '-ar', str(SR), '-ac', '1', 'audio/_t.wav'], check=True); p = 'audio/_t.wav'
    f = wave.open(p); return np.frombuffer(f.readframes(f.getnframes()), dtype=np.int16).astype(np.float32) / 32768
def save(p, x):
    w = wave.open(p, 'w'); w.setnchannels(2 if x.ndim==2 else 1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
rms = lambda x: 20 * np.log10(np.sqrt(np.mean(x * x)) + 1e-9)
t_ = lambda d: np.arange(int(d * SR)) / SR
rs = np.random.RandomState(7)
def env(d, a=0.005, r=None): t = t_(d); r = r or d; return np.minimum(1, t / a) * np.exp(-t / (r / 4))
def tone(f, d, a=0.004, harm=(1, 0.3, 0.1)): t = t_(d); return sum(h * np.sin(2 * np.pi * f * (i + 1) * t) for i, h in enumerate(harm)) * env(d, a)
def noise(d): return rs.randn(int(d * SR))
def smooth(x, n): return np.convolve(x, np.ones(n) / n, 'same')
SFX = {
    'whoosh': lambda: smooth(noise(0.34), 60) * np.sin(np.pi * t_(0.34) / 0.34) ** 2 * 5.0,                       # big camera moves, entrances
    'pop': lambda: np.sin(2 * np.pi * (520 * t_(0.09) + 2600 * t_(0.09) ** 2)) * env(0.09, 0.002),                # things appearing, face snaps
    'sparkle': lambda: sum(np.pad(tone(f, 0.5, 0.002, (1, 0.2)), (int(i * 0.045 * SR), int((4 - i) * 0.045 * SR))) for i, f in enumerate([1568, 1976, 2349, 3136, 3951])) * 0.5,  # the rule firing
    'ding': lambda: tone(1760, 0.7, 0.002, (1, 0.4, 0.15)) * 0.7,                                                  # idea bulb
    'boing': lambda: np.sin(2 * np.pi * np.cumsum(180 + 240 * np.abs(np.sin(2 * np.pi * 7 * t_(0.38)))) / SR) * env(0.38, 0.004),
    'thud': lambda: np.sin(2 * np.pi * np.cumsum(120 * np.exp(-t_(0.25) * 14) + 45) / SR) * env(0.25, 0.002) * 1.4,
    'sad': lambda: np.concatenate([tone(392, 0.28, 0.01, (1, 0.5)), tone(311, 0.5, 0.01, (1, 0.5))]) * 0.6,
    'rise': lambda: np.sin(2 * np.pi * np.cumsum(300 + 900 * (t_(0.5) / 0.5) ** 2) / SR) * np.sin(np.pi * t_(0.5) / 0.5) * 0.6,   # floating up, growing
    'fall': lambda: np.sin(2 * np.pi * np.cumsum(1100 - 800 * (t_(0.5) / 0.5)) / SR) * np.sin(np.pi * t_(0.5) / 0.5) * 0.6,
    'tick': lambda: tone(2400, 0.04, 0.001, (1,)) * 0.5,
    # upgrade 4b fallbacks (assets/sfx/{siren,school_bell,sting,crowd_gasp}.wav are primary)
    'siren': lambda: np.sin(2 * np.pi * np.cumsum(800 + 220 * np.sin(2 * np.pi * 0.45 * t_(2.4))) / SR) * np.minimum(1, t_(2.4) / 0.08) * np.minimum(1, (2.4 - t_(2.4)) / 0.15) * 0.55,
    'school_bell': lambda: sum(np.pad(tone(2093, 0.55, 0.001, (1, 0.6, 0.35, 0.18)) + tone(2637, 0.4, 0.001, (1, 0.4)), (int(i * 0.32 * SR), 0)) for i in range(4)) * 0.5,
    'sting': lambda: (tone(110, 1.1, 0.002, (1, 0.7, 0.5, 0.3)) + tone(116.5, 1.1, 0.002, (1, 0.6, 0.4)) + tone(220, 0.9, 0.002, (1, 0.5))) * 0.55,
    'crowd_gasp': lambda: smooth(noise(0.9), 90) * (np.sin(np.pi * np.clip(t_(0.9) / 0.9, 0, 1)) ** 1.5) * 1.6,
}
def _bed_playful(d):  # 112 bpm, C major I-V-vi-IV, marimba plucks + soft bass + shaker. Deliberately simple and quiet.
    out = np.zeros(int(d * SR) + SR); beat = 60 / 112; chords = [[261.6, 329.6, 392.0], [196.0, 246.9, 293.7], [220.0, 261.6, 329.6], [174.6, 220.0, 261.6]]
    def put(x, t, g=1.0):
        i = int(t * SR)
        if i < len(out): n = min(len(x), len(out) - i); out[i:i + n] += x[:n] * g
    b = 0
    while b * beat < d:
        ch = chords[(b // 4) % 4]; step = b % 4
        put(tone(ch[0] / 2, 0.4, 0.004, (1, 0.5, 0.2)), b * beat, 0.5)
        put(tone(ch[[0, 2, 1, 2][step]] * 2, 0.3, 0.002, (1, 0.25)), b * beat, 0.35); put(tone(ch[[1, 0, 2, 1][step]] * 2, 0.25, 0.002, (1, 0.25)), (b + 0.5) * beat, 0.28)
        for k in (0, 0.5): put(smooth(noise(0.05), 3) * env(0.05, 0.002), (b + k) * beat, 0.05)
        b += 1
    return out[:int(d * SR)]
def _bed_tense(d):  # 92 bpm, A minor i-VI-III-VII, low pulse + sparse high plucks, no shaker
    out = np.zeros(int(d * SR) + SR); beat = 60 / 92; chords = [[220.0, 261.6, 329.6], [174.6, 220.0, 261.6], [261.6, 329.6, 392.0], [196.0, 246.9, 293.7]]
    def put(x, t, g=1.0):
        i = int(t * SR)
        if i < len(out): n = min(len(x), len(out) - i); out[i:i + n] += x[:n] * g
    b = 0
    while b * beat < d:
        ch = chords[(b // 4) % 4]
        put(tone(ch[0] / 2, 0.55, 0.006, (1, 0.6, 0.25)), b * beat, 0.55)          # heartbeat bass every beat
        if b % 2 == 0: put(tone(ch[0] / 2, 0.3, 0.004, (1, 0.4)), (b + 0.5) * beat, 0.3)
        if b % 4 == 2: put(tone(ch[2] * 2, 0.5, 0.002, (1, 0.2)), b * beat, 0.16)  # sparse uneasy pluck
        if b % 8 == 6: put(tone(ch[1] * 4, 0.4, 0.002, (1, 0.15)), (b + 0.5) * beat, 0.10)
        b += 1
    return out[:int(d * SR)]
def _bed_triumphant(d):  # 124 bpm, C major I-IV-V-I, brighter/faster arpeggio + stronger bass
    out = np.zeros(int(d * SR) + SR); beat = 60 / 124; chords = [[261.6, 329.6, 392.0], [174.6, 220.0, 261.6], [196.0, 246.9, 293.7], [261.6, 329.6, 392.0]]
    def put(x, t, g=1.0):
        i = int(t * SR)
        if i < len(out): n = min(len(x), len(out) - i); out[i:i + n] += x[:n] * g
    b = 0
    while b * beat < d:
        ch = chords[(b // 4) % 4]; step = b % 4
        put(tone(ch[0] / 2, 0.4, 0.004, (1, 0.5, 0.2)), b * beat, 0.55)
        put(tone(ch[[0, 1, 2, 1][step]] * 2, 0.3, 0.002, (1, 0.3)), b * beat, 0.38)
        put(tone(ch[[2, 1, 0, 2][step]] * 2, 0.25, 0.002, (1, 0.25)), (b + 0.5) * beat, 0.30)
        put(tone(ch[2] * 4, 0.2, 0.002, (1, 0.2)), (b + 0.75) * beat, 0.14)        # sparkle top note
        for k in (0, 0.5): put(smooth(noise(0.05), 3) * env(0.05, 0.002), (b + k) * beat, 0.055)
        b += 1
    return out[:int(d * SR)]
MOODS = {"playful": _bed_playful, "tense": _bed_tense, "triumphant": _bed_triumphant}
def bed(d, mood=None):
    return MOODS.get(mood or os.environ.get("MUSIC_MOOD", "playful"), _bed_playful)(d)
os.makedirs('audio', exist_ok=True)
if os.path.exists('audio/vo.wav'):
    vo = load('audio/vo.wav')
    n = int(float(sys.argv[1]) * SR) if len(sys.argv) > 1 else len(vo) + int(0.35 * SR)
else:  # silent clip (e.g. anim_test_10s): no narration, music/sfx still mixed over silence
    if len(sys.argv) <= 1:
        sys.exit('mix.py: no audio/vo.wav and no duration given - pass total seconds: python audio_tools/mix.py <seconds>')
    n = int(float(sys.argv[1]) * SR)
    vo = np.zeros(n, dtype=np.float32)
    print('mix.py: no audio/vo.wav - silent narration track (%.2fs), music/sfx only' % (n / SR), flush=True)
pad = lambda x: np.pad(x, (0, max(0, n - len(x))))[:n]; vo = pad(vo)
mfile = next((f for f in sorted(glob.glob('audio/music.*'))), None)
music = pad(np.tile(load(mfile), 1 + n // max(1, len(load(mfile))))) if mfile else bed(n / SR)
# ---- sound effects: assets/sfx samples first (name_0..k.wav random variant, or name.wav), synth SFX as fallback
LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "sfx")
ALIAS = {"thud": "hit_soft", "pop": "ui_pop", "tick": "ui_toggle", "whoosh": "whoosh",
         "police_siren": "siren", "bell": "school_bell", "gasp": "crowd_gasp",
         "dramatic_sting": "sting"}  # upgrade 4b names; plan sfx: ["siren"|"school_bell"|"sting"|"crowd_gasp", "wN", gain]
_lib = {}
def sample(name, t):
    name = ALIAS.get(name, name)
    if name not in _lib:
        fs = sorted(glob.glob(os.path.join(LIB, name + "_[0-9]*.wav"))) or sorted(glob.glob(os.path.join(LIB, name + ".wav")))
        _lib[name] = [load(f) for f in fs]
    v = _lib[name]
    if not v:
        return None
    index = int(t * 1000 + 7) % len(v)
    if spatial:
        if variants.get(name)==index:
            index=(index+1)%len(v)
        variants[name]=index
    return v[index]
_loud = vo[np.abs(vo) > 0.01]
vr = rms(_loud) if len(_loud) else -20.0  # silent clip: reference level so music/sfx gains stay sane
K = 10 ** ((vr + 5) / 20) / 0.9           # a gain-1.0 effect peaks ~5 dB over the voice RMS (v2: was +11, too loud)
sfx = np.zeros((n,2) if spatial else n)
for ev in (json.load(open('sfx.json')) if os.path.exists('sfx.json') else []):
    t, name, gain = ev[:3]
    x = sample(name, t)
    if name in ("world_light_rain","world_heavy_rain","world_thunderstorm","world_wind"):
        duration=ev[3]
        clock=np.arange(int(SR*duration))/SR
        weather_noise=np.random.default_rng(int(t*1000)+35).normal(size=len(clock))
        x=weather_noise*.24 if name!="world_wind" else np.convolve(weather_noise,np.ones(100)/38,mode="same")
        if name=="world_thunderstorm":
            x+=np.convolve(weather_noise,np.ones(180)/23,mode="same")*np.exp(-4*np.abs(clock-duration*.37))
        x*=np.clip(np.minimum(clock,duration-clock)*7,0,1)

    if x is None and name in SFX:
        x = SFX[name](); x = x / (np.abs(x).max() + 1e-9) * 0.9
    if x is None:
        continue
    if len(ev) > 3 and ev[3]:                     # optional length (s): trim with a 0.25 s fade
        L = int(ev[3] * SR)
        if L < len(x):
            x = x[:L].copy(); f = min(L // 2, int(0.25 * SR)); x[-f:] *= np.linspace(1, 0, f)
    i = int(max(0, t) * SR); m = min(len(x), n - i)
    if m > 0:
        if spatial:
            spatial_cine.add(sfx,i,x[:m]*gain*K,SR,ev[4] if len(ev)>4 else {})
        else:
            sfx[i:i + m] += x[:m] * gain * K
# ---- ambience beds: amb.json [[t0, t1, name, db_under_voice], ...], looped, 0.15 s fades at the cuts
amb = np.zeros(n)
for t0, t1, name, db in (json.load(open('amb.json')) if os.path.exists('amb.json') else []):
    x = sample(name, 0)
    if x is None:
        continue
    i0, i1 = int(t0 * SR), min(n, int(t1 * SR))
    if i1 <= i0:
        continue
    off = int((t0 * 7.3 % (len(x) / SR)) * SR)
    seg = np.tile(x, 2 + (i1 - i0) // len(x))[off:off + i1 - i0]
    seg = seg * 10 ** ((vr - db - rms(x)) / 20)
    f = min(int(0.15 * SR), len(seg) // 2)
    seg[:f] *= np.linspace(0, 1, f); seg[-f:] *= np.linspace(1, 0, f)
    amb[i0:i1] += seg
# duck the music under the voice; level relative to the voice (MUSIC_DB under, default 22)
e = smooth(np.abs(vo), int(0.12 * SR)); duck = 1 - 0.45 * np.clip(e / (e.max() * 0.25 + 1e-9), 0, 1)
music *= 10 ** ((vr - float(os.environ.get("MUSIC_DB", 22)) - rms(music)) / 20); music *= duck
if os.environ.get("TOWN_ACCENTS"):
    from delivery_v8 import duck
    duck(music,sfx,SR,json.loads(os.environ["TOWN_ACCENTS"]))
if spatial:
    with open("quiet.json") as f:
        spatial_cine.silence([music,sfx,amb],json.load(f),SR)
    mix = (vo+music+amb)[:,None]+sfx
else:
    mix = vo + music + sfx + amb
fade = min(n,int(0.05*SR))
ramp = np.linspace(1,0,fade)
mix[-fade:] *= ramp[:,None] if spatial else ramp
save('audio/mix.wav', mix * 0.8)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'audio/mix.wav', '-af', 'acompressor=threshold=-18dB:ratio=3:attack=5:release=80,loudnorm=I=-14:TP=-1:LRA=5', '-ar', '48000', '-ac', '2', 'audio/final_audio.wav'], check=True)
print(json.dumps({'seconds': round(n / SR, 2), 'narration': 'vo.wav' if len(_loud) else 'silent', 'voice_rms_db': round(float(vr), 1), 'bed_rms_db': round(float(rms(music)), 1), 'sfx_events': int(len(json.load(open('sfx.json')))) if os.path.exists('sfx.json') else 0, 'sfx_rms_db': round(float(rms(sfx[np.abs(sfx) > 1e-4])) if np.abs(sfx).max() > 0 else -99, 1), 'amb_rms_db': round(float(rms(amb)), 1), 'music': mfile or ('synth bed:' + os.environ.get('MUSIC_MOOD', 'playful'))}))
if os.path.exists('audio/_t.wav'): os.remove('audio/_t.wav')
