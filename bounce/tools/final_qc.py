"""Decode the actual delivery file, including captions, grading and any later FX."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

import cv2
import numpy as np

B = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(B/name) for name in ("core","moves","camera")]
import production_check
from camera_v10 import eye_risk
from video_defaults import resolve
from review_v9 import landmarks
from visual_review import heads, readable
import shots


def parse_loudness(text):
    integrated = re.search(r"(?:I|Integrated):\s*(-?\d+(?:\.\d+)?) LUFS", text, re.IGNORECASE)
    peak = re.search(r"(?:True\s+)?Peak:\s*(-?\d+(?:\.\d+)?) dB(?:FS|TP)", text, re.IGNORECASE)
    integrated = float(integrated.group(1)) if integrated else None
    peak = float(peak.group(1)) if peak else None
    return ((None if integrated <= -69 else integrated) if integrated is not None else None, peak)


def overexposed(im):
    return bool(im.size and (im.min(axis=2) >= 250).mean() > .18)


def opening_motion(frames):
    if len(frames) < 2:
        return None
    return round(sum(cv2.absdiff(a,b).mean() for a,b in zip(frames,frames[1:])) / (len(frames)-1), 3)


def altered(im, original, x, y, r):
    top,left = max(0,y-r),max(0,x-r)
    a = im[top:y+r,left:x+r]
    b = original[top:y+r,left:x+r]
    if not a.size:
        return False
    delta = cv2.absdiff(a,b)
    return (delta.max(axis=2)>65).mean()>.39


def inspect(folder, video=None, resolution=(1080,1920)):
    folder = Path(folder)
    path = Path(video) if video else folder/"out.mp4"
    result = folder/"final_qc.json"
    # Never leave a successful report attached to a failed rerun.
    result.write_text(json.dumps(dict(video=str(path),status="incomplete")),encoding="utf8")
    plan = json.loads((folder/"plan.json").read_bytes())
    version = "V"+str(resolve(plan,folder).get("acting_version",9))
    with path.open("rb") as stream:
        h = hashlib.sha256()
        for block in iter(lambda:stream.read(1024*1024),b""):
            h.update(block)
    errors, warnings = [], []
    capture = cv2.VideoCapture(str(path))
    width,height = (int(capture.get(k)) for k in (cv2.CAP_PROP_FRAME_WIDTH,cv2.CAP_PROP_FRAME_HEIGHT))
    fps = capture.get(cv2.CAP_PROP_FPS)
    if (width,height)!=resolution:
        errors.append(f"wrong size {width}x{height}, expected {resolution}")
    meta = json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-of","json",str(path)]))
    audio = next((s for s in meta["streams"] if s["codec_type"]=="audio"),None)
    loudness_text = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128=peak=true:framelog=verbose",
                                    "-f", "null", "-"], capture_output=True, text=True, check=True).stderr
    integrated, peak = parse_loudness(loudness_text)
    silent = bool(re.search(r"I:\s*(?:-inf|-70(?:\.0+)?) LUFS", loudness_text))
    if silent:
        errors.append("silent audio track")
    if integrated is None and audio and not silent:
        warnings.append("could not measure integrated loudness")
    elif integrated is not None and abs(integrated + 14) > 1.0:
        warnings.append(f"integrated loudness {integrated:.1f} LUFS; target -14 LUFS")
    if peak is not None and peak > -1.0:
        warnings.append(f"true peak {peak:.1f} dBFS exceeds -1 dBFS")
    loudness_stats = {"integrated_lufs": integrated, "target_lufs": -14.0,
                      "true_peak_dbtp": peak, "target_true_peak_dbtp": -1.0}
    count = expected = 0
    opening_frames = []
    first_screen = {}
    from screen220 import Monitor
    monitor=Monitor()
    previous = None
    older = None
    metrics55 = dict(duplicate_frames=0, dark_frames=0, color_flashes=0, soft_faces=0,
                     block_artifacts=0, ghost_candidates=0)
    def diagnostic(label, issue, message, limit=3):
        if issue:
            metrics55[label] += 1
            flag(("v55",label),message,limit,True)
    still = 0
    active = {}
    def flag(key,problem,threshold=3,warning=False):
        last,run = active.get(key,(-1,0))
        run = run+1 if last==count-1 else 1
        active[key] = count,run
        if run==threshold:
            (warnings if warning else errors).append(f"frame {count-run+1}: {problem}")
    try:
        for i,_ in enumerate(plan["beats"]):
            segment = folder/"segs"/str(i)
            data = json.loads((segment/"bake.json").read_bytes())
            perf = data["performance"]
            expected += len(data["frames"])
            if abs(data["fps"]-fps)>.025:
                errors.append(f"beat {i}: wrong fps {fps}")
            older=previous=None
            for j,f in enumerate(data["frames"],1):
                ok,im = capture.read()
                if not ok:
                    break
                count += 1
                tiny = cv2.resize(im,(144,256),interpolation=cv2.INTER_AREA)
                if cv2.cvtColor(tiny[:180],cv2.COLOR_BGR2GRAY).std()<2:
                    flag("blank","near-uniform decoded picture",1)
                if count / fps <= 3.0:
                    opening_frames.append(tiny)
                # Flag sustained near-white clipping in visible face regions, not bright backgrounds.
                for n, (u, v, _, radius, _) in heads(f):
                    x, y = round(u * width), round(v * height)
                    r = max(3, round(radius * height * .75))
                    patch = im[max(0, y-r):min(height, y+r), max(0, x-r):min(width, x+r)]
                    if overexposed(patch):
                        flag(("white_clip", n), f"inspect overexposure on {n}", 5, True)
                    else:
                        active.pop(("white_clip", n), None)
                if previous is not None and cv2.absdiff(tiny,previous).mean()<.33:
                    still += 1
                    if still==round(fps*1.25):
                        warnings.append(f"frame {count-still}: check for frozen image")
                else:
                    still = 0
                diagnostic("duplicate_frames",previous is not None and np.array_equal(previous,tiny),
                           "duplicate frames, verify intended hold",max(4,round(fps*.6)))
                diagnostic("dark_frames",float(tiny.max())<10,"near-black output",2)
                # A one-frame excursion bounded by nearly identical neighbours can be a
                # deliberate flash. Flag for review, do not erase it or auto-rewrite timing.
                if older is not None:
                    excursion=cv2.absdiff(older,tiny).mean()<6 and cv2.absdiff(previous,tiny).mean()>24
                    diagnostic("color_flashes",excursion,"review flash or flicker one frame earlier",1)
                    ghost=(cv2.absdiff(older,tiny).mean()>25 and
                           cv2.absdiff(cv2.addWeighted(older,.5,tiny,.5,0),previous).mean()<3)
                    diagnostic("ghost_candidates",ghost,"review temporal blending",2)
                # Sample across codec block boundaries on the actual decoded frame.
                plane=im[::8,:,1].astype(np.float32)
                diffs=np.abs(np.diff(plane,axis=1))
                if diffs.shape[1]>=16:
                    diagnostic("block_artifacts",diffs[:,15::16].mean()>4*diffs.mean()+6,
                               "inspect compression blocks")
                older,previous=previous,tiny
                view = dict(heads(f))
                faces = {n:p for n,p in view.items() if n in perf.get("cast_v4",data["actors"]) and readable(n,view)}
                monitor.observe(tiny,i,f,count,faces.get("hero"))
                if i==0 and j==1:
                    first_screen=dict(hero_readable=('hero' in faces if 'hero' in data['actors'] else None),
                                      expected=plan['beats'][0].get('opening_form190'),
                                      form=f.get('actors',{}).get('hero',{}).get('form110'))
                soft=False
                for u,v,_,radius,_ in faces.values():
                    x,y,r=round(u*width),round(v*height),round(radius*height*.65)
                    crop=im[max(y-r,0):y+r,max(x-r,0):x+r]
                    if r>=16 and crop.size:
                        soft |= bool(cv2.Laplacian(cv2.cvtColor(crop,cv2.COLOR_BGR2GRAY),cv2.CV_32F).var()<4)
                diagnostic("soft_faces",soft,"inspect focus and face texture",6)
                problem = production_check.blocked(tiny,list(faces.values()))
                if problem:
                    flag("blocked",problem)
                targets = []
                for n,p in faces.items():
                    if eye_risk(im,f,n,p,perf.get("v10")):
                        flag(("eyes",n),f"inspect {n} eyes",5,True)
                    targets.append((n,p[0],p[1],max(4,round(p[3]*170))))
                for e in perf.get("actions9",[]):
                    if e["start"]<=f["t"]<=e["end"]:
                        for k,p in enumerate(landmarks(f,e)[2:]):
                            u,v,d = shots.project(f["cam"],p)
                            if d>0 and 0<u<1 and 0<v<1:
                                targets.append((f"{e['kind']} {k}",u,v,6))
                if targets:
                    raw = cv2.imread(str(segment/"frames"/f"{j:04d}.png"),cv2.IMREAD_REDUCED_COLOR_4)
                    if raw is None:
                        raise ValueError(f"missing clean reference beat {i} frame {j}")
                    ref = cv2.resize(raw,(144,256),interpolation=cv2.INTER_AREA)
                    for name,u,v,r in targets:
                        if altered(tiny,ref,round(144*u),round(256*v),r):
                            flag(("overlay",name),f"possible overlay obscures {name}")
        if capture.read()[0]:
            errors.append("extra frames after last beat")
    finally:
        capture.release()
    if count!=expected or not count:
        errors.append(f"decoded {count} of {expected} expected frames")
    motion = opening_motion(opening_frames)
    if motion is not None and motion < 1.0:
        warnings.append(f"opening motion {motion:.3f}/255 is low; review first 3 seconds for a weak hook")
    if not audio or not fps or abs(float(audio.get("duration",0))-count/fps)>.20:
        errors.append("missing audio or audio/video length mismatch")
    from screen190 import check
    screen=check(path,opening_frames,previous,fps,first_screen)
    warnings.extend(screen['review'])
    metrics220=monitor.finish(fps)
    warnings.extend(metrics220["review"])
    report = dict(v220=metrics220,v190=screen,v54=metrics55,video=str(path),sha256=h.hexdigest(),frames=count,expected=expected,fps=fps,
                  width=width,height=height,loudness=loudness_stats,opening_motion_3s=motion,
                  errors=errors,warnings=warnings,
                  status="failed" if errors else "review" if warnings else "passed")
    result.write_text(json.dumps(report,indent=2),encoding="utf8")
    print(version,"FINAL QC",count,"frames",report["status"],result)
    for warning in warnings:
        print(version,"REVIEW",warning)
    if errors:
        raise ValueError(version+" FINAL QC: "+", ".join(errors))
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clip")
    parser.add_argument("--video",help="inspect an external post-FX delivery file")
    args = parser.parse_args()
    inspect(args.clip,args.video)
