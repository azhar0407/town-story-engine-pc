"""Roblox .mesh parser (versions 1.x - 7.00). Pure Python except v7.

parse_mesh(bytes) -> dict(version, verts[(x,y,z)], normals, uvs[(u,v)], colors, faces[(a,b,c)])
UVs are returned exactly as stored (v=0 at the TOP of the image).

v6.00: COREMESH container, uncompressed 40-byte vertex records.
v7.00: COREMESH container holding a single Draco bitstream; decoding needs
the DracoPy package (pip install DracoPy). Without it, v7 raises MeshError
naming the missing package instead of a bare unsupported-version error.
"""
import re
import struct


class MeshError(Exception):
    pass


def _parse_v1(data, version):
    text = data.decode("latin-1")
    lines = text.split("\n", 2)
    nfaces = int(lines[1].strip())
    nums = re.findall(r"\[([^\]]*)\]", lines[2])
    scale = 0.5 if version == "1.00" else 1.0
    verts, normals, uvs, faces = [], [], [], []
    for i in range(nfaces * 3):
        p = [float(x) for x in nums[i * 3].split(",")]
        n = [float(x) for x in nums[i * 3 + 1].split(",")]
        t = [float(x) for x in nums[i * 3 + 2].split(",")]
        verts.append((p[0] * scale, p[1] * scale, p[2] * scale))
        normals.append(tuple(n))
        uvs.append((t[0], 1.0 - t[1]))
    for i in range(nfaces):
        faces.append((i * 3, i * 3 + 1, i * 3 + 2))
    return dict(version=version, verts=verts, normals=normals, uvs=uvs,
                colors=None, faces=faces)


def _read_verts(data, off, n, size):
    if off < 0 or n < 0 or size < 32 or off + n * size > len(data):
        raise MeshError("vertex section out of bounds (off=%d n=%d size=%d len=%d)"
                        % (off, n, size, len(data)))
    verts, normals, uvs, colors = [], [], [], ([] if size >= 40 else None)
    for i in range(n):
        o = off + i * size
        px, py, pz, nx, ny, nz, u, v = struct.unpack_from("<8f", data, o)
        verts.append((px, py, pz))
        normals.append((nx, ny, nz))
        uvs.append((u, v))
        if colors is not None:
            colors.append(tuple(data[o + 36:o + 40]))
    return verts, normals, uvs, colors


def _read_faces(data, off, nf, nv):
    if off < 0 or nf < 0 or off + nf * 12 > len(data):
        raise MeshError("face section out of bounds (off=%d nf=%d len=%d)"
                        % (off, nf, len(data)))
    faces = [struct.unpack_from("<3I", data, off + i * 12) for i in range(nf)]
    for f in faces:
        if max(f) >= nv:
            raise MeshError("face index %d out of range (verts=%d)" % (max(f), nv))
    return faces


def _parse_coremesh(data, version):
    # Layout (file offsets, version line is 13 bytes):
    #   13..21  "COREMESH" magic
    #   21..29  reserved / header fields (not needed for geometry)
    #   29      u32: v6 numVerts | v7 Draco blob length
    #   33      v6: numVerts x 40-byte records, then u32 numFaces, then faces
    #           v7: raw Draco bitstream starting with b"DRACO"
    if len(data) < 33 or data[13:21] != b"COREMESH":
        raise MeshError("mesh v%s: missing COREMESH magic" % version)
    (count,) = struct.unpack_from("<I", data, 29)
    if version.startswith("6."):
        nv = count
        verts, normals, uvs, colors = _read_verts(data, 33, nv, 40)
        p = 33 + nv * 40
        if p + 4 > len(data):
            raise MeshError("mesh v6: truncated before face count")
        (nf,) = struct.unpack_from("<I", data, p)
        faces = _read_faces(data, p + 4, nf, nv)
        return dict(version=version, verts=verts, normals=normals, uvs=uvs,
                    colors=colors, faces=faces)
    # v7: Draco blob
    blob_len = count
    if blob_len <= 0 or 33 + blob_len > len(data):
        raise MeshError("mesh v7: Draco blob length %d out of bounds (len=%d)"
                        % (blob_len, len(data)))
    blob = data[33:33 + blob_len]
    if not blob.startswith(b"DRACO"):
        raise MeshError("mesh v7: payload is not a Draco bitstream")
    try:
        import DracoPy
    except ImportError:
        raise MeshError(
            "mesh v7.00 is Draco-compressed and needs the DracoPy package: "
            "pip install DracoPy (in the studio venv), then retry")
    try:
        m = DracoPy.decode(blob)
    except Exception as e:
        raise MeshError("mesh v7: Draco decode failed: %s" % e)
    verts = [tuple(float(x) for x in p[:3]) for p in m.points]
    faces = [tuple(int(x) for x in f[:3]) for f in m.faces]
    nv = len(verts)
    for f in faces:
        if f and max(f) >= nv:
            raise MeshError("mesh v7: face index out of range")
    def _attr(name, width, default):
        arr = getattr(m, name, None)
        if arr is None or len(arr) != nv:
            return [default] * nv
        return [tuple(arr[i][:width]) for i in range(nv)]
    normals = [(float(a), float(b), float(c)) for a, b, c in
               _attr("normals", 3, (0.0, 1.0, 0.0))]
    uvs = [(float(a), float(b)) for a, b in _attr("tex_coord", 2, (0.0, 0.0))]
    raw_colors = getattr(m, "colors", None)
    if raw_colors is not None and len(raw_colors) == nv:
        colors = []
        for c in raw_colors:
            c = tuple(int(x) for x in c)
            colors.append(c if len(c) >= 4 else c + (255,) * (4 - len(c)))
    else:
        colors = None
    return dict(version=version, verts=verts, normals=normals, uvs=uvs,
                colors=colors, faces=faces)


def parse_mesh(data):
    if not data.startswith(b"version "):
        raise MeshError("not a Roblox mesh: %r" % data[:16])
    if len(data) < 13:
        raise MeshError("truncated mesh header")
    version = data[8:12].decode()
    if version.startswith("1."):
        return _parse_v1(data, version)
    if version[0] in "67":
        return _parse_coremesh(data, version)
    off = data.index(b"\n") + 1
    major = version[0]
    if major == "2":
        hsize, vsize, fsize, nv, nf = struct.unpack_from("<HBBII", data, off)
        lods = None
    elif major == "3":
        hsize, vsize, fsize, lsize, nlods, nv, nf = struct.unpack_from("<HBBHHII", data, off)
    elif major in "45":
        hsize, lodtype, nv, nf, nlods, nbones, bnsize, nsub, nhq, _ = struct.unpack_from(
            "<HHIIHHIHBB", data, off)
        vsize, fsize = 40, 12
    else:
        raise MeshError("unsupported mesh version %s" % version)
    p = off + hsize
    verts, normals, uvs, colors = _read_verts(data, p, nv, vsize)
    p += nv * vsize
    if major in "45" and nbones > 0:
        p += nv * 8
    faces = _read_faces(data, p, nf, nv)
    p += nf * fsize
    if major != "2" and nlods >= 2:
        if p + nlods * 4 <= len(data):
            lod = struct.unpack_from("<%dI" % nlods, data, p)
            if 0 <= lod[0] < lod[1] <= nf:
                faces = faces[lod[0]:lod[1]]  # highest quality LOD only
    return dict(version=version, verts=verts, normals=normals, uvs=uvs,
                colors=colors, faces=faces)


if __name__ == "__main__":
    import sys
    for path in sys.argv[1:]:
        m = parse_mesh(open(path, "rb").read())
        xs = [v[0] for v in m["verts"]]; ys = [v[1] for v in m["verts"]]; zs = [v[2] for v in m["verts"]]
        us = [t[0] for t in m["uvs"]]; vs = [t[1] for t in m["uvs"]]
        print("%s v%s verts=%d faces=%d  x[%.2f,%.2f] y[%.2f,%.2f] z[%.2f,%.2f]  u[%.3f,%.3f] v[%.3f,%.3f]" % (
            path.replace("\\", "/").split("/")[-1], m["version"], len(m["verts"]), len(m["faces"]),
            min(xs), max(xs), min(ys), max(ys), min(zs), max(zs), min(us), max(us), min(vs), max(vs)))
