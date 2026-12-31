"""Offline reports. No embedded JS, external fonts, analytics pixels or remote assets."""

from html import escape
from pathlib import Path
import os
import tempfile

STYLE = """
*{box-sizing:border-box}body{margin:0;background:#f4f3ed;color:#192e35;font:16px/1.55 system-ui,sans-serif}
main{max-width:1060px;margin:auto;padding:32px 18px 70px}h1,h2,h3,p{margin:0 0 .65em}
h1{font-size:clamp(28px,4vw,48px);line-height:1.12;letter-spacing:-.04em}
h2{margin:1.55em 0 .65em;letter-spacing:-.025em;font-size:23px}
header{background:#102e37;color:white;border-radius:18px;padding:clamp(20px,4vw,42px)}
header b{color:#99e6ce;font-size:12px;letter-spacing:.15em}header h1{margin-top:.42em}
header p{color:#e3efeb;max-width:68ch}.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(178px,1fr));gap:10px;margin:14px 0}
article,details,.panel{border-radius:12px;padding:16px;background:white;border:1px solid #dde2d9}
article strong{display:block;font-size:26px;letter-spacing:-.02em}small,summary,th{color:#47646c;font-weight:600}
details{margin:8px 0}summary{cursor:pointer}details p{margin:10px auto 0}
.panel{overflow-x:auto}table{width:100%;text-align:left;border-collapse:collapse;font-size:14px}
td,th{padding:10px 9px;border-bottom:1px solid #e6ebe7;vertical-align:top}th{white-space:nowrap}tr:last-child td{border:0}
.track{display:flex;gap:2px;margin:8px 0}.track span{height:19px;background:#138471;border-radius:3px}
.track span:nth-child(even){background:#50a399}.track span:nth-child(3n){background:#da8248}
.badge{color:#854724;background:#faebd8;border-radius:8px;padding:3px 8px;font-size:13px}
svg{width:100%;height:142px;display:block;margin:12px 0;background:#f4f9f6}
pre{font:inherit;white-space:pre-wrap}li{margin:.45em 0}p{overflow-wrap:anywhere}
"""


def esc(value):
    return escape(str(value), quote=True) if value is not None and value != "" else "—"


def label(value):
    return str(value).replace("_", " ").capitalize()


def tiles(values):
    return (
        '<div class="tiles">'
        + "".join(
            f"<article><small>{esc(label(k))}</small><strong>{esc(v)}</strong></article>"
            for k, v in values.items()
        )
        + "</div>"
    )


def table(columns, rows):
    return (
        '<div class="panel"><table><thead><tr>'
        + "".join(f"<th>{esc(h)}</th>" for h in columns)
        + "</tr></thead><tbody>"
        + "".join("<tr>" + "".join(f"<td>{esc(cell)}</td>" for cell in row) + "</tr>" for row in rows)
        + "</tbody></table></div>"
    )


def write(path, title, subtitle, content):
    path = Path(path)
    doc = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title><style>{STYLE}</style><main>
    <header><b>TOWN STORY &nbsp; / &nbsp; V190</b><h1>{esc(title)}</h1><p>{esc(subtitle)}</p></header>
    {content}</main></html>"""
    with tempfile.NamedTemporaryFile("w", encoding="utf8", delete=False, dir=path.parent) as out:
        out.write(doc)
    os.replace(out.name, path)


def story(clip, r, beats):
    s = tiles(
        dict(
            words=r["words"],
            word_budget=r["word_budget"],
            target_seconds=r["target_seconds"],
            aligned_seconds=r["actual_seconds"],
        )
    )
    s += (
        "<h2>Story review</h2><p>Editorial checks on a 0–100 scale. Lower repetition risk is better. A dash means insufficient evidence. These checks cannot predict views.</p>"
        + tiles(r["scores"])
    )
    s += (
        '<div class="panel"><b>'
        + esc(r["first_three_seconds"] or "Opening awaits audio alignment")
        + "</b>"
    )
    s+="</div>"
    trial=r.get("retention190")
    if trial:
        s+="<h2>V190 · Shorts review</h2>"+tiles({k:trial[k] for k in ("profile","rule_sentence_end","first_two_seconds","payoff_start")})
        s+="<p>"+esc(trial["loop_readback"])+"</p>"
        s+=table(["Title candidate","Characters","Mobile fit"],[(x["text"],x["characters"],x["mobile"]) for x in trial["candidates"]])
        s+=table(["Beat","Time (s)","Silent review cues","Emotions"],[(x["beat"],x["start"],", ".join(x["cues"]),", ".join(x["emotions"])) for x in trial["beats"]])
        s+=table(["Beat","Check","Review"],[(x["beat"],x["kind"],x["note"]) for x in trial["risks"]])
    s+='<div class="panel"><ul>'
    for n in r["review"]:
        s += f'<li><span class="badge">{esc(label(n["code"]))}</span> {esc(n["review"])} {esc(str(n["beats"])) if n["beats"] else ""}</li>'
    s += "</ul><p>" + esc(r["ending_direction"]) + "</p></div>"
    s += "<h2>Story timeline</h2><p>Beat numbers start at zero. Width follows aligned duration when available, otherwise word count.</p>"
    bars = []
    for b in r["sections"]:
        weight = b["words"] if b["start"] is None else max(0.01, b["end"] - b["start"])
        bars.append(f'<span title="{esc(b["role"])}" style="flex:{float(weight)}"></span>')
    s += '<div class="track">' + "".join(bars) + "</div>"
    s += table(
        ["Beat", "Role", "Start (s)", "End (s)", "Emotion cues", "Narration"],
        [
            (v["beat"], label(v["role"]), v["start"], v["end"], ", ".join(v["emotions"]), b["text"])
            for v, b in zip(r["sections"], beats)
        ],
    )
    s += "<h2>Opening options</h2>" + table(
        ["Style", "Draft", "Score"], [(h["style"], h["text"], h["score"]) for h in r["hooks"]]
    )
    s += "<h2>Revision</h2><div class='panel'><pre>" + esc(r["revision"]) + "</pre></div>"
    s += (
        "<h2>Earlier episodes</h2><p>"
        + str(r["history_count"])
        + " completed episodes in this snapshot.</p>"
    )
    if r["matches"]:
        s += table(
            ["Feature", "Closest episode", "Similarity (%)", "Lookback"],
            [(label(k), v["clip"], v["similarity"], v["window"]) for k, v in r["matches"].items()],
        )
    s += "<h2>Ranked alternatives</h2><p>Genre, pilot slot, previous episodes and audience evidence also affect order.</p>"
    s += table(
        ["Rank", "Genre", "Premise", "Twist", "Ending", "Score"],
        [
            (i, label(v["genre"]), v["premise"], label(v["twist"]), label(v["ending"]), v["score"])
            for i, v in enumerate(r["ideas"], 1)
        ],
    )
    write(
        Path(clip) / "story_report.html",
        "Story review · " + Path(clip).name,
        " ".join(b["text"] for b in beats)[:240],
        s,
    )


def analytics(path, result):
    s = tiles(
        dict(
            videos=result["videos"],
            matched=result["matched"],
            window_days=result["window_days"],
            slots=result["slots_filled"],
            validated=result["slots_validated"],
            paired=result["slots_paired"],
            excluded_views=result["excluded_views"],
            pilot="Complete" if result["experiment_complete"] else "Partial",
        )
    )
    s += "<h2>Planning signals</h2><p>Group medians. Comparison uses only videos with positive views, stayed-to-watch and percentage-viewed data. A higher descriptive score does not prove causation.</p>"
    s += (
        tiles(result["recommend"])
        if result["recommend"]
        else "<p>No clear recommendation from comparable groups yet.</p>"
    )
    for field, groups in result["groups"].items():
        if not groups:
            continue
        s += "<h2>" + esc(label(field)) + "</h2>"
        s += table(
            [
                "Group",
                "Videos",
                "Paired",
                "Views",
                "Stayed %",
                "Swiped %",
                "Avg s",
                "Avg %",
                "Shares / 1k",
                "Likes / 1k",
                "Comments / 1k",
                "Subs / 1k",
                "Comparison",
            ],
            [
                (
                    k,
                    *[
                        r[v]
                        for v in (
                            "videos",
                            "paired",
                            "views",
                            "stayed",
                            "swiped",
                            "avd",
                            "apv",
                            "shares_per_1000",
                            "likes_per_1000",
                            "comments_per_1000",
                            "subs_per_1000",
                            "comparison",
                        )
                    ],
                )
                for k, r in groups.items()
            ],
        )
    s += "<h2>Retention by video</h2>"
    for item in result["items"].values():
        points = item.get("retention", [])
        if len(points) < 2:
            continue
        duration = item.get("duration") or max(1, points[-1][0])
        top = max(100, max(p[1] for p in points))
        coords = " ".join(f"{x / duration * 900:.2f},{140 - y / top * 136:.2f}" for x, y in points)
        s += f'<details open><summary>{esc(item["clip"])} · 0–{duration:g} s · 0–{top:g}%</summary><svg role="img" aria-label="Audience retention" viewBox="0 0 900 144" preserveAspectRatio="none"><polyline points="{coords}" stroke="#117967" stroke-width="3" fill="none"/></svg>'
        s += (
            table(
                ["From (s)", "To (s)", "Drop (points)", "Section"],
                [(v["start"], v["end"], v["drop_points"], v["section"]) for v in item["largest_drops"]],
            )
            + "</details>"
        )
    write(
        path,
        "Audience review",
        "Only the supplied CSV rows are used. Verify equivalent time since publication before comparing groups.",
        s,
    )
