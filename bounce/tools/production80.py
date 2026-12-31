"""V75–V79. Resumable, local-only orchestration. Never author inspection notes."""

import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]


def dependencies(repair=False):
    import settings
    import setup_check as check

    missing = [
        pip
        for module, pip, _ in check.PACKAGES
        if importlib.util.find_spec(module) is None
    ]
    if missing and (repair or sys.prefix != sys.base_prefix):
        subprocess.run(
            [sys.executable, "-m", "pip", "install", *missing], check=True, timeout=600
        )
        importlib.invalidate_caches()
        missing = [
            pip
            for module, pip, _ in check.PACKAGES
            if importlib.util.find_spec(module) is None
        ]
    if repair:
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
            check.check_ffmpeg(True)
        if not settings.blender_exe(False):
            check.check_blender(True)
    missing += [app for app in ("ffmpeg", "ffprobe") if not shutil.which(app)]
    if not settings.blender_exe(False):
        missing.append("Blender")
    for name in ("Fredoka-var.ttf", "Montserrat-800.ttf"):
        path = ROOT / "assets" / "fonts" / name
        if (
            not path.exists()
            and shutil.which("git")
            and (ROOT / ".git").exists()
            and path.resolve().is_relative_to(ROOT)
        ):
            src = subprocess.run(
                ["git", "show", "HEAD:assets/fonts/" + name],
                cwd=ROOT,
                capture_output=True,
            )
            if not src.returncode and src.stdout[:4] in (b"OTTO", b"\x00\x01\x00\x00"):
                path.parent.mkdir(exist_ok=True, parents=True)
                with path.open("xb") as f:
                    f.write(src.stdout)
        if not path.is_file():
            missing.append(name)
    if missing:
        raise SystemExit(
            "Missing "
            + ", ".join(missing)
            + ". Run python setup_check.py --fix or produce with --repair."
        )


def inspected(clip, source):
    row = read(clip / "inspection.json", {})
    notes = row.get("beats", [])
    return (
        row.get("source") == source
        and isinstance(notes, list)
        and bool(notes)
        and len(notes) == len(read(clip / "plan.json", {})["beats"])
        and all(isinstance(x, str) and x.strip() for x in notes)
    )


def read(path, default):
    try:
        return json.loads(path.read_bytes())
    except (OSError, ValueError):
        return default


def produce(a, clips):
    if (
        not a.name
        or a.name.lower() == "production_history"
        or not re.fullmatch(r"[\w][\w.-]*", a.name)
    ):
        raise SystemExit("Use a single episode name")
    if a.script and a.text:
        raise SystemExit("Choose --script or --text")
    dependencies(a.repair)
    from . import render55 as R, video_defaults, voice55, validation55

    sys.path.insert(0, str(ROOT / "bounce/tools"))
    import production_check as policy

    clip = Path(clips) / a.name
    if (
        video_defaults.historical(clip)
        or policy.legacy(clip)
        or clip.resolve().parent != Path(clips).resolve()
    ):
        raise SystemExit("Use a fresh production name outside the archives")
    clip.mkdir(parents=True, exist_ok=True)
    with R.exclusive(clip / ".produce80.lock"):
        state = clip / "production80.json"

        def mark(stage, status="running", **info):
            R.atomic(
                state,
                dict(
                    stage=stage, status=status, updated=time.time(), mode=a.mode, **info
                ),
            )

        def run(stage, *args):
            mark(stage)
            print("PRODUCE", stage, flush=True)
            subprocess.run(
                [sys.executable, str(ROOT / "make_video.py"), stage, a.name, *args],
                cwd=ROOT,
                check=True,
            )

        try:
            mark("hardware")
            R.hardware(clip.parent / "production_history")
            if not (clip / "plan.json").exists():
                opts = []
                if a.script:
                    opts = ["--script", str(Path(a.script).resolve())]
                elif a.text:
                    opts = ["--text", a.text]
                elif (clip / "script.txt").exists():
                    opts = ["--script", str(clip / "script.txt")]
                else:
                    opts = ["--generate"]
                opts += ["--genre", a.genre, "--profile",getattr(a,"profile","auto")]
                if a.target is not None:
                    opts += ["--target", str(a.target)]
                if a.slot:
                    opts += ["--slot", str(a.slot)]
                opts += ["--delivery", "auto" if a.mode=="auto" else "standard"]
                if getattr(a,"delivery",None) and a.mode!="quick":
                    opts[-1]=a.delivery
                if a.jobs: opts += ["--jobs",str(a.jobs)]
                run("new", *opts)
            elif a.text or a.script:
                requested = a.text or Path(a.script).read_text(encoding="utf8")
                if (
                    requested.split()
                    != (clip / "script.txt").read_text(encoding="utf8").split()
                ):
                    raise SystemExit(
                        "Existing episode preserved. Use a new name for a different script."
                    )
            slug = re.sub(r"[^a-z0-9]+", "-", a.name.lower()).strip("-") or "new-video"
            package = ROOT / "upload-packages" / (slug + "-upload-package.md")
            if not package.exists():
                run("new")
            mark("voice")
            try:
                voice55.verify(clip, prepared=True)
            except ValueError:
                run("voice", *(["--redo"] if a.redo else []))
            else:
                if a.redo:
                    run("voice", "--redo")
            run("story")
            mark("verification")
            source = policy.fingerprint(clip)
            try:
                report = validation55.verify_delivery(clip, source)
            except (ValueError, OSError):
                report = None
            args = ["--mode", a.mode]
            if a.jobs:
                args += ["--jobs", str(a.jobs)]
            if a.force:
                args += ["--force"]
            if a.music_mood:
                args += ["--music-mood", a.music_mood]
            if a.no_caption_highlight:
                args += ["--no-caption-highlight"]
            if a.dof is not None:
                args += ["--dof", str(a.dof)]
            if not report or a.force:
                check = read(clip / "check55.json", {})
                if (
                    a.force
                    or check.get("source") != source
                    or check.get("problems") != 0
                    or check.get("revision") != R.REVISION
                ):
                    run("check")
                    source = policy.fingerprint(clip)
                if a.force or not validation55.approved_preview(clip, source):
                    run("preview", *args)
                if not inspected(clip, source) or (
                    (clip / "inspection.json").stat().st_mtime_ns
                    < (clip / "preview55.json").stat().st_mtime_ns
                ):
                    priority=read(clip/"review110.json",{}).get("review_first",[])
                    mark("inspection", "review", source=source,review_first=priority)
                    print("V110 review110-*.jpg and review110.json, priority beats:",priority)
                    print(
                        "Review the contact sheets, studio.html and visual_review.json. Record one note per beat in inspection.json, then repeat produce without --force."
                    )
                    return
                final = list(args)
                if a.samples:
                    final += ["--samples", str(a.samples)]
                if a.budget_seconds:
                    final += ["--budget-seconds", str(a.budget_seconds)]
                run("final", *final)
            run("audit")
            report = validation55.verify_delivery(clip, policy.fingerprint(clip))
            mark(
                "delivery",
                "review"
                if report.get("qc_levels", {}).get("warning") or report.get("warnings")
                else "passed",
                sha256=report["sha256"],
                manual_review_required=True,
                package=package.name,
            )
            print("Review", clip / "out.mp4", "and metadata draft", package)
        except (Exception, SystemExit, KeyboardInterrupt) as exc:
            mark(
                read(state, {}).get("stage", "startup"),
                "blocked",
                reason=str(exc)[-300:],
            )
            raise
