"""Check the narrated event, then verify its execution on the baked timeline."""
import math
import re

import shots
from action_v9 import CONTACT, TRAVEL, SHADOW_POINT, kind
from acting_v8 import eye_point, world

VERBS = (
    ("run", r"ran|runs?|running"), ("walk", r"walk(?:s|ed|ing)?"),
    ("hand_over", r"gave|gives?|giving|handed|hands over|passed .{0,20} to"),
    ("grab_sleeve", r"(?:grabb?ed|grabs?|caught|tugged) (?:at )?[\w']+ sleeve"),
    ("cap_pull", r"(?:pull(?:s|ed|ing)?|tugg?ed|adjusted) (?:down )?(?:on )?[\w']+ (?:cap|hat)"),
    ("point",r"point(?:s|ed|ing)?"),
    ("stretch",r"stretch(?:es|ed|ing)?"), ("slump",r"sagged|slumped"),
    ("stay",r"stayed|remained"), ("wave",r"waved|waves"),
)
NEG = re.compile(r"\b(?:never|not|didn't|don't|won't|wouldn't|couldn't|doesn't|stopped|refused to)(?: even)? $")


def defects(plan):
    cast = {"hero":"noir",**plan.get("cast",{})}
    import propinfo
    for i,b in enumerate(plan["beats"]):
        text = b["text"].lower().replace("’","'")
        names = {cast.get(n,n).replace("_"," "):n for n in b.get("place",{})}
        hero = names.get("noir","hero")
        names.update({"i":hero,"me":hero,"my":hero})
        actions = b.get("do",[])
        prefix = f"b{i}.action9."
        used = set()
        for a in actions:
            if kind(a)=="hand_over":
                item = a.get("item","cookie" if a["do"]=="give" else "phone")
                if not propinfo.PROPS.get(item,{}).get("hand"):
                    yield prefix+"item",f"unsupported transfer item {item}"
                if any(d["do"]=="hold" and d.get("item","phone")==item and
                       d["who"] in (a.get("who"),a.get("to") or a.get("target"))
                       and "until" not in d for d in actions):
                    yield prefix+"duplicate","end the old hold before transferring the same prop"
            if kind(a) in CONTACT|{"shadow"} and "peak_at" in a:
                if not re.fullmatch(r"w\d+",str(a["peak_at"])) or int(a["peak_at"][1:])>=len(text.split()):
                    yield prefix+"peak","invalid action peak_at"
        if re.search(r"\b(?:stayed|stood|sat) (?:right )?(?:beside|next to) (?:her|him|me|polly)\b",text):
            if len(b.get("place",{}))<2 or ("polly" in text and "polly" not in names):
                yield prefix+"pair","stage both people for the narrated ending"
        for k,pattern in VERBS:
            for m in re.finditer(r"\b(?:"+pattern+r")\b",text):
                if k=="walk" and re.match(r'["“]walking feet[,!.?"]',text[max(0,m.start()-1):]):
                    continue
                before = re.split(r"[.!?,;]|\b(?:but|and|then)\b",text[:m.start()])[-1]
                shadow = bool(re.search(r"\bshadows?(?:'s shoulders)? (?:\w+ ){0,2}$",before))
                # V9 generates these literal motions from an unambiguous narration cue.
                if shadow and k in ("point","grab_sleeve","stretch","slump"):
                    negated = bool(NEG.search(before))
                    motion = {"point":"point","grab_sleeve":"grab","stretch":"stretch","slump":"slump"}[k]
                    staged = any(kind(a)==motion or
                                 kind(a)=="shadow" and a.get("motion","point")==motion for a in actions)
                    if negated and staged:
                        yield prefix+"negation","negated shadow motion is staged"
                    continue
                if k=="cap_pull" and re.search(r"\b(?:pull(?:s|ed|ing)?|tugg?ed|adjust(?:s|ed|ing)?) (?:my|his|her|their) (?:cap|hat)\b",text):
                    negated = bool(NEG.search(before))
                    staged = any(a["do"]=="cap_pull" for a in actions)
                    if negated and staged:
                        yield prefix+"negation","negated cap pull is staged"
                    continue
                if k=="point" and re.search(r"\b(?:whole school|everyone|everybody|the crowd|they all)\b",before):
                    continue
                if not shadow and k in ("stretch","slump","wave","stay"):
                    continue
                if k=="hand_over" and re.match(r" (?:up|in|out|away|me a look|me a smile)\b",text[m.end():]):
                    continue
                neg = NEG.search(before)
                subject = before[:neg.start()] if neg else before
                subject = re.sub(r"shadow(?:'s shoulders)? (?:\w+ ){0,2}$","",subject)
                who = next((names[n] for n in names if re.search(r"\b"+re.escape(n)+r"(?:'s)? $",subject)),None)
                if k=="cap_pull" and "my " in before:
                    who = hero
                target = re.match(r" (?:straight |right back )?(?:at |to )?([\w']+)",text[m.end():])
                dest = names.get(target[1]) if target and k in ("hand_over","point") else None
                if k=="grab_sleeve" and "my sleeve" in m[0]:
                    dest = hero
                matches = []
                for j,a in enumerate(actions):
                    if who and a.get("who")!=who:
                        continue
                    if shadow:
                        motion = "grab" if k=="grab_sleeve" else k
                        if not ((kind(a)=="shadow" and a.get("motion","point")==motion) or
                                (k=="point" and kind(a)=="point" and not a.get("physical") and SHADOW_POINT.search(text))):
                            continue
                    elif kind(a)!=k:
                        continue
                    if dest and (a.get("target") or a.get("to"))!=dest:
                        continue
                    if k=="hand_over":
                        tail = re.split(r"[.!?,]",text[m.end():])[0]
                        noun = re.search(r"\b(homework|paper|answer sheet|phone|cookie|sandwich|ticket|camera)\b",tail)
                        item = a.get("item","cookie" if a["do"]=="give" else "phone")
                        if noun and item!={"paper":"homework","answer sheet":"homework"}.get(noun[1],noun[1]):
                            continue
                    matches.append(j)
                candidates = [j for j in matches if j not in used]
                if neg and matches:
                    yield prefix+k,"negated action staged: "+m[0]
                elif not neg and not candidates:
                    yield prefix+k,f"missing matching {'shadow ' if shadow else ''}{m[0]} for {who or 'subject'}"
                elif not neg:
                    used.add(candidates[0])


def visible(frame,point):
    u,v,d = shots.project(frame["cam"],point)
    return d>.1 and .025<u<.975 and .025<v<.975


def landmarks(f,e):
    s = f["actors"][e["actor"]]
    points = [world(s,(0,0,0)),eye_point(s)]
    if e["other"]:
        points.append(world(f["actors"][e["other"]],(0,0,0)))
    key = e["id"]
    if e["kind"] in CONTACT:
        if key not in f.get("contacts9",{}):
            return []
        points.append(f["contacts9"][key]["pos"])
    if e["kind"]=="shadow":
        parts = f.get("shadows9",{}).get(e["actor"])
        if not parts or key not in f.get("shadow_tips9",{}):
            return []
        points.extend([parts[0][0],parts[3][1],*f["shadow_tips9"][key]])
    return points


def on_screen(f,e):
    points = landmarks(f,e)
    if not points or any(not visible(f,p) for p in points):
        return False
    if not all(f["actors"][n]["vis"] for n in (e["actor"],e["other"]) if n):
        return False
    if e["kind"] in CONTACT|{"shadow"}:
        # A closer actor covering the reveal is a failure even if x/y are in range.
        from visual_review import heads
        u,v,d = shots.project(f["cam"],points[-1])
        for name,(x,y,depth,r,_) in heads(f):
            if name!=e["actor"] and depth<d-.55 and abs(x-u)<1.4*r and abs(y-v)<r:
                return False
    return True


def inspect(data,beat):
    row = dict(beat=beat, actions=[],issues=[])
    frames,perf,fps = data["frames"],data["performance"],data["fps"]
    for message in perf.get("staging_errors9",[]):
        row["issues"].append((f"b{beat}.window9",message))
    for e in perf["actions9"]:
        k,key = e["kind"],e["id"]
        start,peak,end = e["start"],e["peak"],e["end"]
        travel = k in TRAVEL
        lo,hi = (start,end) if travel else (max(start,peak-.1),min(end,peak+.26))
        sample = [f for f in frames if lo<=f["t"]<=hi]
        longest = run = 0
        for f in sample:
            run = run+1 if on_screen(f,e) else 0
            longest = max(longest,run)
        stats = dict(id=key,kind=k,actor=e["actor"],target=e["other"],peak=round(peak,3),
                     visible_frames=longest,samples=len(sample))
        row["actions"].append(stats)
        def problem(code,msg):
            row["issues"].append((f"b{beat}.{code}9.{key}",f"{e['actor']} {k} at {peak:.2f}s: {msg}"))
        if abs(e.get("timing_error",0))>.15:
            problem("timing",f"peak misses the narrated word by {abs(e['timing_error']):.2f}s")
        if longest<max(3,math.ceil(.68*len(sample))):
            problem("visibility","action or target out of view")
        if not sample or end>len(frames)/fps+.055 or not start<=peak<end:
            problem("completion","action outside beat, extend or restage")
            continue
        n = e["actor"]
        if travel:
            path = [f["actors"][n]["loc"][:2] for f in sample]
            miss = min(math.dist(p,e["xy"][:2]) for p in path)
            stats.update(miss=round(miss,3),distance=round(math.dist(path[0],path[-1]),3))
            if miss>.45 or stats["distance"]<(.95 if k=="run" else .35):
                problem("completion","travel too short or destination not reached")
        elif k in CONTACT:
            hits = [f["contacts9"][key] for f in sample if key in f.get("contacts9",{})]
            limit = .27 if k=="hand_over" else .57
            stats["contact_frames"] = sum(h["error"]<=limit for h in hits)
            if stats["contact_frames"]<max(3,math.ceil(.55*len(sample))):
                problem("contact","unreachable contact or wrong word timing")
            if k=="hand_over":
                passed = [f for f in frames if peak+.18<=f["t"]<min(e["until"],peak+.44)]
                if len(passed)<3 or not all(key in f.get("contact_props",{}) and
                         f["contacts9"][key]["owner"]==e["other"] and on_screen(f,e) for f in passed):
                    problem("completion","handoff not visible through receipt")
        else:
            path = [f["shadow_tips9"][key][0] for f in frames
                    if start<=f["t"]<=hi and key in f.get("shadow_tips9",{})]
            if len(path)<3 or (e["motion"]!="stay" and max(math.dist(path[0],p) for p in path)<.36):
                problem("completion","shadow has no independent motion")
            if e["motion"]=="grab" and not any(p[2]>e["floor"]+1 for p in path):
                problem("contact","shadow never reaches the sleeve")
    if perf["ending9"]:
        from visual_review import heads,readable
        last = frames[-max(1,round(.55*fps)):]
        if sum(all(readable(n,dict(heads(f))) for n in perf["ending9"]) for f in last)<len(last)*.65:
            row["issues"].append((f"b{beat}.ending9","both faces must read at the ending"))
    return row
