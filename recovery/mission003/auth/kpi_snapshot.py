"""MISSION003-A KPI snapshot (fixes D005: hardcoded 26/48).

No snapshot number is hardcoded. Counts are recomputed as-file from
TASK_QUEUE.json; a claim is verified only if the CALLER supplies one,
and then against the recomputed value (stale claim -> verified False,
never silently updated). Source hash + queue stamp recorded.
"""
import hashlib, json
from collections import Counter
from pathlib import Path

MISSION = Path(__file__).resolve().parents[2] / "mission"

def _prefix(status):
    s = str(status or "")
    for p in ("done", "blocked", "ready", "active", "prep", "queued", "hold"):
        if s.startswith(p): return p
    return "unknown"

def kpi_snapshot(queue_path=None, claimed=None):
    path = Path(queue_path) if queue_path else (MISSION / "TASK_QUEUE.json" if (MISSION / "TASK_QUEUE.json").exists() else Path(__file__).resolve().parent / "TASK_QUEUE_snapshot.json")
    raw = path.read_bytes(); q = json.loads(raw); tasks = q["tasks"]
    by = Counter(_prefix(t.get("status")) for t in tasks)
    done, total = by.get("done", 0), len(tasks)
    ids = [t.get("id") for t in tasks]
    out = {
        "schema": "mission003-a/kpi-snapshot/1.0",
        "source": str(path), "source_sha256": hashlib.sha256(raw).hexdigest(),
        "queue_updated_stamp": q.get("updated"),
        "tasks": {"total": total, "done": done,
                  "done_frac": round(done / total, 4) if total else None,
                  "by_status_prefix": dict(sorted(by.items())),
                  "blocked_or_hold": by.get("blocked", 0) + by.get("hold", 0),
                  "duplicate_ids": sorted(i for i, c in Counter(ids).items() if c > 1),
                  "done_ids": [t["id"] for t in tasks if _prefix(t.get("status")) == "done"]},
        "snapshot": f"{done}/{total}",
        "note": "as-file count only; not a quality claim. No hardcoded snapshot (D005).",
    }
    if claimed is not None:
        out["claim_check"] = {"claimed": claimed, "recomputed": out["snapshot"],
                              "verified": claimed == out["snapshot"]}
    return out

if __name__ == "__main__":
    print(json.dumps(kpi_snapshot(claimed="26/48"), indent=1))
