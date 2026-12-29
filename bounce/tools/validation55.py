"""Local per-episode evidence. A successful render still needs editorial inspection."""

import atexit
import time
from pathlib import Path

if __package__:
    from . import render55 as R
else:
    import render55 as R


def approved_preview(folder, source):
    row = R.read(Path(folder) / "preview55.json", {})
    return (
        isinstance(row, dict)
        and row.get("revision") == R.REVISION
        and row.get("source") == source
        and row.get("status") in ("passed", "review")
        and row.get("frames", 0) > 0
        and row.get("blank_frames") == 0
        and bool(row.get("sha256"))
    )


class Audit:
    def __init__(self, folder, stage, source):
        self.folder = Path(folder)
        self.path = self.folder / "production_audit.json"
        self.report = dict(revision=R.REVISION, stage=stage, source=source, status="running", checks={})
        if stage == "preview":
            (self.folder / "preview55.json").unlink(missing_ok=True)
        self.save()
        atexit.register(self.interrupted)

    def save(self):
        checks = self.report["checks"]
        critical = list(self.report.get("errors") or checks.get("preflight", {}).get("errors", []))
        if self.report["status"] in ("failed", "blocked", "failed_or_interrupted"):
            critical.append(self.report.get("reason", self.report["status"]))
        warnings = list(self.report.get("warnings", []))
        warnings.extend(checks.get("hardware", {}).get("warnings", []))
        if checks.get("storage", {}).get("warning"):
            warnings.append("Disk estimate exceeds free space")
        if checks.get("encoding", {}).get("failed") or "encoder_qc_retry" in checks:
            warnings.append("Encoder fallback used")
        if "renderer_retry" in checks:
            warnings.append("Renderer fallback used")
        self.report["qc_levels"] = dict(
            critical=critical, warning=warnings,
            info=dict(stage=self.report["stage"], revision=R.REVISION),
        )
        R.atomic(self.path, dict(self.report, updated=time.time()))

    def interrupted(self):
        if self.report["status"] == "running":
            self.report["status"] = "failed_or_interrupted"
            self.save()

    def mark(self, name, value):
        self.report["checks"][name] = value
        self.save()

    def finish(self, status, **info):
        self.report.update(status=status, **info)
        self.save()
        atexit.unregister(self.interrupted)

    def complete(self, qc):
        visual = R.read(self.folder / "visual_review.json", {})
        row = dict(
            source=self.report["source"],
            revision=R.REVISION,
            blank_frames=0,
            frames=qc["frames"],
            sha256=qc["sha256"],
            status=qc["status"],
        )
        if self.report["stage"] == "preview":
            R.atomic(self.folder / "preview55.json", row)
        self.finish(
            qc["status"],
            **{k: v for k, v in row.items() if k != "status"},
            warnings=visual.get("warnings", []) + qc.get("warnings", []),
            beats=visual.get("checked_beats"),
            manual_delivery_review_required=True,
        )


def verify_delivery(folder, source):
    folder = Path(folder)
    report = R.read(folder / "production_audit.json", {})
    qc = R.read(folder / "final_qc.json", {})
    if __package__:
        from .output110 import output
    else:
        from output110 import output
    fps, res = output(R.read(folder / "plan.json", {}))
    if (
        report.get("revision") != R.REVISION
        or report.get("source") != source
        or report.get("stage") not in ("post", "final")
        or report.get("status") not in ("passed", "review")
        or not approved_preview(folder, source)
        or qc.get("status") != report["status"]
        or qc.get("errors")
        or (qc.get("width"), qc.get("height")) != tuple(map(int,res.split("x")))
        or abs(qc.get("fps",24)-fps)>.025
        or not report.get("sha256")
        or qc.get("sha256") != report["sha256"]
        or R.sha(folder / "out.mp4") != report["sha256"]
    ):
        raise ValueError("No current verified final delivery. Review production_audit.json.")
    return report
