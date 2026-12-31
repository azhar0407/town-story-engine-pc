"""Local, opt-in CSV ingestion. Never contact YouTube or infer a channel's performance from missing data."""

import csv
import io
import json
import math
import os
import re
import sqlite3
import statistics
import tempfile
from collections import defaultdict
from pathlib import Path

BANDS = {"A": (35, 45), "B": (50, 65), "C": (70, 90), "D": (110, 145)}
GENRES = {
    "auto": (55, 75),
    "comedy": (30, 45),
    "weird": (35, 50),
    "romance": (45, 65),
    "mystery": (55, 85),
    "horror": (50, 75),
    "betrayal": (60, 90),
    "drama": (75, 110),
    "adventure": (100, 150),
}
METRICS = ("views", "engaged", "stayed", "swiped", "avd", "apv", "likes", "comments", "shares", "subscribers")
HEADERS = {
    "id": "video id|content|video|id video|konten",
    "clip": "episode|clip name",
    "title": "video title|judul video",
    "duration": "duration seconds|duration sec|durasi|durasi detik",
    "engaged": "engaged views|penayangan interaktif|penayangan yang berinteraksi|tayangan terlibat",
    "trial": "trial id|short trial",
    "published": "video publish time|published at|tanggal publikasi",
    "position_percent": "position|position percent|elapsed video time|elapsed video time percentage|video position|video position percent|video progress|persentase posisi|posisi video",
    "watch_ratio": "audience watch ratio|audiencewatchratio",
    "views": "views|penayangan|jumlah penayangan",
    "stayed": "stayed to watch|viewed|how many chose to view|viewed vs swiped away|tetap menonton|memilih untuk menonton",
    "swiped": "swiped away|digeser",
    "avd": "average view duration|average view duration seconds|rata rata durasi tonton|durasi tonton rata rata",
    "apv": "average percentage viewed|persentase rata rata ditonton|rata rata persentase ditonton",
    "likes": "likes|suka",
    "comments": "comments added|komentar",
    "shares": "shares|dibagikan",
    "subscribers": "subscribers gained|subscriber yang diperoleh|subscriber",
    "genre": "theme|tema",
    "hook": "hook type",
    "ending": "ending type",
    "slot": "experiment slot",
    "seconds": "timestamp|elapsed seconds|video time|detik",
    "elapsed": "elapsed video time ratio|elapsed ratio|elapsedvideotimeratio",
    "retention": "audience retention|absolute audience retention|retention percent|retensi penonton",
}


def atomic(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
    os.replace(f.name, path)


def root(clip):
    return Path(clip).resolve().parent / "production_history"


def load(clip):
    path = root(clip) / "story45.sqlite"
    if not path.is_file():
        return []
    with sqlite3.connect(path) as db:
        return [
            json.loads(row[0])
            for row in db.execute(
                "SELECT detail FROM stories WHERE name<>? ORDER BY rowid DESC", (Path(clip).name,)
            )
        ]


def record(clip, report):
    """One record per completed clip. The feature vector contains no narration or voice data."""
    folder = root(clip)
    folder.mkdir(exist_ok=True, parents=True)
    record = dict(
        report["signature"],
        clip=Path(clip).name,
        genre=report["genre"],
        slot=report["slot"],
        duration=report["actual_seconds"],
        sections=report["sections"],
    )
    with sqlite3.connect(folder / "story45.sqlite", timeout=30) as db:
        db.execute("CREATE TABLE IF NOT EXISTS stories(name TEXT UNIQUE,detail TEXT NOT NULL)")
        db.execute("INSERT OR REPLACE INTO stories VALUES(?,?)", (record["clip"], json.dumps(record)))


def experiment():
    # Each block includes all four bands. Each band sees the same three genres.
    return [
        dict(
            slot=i + 1,
            block=i // 4 + 1,
            group=g,
            range_seconds=BANDS[g],
            target_seconds=round(sum(BANDS[g]) / 2),
            genre=("mystery", "adventure", "drama")[(i // 4 + "ABCD".index(g)) % 3],
        )
        for i, g in enumerate("ACBDDBACBCDA")
    ]


def norm(label):
    return re.sub(r"[^a-z0-9]+", " ", label.lower()).strip()


def rows(path, default_id=None):
    raw = Path(path).read_text(encoding="utf-8-sig")
    line = raw.splitlines()[0] if raw.strip() else ""
    delim = max(",;\t", key=line.count)
    reader = csv.DictReader(io.StringIO(raw), delimiter=delim)
    aliases = {norm(s): key for key, values in HEADERS.items() for s in [key, *values.split("|")]}
    # A percent sign in a CSV header is significant even when the values are bare numbers.
    fields=[aliases.get(norm(k)) for k in reader.fieldnames or []]
    for k in reader.fieldnames or []:
        if "%" in k and aliases.get(norm(k)) in ("elapsed","seconds"):
            aliases[norm(k)]="position_percent"
    if default_id is not None and "id" not in fields and "clip" not in fields:
        if not default_id: raise ValueError("A curve without a video ID needs a one-video table")
    known=[aliases[norm(k)] for k in reader.fieldnames or [] if norm(k) in aliases]
    if len(known)!=len(set(known)):raise ValueError("Duplicate or ambiguous CSV header")
    for n, row in enumerate(reader, 2):
        if None in row:
            raise ValueError(f"CSV line {n} has extra columns")
        result = {
            aliases[norm(k)]: v.strip()
            for k, v in row.items()
            if norm(k) in aliases and v and v.strip() not in ("", "-", "—", "N/A")
        }
        if any(result.get(k, "").lower() in ("total", "jumlah") for k in ("id", "title")):
            continue
        if default_id and "id" not in fields and "clip" not in fields:
            result["id"]=default_id
        if not result.get("id") and not result.get("clip"):
            raise ValueError(f"CSV line {n} needs Content / video_id or clip")
        yield result, delim


def number(value, delim, field):
    v = value.strip().replace("\u00a0", "").replace(" ", "").rstrip("%")
    if ":" in v and field in ("duration", "avd", "seconds"):
        parts = v.split(":")
        if len(parts) not in (2, 3) or any(not 0 <= float(x) < 60 for x in parts[1:]):
            raise ValueError("Invalid clock " + value)
        out = sum(float(x) * 60**i for i, x in enumerate(reversed(parts)))
    else:
        if delim == ";" and "," in v:
            v = v.replace(".", "").replace(",", ".")
        elif "," in v:
            if re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", v):
                v = v.replace(",", "")
            else:
                v = v.replace(",", ".")
        out = float(v)
    if not math.isfinite(out) or out < 0 or (field in ("stayed", "swiped") and out > 100):
        raise ValueError(f"Invalid {field} value")
    if field in ("views", "engaged", "shares", "likes", "comments", "slot") and not out.is_integer():
        raise ValueError("Expected count for " + field)
    return out


def comparable(row):
    return row.get("views",0)>0 and "stayed" in row and "apv" in row


def summarize(data):
    def median(values):
        return round(statistics.median(values), 3) if values else None

    grouped = {}
    for key in ("genre", "band", "hook", "ending", "group"):
        bins = defaultdict(list)
        for row in data:
            if row.get(key):
                bins[row[key]].append(row)
        grouped[key] = {}
        for label, items in bins.items():
            stats = {
                m: median([r[m] for r in items if m in r])
                for m in METRICS
                + ("shares_per_1000", "likes_per_1000", "comments_per_1000", "subs_per_1000", "duration")
            }
            paired = [
                (r["stayed"] + min(100, r["apv"])) / 2 for r in items if comparable(r)
            ]
            grouped[key][label] = dict(
                stats, videos=len(items), paired=len(paired), comparison=median(paired)
            )
    # Do not compare a single outlier or combine missing denominators with measured zeros.
    best = {}
    for field, values in grouped.items():
        eligible = [k for k, v in values.items() if v["paired"] >= 3]
        if len(eligible) > 1:
            top = max(eligible, key=lambda k: values[k]["comparison"])
            if sum(values[k]["comparison"] == values[top]["comparison"] for k in eligible) == 1:
                best[field] = top
    return grouped, best


def learn(clips, table, retention=None, mapping=None, window_days=None):
    if window_days is not None and (type(window_days) is not int or window_days<=0):
        raise ValueError("Use a positive observation window")
    if __package__:
        from . import review110
    else:
        import review110
    if __package__:
        from . import retention190
    else:
        import retention190
    ref = Path(clips) / "_analytics_"
    history = {r["clip"]: r for r in load(ref)}
    links = {}
    if mapping:
        for r, _ in rows(mapping):
            if not r.get("id") or not r.get("clip") or r["id"] in links:
                raise ValueError("Use unique video_id,clip pairs")
            links[r["id"]] = r
    catalog = {}
    seen_clips = set()
    slots = set()
    for row, sep in rows(table):
        ident = row.get("id") or row["clip"]
        if ident in catalog:
            raise ValueError("Duplicate video " + ident)
        row = {**links.get(ident, {}), **row}
        clip = row.get("clip", ident)
        if clip in seen_clips:
            raise ValueError("Duplicate clip "+clip)
        seen_clips.add(clip)
        local = history.get(clip, {})
        item = dict(clip=clip, matched=bool(local))
        for key in ("title","published","trial"):
            if row.get(key):item[key]=row[key]
        for key in ("genre", "hook", "ending", "slot"):
            v = row.get(key) or local.get(key)
            if v:
                item[key] = str(v).lower()
        for key in METRICS + ("duration",):
            if key in row:
                item[key] = number(row[key], sep, key)
        if item.get("engaged",0)>item.get("views",math.inf):
            raise ValueError("Engaged views exceed views")
        if not any(key in item for key in METRICS):
            raise ValueError("Missing analytics columns")
        if "duration" not in item and local.get("duration"):
            item["duration"] = local["duration"]
        if "duration" in item:
            if item["duration"] <= 0:
                raise ValueError("Duration must be positive")
            item["band"] = next(
                (k for k, (a, b) in BANDS.items() if a <= item["duration"] <= b), "other"
            )
        if "slot" in item:
            slot = int(item["slot"])
            if not 1 <= slot <= 12 or slot in slots:
                raise ValueError("Expected unique experiment slots 1–12")
            slots.add(slot)
            item["group"] = experiment()[slot - 1]["group"]
        if "stayed" in item:
            item.setdefault("swiped", round(100 - item["stayed"], 3))
        if "swiped" in item:
            item.setdefault("stayed", round(100 - item["swiped"], 3))
        if "swiped" in item and abs(item["swiped"] + item["stayed"] - 100) > 1:
            raise ValueError("Inconsistent viewed/swiped percentages")
        for field in ("likes", "comments", "shares", "subscribers"):
            if item.get("views") and field in item:
                item[("subs" if field == "subscribers" else field) + "_per_1000"] = round(
                    1000 * item[field] / item["views"], 3
                )
        catalog[ident] = item
    if not catalog:
        raise ValueError("No analytics rows")
    # Keep the default ensemble conservative. Separate slot compliance from the actual duration bin.
    for item in catalog.values():
        if item.get("group"):
            expected = experiment()[int(item["slot"]) - 1]["genre"]
            item["slot_match"] = (
                item.get("band") == item["group"] and item.get("genre") == expected
            )
    curves = defaultdict(dict)
    if retention:
        by_clip={v["clip"]:k for k,v in catalog.items()}
        for r, sep in rows(retention,next(iter(catalog)) if len(catalog)==1 else ""):
            ident = r.get("id") or r["clip"]
            ident=by_clip.get(ident,ident) if "id" not in r else ident
            if ident not in catalog or not ("retention" in r or "watch_ratio" in r):
                raise ValueError("Unknown video or missing retention")
            item = catalog[ident]
            t,value=retention190.point(r,sep,item.get("duration"))
            if t > item.get("duration", math.inf) + 0.01 or t in curves[ident]:
                raise ValueError("Out of range or duplicate retention point")
            curves[ident][t] = value
        if not curves:
            raise ValueError("No retention rows")
    for ident, curve in curves.items():
        item = catalog[ident]
        points = sorted(curve.items())
        item["retention"] = points
        item["curve190"]=retention190.curve(points)
        changes = []
        for (a, x), (b, y) in zip(points, points[1:]):
            section = next(
                (
                    s["role"]
                    for s in history.get(item["clip"], {}).get("sections", [])
                    if s.get("start") is not None and s["start"] <= a < s["end"]
                ),
                None,
            )
            loss=min(100,x)-min(100,y)
            if loss>0:
                changes.append(dict(start=a, end=b, drop_points=round(loss, 2), section=section))
        item["largest_drops"] = sorted(changes, key=lambda v: -v["drop_points"])[:3]
        folder=Path(clips)/item["clip"]
        if folder.resolve().parent==Path(clips).resolve():
            for drop in item["largest_drops"]:
                drop["direction"]=review110.link(folder,drop["start"],drop["end"])
    groups, best = summarize([r for r in catalog.values() if "engaged" not in r or not retention190.sparse(r)])
    if window_days is None:
        best = {}
    if best.get("band") == "other":
        best.pop("band")
    pilot = [x for x in catalog.values() if "group" in x]
    validated = sum(x["slot_match"] for x in pilot)
    paired = sum(comparable(x) for x in pilot)
    complete = validated == paired == 12 and window_days is not None
    if not complete:
        best.pop("group", None)
        if pilot:
            best.pop("band", None)
    declines = defaultdict(list)
    for item in catalog.values():
        if item.get("views",0)<=0 or retention190.sparse(item) or window_days not in (1,7):
            continue
        for drop in item.get("largest_drops", [])[:1]:
            if drop["section"]:
                declines[drop["section"]].append(drop["drop_points"])
    review = [k for k, vals in declines.items() if len(vals) >= 3]
    outcome = dict(
        analytics_revision="55.2",
        excluded_views=sum(r.get("views",0)<=0 for r in catalog.values()),
        videos=len(catalog),
        matched=sum(v["matched"] for v in catalog.values()),
        window_days=window_days,
        groups=groups,
        recommend=best,
        review_sections=review,
        slots_filled=len(slots),
        slots_validated=validated,
        slots_paired=paired,
        data_ready=paired == 12,
        comparison_ready=complete,
        experiment_complete=complete,
        items=catalog,
    )
    if __package__:
        from . import report45
    else:
        import report45
    outcome["performance190"]=retention190.archive(root(ref),catalog,window_days)
    outcome["direction110"]=review110.summary({k:v for k,v in catalog.items() if not retention190.sparse(v)},window_days)
    atomic(root(ref) / "audience45.json", outcome)
    report45.analytics(root(ref) / "audience45.html", outcome)
    return {k: v for k, v in outcome.items() if k not in ("groups", "items")}


def snapshot(clip):
    path = Path(clip) / "story_snapshot.json"
    if not path.exists():
        data = root(clip) / "audience45.json"
        audience = json.loads(data.read_bytes()) if data.exists() else {}
        if audience.get("analytics_revision")!="55.2":
            audience={}
        if __package__:
            from . import retention190
        else:
            import retention190
        signals=retention190.snapshot(root(clip))
        if not signals:
            audience={}
        if signals:
            audience.update(performance190=signals,recommend=signals["recommend"],review_sections=signals.get("review_sections",[]))
        atomic(
            path,
            dict(
                history=load(clip)[:50],
                audience={k: v for k, v in audience.items() if k not in ("items", "groups", "direction110")},
            ),
        )
    return json.loads(path.read_bytes())
