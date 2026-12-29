"""Review before captions, compare shape across palettes, and link retention to real cuts."""

from pathlib import Path
import json
import sqlite3
import statistics
from PIL import Image, ImageOps, ImageDraw, ImageChops, ImageStat

if __package__:
    from . import audience45 as store
else:
    import audience45 as store


def signature(img):
    # Local contrast and gradients are robust to a different costume or global tint.
    small = ImageOps.autocontrast(
        img.convert("L").resize((13, 20), Image.Resampling.LANCZOS)
    )
    return "".join(
        "1" if small.getpixel((x, y)) > small.getpixel((x + 1, y)) else "0"
        for y in range(20)
        for x in range(12)
    )


def compare(current, prior):
    def score(row):
        old = row["image"]
        pct = sum(a == b for a, b in zip(current["image"], old)) / len(old)
        bonus = sum(
            current.get(k) == row.get(k) for k in ("blocking", "actions", "cuts")
        )
        if row.get("approximate"):
            return round(100 * pct, 1)
        return round(85 * pct + bonus * 5, 1)

    scores = sorted(
        [
            dict(
                clip=row["clip"],
                beat=row["beat"],
                score=score(row),
                approximate=row.get("approximate", False),
            )
            for row in prior
            if row["role"] == current["role"]
            and len(row["image"]) == len(current["image"])
        ],
        key=lambda v: -v["score"],
    )
    return scores[:3]


def db(clip):
    return store.root(clip) / "images110.sqlite"


def previous(clip):
    if not db(clip).exists():
        return []
    with sqlite3.connect(db(clip)) as con:
        return [
            r
            for (data,) in con.execute(
                "SELECT detail FROM images WHERE clip<>? ORDER BY rowid DESC LIMIT 40",
                (Path(clip).name,),
            )
            for r in json.loads(data)
        ]


def record(clip, rows):
    db(clip).parent.mkdir(exist_ok=True, parents=True)
    with sqlite3.connect(db(clip), timeout=30) as con:
        con.execute(
            "CREATE TABLE IF NOT EXISTS images(clip TEXT PRIMARY KEY,detail TEXT NOT NULL)"
        )
        con.execute(
            "INSERT OR REPLACE INTO images VALUES(?,?)",
            (Path(clip).name, json.dumps(rows)),
        )


def import_archive(path, clip, sections):
    """Read only already rendered, caption-free frames from an older episode."""
    rows = []
    for i, row in enumerate(sections):
        if row["role"] not in ("hook", "twist", "climax", "ending"):
            continue
        folder = path / "segs" / str(i)
        if not (folder / "bake.json").exists():
            continue
        data = json.loads((folder / "bake.json").read_bytes())
        if not data.get("frames"):
            continue
        j = len(data["frames"]) // 2
        frame = folder / "frames" / f"{j + 1:04d}.png"
        if frame.exists():
            with Image.open(frame) as im:
                rows.append(features(clip, i, row["role"], data, j, im))
    if rows:
        record(clip, rows)
    elif (path / "out.mp4").is_file():
        import_video(path / "out.mp4", clip, sections)


def features(clip, i, role, data, j, im):
    perf = data.get("performance", {})
    return dict(
        clip=Path(clip).name,
        beat=i,
        role=role,
        image=signature(im),
        cuts=[c["style"] for c in perf.get("cinematic", {}).get("cuts", [])],
        actions=[e["op"] for e in perf.get("studio110", {}).get("events", [])]
        + [a["name"] for a in data.get("events", []) if a.get("name")],
        blocking=sorted(
            [
                [round(x, 1) for x in s["loc"][:2]]
                for s in data["frames"][j].get("actors", {}).values()
                if s.get("vis")
            ]
        ),
    )


class Review:
    def __init__(self, clip):
        self.clip = Path(clip)
        self.history = previous(clip)
        self.rows = []
        self.images = []
        self.tiles = []
        self.pages = 0
        self.notes = []

    def sheet(self):
        if not self.tiles:
            return
        page = self.pages
        self.pages += 1
        sheet = Image.new("RGB", (720, 230 * ((len(self.tiles) + 1) // 2)), "#112130")
        for i, im in enumerate(self.tiles):
            sheet.paste(im, (360 * (i % 2), 230 * (i // 2)))
        sheet.save(self.clip / f"review110-{page + 1:03d}.jpg", quality=89)
        self.tiles.clear()

    def add(self, i, data, folder):
        perf = data.get("performance", {})
        s = perf.get("studio110", {})
        from importlib import import_module

        module = (
            import_module(".studio110", __package__)
            if __package__
            else import_module("studio110")
        )
        if (
            s.get("versions") != module.VERSIONS
            or s.get("beat") != i
            or s.get("frames") != len(data["frames"])
        ):
            raise ValueError(f"Beat {i}: incomplete Studio V110 evidence")
        frames = data["frames"]
        cine = perf["cinematic"]
        n = len(frames)
        notes = list(s["notes"])
        row = dict(
            beat=i,
            role=s["role"],
            text=s.get("text", ""),
            start=s["start"],
            end=s["start"] + n / data["fps"],
            cuts=cine["cuts"],
            events=[
                dict(
                    op=e["op"],
                    word=e["at"],
                    who=e.get("who"),
                    id=e.get("id"),
                    end=round(s["start"] + e["t"] + e["duration"], 4),
                    time=round(s["start"] + e["t"], 4),
                )
                for e in s["events"]
            ],
            notes=notes,
        )
        self.rows.append(row)
        events = s["evidence"] or [
            dict(op="beat", samples=[dict(frame=j) for j in (1, n // 2 + 1, n)])
        ]
        for k, event in enumerate(events):
            tile = Image.new("RGB", (360, 230), "#102237")
            sample = []
            for j, pt in enumerate(event["samples"]):
                idx = pt["frame"]
                with Image.open(folder / f"{idx:04d}.png") as source:
                    img = source.convert("RGB").resize(
                        (118, 210), Image.Resampling.LANCZOS
                    )
                tile.paste(img, (120 * j, 18))
                sample.append(img)
                if (
                    k == 0
                    and j == 1
                    and (s["role"] in ("hook", "twist", "climax", "ending") or i == 0)
                ):
                    feature = features(self.clip, i, s["role"], data, idx - 1, img)
                    self.images.append(feature)
                    row["nearest"] = compare(feature, self.history)
                    if row["nearest"] and row["nearest"][0]["score"] >= 90:
                        notes.append("similar shot: vary route, placement or viewpoint")
            delta = ImageStat.Stat(
                ImageChops.difference(sample[0], sample[-1]).convert("L")
            ).mean[0]
            if delta < 1 and s["events"]:
                notes.append("minimal image change: inspect " + event["op"])
            title = f"b{i} {event['op']}   " + " / ".join(
                str(pt["frame"]) for pt in event["samples"]
            )
            ImageDraw.Draw(tile).text((5, 1), title, fill="#b9f2e8")
            self.tiles.append(tile)
            if len(self.tiles) == 6:
                self.sheet()
        self.notes.extend(f"V110 b{i} {note}" for note in notes)

    def finish(self):
        self.sheet()
        result = dict(
            beats=self.rows,
            images=self.images,
            review_first=[r["beat"] for r in self.rows if r["notes"]],
            evidence_pages=self.pages,
            history_images=len(self.history),
        )
        store.atomic(self.clip / "review110.json", result)
        return result


def link(clip, a, b):
    path = clip / "review110.json"
    if not path.is_file():
        return []
    rows = json.loads(path.read_bytes())["beats"]
    return [
        dict(
            beat=r["beat"],
            role=r["role"],
            text=r.get("text", ""),
            cues=[
                e for e in r["events"] if e["time"] < b and e.get("end", e["time"]) >= a
            ],
            actions=[
                e["op"]
                for e in r["events"]
                if e["time"] < b and e.get("end", e["time"]) >= a
            ],
            camera=[c["style"] for c in r["cuts"] if a <= r["start"] + c["at"] < b],
        )
        for r in rows
        if r["start"] < b and r["end"] > a
    ]


def summary(catalog, window_days):
    groups = {}
    for row in catalog.values():
        if row.get("views", 0) <= 0:
            continue
        for d in row.get("largest_drops", []):
            for beat in d.get("direction", []):
                for style in [*beat["actions"], *beat["camera"]]:
                    groups.setdefault(style, {}).setdefault(
                        row["clip"], d["drop_points"]
                    )
    return dict(
        observation_days=window_days,
        interpretation="Selected declines only. Association is not causation.",
        groups=[
            dict(
                cue=key,
                episodes=len(values),
                median_drop=statistics.median(values.values()),
                range_points=[min(values.values()), max(values.values())],
                examples=list(values)[:3],
                sparse=len(values) < 3 or not window_days,
            )
            for key, values in sorted(groups.items())
        ],
    )


def import_video(path, clip, sections=()):
    """An MP4 has no blocking data. Treat its inferred milestones as approximate."""
    import cv2

    if not path.is_file() or path.suffix.lower() != ".mp4":
        raise ValueError("Expected a local MP4")
    cap = cv2.VideoCapture(str(path.resolve()))
    rows = []
    try:
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        if n <= 0 or fps <= 0:
            raise ValueError(f"Unreadable video {path.name}")
        points = [
            (i, r["role"], (r["start"] + r["end"]) * fps / 2)
            for i, r in enumerate(sections)
            if r.get("start") is not None
            and r.get("end") is not None
            and r["role"] in ("hook", "twist", "climax", "ending")
        ]
        if not points:
            points = [
                (None, role, n * f)
                for role, f in (
                    ("hook", 0.02),
                    ("twist", 0.68),
                    ("climax", 0.85),
                    ("ending", 0.98),
                )
            ]
        for i, role, j in points:
            cap.set(cv2.CAP_PROP_POS_FRAMES, min(n - 1, max(0, int(j))))
            ok, bgr = cap.read()
            if not ok:
                raise ValueError(f"Cannot read {role} in {path.name}")
            im = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
            rows.append(
                dict(
                    clip=Path(clip).name,
                    beat=i,
                    role=role,
                    image=signature(im),
                    approximate=True,
                    second=round(j / fps, 3),
                )
            )
    finally:
        cap.release()
    record(clip, rows)
    return len(rows)
