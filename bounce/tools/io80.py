"""V77–V78. Keep the previous delivery intact during encoding and storage recovery."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

M = 1024**2


def storage(folder, count, final, resolution=None):
    path = Path(folder)
    free = shutil.disk_usage(path).free // M
    # Both raw and graded PNGs may coexist. This is a warning, not a reservation.
    estimate = count * (9 if resolution=="1440x2560" else 5 if final else 1)
    if free < 256:
        raise RuntimeError(
            "Less than 256 MiB free. Free space and resume this episode."
        )
    return dict(free_mib=free, estimate_mib=estimate, warning=free < estimate + 256)


def reclaim(folder):
    # Caller holds the episode lock. Never remove user media, takes or segment checkpoints.
    path = Path(folder)
    for old in path.glob(".encode80-*.tmp.mp4"):
        if old.is_file() and not old.is_symlink():
            old.unlink()


def candidates(h):
    names = " ".join(
        [str(h.get("adapters", ""))] + [g["name"] for g in h.get("gpus", [])]
    ).lower()
    if "darwin" in h.get("os", "").lower():
        yield "h264_videotoolbox", ["-b:v", "18M", "-allow_sw", "0"]
    if "nvidia" in names:
        yield "h264_nvenc", ["-preset", "p5", "-cq", "17", "-b:v", "0"]
    if "intel" in names:
        yield "h264_qsv", ["-global_quality", "17"]
    if "amd" in names or "radeon" in names:
        yield (
            "h264_amf",
            ["-quality", "quality", "-rc", "cqp", "-qp_i", "16", "-qp_p", "18"],
        )
    yield "libx264", ["-crf", "17", "-preset", "medium"]


def encode(fdir, dest, fps, h, software=False):
    dest = Path(dest)
    errors = []
    for codec, args in candidates({} if software else h):
        options = ["-c:v", codec, "-pix_fmt", "yuv420p", *args]
        ff = ["ffmpeg", "-nostdin", "-v", "error", "-y"]
        try:
            if codec != "libx264":
                subprocess.run(
                    [
                        *ff,
                        "-f",
                        "lavfi",
                        "-i",
                        f"color=size=540x960:rate={fps}",
                        "-frames:v",
                        "2",
                        *options,
                        "-f",
                        "null",
                        "-",
                    ],
                    check=True,
                    capture_output=True,
                    timeout=10,
                )
            with tempfile.NamedTemporaryFile(
                dir=dest.parent, prefix=".encode80-", suffix=".tmp.mp4", delete=False
            ) as tmp:
                target = Path(tmp.name)
            try:
                subprocess.run(
                    [
                        *ff,
                        "-framerate",
                        str(fps),
                        "-i",
                        os.path.join(fdir, "%04d.png"),
                        *options,
                        str(target),
                    ],
                    check=True,
                    capture_output=True,
                    timeout=1800,
                )
                info = json.loads(
                    subprocess.check_output(
                        [
                            "ffprobe",
                            "-v",
                            "error",
                            "-select_streams",
                            "v:0",
                            "-show_entries",
                            "stream=codec_name,nb_frames",
                            "-of",
                            "json",
                            str(target),
                        ],
                        timeout=30,
                    )
                )["streams"][0]
                if info["codec_name"] != "h264" or int(info["nb_frames"]) != sum(
                    1 for _ in Path(fdir).glob("*.png")
                ):
                    raise ValueError("Encoded frame count or codec mismatch")
                os.replace(target, dest)
                return dict(encoder=codec, failed=errors)
            finally:
                target.unlink(missing_ok=True)
        except (subprocess.SubprocessError, ValueError, IndexError, KeyError) as exc:
            errors.append(codec)
            if codec == "libx264":
                raise RuntimeError(
                    f"Failed encoders {errors}. Check FFmpeg and free disk."
                ) from exc
