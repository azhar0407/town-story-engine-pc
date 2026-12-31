"""Release regression from an offline test script through EEVEE -> repair -> H.264/AAC -> decoded QC, no production approval."""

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
    import soundfile as sf
    from scipy.signal import resample_poly
    import grade, frame_qc, voice55

    sys.path.insert(0, str(ROOT / "audio_tools"))
    import narrate

    clip.mkdir(parents=True)
    script = "In this town I jump."
    (clip / "script.txt").write_text(script)
    (clip / "story.py").write_text(
        "import os,plan_story\nFPS,SEGMENTS,frames_of,build=plan_story.load(os.path.dirname(__file__))\n"
    )
    (clip / "audio").mkdir()
    wav = clip / "audio/vo.wav"
    speech(wav, script.encode())
    pcm, sr = sf.read(wav)
    timing = voice55.measure(resample_poly(pcm, narrate.SR, sr), script.split())
    R.atomic(clip / "timings.json", timing)
    R.atomic(
        clip / "plan.json",
        dict(
            beats=[
                dict(
                    text=script,
                    set="bedroom",
                    key_beat=True,
                    place={"hero": [0, 0, 0]},
                    life=[0, 0],
                    do=[dict(who="hero", do="jump", at=0.03, height=1.3)],
                )
            ]
        ),
    )
    count = round(timing["duration"] * 24)
    print("Offline words", timing["times"], "frames", count, flush=True)
    import universal80, io80
    cfg = universal80.profile(clip.parent / "history", jobs=1)
    estimate = R.estimate(R.read(clip / "plan.json"), [count], cfg, [], "preview")
    selected = estimate["segments"][0]["planned_samples"]
    assert selected >= 1 and (cfg["profile"] != "QUICK" or selected == 1)
    import visual220
    stamp = dict(visual220=visual220.identity(visual220.budget(cfg)),
        res="144x256",
        quality="preview",
        dof=0,
        samples=selected,
        fps=24,
        versions=R.VERSIONS,
        revision=R.REVISION,
    )

    def run():
        return D.dispatch(clip, cfg, estimate, [0], [stamp], False)["segments"][0]

    assert run()["samples"] == selected
    segment = clip / "segs/0"
    frames = segment / "frames"
    look=R.read(segment / "render_stamp.json")["surface220"]
    assert visual220.evidence(look,stamp["visual220"]["budget"]) and look["rim_materials"]
    control = (frames / "0001.png").stat().st_mtime_ns
    (frames / "0006.png").write_bytes(b"interrupted")
    assert run()["repaired_frames"] == [6]
    assert (frames / "0001.png").stat().st_mtime_ns == control and run()["cached"]
    import motion_review55

    scene = R.read(segment / "bake.json")
    motion_review55.observe(scene, 0, {}, [])
    assert R.read(segment / "benchmark.json")["detail"]["vertices"] > 0
    graded = clip / "frames"
    graded.mkdir()
    grade.grade_files([(str(p), str(graded / p.name)) for p in frames.glob("*.png")], jobs=1)
    frame_qc.require(clip, expected=count)
    caps = [[t[0], t[1], w, post.caption_style(w)] for t, w in zip(timing["times"], timing["words"])]
    post.captions(str(graded), dict(captions=caps, fps=24))
    io80.encode(graded, clip / "silent.mp4", 24, cfg["hardware"])
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-i",
            str(clip / "silent.mp4"),
            "-i",
            str(wav),
            "-t",
            str(timing["duration"]),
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
    assert qc["frames"] == count and qc["fps"] == 24
    assert qc["v220"]["frames"]==count and qc["v220"]["median_luma"]>0
    assert qc["v190"]["audio"] and qc["v190"]["visual_mae"] is not None
    assert "contrast" in qc["v190"]["first"]
    print("Decoded offline smoke test, not a delivery.", qc["status"])


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        smoke(Path(temp) / "offline")
