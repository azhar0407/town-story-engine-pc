"""Run release regressions in separate interpreters. Fail closed before staging."""

import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import settings


def run():
    if not __debug__ or os.environ.get("PYTHONOPTIMIZE"):
        raise SystemExit("Enable assertions for the release tests")
    try:
        import espeakng_loader
    except ImportError:
        raise SystemExit(
            "Install the offline test dependency with python -m pip install espeakng-loader"
        ) from None
    blender = settings.blender_exe()
    checks = sorted((ROOT / "tools").glob("check_*.py"))
    checks.extend(sorted((ROOT / "bounce/tools").glob("test_*.py")))
    checks.extend([ROOT / "tools/blender_visual220.py", ROOT / "tools/smoke_render55.py"])
    env = dict(
        os.environ,
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        HF_HUB_OFFLINE="1",
        PYTHONIOENCODING="utf-8",
    )
    tests = 0
    for path in checks:
        start = time.monotonic()
        cmd = [sys.executable, str(path)]
        if path.name in ("check_world_blender.py", "blender_visual220.py"):
            cmd = [blender, "-b", "-t", "2", "--python-exit-code", "1", "-P", str(path)]
        print("Testing", path.name, flush=True)
        p = subprocess.run(
            cmd,
            cwd=ROOT,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
        )
        if p.returncode:
            print(p.stdout[-2400:])
            raise SystemExit(f"{path.name} failed (exit {p.returncode})")
        count = re.search(r"^Ran (\d+) tests? in ", p.stdout, re.M)
        if count:
            tests += int(count[1])
        if path.name in ("check_world_blender.py", "blender_visual220.py", "smoke_render55.py"):
            for line in p.stdout.splitlines():
                if line.startswith(
                    ("Built ", "Animated ", "Constructed ", "Decoded ", "V11 FINAL QC", "V11 REVIEW")
                ):
                    print(line[:150])
        print("Passed", path.name, round(time.monotonic() - start, 1), "seconds", flush=True)
    print(f"Release tests passed: {len(checks)} scripts, {tests} unittest cases", flush=True)


if __name__ == "__main__":
    run()
