"""Coverage chosen from the line of action, with projection checks in the bake."""
import math
import shots
from acting_v8 import ARM, limb, target_position, smooth, clamp, eye_point


def coverage(b, cuts, lines, time, duration, aims):
    result = []
    for i,e in enumerate(aims):
        who, other = e["who"], e["target"]
        start = max(0,e["start"]-.22) if i else 0.
        stop = max(0,aims[i+1]["start"]-.22) if i+1<len(aims) else duration
        on = [who,other] if other and who!=other else who
        if isinstance(on,list):
            x,y = b["place"][who][:2]
            u,v = b["place"][other][:2]
            # View across the line joining the two marks. Keep the established screen side.
            angle = math.degrees(math.atan2(v-y,u-x))
            az = (angle+90)%180-90
        else:
            az = 0
        def shot(t,subject,size,angle):
            return dict(at=t,on=subject,world_az=True,az=angle,size=size,
                        height="chest",move="push",amount=.045)
        free = not any(x<stop and y>start for x,y,_ in lines)
        if free and e["peak"]-start>.78:
            result.append(shot(start,who,"close",0))
            start = e["peak"]-.40
        if free and stop-start>1.65 and e["peak"]-start>=.48 and not b["_protected"]:
            result.append(shot(start,who,"medium",az))
            e["insert"] = (start,min(start+.38,e["peak"]+.06))
            start = e["insert"][1]
        result.append(shot(start,on,.60 if isinstance(on,list) else "medium",az))
        if b.get("key_beat") and b["_hero8"] in b["place"] and b["_hero8"] not in (who,other) and stop-e["peak"]>.72:
            result.append(shot(max(start+.55,stop-.42),b["_hero8"],"close",0))
        elif free and other and other!=who and stop-e["peak"]>1.45:
            reaction = e["peak"]+(.75 if b["_comic7"] else .94)
            result.append(shot(reaction,other,"close",0))
        if result[-1]["at"] > start:
            e["reaction_cut"] = len(result)
        e["angle"] = az
    cuts[:] = result


def silhouette(cam, state, hands, goal):
    """Reward visible wrists, horizontal separation from the chest and distinct arms."""
    centre = shots.project(cam,state["loc"])[0]
    endpoints = []
    score = 0.
    for hand in hands:
        u,v,d = shots.project(cam,limb(state,ARM[hand],1))
        if not (.04<u<.96 and .08<v<.93 and d>0):
            return -10.
        endpoints.append((u,v))
        score += min(.16,abs(u-centre))
    if len(hands)==2:
        score += min(.11,math.dist(*endpoints))
    return score


def move(frame,aims,comic,duration,cache):
    t,cam,states = frame["t"],frame["cam"],frame["actors"]
    if comic and not aims:
        cam["fov"] *= 1-.045*smooth((t-duration+.42)/.16)
    for e in aims:
        if not e["start"]-.5<=t<=e["end"]+.12:
            continue
        s = states[e["who"]]
        hands = list(ARM) if e["hand"]=="both" else [e["hand"]]
        goal = target_position(e,states)
        if "insert" in e and e["insert"][0]<=t<e["insert"][1]:
            hand = limb(s,ARM[hands[0]],.82)
            cam["target"] = tuple(.78*x+.22*y for x,y in zip(hand,eye_point(s)))
            cam.update(fov=14.,sx=0.,sy=0.)
            frame["insert8"] = True
            return
        if frame["cut"] > 0 and frame["cut"] == e.get("reaction_cut"):
            continue
        if t<e["start"]-.15 or t>e["peak"]+.72:
            continue
        weight = smooth((t-e["start"]+.15)/.19)*smooth((e["peak"]+.72-t)/.18)
        pos = cam["pos"]
        centre = tuple((a+b)*.5 for a,b in zip(eye_point(s),goal))
        # Small lateral camera move before the reveal. Select a side once per cut.
        key = (e["who"],e["peak"],frame["cut"])
        def orbit(angle):
            dx,dy = pos[0]-centre[0],pos[1]-centre[1]
            c,sn = math.cos(angle),math.sin(angle)
            return (centre[0]+dx*c-dy*sn,centre[1]+dy*c+dx*sn,pos[2])
        if key not in cache:
            def score(angle):
                test = dict(cam,pos=orbit(angle),target=centre,sx=0.,sy=0.)
                for pt in (eye_point(s),goal):
                    u,v,d = shots.project(test,pt)
                    if not .11<u<.89 or not .13<v<.85 or d<.2:
                        return -20-abs(angle)
                return silhouette(test,s,hands,goal)-abs(angle)*.035
            cache[key] = max((0.,-.22,.22),key=score)
        cam["pos"] = orbit(cache[key]*weight)
        cam["target"] = tuple(a+(b-a)*weight for a,b in zip(cam["target"],centre))
        cam["sx"] *= 1-weight
        cam["sy"] *= 1-weight
        cam["fov"] *= 1-.04*weight
