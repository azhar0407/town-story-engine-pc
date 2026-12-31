"""Camera-aware performance diagnostics for staged and rendered V4 through V6 episodes."""
from collections import Counter, defaultdict
import math
from pathlib import Path

import anim
import expression
import shots


def heads(frame):
    cam = frame["cam"]
    for n,s in frame["actors"].items():
        if not s["vis"]:
            continue
        yaw = s["yaw"]
        c,sn = math.cos(yaw),math.sin(yaw)
        x,y,z = s["loc"]
        hx,hy,hz = anim.body_points(s["joints"])[1]
        scale=s.get("scale110",1)
        pos = (x+scale*(c*hx-sn*hy),y+scale*(sn*hx+c*hy),z+scale*hz*s["squash"])
        u,v,d = shots.project(cam,pos)
        if d<=.1 or not (0<u<1 and 0<v<1):
            continue
        r = abs(v-shots.project(cam,(*pos[:2],pos[2]+.52*scale))[1])
        direction = yaw+s["joints"]["Torso"][2]+s["joints"]["Head"][2]
        bearing = math.atan2(pos[0]-cam["pos"][0],cam["pos"][1]-pos[1])
        angle = math.degrees(math.acos(max(-1,min(1,math.cos(direction-bearing)))))
        yield n,(u,v,d,r,angle)


def readable(n,view):
    if n not in view:
        return False
    u,v,d,r,angle = view[n]
    if angle>60 or r<.025 or min(v,1-v)<r or min(u,1-u)<r*1.3:
        return False
    return not any(depth<d-.1 and abs(u-x)<radius*1.55 and abs(v-y)<radius
                   for x,y,depth,radius,_ in view.values())


class Review:
    def __init__(self):
        self.faces = defaultdict(Counter)
        self.bases = defaultdict(Counter)
        self.notes = []
        self.v7 = []
        self.v8 = []
        self.v9 = []
        self.v10 = []
        self.pixel_stats = None
        self.shots = 0
        self.seconds = 0
        self.composition = None
        self.repeats = 0
        self.motion = self.quality = None
        self.arm_samples, self.raised, self.noir_visible = Counter(), Counter(), set()

    def add(self,data,beat,folder=None):
        perf = data.get("performance",{})
        fps = data["fps"]
        lines = perf.get("lines",[])
        visible = Counter()
        total = Counter()
        previous = None
        still = 0
        face_regions = {}
        views = []
        pose = {}
        for j,f in enumerate(data["frames"]):
            view = dict(heads(f))
            if perf.get("v5"):
                views.append(view)
            t = f["t"]
            self.seconds += 1/fps
            if j==0 or f["cut"]!=previous["cut"]:
                self.shots += 1
                pose.clear()
                composition = tuple(sorted((n,round(u*3),round(r*12))
                                           for n,(u,v,d,r,angle) in view.items()))
                self.repeats = self.repeats+1 if self.composition==composition else 1
                self.composition = composition
                if self.repeats==4 and composition:
                    self.notes.append(f"beat {beat}: four similar camera compositions")
            for k,(start,end,n) in enumerate(lines):
                if start<=t<end:
                    total[k] += 1
                    visible[k] += readable(n,view)
                    if readable(n,view):
                        face_regions[j] = view[n]
            for n in perf.get("cast_v4",data["actors"]):
                if not readable(n,view):
                    pose.pop(n,None)
                    continue
                s = f["actors"][n]
                face = s.get("expression") or s.get("face") or "neutral"
                avatar = data["actors"][n]
                if avatar=="noir":
                    self.noir_visible.add(beat)
                self.arm_samples[avatar] += 1
                self.raised[avatar] += any(abs(x)>math.pi/6 for arm in ("Left Arm","Right Arm")
                                           for x in s["joints"][arm][:2])
                if n not in perf.get("allow_dominant",[]):
                    self.faces[avatar][face] += 1
                    self.bases[avatar][expression.ALIASES.get(face,face)] += 1
                joints = [v for values in s["joints"].values() for v in values]
                if n not in pose or max(abs(a-b) for a,b in zip(joints,pose[n][0]))>.10:
                    pose[n] = joints,t
                if t-pose[n][1]>=1.55:
                    still = max(still,t-pose[n][1])
            previous = f
        if perf.get("v5"):
            if self.motion is None:
                from motion_review import MotionReview
                self.motion = MotionReview()
            self.motion.inspect(data,beat,views,self.notes)
        if perf.get("v8"):
            import review_v8
            self.v8.append(review_v8.inspect(data,beat))
        if perf.get("v10"):
            cameras = perf["camera10"]
            self.v10.append(dict(beat=beat, cameras=cameras, repaired=sum(c["changed"] for c in cameras)))
            for c in cameras:
                for reason in c["remaining"]:
                    self.notes.append(f"beat {beat} at {c['at']}s: {c['on']} camera: {reason}")
        if perf.get("v9"):
            import review_v9
            self.v9.append(review_v9.inspect(data,beat))
        if perf.get("v7"):
            import review_v7
            if self.pixel_stats is None:
                self.pixel_stats = review_v7.Pixels()
            self.v7.append(review_v7.inspect(data, views, beat, self.notes))
        if perf.get("v6"):
            if self.quality is None:
                from review_v6 import Quality
                self.quality = Quality()
            self.quality.inspect(data,beat,views,self.notes,Path(folder) if folder is not None else None)
        for k,count in total.items():
            if visible[k]<.65*count:
                self.notes.append(f"beat {beat}: {lines[k][2]} face readable {visible[k]}/{count} speaking frames")
        if still:
            self.notes.append(f"beat {beat}: near-static pose for {still:.2f}s")
        if folder is not None:
            self.pixels(folder,beat,fps,len(data["frames"]),face_regions)

    def pixels(self,folder,beat,fps,count,regions):
        from PIL import Image, ImageChops, ImageStat
        files = sorted(Path(folder).glob("*.png"))
        if len(files)!=count:
            self.notes.append(f"beat {beat}: {len(files)}/{count} rendered frames")
        previous = None
        step = max(1,round(fps/5))
        frozen = flat = 0
        obscured = 0
        for j in range(0,len(files),step):
            path = files[j]
            with Image.open(path) as src:
                im = src.convert("L").resize((90,160))
                if j in regions:
                    u,v,_,r,_ = regions[j]
                    x,y = u*src.width,v*src.height
                    half = max(2,r*src.height*.7)
                    crop = src.crop((x-half,y-half,x+half,y+half)).convert("L")
                    obscured += ImageStat.Stat(crop).stddev[0]<8
            flat += ImageStat.Stat(im).stddev[0]<9
            if previous is not None:
                diff = ImageStat.Stat(ImageChops.difference(im,previous)).mean[0]
                frozen = frozen+step if diff<1.2 else 0
                if frozen>=1.4*fps and frozen-step<1.4*fps:
                    self.notes.append(f"beat {beat}: static picture near {path.name}")
            previous = im
        if flat:
            self.notes.append(f"beat {beat}: {flat} low-contrast samples")
        if obscured>=2:
            self.notes.append(f"beat {beat}: inspect {obscured} low-detail speaker face samples")

    def report(self):
        for avatar,counts in self.bases.items():
            total = sum(counts.values())
            for face,count in counts.items():
                if total>=24 and face!="neutral" and count>.35*total:
                    self.notes.append(f"{avatar}: {face} base {count/total:.1%} of readable faces, review dominance")
        if self.shots>=4 and self.seconds/self.shots>1.8:
            self.notes.append(f"slow camera cadence: {self.seconds/self.shots:.2f}s per shot")
        quality = self.quality.report(self.notes) if self.quality else None
        result = dict(shots=self.shots,seconds=round(self.seconds,2),expressions=dict(self.faces),
                      texture_bases=dict(self.bases),warnings=list(dict.fromkeys(self.notes)))
        if self.v8:
            result["v8"] = self.v8
        if self.v10:
            result["v10"] = self.v10
        if self.v9:
            result["v9"] = self.v9
        if self.v7:
            result["v7"] = self.v7
            import review_v7
            review_v7.regression(result, self.pixel_stats)
        if quality:
            result["v6"] = quality
        result["arm_percent"] = {n:round(100*self.raised[n]/total,2)
                                 for n,total in self.arm_samples.items()}
        result["noir_visible"] = sorted(self.noir_visible)
        if self.motion:
            result["v5"] = self.motion.report()
        return result


def rendered(clip,segments,production=False,expected=None,static_codes=None):
    import json
    import production_check as policy
    review = Review()
    cinematic_reports = []
    world_reports = []
    story_reports = []
    render_reports = []
    city_reports = []
    looks220 = []
    studio=None
    if production and not policy.historical(clip):
        from review110 import Review as Studio
        studio=Studio(clip)
    motion_reports, prior = [], {}
    pixel_notes = []
    issues = []
    if production:
        plan = json.loads((Path(clip)/"plan.json").read_bytes())
        if len(segments)!=len(plan["beats"]):
            raise ValueError("incomplete beat coverage")
    for i in range(len(segments)):
        folder = Path(clip)/"segs"/str(i)
        data = json.loads((folder/"bake.json").read_bytes())
        if expected is not None and len(data["frames"])!=expected[i]:
            raise ValueError(f"beat {i}: incomplete timeline")
        review.add(data,i,folder/"frames")
        cfg=data.get("performance",{}).get("cinematic",{})
        if production and not policy.historical(clip):
            from cinematic import FEATURES
            from video_defaults import CURRENT_ACTING
            if (cfg.get("acting_version") != CURRENT_ACTING
                    or set(cfg.get("features", [])) != set(FEATURES)
                    or cfg.get("review", {}).get("frames") != len(data["frames"])):
                raise ValueError(f"beat {i}: missing current cinematic bake, render a fresh preview")
            if data["performance"].get("world35",{}).get("versions") != list(range(26,36)):
                raise ValueError(f"beat {i}: missing World V35 bake, render a fresh preview")
            stage=data["performance"].get("story45",{})
            if stage.get("versions")!=list(range(36,46)) or stage.get("beat")!=i:
                raise ValueError(f"beat {i}: missing Story V45 bake, render a fresh preview")
            story_reports.append(stage)
            import render55
            stamp_file=folder/"render_stamp.json"
            stamp=json.loads(stamp_file.read_bytes()) if stamp_file.exists() else {}
            if (stamp.get("versions")!=render55.VERSIONS or not stamp.get("actual_samples")
                    or stamp.get("revision")!=render55.REVISION or not stamp.get("png_sha")):
                raise ValueError(f"beat {i}: missing Render V80 evidence, run preview")
            studio.add(i,data,folder/"frames")
            import city160
            city_reports.append(city160.audit(data,i))
            city160.inspect_pixels(data,folder/"frames",city_reports[-1])
            import visual220
            look=stamp.get("surface220")
            if not visual220.evidence(look,stamp.get("visual220",{}).get("budget")):
                raise ValueError(f"beat {i}: missing V220 evidence")
            looks220.append(dict(beat=i,**look))
            pixel_notes.extend(f"V220 b{i} {msg}" for msg in look.get("warnings",[]))
            pixel_notes.extend(f"V160 b{i} {msg}" for msg in city_reports[-1]["warnings"])
            import motion_review55
            metrics,prior=motion_review55.observe(data,i,prior,pixel_notes)
            motion_reports.append(metrics)
            render_reports.append(dict(beat=i,revision=stamp["revision"],samples=stamp["actual_samples"],
                quality=stamp.get("quality"),reference=stamp.get("reference")))
        world=data.get("performance",{}).get("world35")
        if world:
            world_reports.append(dict(beat=i,location=world.get("location"),weather=world.get("weather"),
                                      layout=world.get("layout"),cuts=[c["style"] for c in cfg.get("cuts",[])]))
        if "review" in cfg:
            cinematic_reports.append(dict(beat=i,**cfg["review"]))
            for code,count in cfg["review"]["counts"].items():
                t=cfg["review"]["first_seconds"][code]
                pixel_notes.append(f"V25 b{i} {code} at {t:.3f}s ({count} frames)")
        if production:
            issues.extend(policy.scan(folder/"frames",data,i,plan["beats"][i], pixel_notes, review.pixel_stats))
    result = review.report()
    if studio:
        result["v110"]=studio.finish()["beats"]
        result["v160"]=city_reports
        result["v220"]=looks220
        (Path(clip)/"city160.json").write_text(json.dumps(city_reports,indent=2),encoding="utf8")
        result["warnings"].extend(studio.notes)
    if render_reports:
        result["motion55"]=motion_reports
        result["v55"]=render_reports
    if story_reports:
        result["v45"]=story_reports
    if world_reports:
        result["v35"]=world_reports
    if cinematic_reports:
        result["v25"]=cinematic_reports
    if production:
        policy.metrics(result,plan)
        issues.extend(issue for row in result.get("v7", [])+result.get("v8", [])+result.get("v9", []) for issue in row["issues"])
        result["warnings"].extend(pixel_notes)
        for i,b in enumerate(plan["beats"]):
            if b.get("key_beat") and i not in result["noir_visible"]:
                issues.append((f"b{i}.noir","Noir unreadable throughout key beat"))
        result.update(source=policy.fingerprint(clip),checked_beats=len(segments),
                      finding_codes=sorted({code for code, _ in issues}),
                      production_errors=policy.enforce(plan,issues,partial=static_codes is None,
                                                       active_codes=static_codes or ()))
    (Path(clip)/"visual_review.json").write_text(json.dumps(result,indent=2),encoding="utf8")
    for warning in result["warnings"]:
        print("V10 REVIEW" if "v10" in result else "V9 REVIEW" if "v9" in result else "V8 REVIEW" if "v8" in result else "V7 REVIEW" if "v7" in result else "V6 REVIEW" if "v6" in result else "V5 REVIEW" if "v5" in result else "V4 REVIEW",warning)
    errors = result.get("v6",{}).get("errors",[])+result.get("production_errors",[])
    if errors:
        raise ValueError(("V10" if "v10" in result else "V9" if "v9" in result else "V6")+" export check: " + ", ".join(errors))
