"""V46–V50, V55. Local machine measurements, EEVEE throughput and episode planning."""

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
else:
    from studio_cine import atomic
B = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(B.parent))
import settings

M = 1024**2
VERSIONS = list(range(46, 56))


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
    return dict(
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
    key = digest([(s.name, s.stat().st_size, s.stat().st_mtime_ns) for s in sources])
    target = folder / "textures55" / key
    target.mkdir(parents=True, exist_ok=True)
    for src in sources:
        dst = target / src.name
        if dst.is_file():
            continue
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


def workload(folder, jobs, threads, probe=False):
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
        p = subprocess.run(cmd, capture_output=True, timeout=900)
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
    return max(1, min(6, h["effective"] // 2, h["available_mib"] // 3000, vram // 2500))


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
            f"ETA {state.get('remaining_seconds', '?')}s",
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


def history(folder):
    return read(folder / "performance55.json", [])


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
        for r in history(folder)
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
            atomic(path, dict(time=time.time(), device=device, key=key, tests=tests))
    device = tests[0]["device"]
    best = min(
        (r for r in tests if r["jobs"] <= ceiling(h, device)), key=lambda r: r["effective_seconds"]
    )
    # Recent failures are stronger evidence than a short synthetic run.
    limit_jobs = best["jobs"]
    for r in recent[-3:]:
        if r.get("retries") and r.get("jobs", 0) > 1:
            limit_jobs = min(limit_jobs, r["jobs"] - 1)
    mode = profile(h, device)
    cfg = dict(
        versions=VERSIONS,
        key=key,
        hardware=h,
        device=device,
        software=software(device),
        profile=mode,
        jobs=limit_jobs,
        threads=h["effective"],
        reserve={"ECO": 0.30, "BALANCED": 0.25}.get(mode, 0.20),
        preview=1 if mode == "ECO" else 4 if mode == "ULTRA" else 2,
        final=8 if mode == "ULTRA" else 6,
        benchmark=best,
    )
    atomic(folder / "profile55.json", cfg)
    print("V48", mode, device["renderer"], "jobs", cfg["jobs"], flush=True)
    return cfg


def estimate(plan, counts, cfg, records):
    rows = []
    if len(plan["beats"]) != len(counts) or any(n <= 0 for n in counts):
        raise ValueError("Cannot schedule an incomplete or empty beat")
    for i, (b, n) in enumerate(zip(plan["beats"], counts)):
        actors = len(b.get("place", {}))
        props = len(b.get("props", [])) + len(b.get("prop_actions", []))
        cost = (
            actors * 3
            + props
            + len(b.get("do", []))
            + 4 * bool(b.get("weather") or b.get("effects"))
            + 4 * bool(b.get("crowd"))
        )
        tier = "heavy" if cost >= 22 else "medium" if cost >= 10 else "simple"
        prior = [
            e["seconds"] / e["frames"]
            for r in records
            if r["key"] == cfg["key"] and r["quality"] == "final"
            for e in r["segments"]
            if e["tier"] == tier and e["frames"] and not e.get("cached")
        ]
        rate = (
            statistics.median(prior[-30:])
            if prior
            else cfg["benchmark"]["times"]["final"] * {"simple": 1, "medium": 1.4, "heavy": 2}[tier]
        )
        rows.append(
            dict(
                beat=i,
                actors=actors,
                props=props,
                cost=cost,
                tier=tier,
                frames=n,
                seconds=round(n * rate, 2),
                observations=len(prior),
            )
        )
    lanes = [0.0] * cfg["jobs"]
    for row in sorted(rows, key=lambda r: -r["seconds"]):
        if row["tier"] == "heavy":
            lanes = [max(lanes) + row["seconds"]] * len(lanes)
        else:
            lanes[lanes.index(min(lanes))] += row["seconds"]
    return dict(
        segments=rows,
        estimated_seconds=round(max(lanes)),
        estimated_disk_mib=sum(counts) * 5,
        confidence="history" if rows and all(r["observations"] >= 3 for r in rows) else "provisional",
    )


def record(folder, result):
    atomic(folder / "performance55.json", (history(folder) + [result])[-100:])


def finish(folder, clip, cfg, run, qc, quality, samples):
    frames = sum(x["frames"] for x in run["segments"] if not x.get("cached"))
    result = dict(
        **run,
        versions=VERSIONS,
        key=cfg["key"],
        time=time.time(),
        device=cfg["device"],
        blender=cfg["hardware"]["blender"],
        cpu=cfg["hardware"]["cpu"],
        profile=cfg["profile"],
        episode=clip.name,
        quality=quality,
        samples=samples,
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
