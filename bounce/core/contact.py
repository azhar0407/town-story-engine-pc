"""Solve short R6 contact windows after springs, before writing the Blender bake."""
import math
import numpy as np
from scipy.optimize import least_squares
import anim

def point(st,side,euler=None,depth=1.62):
    part="Right Arm" if side==1 else "Left Arm"
    pivot=np.array([side,0,.5])
    local=pivot if euler is None else pivot+np.array(anim.joint_matrix(part,euler))@[.5*side,0,-depth]
    body=np.array(anim.euler_matrix(st["joints"]["Torso"]))@local+[0,0,3]
    q=st["squash"]
    return np.array(st["loc"])+np.array(anim._rz(st["yaw"]))@(body*[q**-.5,q**-.5,q])

def reach(st,side,target,weight,*,max_nfev=22,stiffness=.045,x_scale=1.0):
    part="Right Arm" if side==1 else "Left Arm"
    old=np.array(st["joints"][part])
    def residual(e):
        return np.r_[point(st,side,e)-target,stiffness*(e-old)]
    result=least_squares(residual,old,max_nfev=max_nfev,x_scale=x_scale)
    e=old+weight*(result.x-old)
    st["joints"][part]=e.round(5).tolist()
    return point(st,side,e)

def smooth(x):
    u=min(1,max(0,x))
    return u*u*(3-2*u)

def solve(fr,events,polish=False):
    for ev in events:
        t=fr["t"]
        u=(t-ev["start"])/ev["length"]
        ready=polish and ev["kind"]=="write" and ev.get("ready")
        if ready:
            u=max(0,min(1,u))
        if u<0:
            continue
        w=smooth(u/.28)*smooth((1-u)/.23)
        actor=fr["actors"][ev["actor"]]
        kind=ev["kind"]
        if kind in ("write","lean_on_desk"):
            if u>1:
                continue
            x,y,z=ev["desk"]
            if kind=="write":
                tip=np.array([x+.69*(u-.5),y+.103*math.sin(42*u),z])
                if polish:
                    f=smooth((u-.23)/.53)
                    tip=np.array([x+.94*(f-.5),y+.072*math.sin(10*math.pi*f)+.04*math.sin(23*f),z])
                    if .23<=u<=.76:
                        fr.setdefault("ink",{})[ev["id"]]=tip.tolist()
                if ready:
                    tip[2]+=.19*(1-smooth(u/.23)*smooth((1-u)/.24))
                    w=1.
                palm=reach(actor,1,tip+[-.22,-.23,.61],w)
                pos=(1-w)*(palm+[.2,.23,-.61])+w*tip
                pos[2]=max(z,pos[2])
                if polish:
                    pos[2]+=.17*(1-w)
                    fr.setdefault("prop_tilt",{})[ev["id"]]=.09*math.sin(26*u)*w
                fr.setdefault("contact_props",{})[ev["id"]]=pos.tolist()
            else:
                for side in (-1,1):
                    contact=w
                    if polish:
                        delay=.045*side
                        contact=smooth((u-delay)/.31)*smooth((1-u+delay)/.25)
                    reach(actor,side,np.array([x+side*1.35,y,z+.5]),contact)
            continue
        other=fr["actors"][ev["other"]]
        if kind=="grab_shoulder":
            if w:
                target=point(other,1)
                if polish:
                    target=target+np.array([0,.05,.26+.08*math.sin(8*u)])
                reach(actor,-1,target+[0,.16,.08],w)
            continue
        # The same phone follows both palms, with a smooth change of ownership.
        a,b=point(actor,-1),point(other,1)
        axis=b-a
        axis/=max(.01,np.linalg.norm(axis))
        center=(a+b)/2+np.array([0,.40,-.15])
        a_weight=b_weight=w
        if polish:
            a_weight=smooth(u/.34)*smooth((.85-u)/.27)
            b_weight=smooth((u-.14)/.27)*smooth((1-u)/.34)
            center[2]+=.15*math.sin(math.pi*min(1,u))
            fr.setdefault("prop_tilt",{})[ev["id"]]=.12*(smooth(u/.4)-smooth((u-.5)/.4))
        send=reach(actor,-1,center-.52*axis,a_weight)
        take=reach(other,1,center+.52*axis,b_weight)
        k=smooth((u-.40)/.2)
        offset=np.array([0,.35,.09])
        pos=(send+.36*axis+offset)*(1-k)+(take-.36*axis+offset)*k
        fr.setdefault("contact_props",{})[ev["id"]]=pos.tolist()
