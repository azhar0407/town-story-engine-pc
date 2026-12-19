"""Word-aware V6 coverage. Authored shots bypass this module."""
import math
import re
from acting_v5 import PHYSICAL


class Coverage:
    def __init__(self):
        self.cut = 0
        self.last_pair = self.last_detail = self.last_over = -4

    def stage(self, b, names, locked, lines, time, length, index, shots):
        cast = [n for n in names if n not in locked]
        if not cast or b.get("signs") or b.get("props") or b.get("frames"):
            return
        actions = [a for a in b["do"] if a["do"] in PHYSICAL]
        if any(a["do"] not in ("fly","land") for a in actions):
            return  # V5 contact, jump and travel coverage
        pair = b["_pair"]
        opens_smiling = re.match(r"^\s*[\w ]{1,28}\s+(?:smiled|grinned)\b", b["text"], re.I)
        key = b.get("key_beat") or b["_peak"] or b.get("_punch")
        # Preserve dialogue boundaries, then distribute cuts in long gaps.
        pace = .86 if key or actions else 1.16 if pair and lines else 1.01
        boundaries = [0.,length]
        for x,y,_ in lines:
            for t in (x,y):
                if min(abs(t-z) for z in boundaries) >= .46:
                    boundaries.append(t)
        boundaries.sort()
        starts = []
        for x,y in zip(boundaries, boundaries[1:]):
            count = max(1,round((y-x)/pace))
            starts.extend(x+(y-x)*j/count for j in range(count))
        result = []
        for t,end in zip(starts, starts[1:]+[length]):
            line = max(((min(y,end)-max(x,t),n) for x,y,n in lines if x<end and t<y),
                       default=(0,None))[1]
            recent = next((n for x,y,n in reversed(lines) if y <= t < y+.58),None)
            active = [a["who"] for a in actions if time(a) < end and time(a)+a["dur"] > t+.05]
            cues = [c for c in b["_protected"] if c["at"] < end and c["end"] > t]
            cue = max(cues, key=lambda c:(c["important"],min(c["end"],end)-max(t,c["at"])),
                      default={}).get("who")
            listener = next((n for n in cast if n != recent),None) if recent else None
            # A short reaction after a take-off or landing keeps the reveal in context.
            just_moved = next((a["who"] for a in actions if
                               -.05 <= t-time(a)-a["dur"] < .34), None)
            if just_moved and not any(c["important"] for c in cues):
                witness = next((c["who"] for c in cues if c["who"] != just_moved), None)
                if witness:
                    cue = witness
            who = line or next(iter(active),None) or cue or listener or cast[0]
            if who not in cast:
                return
            other = next((n for n in active if n != who), None) or next(
                (n for n in pair or cast if n != who), None)
            marks = b.get("place",{})
            gap = math.dist(marks[who][:2],marks[other][:2]) if who in marks and other in marks else 0
            adjacent = 3.5 < gap < 8.7 and abs(marks[who][0]-marks[other][0]) > 2.7
            facial_reveal = not t and opens_smiling and any(
                c["who"]==who and c["face"] in ("grin","happy","joy") for c in cues)
            paired = adjacent and not facial_reveal and (len(set(active))>1 or
                      (not active and not recent and not key and self.cut-self.last_pair >= 4
                       and (not line or len(lines)>1) and len(cast)==2))
            reaction = not line and (listener or cue) and not active
            repeat = result and result[-1]["on"] == who
            detail = (not paired and not active and (reaction or key or repeat)
                      and self.cut-self.last_detail >= 6 and end-t >= .55)
            az = (7,13,9,16)[self.cut%4] * (-1 if who == cast[0] else 1)
            if who in marks and other in marks:
                az = math.copysign(abs(az)+6,marks[who][0]-marks[other][0])
            shot = dict(at=t, on=who, world_az=True, height="shoulder", az=az,
                        move="push", amount=.12 if line or key else .08, size="close")
            if paired:
                self.last_pair = self.cut
                heights = b.get("flying") or {}
                elevated = abs(heights.get(who,0)-heights.get(other,0)) >= 1.8
                low_angle = elevated and lines and "?" in b["text"] and not active
                shot.update(on=[who,other],size=.62,az=0,height=2.1 if low_angle else "chest",amount=.055,
                            follow=bool(active))
            elif active and not line:
                shot.update(size=.51,az=az/2,height="chest",move="pull",follow=True)
            elif detail:
                self.last_detail = self.cut
                shot.update(size="xclose",amount=.045,az=az,follow="face")
            elif (line and adjacent and not actions and not b.get("flying") and not key
                  and self.cut-self.last_over >= 7 and end-t > .7):
                self.last_over = self.cut
                shot.update(over=other,side="right" if marks[other][0] > marks[who][0] else "left")
            elif not line and not reaction and (repeat or self.cut%3 == 1):
                shot.update(size="medium",height="chest",move="pull")
            if not paired and not detail and (who in active or who in (b.get("flying") or {})):
                shot["follow"] = True
            result.append(shot)
            self.cut += 1
        shots[:] = result
        b["_coverage"] = result
