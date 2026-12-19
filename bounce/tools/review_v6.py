"""V6 QA on actual frame samples. Narrative targets are advisory, not shot quotas."""
from collections import Counter

from acting_v6 import SMILES
from visual_review import readable


class Quality:
    def __init__(self):
        self.totals = Counter()
        self.sounds = Counter()
        self.flights = []
        self.errors = []
        self.automatic = Counter()

    def inspect(self, data, beat, views, notes, folder):
        perf, frames, fps = data["performance"], data["frames"], data["fps"]
        cast = perf["cast_v4"]
        t = self.totals
        if not frames or (folder is not None and len(list(folder.glob("*.png"))) != len(frames)):
            self.errors.append(f"beat {beat}: incomplete frame sequence")
        missing = Counter()
        for j, (f, view) in enumerate(zip(frames, views)):
            t["frames"] += 1
            visible = {n for n in cast if readable(n, view)}
            t["two_readable"] += len(visible) >= 2
            for n in cast:
                state = f["actors"][n]
                face = state.get("expression") or state["face"]
                if state.get("mouth") not in (None,"REST"):
                    t["speaking"] += 1
                    t["speaker_readable"] += n in visible
                    if n not in visible:
                        missing[n] += 1
                if face in SMILES and data["actors"][n] == "polly":
                    t["smile_frames"] += 1
                    if state.get("smile", 0) <= 0:
                        t["lost_smiles"] += 1
                        self.errors.append(f"beat {beat}: Polly lost smile during {state.get('mouth') or 'idle'}")
            for c in perf["protected"]:
                if c["at"] <= j/fps < c["end"]:
                    st = f["actors"][c["who"]]
                    if (st.get("expression") or st["face"]) != c["face"]:
                        self.errors.append(f"beat {beat}: {c['who']} lost {c['face']}")
        for n,count in missing.items():
            if count >= max(2, round(.12*fps)):
                notes.append(f"beat {beat}: {n} unreadable for {count} active speech frames")
        for sh in perf["coverage_v6"]:
            self.automatic["shots"] += 1
            self.automatic["xclose"] += sh["size"] == "xclose"
            self.automatic["pairs"] += isinstance(sh["on"], list)
            self.automatic["ots"] += "over" in sh
        self.automatic["ots"] -= len(perf.get("ots_fallbacks", []))
        fx = sorted((e for e in data["effects"] if e["kind"]=="sfx"), key=lambda e:e["t"])
        for i,e in enumerate(fx):
            self.sounds[e["name"]] += 1
            if e.get("automatic") and (not 0 <= e["t"] < len(frames)/fps or not 0 < e["gain"] <= 1):
                self.errors.append(f"beat {beat}: invalid automatic sound {e['name']}")
            if i and e["name"] == fx[i-1]["name"] and e["t"]-fx[i-1]["t"] < .16:
                notes.append(f"beat {beat}: stacked {e['name']} effects")
        for flight in perf["flights"]:
            self.arrival(flight, beat, frames, fps, notes)

    def arrival(self, event, beat, frames, fps, notes):
        """Measure 97% of actual travel and check the absolute destination separately."""
        n = event["who"]
        path = [(j/fps, f["actors"][n]["loc"][2]) for j,f in enumerate(frames)
                if event["start"]-1/fps <= j/fps <= event["end"]+.5/fps]
        observed = None
        if len(path) >= 2:
            start, end = path[0][1], path[-1][1]
            if abs(end-event["target"]) <= .35 and abs(end-start) > .05:
                observed = next(t for t,z in path if (z-start)/(end-start) >= .97)
        error = None if observed is None else round(observed-event["peak"], 3)
        self.flights.append(dict(beat=beat,who=n,style=event["style"],target_z=event["target"],
                                 peak_s=round(event["peak"],3),arrival_s=observed,error_s=error))
        if error is None:
            notes.append(f"beat {beat}: {n} did not reach flight target or no measurable travel")
        elif abs(error) > .15:
            notes.append(f"beat {beat}: {n} flight timing error {error:+.2f}s")

    def report(self, notes):
        t = self.totals
        if t["speaking"] and t["speaker_readable"] < .95*t["speaking"]:
            notes.append("review camera coverage: less than 95% of active speaker frames readable")
        if t["frames"] >= 720 and len(self.sounds) <= 1:
            notes.append("review sound variety against the actions in this episode")
        return dict(samples=dict(t),automatic_shots=dict(self.automatic),effects=dict(self.sounds),
                    flights=self.flights,errors=list(dict.fromkeys(self.errors)))
