"""Opt-in offline EEVEE -> repair -> H.264/AAC -> decoded QC, no production approval."""

from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "bounce/tools"), str(ROOT)]
import dispatch55 as D
import render55 as R
import plan_story
import post
from final_qc import inspect
from regression_fixtures import speech


def smoke(clip):
    R.benchmark_scene(clip)
    cfg = dict(jobs=1, threads=R.limit(), reserve=0.3, profile="ECO")
    stamp = dict(
        res="144x256",
        quality="preview",
        dof=0,
        samples=1,
        fps=24,
        versions=R.VERSIONS,
        revision=R.REVISION,
    )
    row = dict(beat=0, frames=12, cost=1, tier="simple")
    estimate = dict(segments=[row], estimated_seconds=120)

    def run():
        return D.dispatch(clip, cfg, estimate, [0], [stamp], False)["segments"][0]

    run()
    segment = clip / "segs/0"
    frames = segment / "frames"
    control = (frames / "0001.png").stat().st_mtime_ns
    (frames / "0006.png").write_bytes(b"interrupted")
    assert run()["repaired_frames"] == [6]
    assert (frames / "0001.png").stat().st_mtime_ns == control and run()["cached"]
    import motion_review55

    scene = R.read(segment / "bake.json")
    motion_review55.observe(scene, 0, {}, [])
    assert R.read(segment / "benchmark.json")["detail"]["vertices"] > 0
    speech(clip / "offline.wav")
    post.encode(str(frames), str(clip / "silent.mp4"), 24)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(clip / "silent.mp4"),
            "-i",
            str(clip / "offline.wav"),
            "-t",
            "0.5",
            "-af",
            "volume=13dB,alimiter=limit=0.75:level=false",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            str(clip / "test.mp4"),
        ],
        check=True,
    )
    qc = inspect(clip, clip / "test.mp4", (144, 256))
    assert qc["frames"] == 12 and qc["fps"] == 24
    print("Decoded offline smoke test, not a delivery.", qc["status"])


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        smoke(Path(temp) / "offline")
