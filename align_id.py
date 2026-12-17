import difflib, json, os, re, shutil, subprocess, sys, wave
import numpy as np
sys.path.insert(0, 'audio_tools')
import narrate as N
DST='bounce/clips/santa_peekers_id'; SRC='bounce/clips/santa_peekers'; A=os.path.join(DST,'audio')
def read(path,sr):
    tmp=os.path.join(A,'_tmp.wav')
    subprocess.run(['ffmpeg','-v','error','-y','-i',path,'-ar',str(sr),'-ac','1',tmp],check=True)
    f=wave.open(tmp); a=np.frombuffer(f.readframes(f.getnframes()),np.int16).astype(np.float32)/32768; f.close(); return a
cfg=json.load(open(os.path.join(DST,'beats_id.json'),encoding='utf8'))
dur=len(read(os.path.join(A,'vo.wav'),N.SR))/N.SR; print(f'vo.wav {dur:.2f}s',flush=True)
from faster_whisper import WhisperModel
pcm=read(os.path.join(A,'vo.wav'),16000)
model=WhisperModel('small',device='cpu',compute_type='int8')
segs,_=model.transcribe(pcm,language='id',word_timestamps=True,beam_size=5,initial_prompt=' '.join(cfg['beats'])[:800])
heard=[(w.word.strip(),w.start,w.end) for s in segs for w in s.words]
toks=' '.join(cfg['beats']).split()
norm=lambda w: re.sub(r'[^a-z0-9]','',w.lower())
T=[None]*len(toks)
sm=difflib.SequenceMatcher(None,[norm(t) for t in toks],[norm(h[0]) for h in heard],autojunk=False)
for i,j,n in sm.get_matching_blocks():
    for k in range(n): T[i+k]=[heard[j+k][1],heard[j+k][2]]
miss=sum(1 for x in T if x is None); T=N.fill(T,toks,dur)
json.dump(dict(words=toks,times=[[round(s,3),round(e,3)] for s,e in T],duration=round(dur,3)),
 open(os.path.join(DST,'captions.json'),'w',encoding='utf8'),ensure_ascii=False,indent=0)
print(f'aligned {len(toks)-miss}/{len(toks)} words',flush=True)
for f in ('plan.json','story.py','timings.json'): shutil.copy(os.path.join(SRC,f),os.path.join(DST,f))
if not os.path.lexists(os.path.join(DST,'segs')): os.symlink(os.path.abspath(os.path.join(SRC,'segs')),os.path.join(DST,'segs'))
print('ready',DST)
