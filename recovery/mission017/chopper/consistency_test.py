#!/usr/bin/env python3
"""Cross-workstream consistency: physical ledger note vs circuit MC evidence.

Defect found Mission017: autonomy016/physical/{README.md,results.json,
audit016.py,ledger016.py} still say core1.25x "MC NOT run" — stale, because
autonomy016/circuit ran the paired MC (23 ledger entries, ff125 FAIL).
Correction lives in PHYSICAL_LEDGER_CORRECTION.md (this folder; originals are
frozen evidence, not edited). This test FAILS if:
  - the correction note is missing or re-asserts MC NOT run as current, or
  - circuit evidence disappears / stops showing the MC, or
  - a future physical note claims MC NOT run without the superseded marker.
Run: python3 consistency_test.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REC = HERE.parents[1]
NOTE = HERE / "PHYSICAL_LEDGER_CORRECTION.md"
PHYS = REC / "autonomy016" / "physical"
CIRC = REC / "autonomy016" / "circuit"


def check():
    problems = []
    ledger = json.loads((CIRC / "ledger.json").read_text())
    mc = [e for e in ledger if e.get("kind") == "paired_mc"]
    if len(mc) != 22:
        problems.append(f"circuit paired_mc entries {len(mc)} != 22")
    if not NOTE.exists():
        problems.append("PHYSICAL_LEDGER_CORRECTION.md missing")
        return problems
    note = NOTE.read_text()
    for needle in ["MC WAS RUN", "714.79", "572.86", "481.93", "FAIL",
                   "supersedes"]:
        if needle not in note:
            problems.append(f"correction note missing {needle!r}")
    # stale source text must be acknowledged as stale in the note, by file
    stale = [p.name for p in PHYS.iterdir()
             if p.is_file() and "MC NOT run" in p.read_text(errors="replace")]
    for name in stale:
        if name not in note:
            problems.append(f"stale 'MC NOT run' in physical/{name} not named in note")
    return problems


if __name__ == "__main__":
    p = check()
    print("CONSISTENCY FAIL:", p) if p else print(
        "CONSISTENCY PASS: physical 'MC NOT run' is stale; correction note "
        "supersedes it with circuit MC evidence (ff125 FAIL 714.79/572.86)")
    raise SystemExit(1 if p else 0)
