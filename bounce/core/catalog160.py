"""Verified R6 wardrobe shared by planning, inspection and Blender."""

import hashlib
import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "assets/avatars_classic"
LOCAL = ROOT / "bounce/clips/production_history/catalog160"
SLOTS = {8, 41, 42, 43, 44, 45, 46, 47}


def digest(path):
    raw = path.read_bytes()
    if path.suffix == ".json":
        raw = raw.replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def record(spec, directory, items):
    shirt, pants = spec["shirt"], spec["pants"]
    ids = spec["accessories"]
    if (
        items[shirt][0] != 11
        or items[pants][0] != 12
        or any(items[i][0] not in SLOTS for i in ids)
    ):
        raise ValueError("Incorrect Roblox classic catalog slot")
    rig = json.loads((directory / "avatar.json").read_bytes())
    if rig.get("rig") != "R6" or rig["parts"]["Torso"]["texture"] != "body.png":
        raise ValueError("Expected classic R6 body")
    import math

    for accessory in rig["accessories"]:
        if (
            accessory["part"] not in rig["parts"]
            or not accessory["verts"]
            or any(
                len(point) != 3
                or any(not math.isfinite(v) or abs(v) > 8 for v in point)
                for point in accessory["verts"]
            )
        ):
            raise ValueError("Invalid R6 attachment bounds")
    if sorted(x["id"] for x in rig["accessories"]) != sorted(ids):
        raise ValueError("Incomplete R6 accessories")
    textures = {x["texture"] for x in rig["accessories"] if x["texture"]}
    if any(Path(t).name != t for t in textures):
        raise ValueError("Unsafe accessory path")
    return dict(
        shirt=shirt,
        pants=pants,
        accessories=ids,
        skin=spec["body_colors"]["head"],
        files={
            f: digest(directory / f)
            for f in sorted({"body.png", "avatar.json", *textures})
        },
    )


def library():
    if __package__:
        from .catalog_snapshot160 import ITEMS, LOOKS
    else:
        from catalog_snapshot160 import ITEMS, LOOKS
    return ITEMS, LOOKS


def entry(key):
    if key in library()[1]:
        return BASE / key, library()[1][key]
    if not key.startswith("local160_") or not key.replace("_", "").isalnum():
        raise ValueError(f"Unverified Roblox look {key}")
    directory = LOCAL / key
    receipt = json.loads((directory / "receipt.json").read_bytes())
    d = receipt["look"]
    items = receipt["items"]
    for i, types in [
        (d["shirt"], {11}),
        (d["pants"], {12}),
        *((a, SLOTS) for a in d["accessories"]),
    ]:
        if (
            type(i) != int
            or i <= 0
            or items[str(i)][0] not in types
            or not items[str(i)][2]
        ):
            raise ValueError("Invalid Roblox import receipt")
    if not {"body.png", "avatar.json"} <= set(d["files"]):
        raise ValueError("Missing atlas or rig receipt")
    return directory, d


@lru_cache(maxsize=2048)
def _hash(path, size, mtime, ctime):
    return digest(path)


def verify(key):
    directory, d = entry(key)
    for f, h in d["files"].items():
        p = directory / f
        if p.parent != directory:
            raise ValueError("Invalid catalog path")
        st = p.stat()
        if _hash(p, st.st_size, st.st_mtime_ns, st.st_ctime_ns) != h:
            raise ValueError(f"Catalog integrity failure {key}/{f}")
    return d


def bind(head, look):
    h = verify(head)
    d = verify(look)
    return dict(
        head=head,
        look=look,
        shirt=d["shirt"],
        pants=d["pants"],
        accessories=h["accessories"],
        atlas=d["files"]["body.png"],
        rig=h["files"]["avatar.json"],
    )


def resolve(binding):
    head, look = binding["head"], binding["look"]
    if bind(head, look) != binding:
        raise ValueError("Catalog receipt mismatch")
    hd, h = entry(head)
    ld, d = entry(look)
    return str(hd), str(ld), (d["skin"], h["skin"])


def model(asset):
    if type(asset) != int or asset <= 0:
        raise ValueError("Use numeric Creator Store ID")
    directory = LOCAL / "models" / str(asset)
    d = json.loads((directory / "receipt.json").read_bytes())
    if (
        d["id"] != asset
        or d["item"][0] != 10
        or not {"model.json", "model.npz"} <= set(d["files"])
    ):
        raise ValueError("Invalid Creator Store receipt")
    for f, h in d["files"].items():
        p = directory / f
        st = p.stat()
        if (
            p.parent != directory
            or _hash(p, st.st_size, st.st_mtime_ns, st.st_ctime_ns) != h
        ):
            raise ValueError("Model integrity failure")
    return d
