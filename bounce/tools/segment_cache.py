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
    for path in sorted(map(str, inputs)):
        p = Path(path)
        digest.update(path.encode() + b"\0" + (p.read_bytes() if p.is_file() else b""))
    return digest.hexdigest()
