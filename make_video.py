"""One command for a whole "In this world" Short (bounce engine). Run from the project folder.

    python make_video.py produce <name>                       start or resume production through inspection and delivery
    python make_video.py new <name> --script my_script.txt      start a video from YOUR script (or --text "...")
                                                                also creates an upload-metadata draft
    python make_video.py new <name>                             empty folder; write script.txt yourself / with the skill
    python make_video.py new <name> --generate [--genre mystery]   create a ranked English story and staging draft
    python make_video.py hardware | benchmark | optimize | performance
    python make_video.py estimate <name> | monitor <name> | resume <name>
    python make_video.py audit <name>                         verify final QC and MP4 against current inputs
    python make_video.py story <name>                         inspect story_report.json without rendering
    python make_video.py experiment                           plan twelve duration trials
    python make_video.py learn analytics.csv --window-days 7  import comparable local YouTube CSV data
    python make_video.py voice <name> [--target seconds]            makes the narration from script.txt using
                                                                free Edge Andrew -> vo.wav + word timings.
                                                                Only a matching Andrew receipt allows reuse.
                                                                --redo makes a new voice even if one exists.
    python make_video.py check <name>                           every beat: picture matches the line, collisions
                                                                (incl. extras/creatures), hook motion, cut rate,
                                                                camera (back of head, blocked, tiny, edge, inside)
    python make_video.py preview <name>                         540x960 render + contact sheets (fast)
    python make_video.py final <name>                           planned final -> bounce/clips/<name>/out.mp4
                                                                AUTO selects shading, samples and jobs. Use --mode quick for 1 sample.
                                                                --adaptive enables V65 calibration. --force
                                                                re-renders complete segments (default: resume/skip),
                                                                --music-mood playful|tense|triumphant,
                                                                --no-caption-highlight for plain white captions
    python make_video.py cast                                   list the characters you can use
    python make_video.py demo [--final]                         make the built-in test video (checks everything works)
    python make_video.py post <name>                            redo grade / captions / sound mix only
    python make_video.py dub <name>_es                          translated copy of a finished clip: needs
                                                                beats_es.json (one line per source beat); voice from
                                                                audio/vo_raw.* or the voice in settings.json; reuses the
                                                                source staging + music; then check + final as usual

Files in bounce/clips/<name>/: script.txt, plan.json (staging, see bounce/tools/plan_story.py), story.py (generated
stub; a hand-written story.py also works), audio/vo_raw.*, audio/music.wav (instrumental), timings.json, out.mp4.
Each new clip also gets an upload-package draft at upload-packages/<slug>-upload-package.md.
Full rules: bounce/STORY_PIPELINE.md.
"""
import argparse
import glob
import json
import math
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
B = os.path.join(ROOT, "bounce")
CLIPS = os.path.join(B, "clips")
STUB = '''import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
import plan_story  # noqa: E402
FPS, SEGMENTS, frames_of, build = plan_story.load(os.path.dirname(os.path.abspath(__file__)))
'''


def clip_dir(name):
    return os.path.join(CLIPS, name)


def draft_beats(text):
    from bounce.tools.acting_director import sentences
    from bounce.tools.crush_direction import split_line

    return [dict(text=line, set="auto", place={}, do=[])
            for sentence in sentences(text) for line in split_line(sentence)]


def cmd_new(a):
    from bounce.tools.video_defaults import historical
    d = clip_dir(a.name)
    if historical(d):
        sys.exit("Reserved archive name. Use a new episode name.")
    os.makedirs(os.path.join(d, "audio"), exist_ok=True)
    from bounce.tools import story45, audience45
    from pathlib import Path
    genre = getattr(a, "genre", "auto")
    slot = getattr(a, "slot", None)
    target = getattr(a, "target", None)
    generated = getattr(a, "generate", False)
    if generated and (getattr(a,"text",None) or getattr(a,"script",None)):
        sys.exit("Choose --generate or your own script.")
    if generated and ((Path(d)/"plan.json").exists() or (Path(d)/"script.txt").exists()):
        sys.exit("Generation requires a fresh episode name. Existing work preserved.")
    if slot and genre not in ("auto",audience45.experiment()[slot-1]["genre"]):
        sys.exit("Use the genre assigned to this experiment slot.")
    from bounce.tools import shorts190
    mode="standard"
    if not (Path(d)/"plan.json").exists():
        mode,target=shorts190.profile(generated,genre,slot,target,getattr(a,"profile","auto"),
                                      audience45.snapshot(d) if generated else {})
    draft = story45.describe(d,genre,slot,target,mode=="short") if generated else None
    text = draft["script"] if draft else a.text or (Path(a.script).read_text(encoding="utf8") if a.script else "")
    original_text = text
    text = re.sub(r"\s+", " ", text).strip()
    if not os.path.exists(os.path.join(d, "story.py")):
        with open(os.path.join(d, "story.py"), "w") as file:
            file.write(STUB)
    pp = os.path.join(d, "plan.json")
    from bounce.tools.video_defaults import resolve
    template = dict(cast={}, beats=[])
    starter = resolve(template)
    previous = {}
    create = not os.path.exists(pp)
    if not create and text:
        with open(pp, encoding="utf8") as file:
            previous = json.load(file)
            create = resolve(previous) == starter
    script_path = Path(d) / "script.txt"
    saved = script_path.read_text(encoding="utf8") if script_path.exists() else ""
    if text and saved.strip() and saved.split() != text.split() and (create or not previous.get("beats")):
        sys.exit("Existing script preserved. Use a new episode name.")
    if create:
        # Short staging units. Actual voice timings drive the reaction cuts.
        if text or mode!="standard":
            starter["shorts_profile"]=mode
        starter["beats"] = draft_beats(text)
        if draft:
            starter["story"]=draft["selected"]
            starter["beats"]=story45.stage(draft["selected"])
        elif text or genre != "auto" or slot or target is not None:
            if slot:
                genre = audience45.experiment()[slot - 1]["genre"]
            goal = story45.target_for(genre, slot, target, audience45.snapshot(d)["audience"].get("recommend"))
            starter["story"] = dict(genre=genre, slot=slot, target=goal)
        from bounce.tools import studio110
        studio110.stage(starter["beats"])
        if getattr(a,"delivery",None):
            from bounce.tools import universal80, output110
            choice=a.delivery
            if choice=="standard":
                starter["delivery"]="standard"
            else:
                cfg=universal80.profile(Path(d).parent/"production_history",int(a.jobs or 6),reuse=True)
                decision=output110.choose(cfg,starter.get("story",{}).get("target",65),choice)
                starter["delivery"]=decision["delivery"]
                starter["city_profile"]=decision["profile"]
                audience45.atomic(Path(d)/"delivery110.json",decision)
                print("V106",decision["profile"],choice,"->",starter["delivery"])
        if text and not saved.strip():
            script_path.write_text(original_text, encoding="utf8")
        with open(pp,"w",encoding="utf8") as file:
            json.dump(starter,file,indent=2)
    else:
        if text:
            print("Existing plan and script preserved. Choose a new name for a different story.")
        text=(Path(d)/"script.txt").read_text(encoding="utf8") if (Path(d)/"script.txt").exists() else ""
    if text:
        story45.publish(d,json.loads(Path(pp).read_bytes()))
    upload_root = os.path.join(ROOT, "upload-packages")
    os.makedirs(upload_root, exist_ok=True)
    upload_slug = re.sub(r"[^a-z0-9]+", "-", a.name.lower()).strip("-") or "new-video"
    upload_path = os.path.join(upload_root, upload_slug + "-upload-package.md")
    if not os.path.exists(upload_path):
        with open(os.path.join(upload_root, "TEMPLATE.md"), encoding="utf8") as file:
            upload_text = file.read().replace("{CLIP_NAME}", a.name).replace(
                "{VIDEO_PATH}", os.path.join("bounce", "clips", a.name, "out.mp4"))
        hook = re.split(r"(?<=[.!?])\s+",text,1)[0]
        topic = re.sub(r"[-_]+"," ",os.path.basename(a.name)).title()
        title = re.sub(r"^in this town[, ]*","",hook,flags=re.I).rstrip(".!?")
        fields = {
            "Title": f"{title[:78].strip().title() or topic} in This Town\n\n"
                     f"## Backup title\nNoir Learns the Rule About {topic} in This Town",
            "Description": (hook or "[Add the opening rule.]") +
                           "\n\nWhat would you do in Noir's place? #InThisTown #Noirblox #Shorts",
            "Tags": f"In This Town, Noir, Noirblox, {topic}, animated story, Roblox animation, Shorts",
        }
        saved_plan=json.loads(Path(pp).read_bytes())
        compact=saved_plan.get("shorts_profile")=="short"
        if compact:
            primary,backup=shorts190.titles(hook,saved_plan.get("story",{}))
            fields["Title"]=primary["text"]+"\n\n## Backup title\n"+backup["text"]
        upload_text = re.sub(r"## (Title|Description|Tags)\n\[.*?\]",
                             lambda m: "## "+m[1]+"\n"+fields[m[1]], upload_text)
        pinned=f"How would you deal with this rule about {topic}?"
        if draft:
            selected=draft["selected"]
            alt=next((item["text"] for item in selected["hooks"] if item["text"]!=hook),hook)
            alt=re.sub(r"^in this town,?\s*","",alt,flags=re.I).rstrip(".?!")
            upload_text=upload_text.replace(f"Noir Learns the Rule About {topic} in This Town",
                                            f"{alt[:78].strip().title()} in This Town")
            pinned={"hidden_clue":"Which detail gave it away first?", "loop":"Did the first scene change for you the second time?",
                    "dilemma":"What would you have chosen in my place?", "emotional":"Which moment stayed with you?",
                    "comedy_payoff":"Who got the last laugh?", "mystery_ending":"What do you think the last clue means?"}[selected["ending"]]
            upload_text=upload_text.replace("What would you do in Noir's place? ","")
        from bounce.tools.output110 import output
        upload_fps,upload_size=output(json.loads(Path(pp).read_bytes()))
        upload_text += (f"\n## Pinned comment\n{pinned}\n"
                        f"\n## Upload settings\nEnglish, vertical 9:16, {upload_size}, {upload_fps} fps. Review audience, "
                        "rights and visibility on YouTube Shorts, Facebook Reels and Instagram Reels.\n")
        with open(upload_path, "w", encoding="utf8") as file:
            file.write(upload_text)
    print("ready:", d)
    print("upload package draft:", upload_path)
    print("next: stage plan.json (sets, places, actions), then: python make_video.py voice", a.name,
          "   Use voice --redo to replace an unverified take. Complete the upload package before delivery.")


def make_voice(d):
    sys.path.insert(0, os.path.join(ROOT, "audio_tools"))
    import make_voice as MV
    MV.make(d)
    return True


def cmd_voice(a):
    d = clip_dir(a.name)
    if not os.path.exists(os.path.join(d, "script.txt")):
        sys.exit("no script.txt in %s yet: run  python make_video.py new %s --script your_script.txt" % (d, a.name))
    from pathlib import Path
    from bounce.tools import story45, video_defaults
    plan_path=Path(d)/"plan.json"
    current=not video_defaults.historical(d)
    if current and not plan_path.is_file():
        sys.exit("Production requires plan.json. Use new first.")
    if current:
        raw=json.loads(plan_path.read_bytes())
        if not raw.get("beats"):
            script=(Path(d)/"script.txt").read_text(encoding="utf8").strip()
            if not script:
                sys.exit("An empty script cannot be narrated.")
            from bounce.tools import studio110
            raw["beats"] = studio110.stage(draft_beats(script))
            story45.audience.atomic(plan_path,raw)
        if " ".join(b["text"] for b in raw["beats"]).split()!=(Path(d)/"script.txt").read_text(encoding="utf8").split():
            sys.exit("Script differs from plan. Reconcile the words before making voice.")
        if a.target is not None:
            meta=raw.setdefault("story",{})
            meta["target"]=story45.target_for(meta.get("genre","auto"),meta.get("slot"),a.target)
            story45.audience.atomic(plan_path, raw)
        a.target=story45.publish(d,raw)["target_seconds"]
    have = glob.glob(os.path.join(d, "audio", "vo_raw.*"))
    if current and have and not a.redo:
        from bounce.tools import voice55
        try:
            voice55.verify(d)
        except ValueError as exc:
            sys.exit(str(exc))
    if not have or a.redo:
        make_voice(d)
    subprocess.run([sys.executable, os.path.join(B, "tools", "vo_prep.py"), d, os.path.join(d, "script.txt"),
                    str(a.target if a.target is not None else (145 if video_defaults.historical(d) else 65))], check=True)
    if current:
        story45.publish(d,raw)


def cmd_dub(a):
    d = clip_dir(a.name)
    cfg = glob.glob(os.path.join(d, "beats_*.json"))
    if not cfg:
        sys.exit("write " + os.path.join(d, "beats_es.json") + " first (see bounce/tools/dub.py)")
    c = json.load(open(cfg[0], encoding="utf8"))
    open(os.path.join(d, "script.txt"), "w", encoding="utf8").write(" ".join(c["beats"]))
    os.makedirs(os.path.join(d, "audio"), exist_ok=True)
    if not glob.glob(os.path.join(d, "audio", "vo_raw.*")):
        make_voice(d)   # tip: pick a voice that speaks the language in settings.json first
    subprocess.run([sys.executable, os.path.join(B, "tools", "dub.py"), d], check=True)


def _story(d):
    import importlib.util
    spec = importlib.util.spec_from_file_location("story_" + os.path.basename(d), os.path.join(d, "story.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _prop_xyz(path, t):
    """Position of a moving prop at time t from its path [(t, x, y, yaw[, z]), ...] (clamped at the ends)."""
    keys = sorted(path, key=lambda k: k[0])
    pt = lambda k: (k[1], k[2], k[4] if len(k) > 4 else 0.0)
    if t <= keys[0][0]:
        return pt(keys[0])
    for k0, k1 in zip(keys, keys[1:]):
        if t <= k1[0]:
            u = (t - k0[0]) / max(1e-6, k1[0] - k0[0])
            return tuple(a + (b - a) * u for a, b in zip(pt(k0), pt(k1)))
    return pt(keys[-1])


def _hook_action(S, secs=1.0, fps=24):
    """Does something big happen in the hook's first second? Any of: a person moves 2.5+ studs (run, fall, launch,
    crowd surge; measured as the farthest point from where they started, so a fall-and-bounce counts), a moving
    prop travels 2.5+ studs (crash, thrown object, vehicle), or a body visibly changes size (girth 0.3+)."""
    data=S.bake(fps)
    fr = data["frames"][:int(secs * fps)]
    studio=data.get("performance",{}).get("studio110",{})
    for e in studio.get("evidence",[]):
        mid=e["samples"][1]
        if mid["frame"]<=len(fr) and mid["visible"] and e["op"] in ("draw","mark","strike","transform","bridge","pass","burst"):
            return True,"on-screen "+e["op"]
    if getattr(S,"performance",{}).get("actions9"):
        from review_v9 import on_screen
        for e in S.performance["actions9"]:
            if e["kind"]=="shadow":
                path = [f["shadow_tips9"][e["id"]][0] for f in fr if on_screen(f,e)]
                if len(path)>=4 and max(math.dist(path[0],p) for p in path)>=1.25:
                    return True,"visible independent shadow motion"
    people = size = 0.0
    for n in fr[0]["actors"]:
        p0, g0 = fr[0]["actors"][n]["loc"], fr[0]["actors"][n].get("girth", 0.0)
        for f in fr:
            people = max(people, math.dist(p0, f["actors"][n]["loc"]))
            size = max(size, abs(f["actors"][n].get("girth", 0.0) - g0))
    props = 0.0
    for p in S.props:
        if p.get("path") and len(p["path"]) > 1:
            q0 = _prop_xyz(p["path"], 0.0)
            props = max(props, max(math.dist(q0, _prop_xyz(p["path"], j / fps)) for j in range(len(fr))))
    ok = people >= 2.5 or props >= 2.5 or size >= 0.3
    return ok, "people move max %.1f studs, props %.1f, size change %.2f" % (people, props, size)


def cmd_check(a):
    """Build every beat without rendering. Problems: collisions, a hook with no motion in its first second,
    shots longer than 3 s, unknown sets."""
    from pathlib import Path
    d = clip_dir(a.name)
    sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
    import setinfo
    from bounce.tools.video_defaults import archived_clip, check_cast, OFFICIAL
    pp = os.path.join(d, "plan.json")
    if not archived_clip(d) and os.path.isfile(pp):
        try:
            with open(pp, encoding="utf8") as source:
                check_cast(json.load(source))
        except ValueError as exc:
            raise SystemExit(str(exc))
    st = _story(d)
    bad = 0
    details=[]
    advice=[]
    review = None
    for issue in getattr(st.build, "direction_issues", []):
        details.append(issue)
        print("DIRECTION", issue)
        bad += 1
    sys.path.insert(0, os.path.join(B, "tools"))
    pp = os.path.join(d, "plan.json")
    if os.path.exists(pp):                  # the picture shows what the line says (user rule 2026-11-19)
        import production_check as policy
        with open(pp,encoding="utf8") as source:
            raw = json.load(source)
        if getattr(st.build,"story_report",None):
            import story45
            story45.publish(d,raw)
        if getattr(st.build,"studio_report",None):
            import studio_cine
            studio_cine.atomic(os.path.join(d,"direction110.json"),st.build.studio_report)
        if not policy.historical(d) and not policy.legacy(d):
            from bounce.tools.validation55 import Audit
            audit55=Audit(d,"check",policy.fingerprint(d))
            (Path(d)/"check55.json").unlink(missing_ok=True)
        errors = policy.audit(d,raw)
        for message in errors:
            print("PRODUCTION",message)
        bad += len(errors)
        sys.path.insert(0, os.path.join(B, "tools"))
        import picture_check
        inspection = raw
        world_report = getattr(st.build,"world_report",None)
        if world_report:
            from pathlib import Path
            import world35
            inspection = world35.evidence(raw,d)
            world35.atomic(Path(d)/"world_report.json",world_report)
            print("WORLD V35",world_report["novelty_percent"])
            for note in world_report["review"]:
                print("WORLD REVIEW",note)
        for i, missing, waived, warn in picture_check.check_plan(inspection):
            for word, need in missing:
                if policy.legacy(d):
                    bad += 1
                print("beat %2d PICTURE: the line says %r but the beat stages none of: %s" % (i, word, need))
            for word, why in waived:
                print("beat %2d picture waiver %r: %s   <- show the user" % (i, word, why))
            for x in warn:
                print("beat %2d picture warning: %s" % (i, x))
    for i, seg in enumerate(st.SEGMENTS):
        name, t0, t1, set_name = seg[:4]
        os.environ["SEG"] = str(i)
        S = st.build(i)
        msgs = []
        if getattr(S,"performance",{}).get("v3") or (os.path.exists(pp) and not policy.legacy(d)):
            from acting_v3 import check_frames
            data = S.bake(st.FPS)
            advice.extend(f"b{i} {note}" for note in data.get("performance",{}).get("studio110",{}).get("notes",[]))
            trace=data.get("performance",{}).get("cinematic",{}).get("review",{})
            for code,count in trace.get("counts",{}).items():
                print(f"V25 REVIEW b{i} {code} at {trace['first_seconds'][code]:.3f}s ({count} frames)")
            if S.performance.get("v3"):
                msgs.extend(check_frames(data))
            if S.performance.get("v4") or (os.path.exists(pp) and not policy.legacy(d)):
                from visual_review import Review
                if review is None:
                    review = Review()
                review.add(data,i)
        if not archived_clip(d):
            for actor in S.actors:
                if getattr(actor,"extra",False):
                    import city160
                    if actor.avatar in city160.registry():
                        continue
                if actor.avatar not in OFFICIAL:
                    raise SystemExit(f"CAST: beat {i}: retired avatar {actor.avatar}")
            if i in (0, len(st.SEGMENTS)-1) and not any(
                    actor.avatar == "noir" and not actor.name.startswith("_spot") and not getattr(actor,"extra",False)
                    for actor in S.actors):
                msgs.append("CAST: Noir absent from key beat")
        if set_name.replace("_night", "") not in setinfo.SETS and set_name not in setinfo.SETS:
            msgs.append("unknown set %r: build it (render/setlib) first" % set_name)
        for t, x, y, ov in S.collisions():
            msgs.append("bodies overlap: %s + %s at %.2fs (%.2f studs)" % (x, y, t, ov))
        import shot_check                     # camera + extras/creature checks (OLD_VIDEO_ISSUES.md 10-18)
        msgs += shot_check.check(S)
        cuts = sorted([c[0] for c in S.cuts] + [S.duration])
        for c0, c1 in zip(cuts, cuts[1:]):
            if c1 - c0 > 3.05:
                msgs.append("shot %.1f-%.1fs is %.1fs long (max 3 s)" % (c0, c1, c1 - c0))
        if i == 0:
            ok, what = _hook_action(S,fps=st.FPS)
            if not ok:
                msgs.append("HOOK: nothing big happens in the first second (%s): stage this premise's own action "
                            "at w0 (a fall, crowd surge, crash, prop flying in, growing...)" % what)
        print("beat %2d %-14s %5.2f-%5.2f %-16s %s" % (i, name, t0, t1, set_name, "ok" if not msgs else ""))
        details.extend(f"b{i} {m}" for m in msgs)
        for m in msgs:
            print("    - " + m)
        bad += len(msgs)
    if review is not None:
        result = review.report()
        if os.path.exists(pp) and not policy.legacy(d):
            policy.metrics(result,raw)
            for i,b in enumerate(raw["beats"]):
                if b.get("key_beat") and i not in result["noir_visible"]:
                    for issue in policy.enforce(raw,[(f"b{i}.noir","Noir unreadable throughout key beat")], partial=True):
                        details.append(issue)
                        print("PRODUCTION",issue)
                        bad += 1
        if result.get("v7"):
            for issue in policy.enforce(raw, [p for row in result.get("v7", [])+result.get("v8", [])+result.get("v9", []) for p in row["issues"]], partial=True):
                details.append(issue)
                print("PRODUCTION",issue)
                bad += 1
        version = "V10" if "v10" in result else "V9" if "v9" in result else "V8" if "v8" in result else "V7" if "v7" in result else "V6" if "v6" in result else "V5" if "v5" in result else "V4"
        print(version, json.dumps(result["texture_bases"]))
        print(version,"shots",result["shots"])
        if "v10" in result:
            print(version,"camera repairs",sum(row["repaired"] for row in result["v10"]))
        if "v5" in result:
            stats = result["v5"]["arms_by_actor"]
            print(version,"seconds/shot",round(result["seconds"]/max(1,result["shots"]),2))
            print(version,"arm angles over 30 degrees",", ".join(
                f"{who} {row['above_30']/row['samples']:.1%}"
                for who,row in stats.items() if row["samples"]))
        if "v6" in result:
            qc = result["v6"]
            print(version,"frame samples",qc["samples"])
            print(version,"automatic camera",qc["automatic_shots"])
            print(version,"scene effects",qc["effects"])
            for message in qc["errors"]:
                details.append(message)
                print(version,"ERROR",message)
                bad += 1
        for warning in result["warnings"]:
            print(version,"REVIEW",warning)
    print("\n%d problem(s)" % bad)
    if os.path.exists(pp) and not policy.legacy(d) and not policy.historical(d):
        from bounce.tools import render55
        from pathlib import Path
        if policy.fingerprint(d)!=audit55.report["source"]:
            sys.exit("Inputs changed during check. Repeat check.")
        from bounce.tools import studio110
        repairs=studio110.queue([*errors,*details],advice+(result.get("warnings",[]) if review is not None else []),raw["beats"])
        render55.atomic(Path(d)/"repairs110.json",dict(source=policy.fingerprint(d),problems=bad,issues=repairs))
        if repairs: print("Review repairs110.json first",repairs[0]["message"])
        audit55.finish("failed" if bad else "checked",problems=bad,errors=errors,
                       warnings=result.get("warnings",[]) if review is not None else [])
        render55.atomic(Path(d)/"check55.json",dict(source=policy.fingerprint(d),problems=bad,
                                                     revision=render55.REVISION))
    if bad:
        raise SystemExit(1)


def _render(a, extra):
    d = clip_dir(a.name)
    subprocess.run([sys.executable, os.path.join(B, "tools", "story_render.py"), d] + extra, check=True)


def _extra(a):
    """Upgrade flags shared by preview/final/post, forwarded to story_render."""
    out = []
    if getattr(a, "adaptive", False) and a.cmd in ("preview","final"):
        out.append("--adaptive")
    if getattr(a, "budget_seconds", None) is not None:
        out += ["--budget-seconds",str(a.budget_seconds)]
    if getattr(a, "force", False):
        out.append("--force")
    if getattr(a, "music_mood", None):
        out += ["--music-mood", a.music_mood]
    if getattr(a, "no_caption_highlight", False):
        out.append("--no-caption-highlight")
    return out


def cmd_demo(a):
    """The test video: copies examples/demo into bounce/clips/demo, then voice, check and a quick render."""
    import shutil
    d = clip_dir("demo")
    os.makedirs(os.path.join(d, "audio"), exist_ok=True)
    for f in ("script.txt", "plan.json"):
        shutil.copy(os.path.join(ROOT, "examples", "demo", f), os.path.join(d, f))
    if not os.path.exists(os.path.join(d, "story.py")):
        open(os.path.join(d, "story.py"), "w").write(STUB)
    a.name, a.target, a.redo = "demo", 15.0, False
    print("1/3 making the voice...")
    cmd_voice(a)
    print("2/3 checking the staging...")
    cmd_check(a)
    print("3/3 drawing the video (about 1-5 minutes)...")
    if a.final:
        _render(a, ["--res", "1080x1920", "--samples", str(a.samples or 6), "--quality", "final", "--jobs", a.jobs] + _extra(a))
    else:
        _render(a, ["--res", "540x960", "--samples", str(a.samples or 8), "--jobs", a.jobs] + (["--dof", str(a.dof)] if a.dof is not None else []) + _extra(a))
    print()
    print("YOUR TEST VIDEO IS READY: " + os.path.join(d, "out.mp4"))


def cmd_cast():
    from bounce.tools.video_defaults import OFFICIAL
    print(f"{len(OFFICIAL)} official characters for new episodes")
    for name, role in OFFICIAL.items():
        print(f"  {name:16} {role}")


def main():
    from bounce.tools import audience45
    from pathlib import Path
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["audit","hardware","produce","benchmark","optimize","monitor","estimate","resume","performance","new","story","learn","experiment","import-stories","import-visuals","voice", "check", "preview", "final", "post", "dub", "cast", "demo"])
    ap.add_argument("name", nargs="?")
    ap.add_argument("--cinematic",action="store_true",help="Compatibility flag. V16–V25 are always enabled for production.")
    ap.add_argument("--script")
    ap.add_argument("--text")
    ap.add_argument("--target",type=float,help="Target seconds. Automatic new stories start with a 40 s trial unless comparable data favors another band.")
    ap.add_argument("--delivery", choices=["auto","standard","fluid","smooth","ultra"],
                    help="new/produce: probe and freeze 24, 30 or 60 fps on creation (ultra up to 1440x2560)")
    ap.add_argument("--profile",choices=["auto","short","standard"],default="auto",
                    help="new/produce: V190 short trial, standard story ranges or automatic selection")
    ap.add_argument("--generate",action="store_true",help="Generate a new story with 30 ranked alternatives")
    ap.add_argument("--genre",choices=list(audience45.GENRES),default="auto")
    ap.add_argument("--slot",type=int,choices=range(1,13))
    ap.add_argument("--retention",help="Optional retention curve CSV")
    ap.add_argument("--mapping",help="Optional video_id,clip mapping CSV")
    ap.add_argument("--window-days",type=int,help="Comparable days after publication for every CSV row")
    ap.add_argument("--folders",nargs="+",help="Completed clip folders or import-visuals MP4s, oldest first")
    ap.add_argument("--watch",action="store_true",help="Continuously display the active render with monitor")
    ap.add_argument("--if-interrupted", action="store_true",help="resume only if the last render did not complete")
    ap.add_argument("--jobs", default=None, help="parallel job ceiling, AUTO uses auto_render_jobs or 6")
    ap.add_argument("--mode",type=str.lower,choices=("auto","quick","adaptive"),help="default auto, quick fixes samples at 1")
    ap.add_argument("--repair",action="store_true",help="allow produce to install missing dependencies")
    ap.add_argument("--validate-cpu",action="store_true",help="optimize only: validate emergency CPU renderer")
    ap.add_argument("--adaptive",action="store_true",help="opt into V65 benchmarking and automatic samples")
    ap.add_argument("--quality",choices=("preview","final"),help="Override AUTO shading for preview or final")
    ap.add_argument("--budget-seconds", type=float, help="optional final render time target for estimate/final/resume")
    ap.add_argument("--samples", type=int, default=None,
                    help="1 selects quick. Higher values opt into adaptive sampling")
    ap.add_argument("--force", action="store_true",
                    help="preview/final: re-render segments even if their frames are already complete (default: resume)")
    ap.add_argument("--music-mood", default=None, choices=["playful", "tense", "triumphant"],
                    help="synth music bed mood (default: plan.json music_mood, else playful)")
    ap.add_argument("--no-caption-highlight", action="store_true",
                    help="plain white captions, no keyword accent colour")
    ap.add_argument("--dof", type=float, default=None, help="override depth of field; -1 = off (much faster on CPU)")
    ap.add_argument("--redo", action="store_true", help="voice: make a new voice even if one exists")
    ap.add_argument("--final", action="store_true", help="demo: full quality 1080x1920")
    a = ap.parse_args()
    if a.profile!="auto" and a.cmd not in ("new","produce"):
        ap.error("--profile belongs to new or produce")
    if a.jobs is not None and (not a.jobs.isdecimal() or int(a.jobs)<1):
        ap.error("Use positive --jobs")
    if a.samples is not None and a.samples < 1:
        ap.error("Use positive --samples")
    if a.quality == "final" and a.cmd not in ("final", "estimate"):
        ap.error("--quality final belongs to final or estimate")
    explicit=a.mode
    if a.repair and a.cmd!="produce": ap.error("--repair belongs to produce")
    if a.validate_cpu and a.cmd!="optimize": ap.error("--validate-cpu belongs to optimize")
    a.adaptive = a.adaptive or a.mode=="adaptive" or a.quality=="final" or a.budget_seconds is not None or (a.samples or 1)>1
    if a.adaptive and a.mode=="quick": ap.error("QUICK cannot request adaptive sampling or a budget")
    a.mode="adaptive" if a.adaptive else ("quick" if a.samples==1 or a.quality=="preview" else a.mode or "auto")
    if a.cmd in ("estimate","final","produce") and a.adaptive and (a.quality=="preview" or (a.samples or 6)<6):
        ap.error("Use --mode quick for 1 sample and preview shading. Adaptive final requires at least 6.")
    if a.budget_seconds is not None:
        import math
        if a.cmd not in ("estimate","final","resume","produce") or not math.isfinite(a.budget_seconds) or a.budget_seconds<=0:
            ap.error("Use a positive --budget-seconds with estimate/final/resume/produce")
    if a.if_interrupted and a.cmd!="resume":
        ap.error("--if-interrupted belongs to resume")
    if a.delivery and a.cmd not in ("new","produce"):
        ap.error("--delivery belongs to new or produce")
    if a.cmd=="produce":
        from bounce.tools.production80 import produce
        return produce(a,CLIPS)
    from bounce.tools import render55,story45,universal80
    if a.cmd=="audit":
        if not a.name:
            ap.error("Supply an episode name")
        sys.path.insert(0,os.path.join(B,"tools"))
        import production_check, validation55
        folder=Path(clip_dir(a.name))
        try:
            source=production_check.fingerprint(folder)
            report=validation55.verify_delivery(folder,source)
        except (OSError,ValueError) as exc:
            sys.exit(str(exc))
        print(json.dumps(report,indent=2))
        return
    history = Path(CLIPS)/"production_history"
    if a.mode=="auto" and a.cmd in ("hardware","optimize","estimate","preview","final"):
        # Legacy settings.example.json pins render_jobs to 2 even on large GPUs.
        a.jobs=a.jobs or str(render55.read(render55.settings.SETTINGS,{}).get("auto_render_jobs",6))
    if a.cmd in ("hardware", "benchmark", "optimize", "performance", "estimate", "monitor", "resume"):
        if a.cmd in ("estimate", "monitor", "resume") and not a.name:
            ap.error("Supply an episode name")
        if a.cmd == "performance":
            print(json.dumps(render55.history(history),indent=2))
            return
        if a.cmd in ("monitor","resume"):
            folder=Path(clip_dir(a.name))
            if a.cmd=="monitor":
                render55.watch(folder/"monitor55.json",a.watch)
                return
            if a.if_interrupted:
                state=render55.read(folder/"monitor55.json",{})
                if not state or state.get("status")=="completed":
                    print("No interrupted render.")
                    return
            run=render55.read(folder/"run55.json")
            if not run:
                ap.error("No previous render for this episode")
            saved=run.get("mode","adaptive" if run.get("adaptive",True) else "quick")
            if explicit and explicit!=saved: ap.error("Start preview or final to change mode")
            a.mode=saved
            if "jobs" in run:
                cap=run.get("requested_jobs",run["jobs"]) if saved=="auto" else run["jobs"]
                a.jobs=str(min(int(a.jobs or cap),int(cap)))
            # The saved stage controls resolution. Both QUICK stages use preview shading.
            a.cmd=run["quality"]
            if not run.get("adaptive",True) and a.adaptive:
                ap.error("Resume keeps the original mode. Start a new adaptive render to change modes.")
            a.adaptive=run.get("adaptive",True)
            a.samples=run["samples"]
            if a.budget_seconds is None: a.budget_seconds=run.get("budget")
            a.dof=run["dof"]
            a.music_mood=run["music_mood"]
            a.no_caption_highlight=run["no_caption_highlight"]
        else:
            if a.cmd=="estimate" and not (Path(clip_dir(a.name))/"timings.json").is_file():
                ap.error("Align the narration before estimating the render")
            if a.validate_cpu:
                result=universal80.validate_cpu(history)
                print(json.dumps(result,indent=2))
                if not result["passed"]: sys.exit("CPU image comparison failed. Cycles disabled.")
                return
            if a.cmd in ("estimate","optimize","hardware") and a.mode=="auto":
                cfg=universal80.profile(history,int(a.jobs or 6),reuse=a.cmd=="estimate")
            elif a.cmd in ("estimate","optimize") and not a.adaptive:
                cfg=render55.quick_profile(history,int(a.jobs or 2))
            else:
                cfg=render55.prepare(history,force=a.cmd=="benchmark",probe_only=a.cmd=="hardware")
            if a.cmd=="estimate":
                folder=Path(clip_dir(a.name))
                sys.path.insert(0,os.path.join(B,"tools"))
                from plan_story import load
                fps,segments,frames_of,_=load(str(folder))
                counts=[b-a for _,t,u,*_ in segments for a,b in [frames_of(t,u)]]
                plan=render55.read(folder/"plan.json")
                for beat,segment in zip(plan["beats"],segments):
                    beat["set"]=segment[3]
                records=[r for r in render55.history(history,cfg["key"]) if r.get("episode")!=folder.name]
                if a.adaptive:
                    cfg["jobs"]=min(cfg["jobs"],max(1,int(a.jobs or render55.read(render55.settings.SETTINGS,{}).get("render_jobs",6))))
                cfg=render55.estimate(plan,counts,cfg,records,minimum=a.samples or 6,budget=a.budget_seconds)
                render55.atomic(folder/"estimate55.json",cfg)
            print(json.dumps(cfg,indent=2))
            return
    if a.cmd in ("new","voice","check") and a.name:
        hardware=render55.hardware(Path(clip_dir(a.name)).parent/"production_history")
        print("V46 hardware",hardware["effective"],"CPU,",hardware["available_mib"],"MiB available")
    if a.generate and a.cmd!="new":
        ap.error("--generate belongs to new")
    if a.cmd=="experiment":
        path=Path(CLIPS)/"production_history"/"experiment45.json"
        audience45.atomic(path,audience45.experiment())
        print(path)
        return
    if a.cmd=="learn":
        if not a.name:ap.error("Supply the analytics CSV")
        result=audience45.learn(CLIPS,a.name,a.retention,a.mapping,a.window_days)
        signal=result["performance190"]
        print("Imported",result["videos"],"videos. V190 planning signals",signal["recommend"],
              "observation days",signal["source_days"])
        print(Path(CLIPS)/"production_history"/"performance190.html")
        return
    if a.cmd=="import-visuals":
        if not a.folders: ap.error("Supply --folders with completed local MP4s")
        from bounce.tools import review110
        for source in a.folders:
            path=Path(source)
            if path.is_dir(): path=path/"out.mp4"
            name=path.parent.name if path.stem=="out" else path.stem
            if name in ("",".",".."): ap.error("Use a named episode folder or MP4")
            count=review110.import_video(path,Path(CLIPS)/name)
            print(name,count,"approximate image samples")
        return
    if a.cmd=="import-stories":
        if not a.folders:ap.error("Supply --folders with completed clips, oldest first")
        return story45.import_history(a.folders,CLIPS)
    if a.cmd=="story":
        if not a.name:ap.error("Supply an episode name")
        folder=Path(clip_dir(a.name))
        from bounce.tools.video_defaults import production_plan,historical
        if historical(folder):ap.error("Use import-stories for archive plans")
        plan=production_plan(json.loads((folder/"plan.json").read_bytes()),folder)
        if not plan.get("beats") and (folder / "script.txt").is_file():
            plan["beats"] = draft_beats((folder / "script.txt").read_text(encoding="utf8"))
        story45.publish(folder,plan)
        return
    if a.cmd == "cast":
        return cmd_cast()
    if a.cmd in ("preview","final","post") and a.name:
        from bounce.tools.video_defaults import historical
        quick=a.mode=="quick" and not historical(clip_dir(a.name))
        if quick:
            a.samples=1
            a.jobs=a.jobs or "2"
    if a.jobs is None and a.cmd not in ("new","check"):
        sys.path.insert(0, ROOT)
        import settings
        a.jobs = str(render55.read(settings.SETTINGS, {}).get("render_jobs", 2 if a.cmd=="demo" else 6))
    if a.cmd == "demo":
        return cmd_demo(a)
    if not a.name:
        ap.error("give the video's name, e.g.  python make_video.py %s my_video" % a.cmd)
    if a.cmd in ("voice", "check", "preview", "final", "post"):
        from bounce.tools.video_defaults import production_plan
        folder = clip_dir(a.name)
        path = os.path.join(folder, "plan.json")
        if os.path.isfile(path):
            with open(path, encoding="utf8") as src:
                try:
                    production_plan(json.load(src), folder)
                except ValueError as exc:
                    sys.exit(str(exc))
    final_size="1080x1920"
    if a.cmd in ("final","post") and not historical(clip_dir(a.name)) and os.path.isfile(os.path.join(clip_dir(a.name),"plan.json")):
        from bounce.tools import output110
        with open(os.path.join(clip_dir(a.name),"plan.json"),encoding="utf8") as f:
            final_size=output110.output(json.load(f))[1]
    if a.cmd == "new":
        cmd_new(a)
    elif a.cmd == "voice":
        cmd_voice(a)
    elif a.cmd == "check":
        cmd_check(a)
    elif a.cmd in ("preview","final"):
        delivery=a.cmd=="final"
        resolution=final_size if delivery else "540x960"
        auto=a.mode=="auto" and not historical(clip_dir(a.name))
        shading=a.quality or ("final" if delivery and not quick else "preview")
        options=["--res",resolution,"--samples",str(a.samples or (6 if delivery else 0)),
                 "--quality",shading,"--jobs",a.jobs]
        if auto:
            options=["--res",resolution,"--mode","auto","--jobs",a.jobs]
        elif quick:
            options+=["--mode","quick"]
        if a.dof is not None:
            options += ["--dof",str(a.dof)]
        _render(a,options+_extra(a))
        if not delivery and historical(clip_dir(a.name)):
            subprocess.run([sys.executable, os.path.join(B,"tools","frame_qc.py"),clip_dir(a.name)],check=True)
    elif a.cmd == "dub":
        cmd_dub(a)
    elif a.cmd == "post":
        _render(a, ["--only-post", "--res", final_size, "--quality", "final"] + _extra(a))


if __name__ == "__main__":
    main()
