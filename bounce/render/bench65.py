"""EEVEE sample sweep on a single baked frame. Run inside Blender only."""

import json
import runpy
import sys
import time
from pathlib import Path

import bpy
import gpu

out, bake, size, requested = sys.argv[sys.argv.index("--") + 1 :]
folder = Path(out)
folder.mkdir(exist_ok=True, parents=True)
times = {}
for stage, levels in (
    ("preview", (1, 2, 4, 8)),
    ("final", (6, 8, 12, 16)),
):
    if stage != requested:
        continue
    # Separate preview lighting from final GI. Warm up before timing each series.
    bpy.app.handlers.frame_change_pre.clear()
    sys.argv = [
        "blender",
        "--",
        bake,
        out,
        "--res",
        size,
        "--quality",
        stage,
        "--samples",
        str(levels[0]),
        "--frames",
        "6-6",
        "--detail55",
        "--blur",
        "0",
        "--dof",
        "0",
    ]
    runpy.run_path(
        str(Path(__file__).with_name("blender_render.py")), run_name="__main__"
    )
    scene = bpy.context.scene
    times[stage] = {}
    for n in levels:
        scene.eevee.taa_render_samples = n
        start = time.monotonic()
        bpy.ops.render.render(animation=True)
        times[stage][n] = time.monotonic() - start
        (folder / "0006.png").replace(folder / f"{stage}-{n}.png")
        print("V56", stage, n, times[stage][n], flush=True)
device = dict(
    renderer=gpu.platform.renderer_get(),
    driver=gpu.platform.version_get(),
    vendor=gpu.platform.vendor_get(),
    backend=gpu.platform.backend_type_get(),
)
(folder / f"{requested}.json").write_text(
    json.dumps(dict(device=device, times=times)), encoding="utf8"
)
