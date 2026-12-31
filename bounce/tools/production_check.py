"""Production policy. Never mutate a plan, timing file or baked performance."""
import difflib
import hashlib
import json
import math
import re
import statistics
from pathlib import Path

from video_defaults import production_requirements, historical, CLIPS, DEFAULTS, OFFICIAL, archived_clip, resolve, dialogue_file, cast_issues

PREVIOUS = set("""anim_test_10s blush_flight crush_gravity demo dont_waste_lunch empty_chair
expressive_lab gesture_lab gesture_polish heartbeat_crush lie_closer lunch_lie say_name_behind""".split())


def legacy(folder):
    path = Path(folder).resolve()
    return archived_clip(path) or (path.parent == CLIPS and path.name.lower() in PREVIOUS)


def fingerprint(folder):
    root = Path(folder)
    project = Path(__file__).resolve().parents[2]
    h = hashlib.sha256()
    for path in (root/"plan.json", root/"story.py", root/"timings.json", root/"world_snapshot.json", root/"story_snapshot.json", root/"script.txt", root/"captions.json", root/"audio/voice55.json", root/"audio/vo_raw.mp3", dialogue_file(root)):
        h.update(hashlib.sha256(path.read_bytes() if path.exists() else b"").digest())
    raw = json.loads((root/"plan.json").read_bytes())
    if resolve(raw, root).get("acting_version") in (7,8,9,10,11):
        for module in ("acting_v7.py", "review_v7.py"):
            h.update(Path(__file__).with_name(module).read_bytes())
    if resolve(raw, root).get("acting_version") in (8,9,10,11):
        for module in ("bounce/tools/acting_v8.py","bounce/tools/camera_v8.py",
                       "bounce/tools/review_v8.py","audio_tools/delivery_v8.py",
                       "bounce/render/blender_render.py"):
            h.update((project/module).read_bytes())
    if resolve(raw, root).get("acting_version") in (9,10,11):
        for module in ("tools/acting_v9.py", "tools/camera_v9.py", "tools/action_v9.py",
                       "tools/review_v9.py", "tools/final_qc.py", "render/shadow_v9.py",
                       "tools/plan_story.py", "core/performance.py", "core/contact.py"):
            h.update((project/"bounce"/module).read_bytes())
    if resolve(raw,root).get("acting_version") in (10,11):
        for module in ("tools/camera_v10.py", "tools/shot_check.py", "tools/acting_director.py",
                       "camera/shots.py", "core/propinfo.py", "tools/visual_review.py"):
            h.update((project/"bounce"/module).read_bytes())
    import cinematic
    if cinematic.enabled(resolve(raw, root)):
        if not historical(folder):
            import render55
            h.update(render55.assets().encode())
            h.update((project/"make_video.py").read_bytes())
        for path in cinematic.dependencies():
            h.update(path.read_bytes())
    return h.hexdigest()


def compare(timing, heard):
    norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
    words = [norm(w) for w in timing["words"]]
    times = timing["times"]
    from story45 import valid_timing
    if not valid_timing(timing,len(words)):
        raise ValueError("invalid word intervals")
    matcher = difflib.SequenceMatcher(None,words,[norm(w) for w,t in heard],autojunk=False)
    errors = [abs(times[i+k][0]-heard[j+k][1]) for i,j,n in matcher.get_matching_blocks()
              for k in range(n) if words[i+k]]
    if not errors:
        raise ValueError("no aligned words")
    return dict(coverage=len(errors)/len(words),median=statistics.median(errors),
                late=sum(x>.5 for x in errors)/len(errors),maximum=max(errors))


def pcm(path):
    import wave
    import numpy as np
    from scipy.signal import resample_poly
    with wave.open(str(path),"rb") as src:
        if src.getsampwidth()!=2:
            raise ValueError("expected 16-bit PCM narration")
        samples = np.frombuffer(src.readframes(src.getnframes()),dtype="<i2")
        mono = samples.reshape(-1,src.getnchannels()).astype(np.float32).mean(axis=1)/32768.
        return resample_poly(mono,16000,src.getframerate()).astype(np.float32)


def alignment(folder, plan):
    if not historical(folder):
        import voice55
        voice55.verify(folder,prepared=True)
    from faster_whisper import WhisperModel
    audio = dialogue_file(folder)
    timing = json.loads((Path(folder)/"timings.json").read_bytes())
    script = " ".join(b["text"] for b in plan["beats"])
    if script.split()!=timing["words"]:
        raise ValueError("timed transcript differs from plan")
    from story45 import valid_timing, words
    if not valid_timing(timing,len(script.split())):
        raise ValueError("invalid word timing order or duration")
    authored = Path(folder)/"script.txt"
    if authored.exists() and words(authored.read_text(encoding="utf8")) != words(script):
        raise ValueError("script and plan differ")
    if plan.get("story",{}).get("slot"):
        from audience45 import experiment
        slot = experiment()[plan["story"]["slot"]-1]
        if plan["story"].get("genre")!=slot["genre"]:
            raise ValueError("genre does not match experiment slot")
        low, high = slot["range_seconds"]
        if not low <= timing["duration"] <= high:
            raise ValueError("recording outside experiment duration")
    model = WhisperModel("small",device="cpu",compute_type="int8")
    segments,info = model.transcribe(pcm(audio),language="en",word_timestamps=True)
    if abs(info.duration-timing["duration"])>.5:
        raise ValueError("duration differs from WAV")
    heard = [(w.word,w.start) for seg in segments for w in seg.words or []]
    result = compare(timing,heard)
    caption_path = Path(folder)/"captions.json"
    if caption_path.exists():
        captions = json.loads(caption_path.read_bytes())
        captions["duration"] = timing["duration"]
        if not valid_timing(captions,len(captions.get("words",[]))):
            raise ValueError("invalid caption timing")
        alternate = compare(captions,heard)
        print("CAPTION ALIGNMENT",alternate)
        for key in result:
            result[key] = (min if key=="coverage" else max)(result[key],alternate[key])
    return result


def defects(plan, folder=None):
    if not historical(folder):
        yield from production_requirements(resolve(plan,folder))
    else:
        # Preserve the original checks for the historical V2–V9 production folders.
        if plan.get("direction","crush_jumps") != "crush_jumps":
            yield "direction", "restore default crush_jumps"
        if plan.get("anim_style","expressive") != "expressive":
            yield "anim_style", "restore default expressive"
    for key,value in dict(DEFAULTS,auto_foley=True,visual_review=True,frame_validation=True).items():
        if key != "anim_style" and plan.get(key,value)!=value:
            yield key, "restore default "+str(value)
    beats = plan.get("beats",[])
    if "story_cues" in plan and not plan["story_cues"]:
        yield "story_cues","disabled"
    if not beats or not re.match(r"^\s*in this town\b",beats[0]["text"],re.I):
        yield "hook","missing In this town opening"
    cast = {"hero":"noir",**plan.get("cast",{})}
    for i,b in enumerate(beats):
        prefix = f"b{i}."
        text = b["text"].lower().replace("’","'")
        actions = b.get("do",[])
        verbs = {d["do"] for d in actions}
        names = set(b.get("place",{})) | {a["who"] for a in actions if "who" in a}
        avatars = [cast.get(n,n) for n in names]
        if (i in (0,len(beats)-1) or b.get("climax") or b.get("key")) and not b.get("key_beat"):
            yield prefix+"key","mark key_beat"
        if b.get("manual_direction") and historical(folder):
            yield prefix+"manual_direction","custom direction"
        if b.get("shots"):
            yield prefix+"shots","custom direction"
        for k in ("auto_foley","dynamic_gaze","continuity","expression_continuity","blink","visual_review","frame_validation"):
            if k in b and not b[k]:
                yield prefix+k,"disabled"
        if "life" in b and not any(b["life"] or []):
            yield prefix+"life","background cast disabled"
        for match in re.finditer(r"\b(?:(\w+) )?(?:did not|didn't|never|no longer|does not|was not) (?:even )?(run|ran|running|walk\w*|jump\w*|fly|flew|laugh\w*)\b",text):
            subject,word = match.groups()
            verb = next(v for v in ("run","walk","jump","fly","laugh")
                        if word.startswith(v) or (word,v) in (("ran","run"),("flew","fly")))
            if subject=="i":
                subject="noir"
            if any(a["do"]==verb and (subject not in avatars or cast.get(a.get("who"),a.get("who"))==subject)
                   for a in actions):
                yield prefix+"negation."+verb,"action contradicts "+match[0]
        evidence = " ".join(str(d.get(k,"")) for d in actions+b.get("props",[])
                            for k in ("item","prop","name","model")).lower()
        for noun in ("fries","ladder","sandwich","cookie","hat","phone"):
            if re.search(r"\b"+noun+r"\b",text) and noun not in evidence and not (noun=="hat" and "cap_pull" in verbs):
                yield prefix+noun,"missing prop "+noun
        for subject,prop in re.findall(r"\b(\w+) (?:held|stole|grabbed|carried|was holding) (?:\w+ ){0,2}?(hat|fries|sandwich|phone)\b",text):
            avatar = "noir" if subject=="i" else subject
            if not any(prop in str(a.get("item","")).lower() and
                       (avatar not in avatars or cast.get(a.get("who"),a.get("who"))==avatar)
                       for a in actions):
                yield prefix+"held."+prop,"no matching held item for "+subject
        if "library" in text and "library" not in b.get("set","").lower():
            yield prefix+"set","library missing"
        for avatar in OFFICIAL:
            if re.search(r"\b(?:two|both|2) "+avatar.replace("_"," ")+r"(?:es|s)?\b",text) and avatars.count(avatar)<2:
                yield prefix+"count."+avatar,"need two "+avatar
        contact_text = re.sub(r"\b(i held my|he held his|she held her|they held their) hand up\b","",text)
        if re.search(r"\b(?:caught|grabbed|held) (?:\w+'?s? )?hand\b",contact_text) and not verbs & {"grab","grab_pull","hold_hands"}:
            yield prefix+"hand","missing hand contact"
        if re.search(r"\b(?:ran|run|running) in circles\b",text) and not any(
                a["do"]=="run" and isinstance(a.get("to"),list) and
                math.dist(b["place"][a["who"]][:2],a["to"][:2])>=1
                for a in actions if a.get("who") in b.get("place",{})):
            yield prefix+"travel","missing running displacement"
        if ("teleport" in text or {"hide","show"}<=verbs or "hide" in verbs and "pop" in text) and "teleport" not in verbs:
            yield prefix+"teleport","use native teleport"
        for verb,pattern in (("fly",r"\b(fly|flies|flying|flew|floated)\b"),("land",r"\bland(ed|s|ing)?\b")):
            if re.search(pattern,text) and not any(a["do"]==verb and re.fullmatch(
                    r"w\d+",str(a.get("peak_at",""))) and int(a["peak_at"][1:])<len(text.split()) for a in actions):
                yield prefix+verb,"need "+verb+" and word peak_at"
        cues = b.get("story_cues") or []
        if (b.get("climax") or ("story_cues" in b and b["story_cues"] is False)
                or re.search(r"\b(smiled|cried|blushed|confessed|turned pink|gasped)\b",text)
                or any(a.get("important") and a.get("face") for a in actions)) and not cues:
            yield prefix+"story_cues","protect important expression"
        for j,cue in enumerate(cues):
            if not .7<=cue.get("min_hold",0)<=1.5:
                yield prefix+f"hold{j}","specify min_hold 0.7-1.5 s"


def enforce(plan, issues, *, partial=False, active_codes=()):
    issues = list(issues)  # callers may supply a single-pass generator
    errors = []
    waivers = plan.get("waivers", {})
    if not isinstance(waivers, dict):
        errors.append("waivers must be an object mapping exact PRODUCTION codes to reasons")
        waivers = {}
    codes = {code for code, _ in issues}.union(active_codes)
    for code, reason in waivers.items():
        if not isinstance(code, str) or (not partial and code not in codes):
            errors.append(f"waiver {code!r}: code does not match a current PRODUCTION finding")
        if not isinstance(reason, str) or len(reason.strip()) < 15:
            errors.append(f"waiver {code!r}: reason must contain at least 15 non-edge-space characters")
    for code,message in issues:
        reason = waivers.get(code)
        measured = re.search(r"\.(?:visibility|completion|contact|ending|window|timing)9(?:\.|$)",code)
        required = code in {"alignment","delivery","visual_version","retention_version","city_version","studio_version","render_version","story_version","world_version","acting_version","cinematic","direction","anim_style"} or code.endswith(".manual_direction")
        if not required and not measured and isinstance(reason,str) and len(reason.strip())>=15:
            print("WAIVER",code,message,reason)
        else:
            errors.append(f"{code}: {message}")
    return errors


def audit(folder,plan,final=False, *, static_codes=None):
    if legacy(folder):
        return []
    import picture_check
    if not historical(folder):
        import world35
        plan=world35.evidence(plan,folder)
    errors = list(cast_issues(plan))
    issues = list(defects(plan,folder))
    acting_version = resolve(plan,folder).get("acting_version")
    if acting_version in (8,9,10,11):
        from review_v8 import defects as hand_defects
        issues.extend(hand_defects(plan))
    if acting_version in (9,10,11):
        from review_v9 import defects as action_defects
        issues.extend(action_defects(plan))
    for i,missing,waived,_ in picture_check.check_plan(plan):
        for word,need in missing:
            issues.append((f"b{i}.picture.{word}",str(need)))
        for word,why in waived:
            print("PICTURE WAIVER",i,word,why)
            if not str(why or "").strip():
                errors.append(f"empty picture waiver {i} {word}")
    try:
        stats = alignment(folder,plan)
        print("ALIGNMENT",stats)
        if stats["coverage"]<.8 or stats["median"]>.2 or stats["late"]>.1:
            issues.append(("alignment","poor timing "+str(stats)))
    except Exception as exc:
        issues.append(("alignment","no independent audio evidence: "+type(exc).__name__+" "+str(exc)[:160]))
    if static_codes is not None:
        static_codes.update(code for code, _ in issues)
    visual_codes = []
    if final:
        report = Path(folder)/"visual_review.json"
        review = json.loads(report.read_bytes()) if report.exists() else {}
        signature = fingerprint(folder)
        if review.get("source")==signature:
            visual_codes = review.get("finding_codes", [])
        if not historical(folder) and [row.get("beat") for row in review.get("v25",[])] != list(range(len(plan.get("beats",[])))):
            errors.append("run a fresh V25 preview covering every beat")
        if not historical(folder) and [row.get("beat") for row in review.get("v45",[])] != list(range(len(plan.get("beats",[])))):
            errors.append("run a fresh V45 preview covering every beat")
        import render55
        if not historical(folder):
            if [row.get("beat") for row in review.get("v110",[])]!=list(range(len(plan["beats"]))):
                errors.append("run a fresh V110 preview covering every beat")
            import visual220
            reports=review.get("v220",[])
            if [r.get("beat") for r in reports if isinstance(r,dict) and visual220.evidence(r,r.get("budget"))]!=list(range(len(plan["beats"]))):
                errors.append("run a fresh V220 preview covering every beat")
            evidence=review.get("v160",[])
            if [row.get("beat") for row in evidence if row.get("versions")==list(range(111,161)) and "cast" in row and "samples" in row]!=list(range(len(plan["beats"]))):
                errors.append("run a fresh V160 catalog preview covering every beat")
            elif not (Path(folder)/"city160.json").is_file() or json.loads((Path(folder)/"city160.json").read_bytes())!=evidence:
                errors.append("missing or stale city160.json")
            from validation55 import approved_preview
            if not approved_preview(folder,signature):
                errors.append("run a complete V80 preview with passing frame and video QC")
        if not historical(folder) and [row.get("beat") for row in review.get("v55",[]) if row.get("revision")==render55.REVISION] != list(range(len(plan.get("beats",[])))):
            errors.append("run a fresh V80 preview covering every beat")
        if (review.get("source")!=signature or review.get("checked_beats")!=len(plan.get("beats",[]))
                or review.get("production_errors") or review.get("v6",{}).get("errors")):
            errors.append("run and correct a complete preview for this plan and audio")
        approval = Path(folder)/"inspection.json"
        inspected = json.loads(approval.read_bytes()) if approval.exists() else {}
        notes = inspected.get("beats",[])
        if (inspected.get("source")!=signature or len(notes)!=len(plan.get("beats",[]))
                or any(not isinstance(x,str) or not x.strip() for x in notes)):
            errors.append("manual frame inspection required for each beat")
    return errors+enforce(plan,issues,partial=not final,active_codes=visual_codes)


def blocked(image, regions):
    import cv2
    import numpy as np
    small = cv2.resize(image,(144,256),interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(small,cv2.COLOR_BGR2HSV)
    hue = np.bincount(hsv[:,:,0][hsv[:,:,1]>130],minlength=180)
    bands = sum(np.roll(hue,k) for k in range(-5,6))
    if bands.max() >= .72*144*256:
        return "dominant foreground hue"
    def flat(patch):
        pixels = patch.reshape(-1,3)
        near = np.max(abs(pixels-np.median(pixels,axis=0)),axis=1)<18
        return near.mean()
    if flat(small) >= .72:
        return "solid/slab"
    for u,v,_,r,_ in regions:
        x,y,d = round(u*144),round(v*256),max(4,round(r*200))
        patch = small[max(0,y-d):y+d,max(0,x-d):x+d]
        if patch.size and flat(patch) >= .92:
            return "flat foreground over face"


def scan(folder, data, index, beat, notes=None, pixels=None):
    import cv2
    import numpy as np
    from visual_review import heads
    frames = data["frames"]
    if not frames or len(list(folder.glob("*.png")))!=len(frames):
        raise ValueError(f"beat {index}: incomplete frames")
    perf = data.get("performance",{})
    shots = perf.get("coverage_v6") or beat.get("shots",[])
    run = 0
    hits = []
    fringe = {}
    for j,f in enumerate(frames,1):
        path = folder/f"{j:04d}.png"
        im = cv2.imdecode(np.fromfile(path,dtype=np.uint8),cv2.IMREAD_COLOR)
        if im is None:
            raise ValueError(f"unreadable frame {path.name}")
        view = dict(heads(f))
        targets = [n for x,y,n in perf.get("lines",[]) if x<=f["t"]<y]
        cut = f.get("cut",0)-1
        if 0<=cut<len(shots):
            on = shots[cut].get("on")
            targets.extend(on if isinstance(on,list) else [on])
        if not targets and view:
            targets = [max(view,key=lambda n:view[n][3])]
        regions = [view[n] for n in targets if isinstance(n,str) and n in view]
        if notes is not None and perf.get("v7"):
            from camera_v10 import eye_risk
            if pixels is not None:
                pixels.add(im, j-1, f.get("cut", 0))
            for n in set(x for x in targets if isinstance(x, str) and x in view):
                if eye_risk(im, f, n, view[n], perf.get("v10")):
                    last, count = fringe.get(n, (-1, 0))
                    count = count+1 if last == j-1 else 1
                    fringe[n] = j, count
                    if count == 5:
                        notes.append(f"beat {index} frame {j-4}: check hair or hat over {n} eyes")
        problem = blocked(im,regions)
        run = run+1 if problem else 0
        if run==3:
            hits.append(f"{problem} from frame {j-2}")
    if hits:
        yield f"b{index}.camera",", ".join(hits)


def metrics(result,plan):
    motion = result.get("v5",{})
    events = motion.get("events",[])
    variants = sorted({e["variant"] for e in events if e["kind"]=="teleport"})
    arms = result.get("arm_percent",{})
    peaks = [e for e in events if "error_s" in e]+result.get("v6",{}).get("flights",[])
    keys = [i for i,b in enumerate(plan["beats"]) if b.get("key_beat")]
    visible = [i for i in keys if i in result.get("noir_visible",[])]
    absent = [x for x in cast_issues(plan) if "Noir absent" in x]
    stats = result["production_metrics"] = dict(
        seconds_per_shot=round(result["seconds"]/max(1,result["shots"]),3),
        arm_percent=arms,teleport_variants=variants,key_beats=keys,noir_visible=visible,noir_missing=absent,
        peak_errors_s=[e["error_s"] for e in peaks],holds=motion.get("holds",[]),
        repeated=[w for w in result["warnings"] if "similar camera" in w])
    if not .9<=stats["seconds_per_shot"]<=1.2:
        result["warnings"].append("shot duration outside 0.9-1.2 s")
    for n,value in arms.items():
        if not 32<=value<=40:
            result["warnings"].append(f"{n} arm activity {value}% outside 32-40%")
    if variants and len(variants)<3:
        result["warnings"].append("fewer than three teleport variants")
    for hold in stats["holds"]:
        if not .7<=hold["readable_s"]<=1.5:
            result["warnings"].append(f"beat {hold['beat']} important hold outside 0.7-1.5 s")
    for e in peaks:
        if e["error_s"] is None or abs(e["error_s"])>.15:
            result["warnings"].append(f"beat {e['beat']} peak missing or outside 0.15 s")
    print("PRODUCTION METRICS",stats)
