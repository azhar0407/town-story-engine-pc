"""Render a segmented story clip end to end.

    python bounce/tools/story_render.py <clip_dir> [--res 540x960] [--samples 1] [--quality preview|final]
                                        [--segs 0,3,5] [--only-post] [--force] [--music-mood playful|tense|triumphant]
                                        [--no-caption-highlight]

Segment resume (upgrade 2a): a segment whose segs/<i>/frames already holds the complete
expected frame count (and bake.json) is skipped, so a failed/interrupted render only
re-renders what is missing. A render_stamp.json written after each successful segment
records res/samples/quality/dof/anim_style (env TOWN_ANIM_STYLE overrides plan
"anim_style", default expressive for new clips - so legacy vs natural never reuse each other's frames);
if the stamp disagrees with this run the segment is
re-rendered. Segments rendered before stamps existed are trusted when complete.
--force re-renders everything. NOTE: editing plan.json/staging does NOT invalidate
complete frames by itself - use --force after restaging a beat.
Studio defaults to white captions. Set caption_highlight true to colour keywords. --no-caption-highlight
(or "caption_highlight": false in plan.json) turns that off.
Music mood (upgrade 4c): --music-mood, or "music_mood" in plan.json; default playful
(the original synth bed). Ignored when the clip has its own audio/music.* file.

<clip_dir>/story.py defines SEGMENTS and build(index); timings.json holds word times; audio/vo.wav the voice.
Steps: each segment -> run.py (frames in <clip>/segs/<i>/frames) -> joined into <clip>/frames (absolute numbering)
-> word captions (1-2 words, just below the middle) -> sfx.json from the segments' "sfx" effects + impacts
-> audio mix (audio_tools/mix.py) -> <clip>/out.mp4.
"""
import argparse
import glob
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
import render55 as R
import universal80 as U
import io80
import dispatch55 as D
import visual220

HERE = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(HERE)
ROOT = os.path.dirname(B)
sys.path[:0] = [HERE] + [os.path.join(B, name) for name in ("core", "moves", "camera")]
import post  # noqa: E402
from segment_cache import fingerprint as segment_fingerprint  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("clip")
ap.add_argument("--res", default="540x960")
ap.add_argument("--samples", type=int)
ap.add_argument("--mode", choices=["auto","quick","adaptive"],default="auto")
ap.add_argument("--adaptive", action="store_true")
ap.add_argument("--budget-seconds",type=float)
ap.add_argument("--quality", choices=["preview","final"])
ap.add_argument("--segs", default=None)
ap.add_argument("--only-post", action="store_true")
ap.add_argument("--ambience", action="store_true", help="add per-set ambience beds (off by default: user 2026-11-18)")
ap.add_argument("--jobs", type=int, default=6, help="segments rendered at the same time")
ap.add_argument("--dof", type=float, default=0, help="0 auto, <0 off (much faster on CPU-only machines)")
ap.add_argument("--grade", default="vivid", help="colour grade preset from grade.py, or none")
ap.add_argument("--music-db", default="21", help="music bed level under the voice, dB")
ap.add_argument("--force", action="store_true", help="re-render segments even if their frames are complete")
ap.add_argument("--music-mood", default=None, choices=["playful", "tense", "triumphant"],
                help="synth music bed mood (default: plan.json music_mood, else playful)")
ap.add_argument("--no-caption-highlight", action="store_true", help="plain white captions, no keyword colour")
args = ap.parse_args()
clip = os.path.abspath(args.clip)
_plan = {}
_pp = os.path.join(clip, "plan.json")
if os.path.exists(_pp):
    try:
        _plan = json.loads(Path(_pp).read_bytes())
    except Exception:
        _plan = {}
MUSIC_MOOD = args.music_mood or _plan.get("music_mood") or "playful"
from video_defaults import production_plan,style,dialogue_file,historical
try:
    _plan=production_plan(_plan,clip)
except ValueError as exc:
    sys.exit(str(exc))
ANIM_STYLE=style(_plan)
import production_check as policy
production = not policy.legacy(clip)
managed=production and not historical(clip)
folder55=Path(clip)
history55=folder55.parent/"production_history"
if managed:
    render_lock=R.exclusive(folder55/".render55.lock")
if not managed:
    args.samples=6 if args.samples is None else (args.samples or 8)
import output110
delivery_fps, delivery_res = output110.output(_plan) if managed else (24,"1080x1920")
final_export = args.quality=="final" or args.only_post or args.res in ("1080x1920","1440x2560")
if managed:
    from validation55 import Audit
    audit55=Audit(folder55,"post" if args.only_post else "final" if final_export else "preview",policy.fingerprint(clip))
if production:
    if not _plan.get("beats"):
        sys.exit("Production requires plan.json with beats")
    static_codes=set()
    problems = policy.audit(clip,_plan,final_export,static_codes=static_codes)
    for problem in problems:
        print("PRODUCTION",problem)
    if managed:
        audit55.mark("preflight",dict(errors=problems,codes=sorted(static_codes)))
        check55=R.read(folder55/"check55.json",{})
        if (check55.get("problems")!=0 or check55.get("revision")!=R.REVISION
                or check55.get("source")!=policy.fingerprint(clip)):
            audit55.finish("blocked",reason="Missing, failed or stale check55.json")
            sys.exit("Run make_video.py check for this plan and fix all problems before rendering.")
    if problems and (managed or final_export):
        if managed:
            audit55.finish("blocked",reason="Production checks failed")
        sys.exit("Correct production problems before rendering.")
if managed:
    if args.segs:
        requested=[int(x) for x in args.segs.split(",")]
        if len(set(requested))!=len(requested) or any(x<0 or x>=len(_plan["beats"]) for x in requested):
            sys.exit("Expected distinct valid segment indices")
    stage55="final" if final_export else "preview"
    if args.res!=(delivery_res if final_export else "540x960"):
        sys.exit("Resolution mismatch with the production plan")
    if args.only_post:
        # Reassemble the published segments without running a benchmark.
        args.quality=R.read(folder55/"segs/0/render_stamp.json",{}).get("quality")
        if args.quality not in ("preview","final"):
            sys.exit("Missing render stamp. Run final before post.")
    mode="adaptive" if args.adaptive or args.budget_seconds is not None or (not args.only_post and (args.quality=="final" or (args.samples or 1)>1)) else args.mode
    if args.only_post:
        mode=R.read(folder55/"segs/0/render_stamp.json",{}).get("mode","adaptive")
    if args.samples is None:
        args.samples=(6 if final_export else 0) if mode=="adaptive" else 1
    if args.samples<0 or args.jobs<1:
        sys.exit("Invalid render parameters")
    if mode=="adaptive" and final_export and args.samples<6:
        sys.exit("Adaptive final requires at least 6 samples")
    if args.only_post or mode=="quick":
        cfg55=R.quick_profile(history55,args.jobs)
    elif mode=="auto":
        cfg55=U.profile(history55,args.jobs)
    else:
        cfg55=R.prepare(history55)
        cfg55["jobs"]=min(cfg55["jobs"],args.jobs)
        if args.budget_seconds is not None:
            cfg55["budget_seconds"]=R.A.budget(args.budget_seconds)
    if not args.only_post:
        R.atomic(folder55/"run55.json",dict(quality=stage55,mode=mode,adaptive=mode=="adaptive",
            render_quality=cfg55.get("render_quality","final") if final_export else "preview",
            samples=args.samples,dof=args.dof,jobs=cfg55["jobs"],requested_jobs=args.jobs,budget=cfg55["budget_seconds"],
            music_mood=args.music_mood,no_caption_highlight=args.no_caption_highlight))
# Expressive clips depend on dialogue samples and inherited faces from prior beats.
PERF_STAMP = {"fingerprint_version": 1} if ANIM_STYLE == "expressive" else {}
PERF_INPUTS = {os.path.join(clip,"story.py"),os.path.join(B,"run.py")}
if ANIM_STYLE == "expressive":
    PERF_INPUTS.add(os.path.join(clip,"timings.json"))
    if _plan.get("auto_lip_sync"):
        PERF_INPUTS.add(str(dialogue_file(clip)))
    for beat in _plan.get("beats",[]):
        for action in beat.get("do",[]):
            if action["do"]=="speak":
                PERF_INPUTS.add(os.path.join(clip,action["audio"]) if "audio" in action else str(dialogue_file(clip)))
    if _plan.get("acting_version") in (7,8,9,10,11):
        PERF_INPUTS.add(os.path.join(B, "tools", "acting_v7.py"))
    if _plan.get("acting_version") in (8,9,10,11):
        for module in ("tools/acting_v8.py","tools/camera_v8.py","tools/review_v8.py",
                       "../audio_tools/delivery_v8.py","render/blender_render.py"):
            PERF_INPUTS.add(os.path.join(B,module))
    if _plan.get("acting_version") in (9,10,11):
        for module in ("tools/acting_v9.py","tools/camera_v9.py","tools/action_v9.py",
                       "tools/review_v9.py","tools/plan_story.py","core/performance.py",
                       "core/contact.py","render/shadow_v9.py","tools/final_qc.py"):
            PERF_INPUTS.add(os.path.join(B,module))
    if _plan.get("acting_version") in (10,11):
        for module in ("tools/camera_v10.py","tools/shot_check.py","tools/acting_director.py",
                       "camera/shots.py","core/propinfo.py","tools/visual_review.py"):
            PERF_INPUTS.add(os.path.join(B,module))
import cinematic
import studio_cine
studio="qc" in cinematic.features(_plan)
if cinematic.enabled(_plan):
    PERF_INPUTS.update(map(str, cinematic.dependencies()))
# ponytail: stage-specific render code belongs here; add a path when a new engine input is introduced.
CAPTION_HIGHLIGHT = (not args.no_caption_highlight) and bool(_plan.get("caption_highlight", not managed))


spec = importlib.util.spec_from_file_location("story", os.path.join(clip, "story.py"))
story = importlib.util.module_from_spec(spec)
spec.loader.exec_module(story)
FPS = story.FPS
if managed and FPS!=delivery_fps:
    sys.exit("Production FPS mismatch")
world_report = getattr(story.build,"world_report",None)
if production and not historical(clip):
    import world35
    from pathlib import Path
    import story45
    if not getattr(story.build,"story_report",None):
        sys.exit("Production requires Story V45. Use the current plan_story loader.")
    story_report=story45.publish(clip,_plan)
    PERF_INPUTS.add(os.path.join(clip,"story_snapshot.json"))
    if not world_report:
        sys.exit("Production requires World V35. Use the current plan_story loader.")
    PERF_INPUTS.add(os.path.join(clip,"world_snapshot.json"))
    world35.atomic(Path(clip)/"world_report.json",world_report)
    if managed:
        R.atomic(folder55/"direction110.json",story.build.studio_report)
    print("WORLD V35",world_report["novelty_percent"],flush=True)
    for note in world_report["review"]:
        print("WORLD REVIEW",note,flush=True)
if not args.only_post:
    issues = getattr(story.build, "direction_issues", [])
    for issue in issues:
        print("DIRECTION", issue, flush=True)
    if issues and (args.quality == "final" or production and final_export):
        sys.exit("Correct staging before final export.")
segs = list(range(len(story.SEGMENTS))) if not args.segs else [int(s) for s in args.segs.split(",")]

# ------------------------------------------------------------------ 1. render segments
if managed:
    counts55=[b-a for _,t,u,*_ in story.SEGMENTS for a,b in [story.frames_of(t,u)]]
    staged55=dict(_plan,beats=[dict(beat,set=segment[3]) for beat,segment in zip(_plan["beats"],story.SEGMENTS)])
    assets55=R.assets()
    source55=audit55.report["source"]
    if source55!=policy.fingerprint(clip):
        sys.exit("Production inputs changed. Run check again.")
    io80.reclaim(folder55)
    disk=io80.storage(folder55,sum(counts55),final_export,args.res)
    audit55.mark("storage",disk)
    if disk["warning"]: print("REVIEW Disk estimate exceeds available space. Monitor free space.")
    if not args.only_post:
        import atexit
        def interrupted55():
            current=R.read(folder55/"monitor55.json",{})
            if current.get("pid")==os.getpid() and current.get("status")!="completed":
                R.atomic(folder55/"monitor55.json",dict(current,status="interrupted",updated=time.time()))
                R.failure(history55,folder55,cfg55,current)
        atexit.register(interrupted55)
        R.atomic(folder55/"monitor55.json",dict(pid=os.getpid(),status="starting",updated=time.time()))
    skipped=[]
    limit220=None
    while True:
        if not args.only_post:
            args.quality=cfg55.get("render_quality","final") if final_export else "preview"
        reference=final_export and mode=="adaptive"
        if not final_export:
            cfg55["textures"]=R.texture_cache(history55)
        audit55.mark("hardware",dict(mode=mode,profile="POST" if args.only_post else cfg55["profile"],
                       renderer=cfg55["device"]["renderer"],quality=args.quality,jobs=cfg55["jobs"],
                       warnings=cfg55.get("warnings",[]),fallback=skipped))
        records=[r for r in R.history(history55,cfg55["key"]) if r.get("episode")!=folder55.name]
        plan55=R.estimate(staged55,counts55,cfg55,records,stage55,args.samples)
        level=limit220 or visual220.budget(cfg55)
        lighting=visual220.identity(level)
        if args.only_post:
            lighting=R.read(folder55/"segs/0/render_stamp.json",{}).get("visual220",{})
            if lighting.get("version")!=220 or lighting.get("budget") not in visual220.BUDGETS:
                sys.exit("Missing V220 evidence. Run final before post.")
        audit55.mark("visual220",lighting)
        stamps55=[dict(visual220=lighting,revision=R.REVISION,assets=assets55,res=args.res,mode=mode,reference_required=reference,
            samples=plan55["segments"][i]["planned_samples"],quality=args.quality,dof=args.dof,fps=FPS,
            anim_style=ANIM_STYLE,versions=R.VERSIONS,device=cfg55["device"],
            segment_fingerprint=segment_fingerprint(_plan,story.SEGMENTS,i,PERF_INPUTS))
            for i in range(len(counts55))]
        if args.only_post: break
        if plan55["over_budget"]: print("V62 REVIEW Budget too short at required quality.")
        audit55.mark("sampling65",plan55)
        R.atomic(folder55/"estimate55.json",plan55)
        print(cfg55["profile"],stage55,args.res,"quality",args.quality,"jobs",cfg55["jobs"],
              "estimated seconds",plan55["estimated_seconds"] or "unknown","disk MiB",disk["estimate_mib"],flush=True)
        try:
            run55=D.dispatch(folder55,cfg55,plan55,segs,stamps55,args.force)
            studio_cine.board(clip,len(story.SEGMENTS))
            break
        except U.RendererFailure as exc:
            if level!="quick" and not args.segs:
                limit220="quick"
                audit55.mark("visual_retry",str(exc)[-400:])
                print("V218 retrying the full stage with lightweight effects.",flush=True)
                continue
            if mode!="auto" or args.segs: raise
            skipped.append(cfg55["route"])
            audit55.mark("renderer_retry",str(exc)[-400:])
            R.failure(history55,folder55,cfg55,R.read(folder55/"monitor55.json",{}))
            cfg55=U.profile(history55,args.jobs,skip=skipped)
            R.atomic(folder55/"run55.json",dict(R.read(folder55/"run55.json"),jobs=cfg55["jobs"],
                render_quality=cfg55["render_quality"] if final_export else "preview"))
            print("REVIEW Switching renderer. Incompatible segments will be redrawn.",flush=True)
    if source55!=policy.fingerprint(clip) or assets55!=R.assets():
        sys.exit("Production inputs changed while rendering. Check the plan and resume.")
    if args.only_post:
        first=R.read(folder55/"segs/0/render_stamp.json",{})
        for stamp in stamps55:
            stamp.update(device=first.get("device"),dof=first.get("dof"))
    for i,stamp in enumerate(stamps55):
        path=folder55/"segs"/str(i)
        prior=R.read(path/"render_stamp.json",{})
        required=set(stamp)-({"samples"} if args.only_post else set())
        if (any(stamp[k]!=prior.get(k) for k in required)
            or (mode=="quick" and prior.get("actual_samples")!=1)
            or (mode=="auto" and prior.get("actual_samples",0)<1)
            or (mode=="auto" and prior.get("actual_samples")!=prior.get("samples"))
            or (reference and prior.get("actual_samples",0)<6)
            or not D.verified(path,counts55[i],prior,reference)):
            sys.exit(f"V55 invalid segment {i}. Run a complete render before assembly.")
    visual_rows=[dict(beat=i,**R.read(folder55/"segs"/str(i)/"render_stamp.json")["surface220"])
                 for i in range(len(counts55))]
    R.atomic(folder55/"visual220.json",dict(source=source55,stage=stage55,beats=visual_rows))
    audit55.mark("segments_verified",len(counts55))
    audit55.mark("actual_samples",[R.read(folder55/"segs"/str(i)/"render_stamp.json")["actual_samples"]
                                    for i in range(len(counts55))])
elif not args.only_post:
    from concurrent.futures import ThreadPoolExecutor

    def seg_complete(i):
        """(complete, note): frames on disk match the expected count and the render stamp."""
        out = os.path.join(clip, "segs", str(i))
        f0, f1 = story.frames_of(story.SEGMENTS[i][1], story.SEGMENTS[i][2])
        want = f1 - f0
        frames = [f for f in glob.glob(os.path.join(out, "frames", "*.png")) if os.path.getsize(f) > 0]
        if len(frames) != want or not os.path.exists(os.path.join(out, "bake.json")):
            return False, "%d/%d frames" % (len(frames), want)
        stamp_p = os.path.join(out, "render_stamp.json")
        if os.path.exists(stamp_p):
            try:
                st = json.load(open(stamp_p))
            except Exception:
                st = {}
            now = dict(res=args.res, samples=args.samples, quality=args.quality, dof=args.dof,
                       anim_style=ANIM_STYLE, segment_fingerprint=segment_fingerprint(
                           _plan, story.SEGMENTS, i, PERF_INPUTS))
            if any(st.get(k) != v for k, v in now.items()):
                return False, "settings changed (%s)" % ", ".join(
                    "%s %s->%s" % (k, st.get(k), v) for k, v in now.items() if st.get(k) != v)
            if studio and not studio_cine.complete(os.path.join(out,"frames"),want,args.res):
                return False,"incomplete or damaged frame"
            return True, "cached, stamp ok"
        if ANIM_STYLE == "expressive":
            return False, "missing segment fingerprint"
        return True, "cached, no stamp (pre-upgrade render)"

    def render_seg(i):
        out = os.path.join(clip, "segs", str(i))
        if not args.force:
            done, note = seg_complete(i)
            if done:
                print("segment %d %s skipped (%s)" % (i, story.SEGMENTS[i][0], note), flush=True)
                return True
        cmd = [sys.executable, os.path.join(B, "run.py"), os.path.join(clip, "story.py"), "--fps", str(FPS),
               "--res", args.res, "--samples", str(args.samples), "--dof", str(args.dof), "--sheet-only", "--out", out]
        if args.quality:
            cmd += ["--quality", args.quality]
        env = dict(os.environ, SEG=str(i))
        stamp = os.path.join(out,"render_stamp.json")
        if os.path.isfile(stamp):
            os.remove(stamp)
        if studio:
            r = studio_cine.run(cmd,env,out)
        else:
            r = subprocess.run(cmd, env=env, capture_output=True, text=True)
        ok = r.returncode==0 and "done ->" in r.stdout
        if ok and studio:
            a,b = story.frames_of(*story.SEGMENTS[i][1:3])
            ok = studio_cine.complete(os.path.join(out,"frames"),b-a,args.res)
        if ok:
            studio_cine.atomic(stamp,dict(res=args.res,samples=args.samples,quality=args.quality,
                               dof=args.dof,anim_style=ANIM_STYLE,segment_fingerprint=segment_fingerprint(
                               _plan,story.SEGMENTS,i,PERF_INPUTS)))
        print("segment %d %s %s" % (i, story.SEGMENTS[i][0], "ok" if ok else "FAILED"), flush=True)
        if not ok:
            print(r.stdout[-2000:], r.stderr[-2000:], flush=True)
        return ok

    with ThreadPoolExecutor(max(1, args.jobs)) as ex:
        results = list(ex.map(render_seg, segs))
    if studio:
        studio_cine.board(clip,len(story.SEGMENTS))
    if not all(results):
        sys.exit(1)

# Post and partial renders must never assemble stale segments from a different engine or plan.
if not historical(clip) and (args.only_post or args.segs):
    for i in range(len(story.SEGMENTS)):
        if not args.only_post and i in segs:
            continue
        try:
            with open(os.path.join(clip,"segs",str(i),"render_stamp.json"),encoding="utf8") as src:
                stamp=json.load(src)
        except (OSError,ValueError):
            stamp={}
        if stamp.get("segment_fingerprint") != segment_fingerprint(_plan,story.SEGMENTS,i,PERF_INPUTS):
            sys.exit(f"PRODUCTION stale or missing segment {i}. Run a complete render before assembly.")

if production or (_plan.get("acting_version") in (4,5,6,7,8,9,10) and ANIM_STYLE=="expressive" and _plan.get("direction")=="crush_jumps"):
    from visual_review import rendered
    rendered(clip,story.SEGMENTS,production=production,static_codes=static_codes if production else None,
             expected=[b-a for _,start,end,*_ in story.SEGMENTS
                       for a,b in [story.frames_of(start,end)]] if production else None)

# ------------------------------------------------------------------ 2. join frames
fdir = os.path.join(clip, "frames")
os.makedirs(fdir, exist_ok=True)
for f in glob.glob(os.path.join(fdir, "*.png")):
    os.remove(f)
import foley  # noqa: E402
sfx, pairs, amb = [], [], []
caption_rows = {}
accents8 = []
prev_set = None
spatial = "audio" in cinematic.features(_plan)
quiet = []
rendered_cameras = []
for i, (name, t0, t1, set_name, fn) in enumerate(story.SEGMENTS):
    f0, f1 = story.frames_of(t0, t1)
    src = sorted(glob.glob(os.path.join(clip, "segs", str(i), "frames", "*.png")))
    if len(src) != f1 - f0:
        print("segment %d has %d frames, expected %d" % (i, len(src), f1 - f0))
    for k, s in enumerate(src[: f1 - f0]):
        pairs.append((s, os.path.join(fdir, "%04d.png" % (f0 + k + 1))))
    bake = json.load(open(os.path.join(clip, "segs", str(i), "bake.json")))
    for k,row in enumerate(bake.get("performance",{}).get("caption_rows",[])):
        caption_rows[f0+k] = row
    base = f0 / FPS
    accents8.extend([[base+t,kind] for t,kind in bake.get("performance",{}).get("accents8",[])])
    cfg = bake.get("performance",{}).get("cinematic",{})
    if spatial and managed:
        for event in bake["performance"]["studio110"]["events"]:
            accents8.append([base+event["t"],"reveal" if event["op"] in ("transform","draw","palette","reveal") else "contact"])
    rendered_cameras.extend(c["style"] for c in cfg.get("cuts",[]))
    quiet.extend([[base+a,base+b] for a,b in cfg.get("quiet",[])])
    fx, bed = foley.segment(bake, base, set_name, prev_set)
    sfx += fx
    w=bake.get("performance",{}).get("world35",{})
    if w.get("outside") and w.get("weather") in ("heavy_rain","light_rain","thunderstorm","wind"):
        sfx.append([base,"world_"+w["weather"],.17 if w["weather"]=="light_rain" else .32,(f1-f0)/FPS])
    if bed and (args.ambience or (world_report and w.get("location") in world35.LOCATIONS)):
        amb.append(bed if args.ambience else [*bed[:3],42])
    prev_set = set_name
    for e in bake.get("effects", []):
        if e["kind"] == "sfx":
            sfx.append([round(base + e["t"], 3), e["name"], e.get("gain", 1.0), e.get("dur")])
if world_report and production and not historical(clip) and rendered_cameras:
    world_report["patterns"]["camera"]=list(dict.fromkeys(rendered_cameras))
    world_report=world35.score(world_report["patterns"],world35.snapshot(clip),world_report["beats"])
    world35.atomic(Path(clip)/"world_report.json",world_report)
if args.grade != "none":
    import grade
    grade.grade_files(pairs, args.grade)
else:
    for s, d in pairs:
        shutil.copyfile(s, d)
if managed:
    import frame_qc
    audit55.mark("graded_frames","checking")
    try:
        frame_qc.require(clip,FPS,sum(counts55))
    except (OSError,ValueError) as exc:
        audit55.finish("failed",reason=str(exc))
        raise
    audit55.mark("graded_frames",sum(counts55))
sfx.sort(key=lambda e: e[0])
json.dump(sfx, open(os.path.join(clip, "sfx.json"), "w"))
if spatial:
    sys.path.insert(0,os.path.join(ROOT,"audio_tools"))
    from spatial_cine import beds
    amb = beds(amb)
    json.dump(quiet,open(os.path.join(clip,"quiet.json"),"w"))
json.dump(amb, open(os.path.join(clip, "amb.json"), "w"))

# ------------------------------------------------------------------ 3. word captions (one word at a time, lowercase)
tm = json.load(open(os.path.join(clip, "timings.json")))
words, times = tm["words"], tm["times"]
cp = os.path.join(clip, "captions.json")       # a dub (tools/dub.py): staging keeps the source words, captions
if os.path.exists(cp):                         # show the spoken language
    c = json.load(open(cp, encoding="utf8"))
    words, times = c["words"], c["times"]
caps = []
for k, w in enumerate(words):
    t0 = times[k][0]
    t1 = times[k + 1][0] if k + 1 < len(words) else tm["duration"]
    text = w.strip('".,!?;:¿¡').lower()
    if text:
        caps.append([t0, t1, text, post.caption_style(w, CAPTION_HIGHLIGHT)])
data = dict(fps=FPS, captions=caps, effects=[], caption_rows=caption_rows)
post.captions(fdir, data)

# ------------------------------------------------------------------ 4. audio + encode
def progress55(stage):
    if managed and not args.only_post:
        audit55.mark("assembly",stage)
        current=R.read(folder55/"monitor55.json",{})
        R.atomic(folder55/"monitor55.json",dict(current,status=stage,updated=time.time()))

progress55("mixing")
D.retry(subprocess.run,[sys.executable, os.path.join(ROOT, "audio_tools", "mix.py"), "%.3f" % tm["duration"]], cwd=clip,
               check=True, timeout=900, env=dict(os.environ, TOWN_SPATIAL=str(int(spatial)), TOWN_ACCENTS=json.dumps(accents8), MUSIC_DB=args.music_db, MUSIC_MOOD=MUSIC_MOOD))
post.sheet(fdir, clip, FPS, per=FPS * 3, cols=8, w=120)
silent = os.path.join(clip, "silent.mp4")
progress55("encoding")
out = os.path.join(clip,"out.mp4")
candidate = os.path.join(clip,"pending55.mp4") if managed else out
def encode80(software=False):
    if managed:
        result=io80.encode(fdir,silent,FPS,cfg55["hardware"],software)
        audit55.mark("encoding",result)
    else:
        D.retry(post.encode,fdir,silent,FPS)
        result=dict(encoder="libx264")
    D.retry(subprocess.run,["ffmpeg","-v","error","-y","-i",silent,"-i",os.path.join(clip,"audio","final_audio.wav"),
               "-c:v","copy","-c:a","aac","-b:a","192k","-shortest",candidate],check=True,timeout=900)
    return result["encoder"]
encoder=encode80()
if _plan.get("acting_version") in (9,10,11):
    from final_qc import inspect
    if managed:
        audit55.mark("studio110",R.read(folder55/"review110.json")["review_first"])
    progress55("decoding for QC")
    try:
        qc55=inspect(clip,candidate,tuple(map(int,args.res.split("x"))))
    except ValueError:
        if encoder=="libx264": raise
        audit55.mark("encoder_qc_retry",encoder)
        encoder=encode80(True)
        qc55=inspect(clip,candidate,tuple(map(int,args.res.split("x"))))
    qc55["encoder"]=encoder
    if managed:
        if source55!=policy.fingerprint(clip):
            sys.exit("Production inputs changed before publication. Run check again.")
        os.replace(candidate,out)
        qc55["video"]=out
        R.atomic(folder55/"final_qc.json",qc55)
    if managed and not args.only_post:
        R.finish(history55,folder55,cfg55,run55,qc55,stage55,args.samples)
    if world_report and production and not historical(clip) and args.res==delivery_res and not args.only_post and not args.segs:
        import review110
        review110.record(clip,R.read(folder55/"review110.json")["images"])
        world35.record(clip,world_report)
        story45.audience.record(clip,story_report)
    if managed:
        audit55.complete(qc55)
print("done ->", out)
