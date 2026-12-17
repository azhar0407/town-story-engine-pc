"""Time-normalised secondary motion for expressive R6 acting. No frame history."""
import math

def ease(x):
    x=max(0.,min(1.,x))
    return x*x*(3-2*x)

def curve(u,*keys):
    """Smoothly join extrema, with rest at the boundaries."""
    t,v=0.,0.
    for end,goal in (*keys,(1.,0.)):
        if u<=end:
            return v+(goal-v)*ease((u-t)/(end-t))
        t,v=end,goal
    return 0.

def sample(actor,d,kind,u,amp,base,t):
    nod,tilt,pitch,left,right,spread=base
    quick=kind in ("freeze","flinch","interrupt","gasp","pull_away")
    slow=kind in ("slump","chin_touch","lean_on_desk","head_scratch","peek")
    rise=.16 if quick else .38 if slow else .245
    def arc(delay,peak,release,tail):
        # Countermotion, leading edge, settling and staggered recovery.
        return curve(u,(.065+delay,-.035 if not quick else 0),
                     (rise+delay,peak),(rise+delay+.12,.88),(release,tail))
    h=arc(0,1.03,.64,.74)
    b=arc(.045,1,.70,.84)
    l=arc(.098,.98,.755,.72)
    r=arc(.055,1.01,.69,.86)
    if kind in ("flinch","interrupt","gasp"):
        # Allow the head to react immediately without whipping the arms up in two frames.
        r=curve(u,(.055,0),(.265,.98),(.42,.86),(.67,.75))
        l=curve(u,(.09,0),(.315,.98),(.46,.89),(.72,.78))
    drift=math.sin(2*math.pi*u)
    pulse=math.sin(4*math.pi*u)
    def c(*ks): return curve(u,*ks)
    p={"head.nod":h*nod,"head.tilt":h*tilt*.78,"torso.pitch":b*pitch,
       "larm.swing":l*left,"rarm.swing":r*right,"larm.raise":l*spread,
       "rarm.raise":r*spread,"torso.roll":b*(1.5+2*drift),
       "torso.twist":b*(3 if right>left else -2)}
    if kind=="double_take":
        p.update({"head.turn":c((.16,-26),(.33,10),(.51,-32),(.76,-17)),
                  "torso.twist":c((.25,-8),(.38,2),(.59,-12),(.78,-7)),
                  "head.tilt":h*(6+5*drift),"head.nod":-h*(6+6*pulse)})
    elif kind=="freeze":
        p.update({"torso.pitch":c((.13,-9),(.27,-4),(.73,-4)),
                  "head.turn":c((.12,-17),(.25,-13),(.75,-13)),
                  "head.nod":-7*h,"rarm.swing":r*24,"larm.raise":l*17})
    elif kind=="flinch":
        recoil=c((.17,1),(.34,.56),(.57,.38),(.77,.12))
        p.update({"torso.roll":9*recoil,"head.turn":21*recoil,"head.nod":13*recoil,
                  "rarm.swing":r*93,"larm.swing":l*62,"torso.pitch":-15*recoil})
    elif kind=="gasp":
        p.update({"larm.twist":l*35,"rarm.twist":r*41,"larm.swing":l*109,
                  "rarm.swing":r*132,"head.nod":-h*5,"torso.pitch":-b*5})
    elif kind in ("facepalm","wipe_tears","whisper","head_scratch","chin_touch","cover_face","hide"):
        # Hold the hand near the cheek. Rotation around the shoulder moves the rigid hand.
        swing,twist,down,lean={"facepalm":(136,55,7,4),"wipe_tears":(132,49,3,3),
            "whisper":(119,43,0,4),"head_scratch":(151,25,4,0),
            "chin_touch":(114,58,4,0),"cover_face":(133,36,8,4),"hide":(129,34,8,7)}[kind]
        hold=c((.075,-.025),(rise+.055,1),(.53,.97),(.73,.96))
        rub=math.sin(7*math.pi*u)*hold if kind in ("wipe_tears","head_scratch") else 0
        p.update({"rarm.swing":hold*swing+rub*6,"rarm.twist":hold*twist+rub*7,
                  "head.nod":h*down+2*rub,"torso.pitch":lean*b,"head.turn":h*(-9+4*drift),
                  "torso.roll":-b*4,"rarm.raise":-hold*3})
        if kind in ("cover_face","hide"):
            p.update({"larm.swing":l*135,"larm.twist":l*36,"head.tilt":h*8,
                      "torso.twist":b*(10+6*drift)})
        if kind=="whisper":
            p["torso.twist"]=b*(13+4*drift)
            p["head.turn"]=h*(12+6*drift)
            p["head.nod"]=h*(3+4*pulse)
            p["rarm.twist"]+=hold*4*pulse
        if kind=="chin_touch":
            p["head.nod"]=-h*4
            p["head.turn"]=h*13
    elif kind=="shrug":
        p.update({"larm.swing":l*45,"rarm.swing":r*56,"larm.raise":l*45,"rarm.raise":r*56,
                  "larm.twist":-l*15,"rarm.twist":-r*18,"head.tilt":h*15,"torso.roll":-b*4})
    elif kind=="eye_roll":
        p.update({"head.turn":c((.2,-9),(.51,14),(.79,6)),"head.nod":c((.18,3),(.42,-11),(.77,4)),
                  "head.tilt":8*h,"torso.pitch":-b*2,"torso.twist":-b*7})
    elif kind=="awkward_pause":
        p.update({"head.turn":c((.26,-14),(.48,-8),(.69,13),(.86,6)),
                  "torso.roll":b*6*drift,"head.nod":h*(3+6*drift),"rarm.swing":r*20})
    elif kind in ("back_away","pull_away"):
        # Two steps and a weight transfer, without sliding forward at release.
        distance=d.get("distance",0)
        fx,fy=actor.forward(t)
        step=.55*ease((u-.06)/.32)+.45*ease((u-.4)/.34)
        p.update({"root.x":-fx*distance*step,"root.y":-fy*distance*step,
                  "lleg.swing":-15*b*pulse,"rleg.swing":15*b*pulse,
                  "torso.pitch":-b*9,"head.nod":-h*3,"torso.roll":b*4*pulse,
                  "head.turn":h*(13 if kind=="pull_away" else -8)})
    elif kind=="peek":
        p.update({"head.turn":-h*21,"head.tilt":h*13,"torso.roll":b*11,
                  "head.nod":h*drift*5,"torso.twist":-8*b})
    elif kind=="stumble":
        step=c((.18,-.58),(.42,1),(.64,-.43),(.81,.18))
        p.update({"rleg.swing":step*24,"lleg.swing":-step*19,"torso.roll":step*13,
                  "torso.pitch":b*11+step*8,"head.nod":-7*b,"head.tilt":-step*10,
                  "larm.swing":l*78+step*30,"rarm.swing":r*18-step*46})
    elif kind=="slump":
        p.update({"torso.pitch":b*9,"head.nod":h*(5-3*drift),"torso.roll":b*5,
                  "head.turn":-h*12,"larm.swing":l*14,"rarm.swing":r*8,"root.squash":-.032*b})
    elif kind=="stomp":
        lift=c((.28,1),(.43,0),(.76,0))
        hit=c((.37,0),(.47,1),(.64,-.13),(.79,0))
        p.update({"rleg.swing":lift*42,"head.nod":-h*6+hit*6,"torso.pitch":-lift*4+hit*10,
                  "torso.roll":-lift*6,"root.squash":.025*lift-.075*hit,
                  "rarm.swing":-lift*30+hit*28,"larm.swing":lift*49-hit*15})
    elif kind=="fist_clench":
        p.update({"torso.twist":b*(6+math.sin(43*u)*1.2),"head.nod":h*3,
                  "rarm.swing":r*47,"larm.swing":l*34,"rarm.twist":r*32,"larm.twist":l*26})
    elif kind in ("lean_forward","lean_on_desk","write"):
        p["head.nod"]=h*(-7 if kind!="write" else 2)
        p["torso.pitch"]=b*(9 if kind=="write" else 14)
        p["head.turn"]=h*(-13 if kind=="write" else 8*drift)
        if kind=="write":
            p["rarm.twist"]=r*22
        if kind=="lean_on_desk":
            p["larm.swing"]=l*91
            p["rarm.swing"]=r*91
    elif kind in ("explain","interrupt","disagree","raise_hand"):
        p["head.nod"]=h*(nod+4*pulse)
        if kind=="explain":
            p.update({"rarm.swing":r*(76+19*pulse),"larm.swing":l*(45-17*pulse),
                      "torso.twist":b*9*drift,"head.turn":h*7*drift})
        if kind=="interrupt":
            p.update({"rarm.raise":-r*14,"torso.twist":b*11,"torso.pitch":b*5})
        if kind=="disagree":
            p["head.turn"]=c((.16,-21),(.37,24),(.57,-17),(.74,10))
            p["torso.twist"]=-p["head.turn"]*.22
        if kind=="raise_hand":
            p.update({"rarm.raise":-15*r,"rarm.swing":c((.09,-6),(.34,165),(.48,155),(.77,158)),
                      "torso.roll":-b*6,"head.tilt":h*8})
    elif kind in ("hand_over","grab_shoulder"):
        p.update({"head.nod":h*(2+5*drift),"torso.pitch":b*5,"rarm.swing":r*86,
                  "rarm.twist":r*13,"larm.swing":-l*8})
        if d.get("contact_side")=="left":
            for key in ("swing","twist","raise"):
                a1,a2="larm."+key,"rarm."+key
                p[a1],p[a2]=p.get(a2,0),p.get(a1,0)
    elif kind=="pacing":
        return {"head.turn":c((.24,7),(.38,29),(.58,-14),(.81,-26),(.92,4)),
                "head.nod":h*3+5*drift,"head.tilt":5*h*drift,"torso.twist":6*b*drift}
    elif kind=="fist_pump":
        p.update({"rarm.swing":c((.14,40),(.32,153),(.56,104),(.71,137)),
                  "rarm.raise":-r*13,"larm.swing":-l*18,"torso.roll":-b*6,
                  "torso.twist":b*11,"head.nod":-h*6})
    elif kind in ("excited_bounce","victory_dance"):
        # Parabolic flights with a crouch before takeoff and compression on landing.
        z,compress=0.,0.
        for start,end,height in ((.16,.49,.37),(.58,.88,.23)):
            phase=(u-start)/(end-start)
            if 0<phase<1: z=4*height*phase*(1-phase)
            compress+=math.exp(-((u-start+.043)/.039)**2)+math.exp(-((u-end-.024)/.036)**2)
        dance=kind=="victory_dance"
        p.update({"root.z":z,"root.squash":-.038*compress,"torso.roll":b*pulse*(9 if dance else 3),
                  "torso.twist":b*drift*(19 if dance else 6),"head.tilt":-h*pulse*8,
                  "larm.swing":l*(left-24*pulse),"rarm.swing":r*(right+18*pulse),
                  "larm.raise":-l*28,"rarm.raise":-r*34,"lleg.swing":z*42,"rleg.swing":-z*42})
    # Keep planted legs closer to vertical when the torso leans.
    if kind not in ("stumble","stomp","victory_dance","excited_bounce"):
        for side,sign in (("l",-1),("r",1)):
            k=side+"leg.swing"
            p[k]=p.get(k,0)+.76*p["torso.pitch"]
            p[side+"leg.raise"]=sign*.80*p["torso.roll"]
    return {key:amp*v for key,v in p.items()}
