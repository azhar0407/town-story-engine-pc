"""V5 checks on baked movement, camera projection and actual expression durations."""
from collections import defaultdict, deque
import math


class MotionReview:
    def __init__(self):
        self.events = []
        self.history = defaultdict(lambda:deque(maxlen=3))
        self.high_arms = self.samples = 0
        self.arms = defaultdict(lambda:dict(samples=0,above_30=0))
        self.holds = []

    def inspect(self, data, beat, views, notes):
        from visual_review import readable
        perf = data["performance"]
        fps = data["fps"]
        frames = data["frames"]
        if not frames:
            notes.append(f"beat {beat}: no frames")
            return
        def warn(message):
            notes.append(f"beat {beat}: {message}")
        for note in perf["direction_notes"]:
            warn(note)
        projected = {n:[readable(n,v) for v in views] for n in perf["cast_v4"]}
        for n,mask in projected.items():
            totals = self.arms[data["actors"][n]]
            for f,visible in zip(frames,mask):
                if visible:
                    self.samples += 1
                    joints = f["actors"][n]["joints"]
                    raised = int(any(abs(x)>math.pi/6 for arm in ("Left Arm","Right Arm")
                                     for x in joints[arm][:2]))
                    self.high_arms += raised
                    totals["samples"] += 1
                    totals["above_30"] += raised
        for cue in perf["protected"]:
            if not cue["important"] or cue.get("exact_hold"):
                continue
            n = cue["who"]
            count = longest = 0
            for j,f in enumerate(frames):
                if (cue["at"]<=j/fps<cue["end"] and projected[n][j]
                        and (f["actors"][n].get("expression") or f["actors"][n]["face"])==cue["face"]):
                    count += 1
                    longest = max(longest,count)
                else:
                    count = 0
            self.holds.append(dict(beat=beat,actor=data["actors"][n],face=cue["face"],
                                   readable_s=round(longest/fps,3)))
            if longest/fps < .7:
                warn(f"{n} {cue['face']} readable for only {longest/fps:.2f}s continuously")
        for r in perf["reactions"]:
            n = r["who"]
            if not any(projected[n][j] and r["at"]-.15<=f["t"]<r["at"]+.95
                       for j,f in enumerate(frames)):
                warn(f"camera misses named reaction of {n} at {r['at']:.2f}s")
        events = perf["events_v5"]
        for e in events:
            n,kind,start = e["who"],e["kind"],e["start"]
            who = data["actors"][n]
            states = [f["actors"][n] for f in frames]
            group = {"teleport","walk","run"} if kind in ("teleport","walk","run") else {kind}
            stop = min([len(frames)/fps]+[a["start"] for a in events
                        if a["who"]==n and a["kind"] in group and a["start"]>start])
            js = [j for j,f in enumerate(frames) if start-.001<=f["t"]<stop]
            if not js:
                warn(f"{n} {kind} outside the beat")
                continue
            record = dict(beat=beat,actor=who,kind=kind)
            if "peak" in e:
                if kind=="jump":
                    def score(j):
                        return states[j]["loc"][2]
                elif kind=="teleport":
                    def score(j):
                        return math.dist(states[j]["loc"][:2],states[max(0,j-1)]["loc"][:2])
                else:
                    js = [j for j in js if frames[j]["t"]<start+e["duration"]] or js[:1]
                    before = states[max(0,js[0]-1)]["joints"]
                    def score(j):
                        return sum(math.dist(before[k],states[j]["joints"][k]) for k in before)
                peak = max(js,key=score)
                error = frames[peak]["t"]-e["peak"]
                record.update(peak_s=frames[peak]["t"],error_s=round(error,3))
                if abs(error)>.15:
                    warn(f"{n} {kind} peak misses word by {error:+.2f}s")
                if n not in views[peak]:
                    warn(f"{n} {kind} peak outside camera")
            if "target" in e:
                target = e["target"]
                def gap(j):
                    return math.dist(states[j]["loc"][:2],frames[j]["actors"][target]["loc"][:2])
                entry = max(0,js[0]-1)
                difference = gap(js[-1])-gap(entry)
                shared = sum(n in views[j] and target in views[j] for j in js)
                record.update(distance_change=round(difference,2),shared_frames=shared)
                if difference*(1 if e["away"] else -1)<.25:
                    warn(f"{n} wrong or negligible distance change relative to {target} ({difference:+.2f})")
                if shared<round(.25*fps):
                    warn(f"show {n} and {target} together during {kind}")
            if "gesture" in e or kind=="teleport":
                signature = e.get("gesture",kind)
                hist = self.history[who,kind=="teleport"]
                record.update(gesture=signature,variant=e["variant"])
                hist.append((signature,e["variant"]))
                if len(hist)==3 and len(set(hist))==1:
                    warn(f"{who} repeats {signature} three times")
            self.events.append(record)

    def report(self):
        return dict(events=self.events,holds=self.holds,arms_by_actor=dict(self.arms),
                    arm_samples=self.samples,arm_above_30=self.high_arms)
