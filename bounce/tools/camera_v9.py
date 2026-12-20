"""Preserve the action through a cut, then let the audience see the response."""
import re
from action_v9 import TRAVEL


def sequence(b, index, last, cuts, lines, duration, recent):
    if not cuts:
        return
    events = b["_actions9"]
    hero = b["_hero8"]
    pair = b["_pair9"]
    places = list(b.get("place",{}))
    beside = re.search(r"\b(beside|side by side|next to|together|hand in hand)\b", b["text"], re.I)
    if beside and not pair and len(places)==2:
        pair = places
    b["_ending9"] = pair if last and pair else []
    if b["_points8"] or any(a["do"] in ("jump","fly","land","teleport","fall","ride") for a in b["do"]):
        return  # keep timing, orbits and apex protection of specialised cameras
    if not events and (b.get("props") or b.get("signs") or b.get("frames")):
        return
    def shot(at, names, phase, size, angle=0):
        names = list(dict.fromkeys(names))
        return dict(at=at, on=names if len(names)>1 else names[0], size=size, az=angle,
                    world_az=True, move="pull" if phase=="action" else "push",
                    amount=.035 if len(names)>1 or phase=="action" else .09,
                    height="chest", phase9=phase)
    def attention(t, fallback):
        return next((n for x,y,n in lines if x<=t<y), next(
            (c["who"] for c in b["_protected"] if c["important"] and c["at"]<=t<c["end"]),fallback))

    if events:
        spans = []
        for j,e in enumerate(events):
            start = max(0,e["start"]-.14)
            end = min(duration,e["end"]+.06)
            if e["kind"] in TRAVEL:
                end = min(end,next((f["start"]-.14 for f in events[j+1:] if f["start"]>start+.6),end))
            if spans and start<spans[-1][1]+.48:
                spans[-1][1] = max(spans[-1][1],end)
                spans[-1][2].append(e)
            else:
                spans.append([start,end,[e]])
        result = []
        for j,(start,end,group) in enumerate(spans):
            if not j and start>=.55:
                cause = attention(0, hero if hero in places else group[0]["actor"])
                result.append(shot(0,[cause],"cause",.81,-12))
            names = [e["actor"] for e in group]+[e["other"] for e in group if e["other"]]
            shadow = any(e["kind"]=="shadow" for e in group)
            chase = any(e["kind"] in TRAVEL for e in group)
            if not chase:
                names += [n for x,y,n in lines if x<end and y>start]
                names += [c["who"] for c in b["_protected"] if c["important"]
                          and c["at"]<end and c["end"]>start]
            if last and pair and duration-end<.55 and not chase:
                names += pair
            s = shot(start if result else 0,names,"action",.36 if shadow else .49 if chase else .65)
            if shadow:
                s.update(height="high",face_y9=.30)
            if chase:
                s.update(follow=.58,az=6 if index%2 else -6)
            result.append(s)
            next_start = spans[j+1][0] if j+1<len(spans) else duration
            if next_start-end>=.53:
                n = attention(end+.18,group[-1]["other"] or (hero if hero in places else names[0]))
                count = max(1,round((next_start-end)/(1.32 if pair else 1.04)))
                for k in range(count):
                    t = end+k*(next_start-end)/count
                    subjects = pair if pair and (last or k%2) else [attention(t+.15,n)]
                    result.append(shot(t,subjects,"reaction",.69 if len(subjects)>1 else .92,(-1)**(index+k)*14))
        cuts[:] = result
    else:
        # Only adapt unprotected coverage. Keep speaker and story cue cuts.
        pace = 1.35 if pair else .88 if b["_comic7"] or index==0 else 1.08
        if not lines and not any(c["important"] for c in b["_protected"]) and not b.get("_locked"):
            count = max(1,round(duration/pace))
            if cuts and count != len(cuts):
                cuts[:] = [dict(cuts[k*len(cuts)//count],at=k*duration/count) for k in range(count)]
        if index==0 and hero in places and not lines and not b.get("_locked"):
            cuts[0] = shot(0,[hero],"opening",.82,-11)
        if pair and (last or beside):
            t = max(0,duration-1.24)
            if t<.54:
                cuts[:] = []
                t = 0
            else:
                cuts[:] = [s for s in cuts if s["at"]<=t-.48]
            cuts.append(shot(t,pair,"ending" if last else "response",.66,8 if index%2 else -8))
    for s in cuts:
        key = (str(s.get("on")),s.get("size"),s.get("height"))
        if recent and key==recent[-1]:
            if not s.get("over") and not s.get("phase9") and not s.get("follow"):
                s["az"] = -14 if s.get("az",0)>=0 else 14
                s["move"] = "pull" if s.get("move")=="push" else "push"
        recent[:] = [key]
    b["_coverage"] = cuts
