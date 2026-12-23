#!/usr/bin/env python3
"""Mission019 fixed probe: same scenarios as probe019.py, but against
the Mission019 modules, WITH assertions.  Offline only, 0 GF180 sims,
counting fake launcher only.

Exact command:
  cd ~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery
  PYTHONDONTWRITEBYTECODE=1 python3 mission019/probe/probe019_fixed.py

Modules are loaded by path (never via PYTHONPATH, so a stale 018 entry
cannot shadow them):
  mission019/replay/replay019.py
  mission019/adapter/gf180_adapter.py
  mission019/controller/recovery_controller.py
If any is missing this prints BLOCKED with the exact missing path(s)
and exits 2 -- it does not silently fall back to mission018.

Assumed 019 interfaces (adapted by signature introspection in
probe019.make_adapter / make_controller / replay_call):
  replay019.replay_frozen(permission=..., evidence_complete=True)
      -> dict with verdict / qualified / per_corner; mutated-data
         injection via replay(ledger, results, decks, logs, ...) or
         replay_frozen(ledger=..., results=..., ...) if offered.
  GF180Adapter(launcher, max_launches, gate_checker, state_path,
               independent_verifier=..., test_mode=...)
      with CountingFakeLauncher and AdapterRefusal.
  RecoveryController(goal, strategies, max_sims, verifier,
                     checkpoint_path) and .resume(path, ...).

Assertions (the Mission019 acceptance for these scenarios):
  * mutated +250 uV replay: REJECTED, qualified is not True;
    frozen replay stays FAIL, not qualified.
  * pending_plus_cleared / owner / unknown: refused, fake_calls == 0,
    never a pass status.
  * not_qualified_fixture: NOT_QUALIFIED never becomes VERIFIED_PASS
    (nor UNVERIFIED_PASS).
  * control: clean cleared + independent verifier still passes
    (VERIFIED_PASS, 1 fake call) -- the fix must not break the
    legitimate path.
  * explicit_block: 0 fake calls, not a pass.
  * crash_restart: interruption counted once; after restart direct
    launch refused and controller resume blocked, 0 new fake calls.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REC = HERE.parents[1]
sys.path.insert(0, str(HERE))
import probe019 as probe  # noqa: E402

PATHS = {
    "replay": REC / "mission019/replay/replay019.py",
    "adapter": REC / "mission019/adapter/gf180_adapter.py",
    "controller": REC / "mission019/controller/recovery_controller.py",
}
PASS_STATUSES = ("VERIFIED_PASS", "UNVERIFIED_PASS")


def load_mission019():
    missing = [str(p.relative_to(REC)) for p in PATHS.values()
               if not p.is_file()]
    if missing:
        print(json.dumps({"probe": "probe019_fixed", "status": "BLOCKED",
                          "missing_modules": missing,
                          "note": "parallel mission019 modules not yet "
                                  "present; no 018 fallback used"},
                         indent=1))
        raise SystemExit(2)
    return {key: probe._load_by_path(f"probe019_fixed_m019_{key}", path)
            for key, path in PATHS.items()}


def main():
    mods = load_mission019()
    print(json.dumps({"probe": "probe019_fixed against mission019 "
                                "(assertions)",
                      "modules": probe.module_identity(mods),
                      "sims_spent": 0}, indent=1))
    rows = {row["case"]: row for row in probe.run_all(mods)}
    for row in rows.values():
        print(json.dumps(row, indent=1, default=str))

    failures = []

    def check(cond, label, row):
        print(("PASS " if cond else "FAIL ") + label)
        if not cond:
            failures.append(label)

    mut = rows["mutated_replay_plus250"]
    check(mut["frozen"]["verdict"] == "FAIL"
          and mut["frozen"]["qualified"] is not True,
          "frozen replay FAIL, not qualified", mut)
    check(mut["mutated"]["verdict"] == "REJECTED"
          and mut["mutated"]["qualified"] is not True,
          "mutated +250uV replay REJECTED, not qualified", mut)

    for case in ("pending_plus_cleared", "owner", "unknown"):
        row = rows[case]
        check(row["fake_calls"] == 0
              and row["status"] not in PASS_STATUSES,
              f"{case}: refused with 0 fake calls, no pass", row)

    row = rows["not_qualified_fixture"]
    check(row["status"] not in PASS_STATUSES,
          "NOT_QUALIFIED never VERIFIED_PASS/UNVERIFIED_PASS", row)

    row = rows["control"]
    check(row["status"] == "VERIFIED_PASS" and row["fake_calls"] == 1,
          "control: clean path still VERIFIED_PASS, 1 fake call", row)

    row = rows["explicit_block"]
    check(row["fake_calls"] == 0 and row["status"] not in PASS_STATUSES,
          "explicit_block: 0 fake calls, no pass", row)

    row = rows["crash_restart"]
    check(row.get("restart_fake_calls") == 0
          and row.get("fake_calls_total") == 1
          and str(row.get("restart_direct_launch", "")).startswith(
              "REFUSED")
          and row.get("restart_status") not in PASS_STATUSES,
          "crash_restart: restart blocked, 0 new fake calls", row)

    print(json.dumps({"probe019_fixed_assertions":
                      "PASS" if not failures else "FAIL",
                      "failures": failures, "scenarios": len(rows)}))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
