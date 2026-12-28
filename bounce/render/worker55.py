"""Persistent EEVEE process. Only execute the bundled renderer, never episode code."""

import gc
import json
import runpy
import sys
import traceback
from pathlib import Path

import bpy

base = Path(__file__).resolve().parent
original = sys.path[:]
loaded = set(sys.modules)
for line in sys.stdin:
    job = json.loads(line)
    receipt = Path(job["receipt"])
    try:
        sys.argv = ["blender", "--", *job["args"]]
        runpy.run_path(str(base / "blender_render.py"), run_name="__main__")
        result = {"ok": True}
        if job.get("verify_renderer"):
            import gpu
            result["renderer"] = gpu.platform.renderer_get()
    except BaseException:
        result = {"ok": False, "error": traceback.format_exc()[-1600:]}
    finally:
        bpy.app.handlers.frame_change_pre.clear()
        sys.path[:] = original
        for k in set(sys.modules) - loaded:
            p = getattr(sys.modules.get(k), "__file__", None)
            if p and Path(p).resolve().is_relative_to(base.parents[1]):
                sys.modules.pop(k, None)
        gc.collect()
        sys.stdout.flush()
    tmp = receipt.with_suffix(".part")
    tmp.write_text(json.dumps(result))
    tmp.replace(receipt)
    if not result["ok"]:
        break
