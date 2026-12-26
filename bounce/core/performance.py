"""Expressive acting. All layers sample absolute time, including out-of-order camera probes."""
import math
from pathlib import Path

BLINKS = dict(blink=(1,.13), double_blink=(2,.11), slow_blink=(1,.33),
              rapid_blink=(4,.09), wink=(1,.32), eyes_closed=(1,.65), auto_blink=(0,0))
KEYS = "walk_speed bounce arm_swing reaction_speed head_motion idle_energy blink_frequency".split()
PROFILES = {
    "noir": (1.05,.85,.9,1.15,1.1,.8,1),
    "polly": (1,1.08,.92,1.06,1.28,.95,1.12),
    "rex": (1.08,1.24,1.25,1.2,.95,1.08,.84),
    "finn": (1.12,1.15,1.12,1.3,1.22,1.3,1.4),
    "miss_hart": (.95,.7,.8,1,.88,.67,.9),
    "principal_cole": (.86,.64,.75,.9,.8,.56,.8),
    "zoe": (1.02,.78,.84,1.24,1.08,.72,.96),
    "mom": (.96,.82,.94,1.08,1.04,.84,1.02),
    "grandma_rose": (.76,.55,.68,.85,.92,.52,.88),
    "mayor_grant": (.92,.73,1.12,.98,.96,.70,.86),
}

def configure(scene, actors, plan, beat, clock):
    p = plan.p
    live = plan.style == "expressive"
    scene.performance = dict(expressive=live, polish=p.get("gesture_polish",live), modes=p.get("expression_modes", {}),
                             hair=dict(p.get("hair_sway") or {}) if live else {}, hair_lift=dict(p.get("hair_lift") or {}))
    for a in actors.values():
        if live and p.get("auto_hair_fit") and p.get("acting_version") in (9,10,11) and a.avatar in ("rex","zoe"):
            scene.performance["hair_lift"].setdefault(a.name,.26 if a.avatar=="rex" else .24)
        elif live and p.get("auto_hair_fit") and a.avatar in ("rex","finn"):
            scene.performance["hair_lift"].setdefault(a.name,.19 if a.avatar=="rex" else .23)
        if live and p.get("hair_sway_default") and "hair_sway" not in p:
            scene.performance["hair"][a.name]=float(p["hair_sway_default"])
        a.clock = clock
        a.polish = p.get("gesture_polish",live)
        if live:
            a.profile = dict.fromkeys(KEYS, 1.)
            if p.get("character_profiles", True):
                # Archived plans keep their original neutral movement for the four added profiles.
                if getattr(plan, "official", True) or a.avatar not in ("zoe","mom","grandma_rose","mayor_grant"):
                    a.profile.update(zip(KEYS, PROFILES.get(a.avatar, ())))
                a.profile.update(p.get("profiles", {}).get(a.name, {}))
            if any(not .1 <= x <= 3 for x in a.profile.values()):
                raise ValueError("Profile values must be 0.1..3")
            if beat.get("auto_idle", p.get("auto_idle", True)):
                a.layer(idle)
        if not p.get("auto_blink", True):
            a.blink = False

def idle(a,t):
    face = a.face_at(t)
    if face == "sleep":
        return {}
    p = a.profile
    phase = sum(map(ord,a.name)) * .73
    u = t + a.clock
    fear = face in ("terror","worried","nervous","shock")
    sad = face in ("sad","cry","sob","teary")
    energy = p["idle_energy"] * (.55 if sad else 1.25 if fear else 1)
    breath = math.sin(u * (5.6 if fear else 2.5) + phase) * energy
    sway = math.sin(u*1.46 + phase) * energy
    tremor = .85*math.sin(37*u) if fear else 0
    return {"torso.pitch":1.25*breath, "torso.roll":1.35*sway,
            "head.nod":p["head_motion"]*(breath + (5 if sad else -2 if face=="angry" else 0)),
            "head.tilt":p["head_motion"]*(1.65*sway+tremor),
            "larm.swing":1.6*sway+tremor,"rarm.swing":-1.6*sway-tremor,
            "root.squash":.005*breath}

def blink(a,d,t):
    verb = d["do"]
    if verb == "auto_blink" or (verb == "blink" and "on" in d):
        a.blink_switches.append((t,bool(d.get("on",True))))
        a.blink_switches.sort(key=lambda k:k[0])
        return
    count, length = BLINKS[verb]
    length = max(.05, d.get("dur",d.get("duration",length)))
    side = d.get("side","left") if verb=="wink" else "both"
    for i in range(d.get("count",count)):
        start = t+i*(length+d.get("gap",.115))
        a.blink_windows.append((start,start+length,side))

def track(a,target,d,t,end):
    import act
    if not hasattr(a,"tracks"):
        a.tracks = []
        def sample(now):
            for start,stop,other,xy,nod,lead in reversed(a.tracks):
                if start <= now:
                    if now >= stop:
                        return None
                    pos = (other.value("root.x",now),other.value("root.y",now)) if other else xy
                    return (max(-55,min(55,-act._local_angle(a,now,pos))),nod)
        a.tracking = sample
        @a.layer
        def follow(actor,now):
            for start,stop,other,xy,nod,lead in reversed(actor.tracks):
                if now >= start:
                    weight = max(0,min(1,(now-start-lead)/.15,(stop-now)/.14))
                    if not weight:
                        return {}
                    turn,pitch = sample(now-lead)
                    return {"head.turn":weight*(turn*.8-actor._raw("head.turn",now)),
                            "torso.twist":weight*.2*turn, "head.nod":weight*pitch}
            return {}
    a.tracks.append((t,t+d.get("duration",d.get("dur",end-t)),target,d.get("xy",(0,8)),
                     d.get("nod",0),.075 if d.get("eyes_first",True) else 0))
    a.tracks.sort(key=lambda x:x[0])

LEVELS = {"happy":["blushing","happy","joy"],"fear":["worried","shock","terror"],
          "angry":["annoyed","angry","furious"],"sad":["teary","sad","sob"],
          "surprise":["surprised","shock","scream"]}
def emotion(d):
    name = d.get("emotion","shock")
    return d.get("face") or (LEVELS[name][min(2,max(0,int(d.get("intensity",.6)*3)))] if name in LEVELS else name)

# head nod, tilt, torso pitch, left and right arm swing, arm spread
GESTURES = {
 "double_take":(-10,12,-9,32,46,22),"freeze":(-3,0,-4,8,8,6),
 "flinch":(10,12,-14,95,93,12),"gasp":(-10,0,-8,125,124,6),
 "facepalm":(22,8,12,0,147,2),"shrug":(-4,14,0,30,30,55),
 "eye_roll":(-16,11,-4,0,0,4),"awkward_pause":(6,-12,3,5,8,4),
 "back_away":(-7,5,-16,75,78,12),"peek":(6,26,10,20,30,8),
 "hide":(19,0,13,145,145,6),"stumble":(14,15,23,81,-38,38),
 "wipe_tears":(15,9,8,0,137,2),"slump":(24,5,17,-7,-7,3),
 "cover_face":(17,0,12,142,142,4),"stomp":(8,0,16,-28,42,22),
 "fist_clench":(8,0,7,22,22,14),"lean_forward":(4,0,17,6,6,3),
 "explain":(-3,7,3,47,83,23),"interrupt":(-4,-8,8,12,115,10),
 "disagree":(0,10,-5,12,67,15),"whisper":(5,-14,12,0,133,3),
 "raise_hand":(-6,0,0,0,166,12),"write":(20,5,12,55,71,6),
 "lean_on_desk":(9,7,19,70,70,8),"hand_over":(3,3,9,10,88,5),
 "grab_shoulder":(2,0,7,87,6,8),"reach":(-2,4,2,46,92,8),"pull_away":(-7,13,-13,48,-30,25),
 "chin_touch":(9,13,0,0,120,4),"head_scratch":(10,14,4,0,158,15),
 "pacing":(8,0,6,24,-24,5),"fist_pump":(-10,8,-6,10,148,15),
 "excited_bounce":(-10,5,-6,113,115,32),"victory_dance":(-7,15,-8,158,140,-34)}
def perform(a,d,t):
    face = emotion(d) if d["do"]=="react" else d.get("face")
    if face:
        a.face(t,face)
    if face in ("side_eye","suspicious","unimpressed","annoyed","thinking"):
        a.gaze_keys.extend([(t,32,0),(t+d.get("duration",d.get("dur",1.05)),0,0)])
    kind = d.get("gesture") or {"terror":"back_away","worried":"chin_touch","happy":"excited_bounce",
        "joy":"victory_dance","blushing":"awkward_pause","angry":"lean_forward","furious":"stomp",
        "sad":"slump","sob":"wipe_tears","teary":"slump","confused":"double_take",
        "annoyed":"eye_roll","thinking":"chin_touch","embarrassed":"hide","disgusted":"pull_away",
        "holding_tears":"wipe_tears","determined":"fist_clench","suspicious":"peek","nervous":"awkward_pause",
        "relieved":"slump","surprised":"flinch","deadpan":"freeze","forced_smile":"awkward_pause",
        "disappointed":"slump","unimpressed":"shrug","side_eye":"eye_roll"}.get(face,"gasp")
    nod,tilt,pitch,left,right,spread = GESTURES[kind]
    speed = a.profile.get("reaction_speed",1)
    amp = min(1.2,max(.1,d.get("intensity",.86)))
    length = max(.35,d.get("duration",d.get("dur",1.05/speed)))
    if kind in ("eye_roll","double_take","peek","awkward_pause","head_scratch","write","chin_touch"):
        # Normalised horizontal and vertical ocular travel. Head follows later.
        cues={"eye_roll":[(.05,0,0),(.21,-1,1),(.40,0,1),(.58,1,1),(.82,0,0)],
              "double_take":[(.02,-1,0),(.28,1,0),(.51,-1,0),(.82,0,0)],
              "peek":[(.10,1,0),(.8,0,0)],"awkward_pause":[(.10,-1,0),(.5,1,0),(.84,0,0)],
              "write":[(.05,0,-1),(.86,0,0)]}.get(kind,[(.07,1,1),(.82,0,0)])
        a.eye_cues=getattr(a,"eye_cues",[])+[(t+x*length,dx,dy) for x,dx,dy in cues]
        a.eye_cues.sort(key=lambda k:k[0])
    @a.layer
    def reaction(actor,now):
        u = (now-t)/length
        polished=getattr(actor,"polish",False) and d.get("polish",True)
        if u>=1 and polished and kind in ("back_away","pull_away") and d.get("distance"):
            fx,fy=actor.forward(t)
            return {"root.x":-fx*d["distance"]*amp,"root.y":-fy*d["distance"]*amp}
        if u<0 or u>=1:
            return {}
        if polished:
            from gesture_motion import sample
            return sample(actor,d,kind,u,amp,GESTURES[kind],t)
        def env(delay):
            x = u-delay
            rise=.08 if kind in ("flinch","interrupt","freeze","gasp") else .32 if kind in ("slump","chin_touch","lean_on_desk") else .16
            amount=max(0,min(1,x/rise,(1-u)/.23))
            return amp*amount*amount*(3-2*amount)*(1+.09*math.exp(-((x-rise)/.07)**2))
        h,b,r = env(0),env(.055),env(.095)
        wave = math.sin(4*math.pi*u)
        pose = {"head.nod":h*nod,"head.tilt":h*tilt,"torso.pitch":b*pitch,
                "larm.swing":r*left,"rarm.swing":r*right,"larm.raise":r*spread,"rarm.raise":r*spread}
        if kind=="eye_roll":
            pose["head.turn"] = h*wave*14
        if kind in ("back_away","pull_away") and d.get("distance"):
            fx,fy = actor.forward(t)
            pose.update({"root.x":-fx*d["distance"]*b,"root.y":-fy*d["distance"]*b})
        if kind=="stomp":
            pose["rleg.swing"] = b*max(0,wave)*36
        if kind in ("disagree","double_take","pacing"):
            pose["head.turn"] = h*wave*24
        if kind in ("victory_dance","excited_bounce","fist_pump","stomp","pacing"):
            pose.update({"root.z":b*abs(wave)*.17,"torso.roll":b*wave*9,"rarm.swing":r*(right+wave*20)})
        if kind in ("wipe_tears","write","head_scratch","explain"):
            pose["rarm.swing"] += r*wave*10
        # Bring block hands across the cheek rather than pointing beside the head.
        inward={"facepalm":50,"wipe_tears":46,"whisper":33,"head_scratch":24,"chin_touch":49,
                "cover_face":34,"hide":36,"gasp":26,"write":22,"hand_over":44}
        if kind in inward:
            pose["rarm.twist"]=r*inward[kind]
            if kind in ("cover_face","hide","gasp"):
                pose["larm.twist"]=r*inward[kind]
        if kind=="freeze":
            pose.update({"torso.pitch":-b*5,"head.turn":-h*9,"arms.raise":(r*8,r*8)})
        elif kind=="flinch":
            pose["torso.roll"]=b*12
            pose["head.turn"]=h*25
        elif kind=="shrug":
            pose.update({"larm.swing":r*38,"rarm.swing":r*46,"torso.roll":b*5})
        elif kind in ("peek","hide"):
            pose["torso.roll"]=b*(14 if kind=="peek" else -10)
            pose["head.turn"]=h*(-21 if kind=="peek" else 22)
        elif kind=="stumble":
            pose.update({"rleg.swing":b*wave*25,"lleg.swing":-b*wave*25,
                         "torso.roll":b*wave*18,"torso.pitch":b*(13+12*wave)})
        elif kind=="stomp":
            pose.update({"root.z":b*.12*max(0,wave),"torso.roll":-b*6,
                         "root.squash":-.06*math.exp(-((u-.31)/.045)**2)})
        elif kind=="fist_clench":
            pose["torso.twist"]=b*math.sin(53*u)*2
            pose["rarm.twist"]=pose["larm.twist"]=r*25
        elif kind=="interrupt":
            pose["rarm.raise"]=-r*18
            pose["torso.twist"]=b*12
        elif kind=="write":
            pose["rarm.twist"]+=r*wave*8
            pose["rarm.swing"]=r*(78+3*math.sin(24*u))
        elif kind=="lean_on_desk":
            pose["larm.swing"]=pose["rarm.swing"]=r*91
        elif kind=="grab_shoulder":
            pose["larm.swing"]=0
            pose["rarm.swing"]=r*91
            pose["rarm.twist"]=r*11
        elif kind=="victory_dance":
            pose.update({"torso.twist":b*wave*19,"head.tilt":h*wave*11,
                         "larm.swing":r*(left-wave*22),"lleg.swing":b*wave*17,"rleg.swing":-b*wave*17})
        if d.get("contact_side")=="left":
            for prop in ("swing","raise","twist"):
                l,rkey="larm."+prop,"rarm."+prop
                pose[l],pose[rkey]=pose.get(rkey,0),pose.get(l,0)
        return pose

def speak(a,d,t,clip,clock):
    import wave, numpy as np
    if "visemes" in d:
        for start,end,shape in d["visemes"]:
            if shape not in ("REST","M","B","P","F","V","A","E","O","U") or not 0<=start<end:
                raise ValueError(f"Invalid viseme {shape} at {start}..{end}")
            a.speech.append((t+start,t+end,shape))
        return
    from video_defaults import dialogue_file
    path=Path(clip)/d["audio"] if "audio" in d else dialogue_file(clip)
    with wave.open(str(path),"rb") as wav:
        if wav.getsampwidth()!=2:
            raise ValueError("speak requires 16-bit PCM WAV")
        hz = wav.getframerate()
        data = np.frombuffer(wav.readframes(wav.getnframes()),dtype="<i2").reshape(-1,wav.getnchannels()).mean(1)
    offset = d.get("offset",0 if "audio" in d else clock+t)
    duration = d.get("dur",d.get("duration",len(data)/hz-offset))
    if offset<0 or duration<=0:
        raise ValueError("Invalid speech window")
    phones=d.get("phonemes",[])
    if not phones and (d.get("auto_phonemes") or d.get("transcript")):
        from dialogue import align
        window=data[int(offset*hz):int((offset+duration)*hz)]
        if d.get("transcript") or (len(window)>=hz*.12 and np.max(np.abs(window))>180):
            try:
                phones=align(window,hz,d.get("transcript"))
            except (ImportError,RuntimeError,ValueError) as err:
                if d.get("transcript"):
                    raise
                import warnings
                warnings.warn(f"Phoneme detection unavailable, using audio level: {err}")
    a.phone_timings=getattr(a,"phone_timings",[])+[(t+x,t+y,p) for x,y,p in phones]
    for i in range(math.ceil(duration*24)):
        start = int((offset+i/24)*hz)
        chunk = data[start:start+hz//24]
        if not len(chunk):
            break
        volume = np.sqrt(np.mean(chunk**2))
        if not hasattr(a,"jaw_levels"):
            a.jaw_levels=[]
        a.jaw_levels.append((t+i/24,t+(i+1)/24,round(min(1,.64+volume/7800)*8)/8))
        shape = "REST" if volume<180 else "E" if volume<1600 else "A"
        for begin,finish,phoneme in phones:
            if begin<=(i+.5)/24<finish:
                phone = phoneme.upper().rstrip("012")
                shape = next((v for v,group in PHONE_GROUPS.items() if phone in group),shape)
        a.speech.append((t+i/24,min(t+duration,t+(i+1)/24),shape))

PHONE_GROUPS = {"A":("A","AA","AE","AH","AW","AY"), "E":("E","EH","EY","IH","IY","I"),
                "O":("O","AO","OW","OY"),"U":("U","UH","UW","W"),
                "M":("M","B","P"),"F":("F","V"),"REST":("SIL","SP")}
