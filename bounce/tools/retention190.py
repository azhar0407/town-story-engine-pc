"""Local observation windows and descriptive retention diagnostics. No YouTube API."""

import json
import statistics
from pathlib import Path

if __package__:
    from . import audience45 as audience
else:
    import audience45 as audience

VERSIONS = list(range(161, 191))
MIN_ENGAGED = 50
MIN_GROUP = 3


def point(row, sep, duration):
    keys = [k for k in ("seconds", "elapsed", "position_percent") if k in row]
    metrics = [k for k in ("retention", "watch_ratio") if k in row]
    if len(keys) != 1 or len(metrics) != 1:
        raise ValueError("Use one time column and one audience retention column")
    key = keys[0]
    x = audience.number(row[key], sep, key)
    if key != "seconds" or "%" in row[key]:
        if not duration:
            raise ValueError("Position requires duration")
        percent = key == "position_percent" or "%" in row[key]
        fraction = x / 100 if percent else x
        if fraction > 1:
            raise ValueError("Use position_percent for 0–100, elapsed_ratio for 0–1")
        x = duration * fraction
    metric = metrics[0]
    y = audience.number(row[metric], sep, metric)
    if metric == "watch_ratio" and "%" not in row[metric]:
        y *= 100
    return round(x, 6), round(y, 5)


def curve(points):
    changes = []
    for (a, x), (b, y) in zip(points, points[1:]):
        # Count only declines below 100 for the first-pass risk heuristic.
        loss = round(max(0, min(100, x) - min(100, y)), 3)
        changes.append(
            dict(
                start=a,
                end=b,
                delta=round(y - x, 3),
                loss=loss,
                risk=loss >= 12 and b - a <= 3,
            )
        )
    return dict(
        above_100=[list(p) for p in points if p[1] > 100],
        spikes=sorted(
            (c for c in changes if c["delta"] > 0), key=lambda c: -c["delta"]
        )[:3],
        risks=[c for c in changes if c["risk"]],
        declines=[c for c in changes if c["loss"] > 0],
    )


def sparse(row):
    return row.get("engaged", 0) < MIN_ENGAGED


def summarize(rows, days):
    """Separate views from engaged views. Never back-compute AVD or swipe from a curve."""
    stats = {}
    for k in ("views", "engaged", "stayed", "swiped", "avd", "apv"):
        xs = [r[k] for r in rows if k in r]
        stats[k] = statistics.median(xs) if xs else None
    baseline = [r["views"] for r in rows if "views" in r and not r.get("trial")]
    reference = (
        statistics.median(baseline)
        if days in (1, 7) and len(baseline) >= MIN_GROUP
        else None
    )
    for row in rows:
        row["views_vs_reference"] = (
            row["views"] - reference
            if reference is not None and "views" in row
            else None
        )
        row["low_sample"] = sparse(row)
        row["targets"] = {
            k: row[k] > v if k in row else None
            for k, v in [("stayed", 60), ("apv", 70)]
        }
        row["swipe_review"] = row["stayed"] <= 60 if "stayed" in row else None
    eligible = [r for r in rows if not sparse(r) and audience.comparable(r)]
    groups, best = audience.summarize(eligible)
    _, duration = audience.summarize(
        [r for r in eligible if r.get("band") in audience.BANDS]
    )
    best.pop("band", None)
    if "band" in duration:
        best["band"] = duration["band"]
    if days not in (1, 7):
        best = {}
    if any("slot" in r for r in rows) and not (
        len(eligible) == 12
        and all(r.get("slot_match") for r in eligible)
        and len({r["slot"] for r in eligible}) == 12
    ):
        best.pop("band", None)
        best.pop("group", None)
    # The declared trial is separate from the complete V45 twelve-slot design.
    trials = {}
    for label in sorted({r["trial"] for r in rows if r.get("trial")}):
        cohort = [r for r in rows if r.get("trial") == label]
        measured = [r for r in cohort if "views" in r]
        hits = sum(r["views"] > 1200 for r in measured)
        complete = (
            days == 7
            and len(measured) == len(cohort) == 3
            and all(35 <= r.get("duration", 0) <= 45 for r in cohort)
        )
        trials[label] = dict(
            measured=len(measured),
            view_hits=hits,
            complete=complete,
            retention_hits=sum(
                not sparse(r) and all(r["targets"].values()) for r in measured
            ),
            view_goal=hits >= 2 if complete else None,
        )
    declines = {}
    for row in eligible:
        for drop in row.get("largest_drops", [])[:1]:
            section = drop.get("section")
            if section:
                declines[section] = declines.get(section, 0) + 1
    return dict(
        window_days=days,
        videos=len(rows),
        medians=stats,
        reference_views=reference,
        eligible=len(eligible),
        low_sample=sum(sparse(r) for r in rows),
        recommend=best,
        bands=groups["band"],
        trials=trials,
        review_sections=[k for k, n in declines.items() if n >= MIN_GROUP],
    )


def archive(folder, catalog, days):
    folder = Path(folder)
    path = folder / "performance190.json"
    history = json.loads(path.read_bytes()) if path.exists() else dict(windows={})
    window = str(days) if days is not None else "unknown"
    saved = history["windows"].setdefault(window, {})
    for ident, item in catalog.items():
        # Re-importing a corrected row replaces the same observation, never another age.
        old = saved.get(ident, {})
        if "retention" not in item and all(
            old.get(k) == item.get(k) for k in ("clip", "duration")
        ):
            item.update(
                {
                    k: old[k]
                    for k in ("retention", "curve190", "largest_drops")
                    if k in old
                }
            )
        saved[ident] = item
    windows = {
        k: summarize(list(v.values()), None if k == "unknown" else int(k))
        for k, v in history["windows"].items()
    }
    # Prefer the mature sample. Never pool 24-hour and seven-day observations.
    selected = next(
        (k for k in ("7", "1") if windows.get(k, {}).get("recommend")), None
    )
    recommendation = windows[selected]["recommend"] if selected else {}
    signal = dict(
        versions=VERSIONS,
        windows=windows,
        source_days=int(selected) if selected else None,
        review_sections=windows.get(selected, {}).get("review_sections", []),
        recommend=recommendation,
        min_engaged=MIN_ENGAGED,
        minimum_per_group=MIN_GROUP,
    )
    history["summary"] = signal
    audience.atomic(path, history)
    if __package__:
        from . import report45 as html
    else:
        import report45 as html
    body = "<p>Compare matching observation ages only. Missing metrics remain blank. The 1,200 view reference is a historical lifetime median, not an age-matched benchmark.</p>"
    for k, v in windows.items():
        age = {"1": "24 hours", "7": "7 days", "unknown": "Unspecified age"}.get(
            k, f"{k} days"
        )
        body += "<h2>" + html.esc(age) + "</h2>" + html.tiles(v["medians"])
        body += html.table(
            [
                "Video",
                "Views",
                "Δ vs non-trial median",
                "Engaged",
                "Stayed %",
                "Swipe %",
                "AVD s",
                "APV %",
                "Low sample",
                "Above 100% points",
                "Spikes (s)",
                "Risks (s)",
            ],
            [
                [
                    r.get("title") or r["clip"],
                    *(
                        r.get(key)
                        for key in (
                            "views",
                            "views_vs_reference",
                            "engaged",
                            "stayed",
                            "swiped",
                            "avd",
                            "apv",
                        )
                    ),
                    r["low_sample"],
                    len(r["curve190"]["above_100"]) if "curve190" in r else None,
                    *[
                        ", ".join(
                            f"{c['start']:g}–{c['end']:g}"
                            for c in r.get("curve190", {}).get(key, [])
                        )
                        for key in ("spikes", "risks")
                    ],
                ]
                for r in history["windows"][k].values()
            ],
        )
        body += html.tiles(
            dict(
                reference_views=v["reference_views"],
                eligible=v["eligible"],
                low_sample=v["low_sample"],
            )
        )
        for label, result in v["trials"].items():
            body += "<h3>" + html.esc(label) + "</h3>" + html.tiles(result)
    body += "<h2>Planning signals</h2>" + html.tiles(
        dict(source_days=signal["source_days"], **recommendation)
    )
    body += "<p>At least 50 engaged views per video, three videos per group and two comparable groups. Associations do not predict views. A retention value over 100% can reflect repeat viewing.</p>"
    html.write(
        folder / "performance190.html",
        "Shorts performance · V190",
        "Local observations",
        body,
    )
    return signal


def snapshot(folder):
    path = Path(folder) / "performance190.json"
    if not path.exists():
        return {}
    summary = json.loads(path.read_bytes())["summary"]
    # Keep channel and trial details in production_history, away from episode reports.
    return {k: v for k, v in summary.items() if k != "windows"}
