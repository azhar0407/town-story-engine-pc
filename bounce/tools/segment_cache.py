"""Stable per-segment cache keys for story renders."""
import hashlib
import json
from pathlib import Path


def fingerprint(plan, segments, index, inputs=()):
    digest = hashlib.sha256(b"segment-render-1")
    digest.update(json.dumps({k: v for k, v in plan.items() if k != "beats"},
                             sort_keys=True, default=str).encode())
    digest.update(json.dumps(segments[index], sort_keys=True, default=str).encode())
    beats = plan.get("beats", [])
    relevant = beats[:index + 1] if plan.get("continuity", True) else beats[index:index + 1]
    digest.update(json.dumps(relevant, sort_keys=True, default=str).encode())
    # Keep the cache portable across mount points. Preserve input roles and content.
    root = Path(__file__).resolve().parents[2]
    def identity(p):
        p=p.resolve()
        if p.is_relative_to(root) and "clips" not in p.parts:
            return p.relative_to(root).as_posix()
        return "/".join(p.parts[-2:])
    for p in sorted(map(Path,inputs), key=identity):
        digest.update(identity(p).encode() + b"\0" + (p.read_bytes() if p.is_file() else b""))
    return digest.hexdigest()
