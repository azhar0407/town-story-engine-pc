"""V46–V80. Local machine measurements, EEVEE throughput and episode planning."""

import hashlib
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

try:
    import psutil
except ImportError:
    raise SystemExit("Render V55 needs psutil. Run python setup_check.py --fix") from None
from PIL import Image

if __package__:
    from .studio_cine import atomic
    from . import adaptive65 as A
else:
    from studio_cine import atomic
    import adaptive65 as A
B = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(B.parent))
import settings

M = 1024**2
VERSIONS = list(range(46, 81))


REVISION = "220"


def sha(path):
    try:
        h = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(M), b""):
                h.update(block)
        return h.hexdigest()
    except FileNotFoundError:
        return None


def assets():
    root = B.parent / "assets"
    paths = []
    for folder in ("avatars_classic", "generated", "textures", "fonts", "models"):
        paths.extend((root / folder).rglob("*"))
    paths.extend((root.parent/"blender").glob("*.py"))
    local=B/"clips/production_history/catalog160"
    if local.is_dir():
        paths.extend(local.rglob("*"))
    return digest([(p.relative_to(root.parent).as_posix(), sha(p)) for p in sorted(paths) if p.is_file()])


def exclusive(path, wait=False):
    """Keep the file descriptor open. OS releases ownership even after a crash."""
    path.parent.mkdir(parents=True, exist_ok=True)
    f = path.open("a+b")
    try:
        if os.name == "nt":
            import msvcrt

            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK if wait else msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(f, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
    except OSError as exc:
        f.close()
        raise RuntimeError(f"Render or update already running in {path.parent}") from exc
    return f


def benchmark_scene(folder):
    """Build a small, real production rig without creating a user episode."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "story.py").write_text(
        "import os, plan_story\nFPS, SEGMENTS, frames_of, build = plan_story.load(os.path.dirname(__file__))\n"
    )
    atomic(
        folder / "plan.json",
        dict(
            beats=[
                dict(
                    text="In this town.",
                    set="bedroom",
                    key_beat=True,
                    place={"hero": [0, 0, 0]},
                    life=[0, 0],
                    do=[],
                )
            ]
        ),
    )
    atomic(
        folder / "timings.json",
        dict(words=["In", "this", "town."], times=[[0, 0.15], [0.15, 0.3], [0.3, 0.5]], duration=0.5),
    )
    cmd = [
        sys.executable,
        str(B / "run.py"),
        str(folder / "story.py"),
        "--bake-only",
        "--fps",
        "24",
        "--out",
        str(folder),
    ]
    proc = subprocess.run(cmd, capture_output=True, env=dict(os.environ, SEG="0"), timeout=300)
    if proc.returncode:
        raise RuntimeError((proc.stdout + proc.stderr)[-1000:].decode(errors="replace"))
    return folder / "bake.json"


def read(path, default=None):
    try:
        return json.loads(Path(path).read_bytes())
    except (OSError, ValueError):
        return default


def command(*cmd):
    try:
        return subprocess.check_output(
            cmd, stderr=subprocess.DEVNULL, text=True, errors="replace", timeout=5
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def line(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return ""


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def limit():
    cpu = psutil.cpu_count() or 1
    try:
        cpu = min(cpu, len(psutil.Process().cpu_affinity()))
    except (AttributeError, psutil.Error):
        pass
    quota = line("/sys/fs/cgroup/cpu.max").split()
    if quota and quota[0].isdigit():
        cpu = min(cpu, max(1, int(quota[0]) // int(quota[1])))
    return cpu


def telemetry(path):
    ram = psutil.virtual_memory()
    total, free = ram.total, ram.available
    cap = line("/sys/fs/cgroup/memory.max")
    used = line("/sys/fs/cgroup/memory.current")
    if cap.isdigit() and used.isdigit():
        total = min(total, int(cap))
        free = min(free, max(0, int(cap) - int(used)))
    cards = []
    if shutil.which("nvidia-smi"):
        for row in command(
            "nvidia-smi",
            "--query-gpu=name,driver_version,memory.total,memory.free,utilization.gpu,temperature.gpu",
            "--format=csv,noheader,nounits",
        ).splitlines():
            cols = [s.strip() for s in row.split(",")]
            if len(cols) == 6:
                cards.append(
                    dict(
                        name=cols[0],
                        driver=cols[1],
                        **{
                            k: int(v) if v.isdigit() else None
                            for k, v in zip(("total", "free", "usage", "temp"), cols[2:])
                        },
                    )
                )
    for f in Path("/sys/class/drm").glob("card[0-9]*/device/mem_info_vram_total"):
        a, b = line(f), line(f.with_name("mem_info_vram_used"))
        if a.isdigit() and b.isdigit() and int(a) > 0:
            cards.append(
                dict(
                    name=f.parents[1].name,
                    driver=line("/sys/module/amdgpu/version"),
                    total=int(a) // M,
                    free=(int(a) - int(b)) // M,
                    usage=None,
                    temp=None,
                )
            )
    try:
        temps = [
            t.current
            for k, rows in psutil.sensors_temperatures().items()
            if k in ("coretemp", "k10temp", "amdgpu", "cpu_thermal")
            for t in rows
        ]
    except (OSError, AttributeError):
        temps = []
    try:
        power=psutil.sensors_battery()
    except (AttributeError, OSError, psutil.Error):
        power=None
    return dict(
        battery=bool(power and not power.power_plugged),
        cpu_percent=psutil.cpu_percent(),
        cpu_temp=max(temps, default=None),
        ram_mib=total // M,
        available_mib=free // M,
        swap_mib=psutil.swap_memory().free // M,
        disk_mib=shutil.disk_usage(path).free // M,
        gpus=cards,
    )


def storage(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    buf = os.urandom(M)
    with tempfile.TemporaryFile(dir=folder) as f:
        t = time.perf_counter()
        f.write(buf)
        f.flush()
        os.fsync(f.fileno())
        w = time.perf_counter()
        f.seek(0)
        f.read()
        return dict(
            write_mib_s=round(1 / (w - t), 1), cached_read_mib_s=round(1 / (time.perf_counter() - w), 1)
        )


def texture_cache(folder):
    # Reuse preview proxies across episodes. Same-name source changes invalidate both the
    # proxy and the segment fingerprint. The final always uses original files.
    sources = sorted((B.parent / "assets" / "textures").glob("*.jpg"))
    key = digest([(s.name, sha(s)) for s in sources])
    target = folder / "textures55" / key
    target.mkdir(parents=True, exist_ok=True)
    for src in sources:
        dst = target / src.name
        if dst.is_file():
            try:
                with Image.open(dst) as cached:
                    cached.verify()
                continue
            except (OSError, SyntaxError, ValueError):
                pass
        with Image.open(src) as im:
            im.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
            with tempfile.NamedTemporaryFile(dir=target, delete=False) as tmp:
                im.save(tmp, format="PNG")
            Path(tmp.name).replace(dst)
    return str(target)


def hardware(folder):
    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    h = telemetry(folder)
    exe = settings.blender_exe(False)
    cpu = next(
        (
            r.split(":")[-1].strip()
            for r in line("/proc/cpuinfo").splitlines()
            if r.startswith("model name")
        ),
        platform.processor(),
    )
    virt = command("systemd-detect-virt")
    model = line("/sys/class/dmi/id/product_name")
    adapters = command("glxinfo", "-B")
    adapters = "\n".join(r for r in adapters.splitlines() if "renderer" in r or "OpenGL version" in r)
    disk = command("lsblk", "-do", "NAME,ROTA,TRAN")
    if sys.platform == "win32":

        def ps(expr):
            return command("powershell", "-NoProfile", "-Command", expr)

        adapters = ps(
            "Get-CimInstance Win32_VideoController | Select Name,DriverVersion,AdapterRAM | ConvertTo-Json"
        )
        model = ps("(Get-CimInstance Win32_ComputerSystem).Model")
        cpu = ps("(Get-CimInstance Win32_Processor).Name") or cpu
        disk = ps("Get-PhysicalDisk | Select MediaType,BusType | ConvertTo-Json")
    elif sys.platform == "darwin":
        cpu = command("sysctl", "-n", "machdep.cpu.brand_string")
        adapters = command("system_profiler", "SPDisplaysDataType")
        disk = command("sysctl", "-n", "hw.model")
    # WMI AdapterRAM wraps at 4 GiB. Treat it as inventory, never free VRAM.
    if sys.platform == "win32" and adapters:
        try:
            raw = json.loads(adapters)
            for gpu in raw if isinstance(raw, list) else [raw]:
                name = gpu.get("Name")
                if name and all(name != card["name"] for card in h["gpus"]):
                    h["gpus"].append(
                        dict(
                            name=name,
                            driver=gpu.get("DriverVersion"),
                            total=None,
                            free=None,
                            usage=None,
                            temp=None,
                        )
                    )
        except (ValueError, AttributeError):
            pass
    if sys.platform == "darwin":
        model = disk
        for row in adapters.splitlines():
            if "Chipset Model:" in row:
                h["gpus"].append(
                    dict(
                        name=row.split(":", 1)[1].strip(),
                        driver=platform.mac_ver()[0],
                        total=None,
                        free=None,
                        usage=None,
                        temp=None,
                    )
                )
    if not virt and any(
        v in model.lower() for v in ["virtual", "vmware", "kvm", "qemu", "hvm", "hyper-v"]
    ):
        virt = model
    try:
        battery = psutil.sensors_battery()
    except (AttributeError, OSError, psutil.Error):
        battery = None
    h.update(
        cpu=cpu,
        physical=psutil.cpu_count(False),
        threads=psutil.cpu_count(),
        effective=limit(),
        os=platform.platform(),
        arch=platform.machine(),
        model=model,
        virtual=virt or ("container" if Path("/.dockerenv").exists() else None),
        power=("ac" if battery.power_plugged else "battery") if battery else None,
        device="vm/container" if virt else "portable" if battery else "desktop/server",
        adapters=adapters,
        disk_types=disk,
        io=storage(folder),
        python=platform.python_version(),
        blender=(command(exe, "--version").splitlines() or ["unknown"])[0] if exe else None,
        ffmpeg=(command("ffmpeg", "-version").splitlines() or [None])[0],
    )
    temp = Path(tempfile.gettempdir())
    scratch = storage(temp)
    h["temporary_io"] = scratch
    h["scratch"] = (
        "temporary"
        if scratch["write_mib_s"] > h["io"]["write_mib_s"] and shutil.disk_usage(temp).free > 512 * M
        else "local"
    )
    h["identity"] = digest(
        [
            h[k]
            for k in (
                "os",
                "cpu",
                "physical",
                "effective",
                "model",
                "virtual",
                "ram_mib",
                "blender",
                "adapters",
            )
        ]
        + [
            [[g["name"], g["driver"], g["total"]] for g in h["gpus"]],
            str(exe),
            os.stat(exe).st_mtime_ns if exe else None,
            os.environ.get("DRI_PRIME"),
            line("/sys/module/nvidia/version"),
            command("uname", "-r"),
            [(p.name, p.stat().st_mtime_ns) for p in Path("/usr/lib").glob("*/dri/*_dri.so")],
        ]
    )
    if h["virtual"]:
        h["device"] = "vm/container"
    atomic(folder / "hardware55.json", h)
    return h


def workload(folder, jobs, threads, probe=False, *, route="native", environment=None, timeout=900):
    scene = None if probe else benchmark_scene(folder / "scene")

    def single(n):
        out = folder / str(n)
        cmd = [
            settings.blender_exe(),
            "-b",
            "-t",
            str(max(1, threads // jobs)),
            "--python-exit-code",
            "1",
            "--python",
            str(B / "render/bench55.py"),
            "--",
            str(out),
        ]
        if probe:
            cmd.append("probe")
            if probe=="simple": cmd.append("--simple-only")
        else:
            cmd.append(str(scene))
        if route=="xvfb": cmd=["xvfb-run","-a",*cmd]
        p = subprocess.run(cmd, capture_output=True, timeout=timeout,env=dict(os.environ,**(environment or {})))
        result = read(out / "results.json")
        if p.returncode or not result:
            raise RuntimeError((p.stdout + p.stderr)[-900:].decode(errors="replace"))
        for key in result["times"]:
            with Image.open(out / (key + ".png")) as im:
                if key == "final" and im.size != (1080, 1920):
                    raise RuntimeError("Invalid final benchmark size")
                if im.convert("L").getextrema()[1] - im.convert("L").getextrema()[0] < 8:
                    raise RuntimeError("Blank EEVEE benchmark")
        return result

    start = time.monotonic()
    with ThreadPoolExecutor(jobs) as pool:
        runs = list(pool.map(single, range(jobs)))
    if any(x["device"] != runs[0]["device"] for x in runs):
        raise RuntimeError("Unstable Blender device selection")
    return dict(
        **runs[0],
        jobs=jobs,
        effective_seconds=(time.monotonic() - start) / jobs,
        final_spf=statistics.mean(r["times"].get("final", 0) for r in runs) / jobs,
    )


def software(device):
    return any(
        k in device["renderer"].lower()
        for k in ("llvmpipe", "softpipe", "swiftshader", "software", "basic render", "swrast")
    )


def ceiling(h, device):
    if software(device) or h["power"] == "battery":
        return 1
    vram = min([g["free"] for g in h["gpus"] if g["free"] is not None] or [6000])
    cap, _, _ = A.limits(h, A.kind(device["renderer"], False))
    return max(1, min(cap, h["effective"] // 2, h["available_mib"] // 3000, vram // 2500))


def profile(h, device):
    if software(device) or h["available_mib"] < 4200 or h["power"] == "battery":
        return "ECO"
    if h["virtual"]:
        return "CLOUD"
    cap = ceiling(h, device)
    return "ULTRA" if cap >= 5 else "PERFORMANCE" if cap >= 3 else "BALANCED"


def engine():
    return digest(
        [
            (p.name, hashlib.sha256(p.read_bytes()).hexdigest())
            for p in [
                B / "run.py",
                B / "tools/adaptive65.py",
                B / "tools/visual220.py",
                *sorted((B / "tools").glob("*80.py")),
                *sorted((B / "render").glob("*.py")),
                *sorted((B / "tools").glob("*55.py")),
            ]
        ]
    )


def watch(path, live=False):
    while True:
        state = read(path, {"status": "no run yet"})
        if not live:
            print(json.dumps(state, indent=2))
            return
        h = state.get("telemetry", {})
        fields = [
            state.get("profile", ""),
            state["status"],
            f"{state.get('percent', 0)}%",
            f"{state.get('finished', 0)} verified / {state.get('total_frames', 0)} frames",
            f"{len(state.get('active', []))} jobs",
            f"CPU {h.get('cpu_percent', '?')}%",
            f"RAM free {h.get('available_mib', '?')} MiB",
            f"disk free {h.get('disk_mib', '?')} MiB",
            f"ETA {state['remaining_seconds']}s" if state.get("remaining_seconds") is not None else "ETA pending",
        ]
        for g in h.get("gpus", []):
            fields.append(f"{g['name']} {g['usage']}% | VRAM free {g['free']} MiB | {g['temp']} C")
        print(" · ".join(fields), flush=True)
        if state["status"] in {"completed", "interrupted", "no run yet"}:
            return
        if not psutil.pid_exists(state.get("pid", -1)):
            print("Render process stopped. Review the error and resume.")
            return
        time.sleep(2)


def history(folder, key=None):
    records = read(folder / "performance55.json", [])
    if key is None:
        return records
    return read(folder / "devices55" / (digest(key) + ".json"), [r for r in records if r["key"] == key])


def quick_profile(folder, jobs=2):
    """Inventory only. Never start a benchmark or raise the requested sample count."""
    h = hardware(folder)
    if not h["blender"]:
        raise RuntimeError("Blender missing. Run python setup_check.py --fix")
    if jobs < 1:
        raise ValueError("Use positive --jobs")
    key = digest(["quick", h["identity"], engine(), h["power"]])
    return dict(
        revision=REVISION, versions=VERSIONS, profile="QUICK", key=key, hardware=h,
        device=dict(renderer="EEVEE auto", identity=h["identity"]),
        threads=h["effective"], jobs=min(2, jobs), reserve=0.20,
        preview=1, final=1, budget_seconds=None, render_quality="preview", fps=24,
    )


def quick_plan(counts, cfg, records, stage):
    """Estimate from matching completed work. No timings are invented on a new machine."""
    rates = [r["spf"] for r in records if r.get("key")==cfg["key"] and r.get("quality")==stage
             and r.get("jobs")==cfg["jobs"] and r.get("spf") and r.get("qc") in ("passed","review")
             and not r.get("retries") and not any(s.get("cached") or s.get("repaired_frames")
                                                 for s in r["segments"])]
    rows = [dict(beat=i, frames=n, tier="quick", cost=n, planned_samples=1)
            for i,n in enumerate(counts)]
    return dict(revision=REVISION, profile="QUICK", quality=stage, render_quality="preview",
                jobs=cfg["jobs"], fps=24, segments=rows, over_budget=False,
                estimated_disk_mib=sum(counts)*5, confidence="history" if rates else "unknown",
                estimated_seconds=round(statistics.median(rates[-10:])*sum(counts)) if rates else None)


def prepare(folder, force=False, probe_only=False):
    folder = Path(folder)
    h = hardware(folder)
    if not h["blender"]:
        raise RuntimeError("Blender missing. Run python setup_check.py --fix")
    if h["disk_mib"] < 256 or h["available_mib"] < 900:
        raise RuntimeError("Insufficient disk or memory for EEVEE benchmark")
    key = digest([h["identity"], engine(), h["power"]])
    path = folder / "benchmark55.json"
    saved = read(path, {})
    recent = [
        r
        for r in history(folder, key)
        if r["key"] == key
        and r["time"] > saved.get("time", 0)
        and r["quality"] == "final"
        and r["frames"] > 0
    ]
    slow = len(recent) >= 5 and statistics.median(
        x["spf"] for x in recent[-2:]
    ) > 1.6 * statistics.median(x["spf"] for x in recent[:-2])
    with tempfile.TemporaryDirectory(dir=None if h.get("scratch") == "temporary" else folder) as temp:
        if probe_only or (
            not force
            and not slow
            and saved.get("key") == key
            and time.time() - saved["time"] < 30 * 86400
        ):
            probe = workload(Path(temp) / "probe", 1, h["effective"], True)
            if probe_only:
                return dict(**h, eevee=probe["device"], software=software(probe["device"]))
            if probe["device"] == saved["device"]:
                tests = saved["tests"]
            else:
                tests = []
        else:
            tests = []
        if not tests:
            print(
                "V47 Measuring EEVEE on this device. First benchmark includes a 1080x1920 frame.",
                flush=True,
            )
            tests = [workload(Path(temp) / "1", 1, h["effective"])]
            device = tests[0]["device"]
            for j in range(2, ceiling(h, device) + 1):
                try:
                    trial = workload(Path(temp) / str(j), j, h["effective"])
                except (RuntimeError, subprocess.SubprocessError):
                    break
                if trial["device"] != device:
                    break
                tests.append(trial)
                if trial["effective_seconds"] >= tests[-2]["effective_seconds"] * 0.97:
                    break
            saved = dict(time=time.time(), device=device, key=key, tests=tests)
            atomic(path, saved)
    device = tests[0]["device"]
    best = min(
        (r for r in tests if r["jobs"] <= ceiling(h, device)), key=lambda r: r["effective_seconds"]
    )
    # Recent failures are stronger evidence than a short synthetic run.
    limit_jobs = best["jobs"]
    failures = read(folder / "failures55.json", [])
    if any(
        x["key"] == key
        and x["time"] > max([time.time() - 86400] + [r["time"] for r in recent])
        and x["retries"]
        for x in failures
    ):
        limit_jobs = max(1, limit_jobs - 1)
    for r in recent[-3:]:
        if r.get("retries") and r.get("jobs", 0) > 1:
            limit_jobs = min(limit_jobs, r["jobs"] - 1)
    mode = profile(h, device)
    backend = A.kind(device["renderer"], software(device))
    _, threads, reserve = A.limits(h, backend)
    cfg = dict(
        backend=backend,
        revision=REVISION,
        versions=VERSIONS,
        key=key,
        hardware=h,
        device=device,
        software=software(device),
        profile=mode,
        jobs=limit_jobs,
        threads=threads,
        reserve=max(reserve, {"ECO": 0.30, "BALANCED": 0.25}.get(mode, 0.20)),
        benchmark=best,
    )
    # Unknown free VRAM stays unknown. Never assume that every listed adapter
    # is available to Blender or add their memory together.
    cfg["gpu_inventory"] = [g.get("name") for g in h["gpus"]]
    cfg["renderer"] = device["renderer"]
    cfg["calibration"] = A.calibrate(sys.modules[__name__], folder, cfg, saved["time"], force)
    cfg["budget_seconds"] = A.budget(read(settings.SETTINGS, {}).get("render_budget_seconds"))
    for stage in A.LEVELS:
        choice = A.options(dict(tier="simple", location="auto", frames=1), cfg, [], stage, 0)[0]
        cfg[stage] = choice["planned_samples"]
    atomic(folder / "profile55.json", cfg)
    print("V65", backend, "baseline preview/final", cfg["preview"], cfg["final"], flush=True)
    print("V48", mode, device["renderer"], "jobs", cfg["jobs"], flush=True)
    return cfg


def estimate(plan, counts, cfg, records, stage="final", minimum=0, budget=None):
    if __package__:
        from .output110 import estimate as scale
    else:
        from output110 import estimate as scale
    baseline=[r for r in records if r.get("resolution")!="1440x2560"]
    return scale(_estimate(plan, counts, cfg, baseline, stage, minimum, budget),plan,stage)


def _estimate(plan, counts, cfg, records, stage, minimum, budget):
    rows = []
    if len(plan["beats"]) != len(counts) or any(n <= 0 for n in counts):
        raise ValueError("Cannot schedule an incomplete or empty beat")
    if cfg.get("profile") == "QUICK":
        return quick_plan(counts, cfg, records, stage)
    for i, (b, n) in enumerate(zip(plan["beats"], counts)):
        actors = len(b.get("place", {}))
        props = len(b.get("props", [])) + len(b.get("prop_actions", []))
        if plan.get("city_version")==160:
            actors+=sum(b.get("life",[]))+sum(g.get("n",20) for g in b.get("followers",[]))
            props+=len(b.get("store_models",[]))
        cost = (
            actors * 3
            + props
            + len(b.get("do", []))
            + 4 * bool(b.get("weather") or b.get("effects"))
            + 4 * bool(b.get("crowd"))
            + 3 * len(b.get("events110", []))
        )
        location = b.get("set", "auto")
        similar = [
            e
            for r in records
            if r["key"] == cfg["key"] and r["quality"] == "final"
            and r.get("device") == cfg["device"] and r.get("qc") in ("passed", "review")
            and not r.get("retries")
            for e in r["segments"]
            if e.get("location") == location
            and location != "auto"
            and not e.get("cached")
            and not e.get("repaired_frames")
        ]
        vertices = [e["detail"]["vertices"] for e in similar if e.get("detail", {}).get("vertices")]
        if vertices:
            cost += min(16, round(statistics.median(vertices[-10:]) / 50000))
        tier = "heavy" if cost >= 22 else "medium" if cost >= 10 else "simple"
        rows.append(dict(beat=i, location=location, actors=actors, props=props, cost=cost,
                         tier=tier, frames=n, key_beat=bool(b.get("key_beat"))))
    limit = cfg.get("budget_seconds") if budget is None else budget
    if cfg.get("mode")=="auto":
        if __package__:
            from .universal80 import plan as select
        else:
            from universal80 import plan as select
        result=select(rows,cfg,records,stage)
    else:
        result = A.schedule(rows, cfg, records, stage, minimum, limit)
    return dict(revision=REVISION, segments=rows, estimated_disk_mib=sum(counts)*5, **result)


def record(folder, result):
    with exclusive(folder / ".history55.lock", wait=True):
        atomic(folder / "performance55.json", (history(folder) + [result])[-100:])
        device = folder / "devices55" / (digest(result["key"]) + ".json")
        atomic(device, (read(device, []) + [result])[-100:])


def failure(folder, clip, cfg, current):
    with exclusive(folder / ".history55.lock", wait=True):
        path = folder / "failures55.json"
        entry = dict(
            time=time.time(),
            key=cfg["key"],
            episode=clip.name,
            jobs=cfg["jobs"],
            stage=current.get("status"),
            retries=current.get("retries", []),
            active=current.get("active", []),
        )
        atomic(path, (read(path, []) + [entry])[-100:])


def finish(folder, clip, cfg, run, qc, quality, samples):
    frames = sum(x.get("rendered_frames", x["frames"]) for x in run["segments"] if not x.get("cached"))
    predicted = read(clip / "estimate55.json", {}).get("estimated_seconds")
    partial = any(x.get("cached") or x.get("repaired_frames") for x in run["segments"])
    hourly = read(settings.SETTINGS, {}).get("render_cost_per_hour")
    result = dict(
        **run,
        revision=REVISION,
        estimated_seconds=predicted,
        resolution=read(clip / "estimate55.json", {}).get("resolution"),
        error_percent=round(100 * (run["seconds"] / predicted - 1), 1)
        if predicted and not partial
        else None,
        render_cost=round(hourly * run["seconds"] / 3600, 4)
        if isinstance(hourly, (int, float)) and hourly >= 0
        else None,
        versions=VERSIONS,
        key=cfg["key"],
        time=time.time(),
        device=cfg["device"],
        blender=cfg["hardware"]["blender"],
        cpu=cfg["hardware"]["cpu"],
        profile=cfg["profile"],
        episode=clip.name,
        mode=cfg.get("mode","adaptive" if "calibration" in cfg else "quick"),
        shading=cfg.get("render_quality") if quality=="final" else "preview",
        encoder=qc.get("encoder"),
        quality=quality,
        samples=max((s.get("samples",samples) for s in run["segments"]), default=samples),
        budget_seconds=read(clip / "estimate55.json", {}).get("budget_seconds"),
        jobs=cfg["jobs"],
        frames=frames,
        spf=run["seconds"] / frames if frames else None,
        qc=qc["status"],
        warnings=qc["warnings"],
    )
    record(folder, result)
    atomic(
        clip / "monitor55.json",
        dict(
            read(clip / "monitor55.json", {}), status="completed", remaining_seconds=0, qc=qc["status"]
        ),
    )
