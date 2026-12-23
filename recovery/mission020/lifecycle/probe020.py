#!/usr/bin/env python3
"""Mission020 child A failing-first probe against frozen Mission019.

ZERO simulations, counting fakes only (runner019 CountingFakeLauncher).
Production HOLD, owner gates preserved; mission019 is read-only here.

Run from recovery/:
  PYTHONDONTWRITEBYTECODE=1 python3 mission020/lifecycle/probe020.py

This probe ASSERTS THE OLD (DEFECTIVE) 019 BEHAVIOUR.  Exit 0 means
every lifecycle defect below was reproduced against
mission019/runner/gf180_runner019.py run_offline(config), whose entry
logic is:  resume only if config["resume"] AND the checkpoint file
exists, otherwise a fresh controller is built over whatever adapter
state / checkpoint already exists on disk.

Defects demonstrated:
 1 stop-lost-on-no-resume   owner-gate stop, then run without resume
                            flag (gate cleared) => fake PASS, stop lost
 2 missing-resume pass      resume=True with no saved checkpoint
                            => silently fresh run, fake PASS
 3 launch_id mismatch pass  request launch_id="a", result launch_id="b"
                            => fake PASS; controller ledger has no
                            launch_id at all (identity not carried)
 4 nested contradiction     permission cleared at top level with a
                            nested {"disposition": "pending"}
                            => fake PASS (nested scope never scanned)
 5 rc bool pass             result rc=False (== 0 in Python)
                            => fake PASS (rc type never checked)
 6 double-spend on rerun    control run, then same paths without
                            resume => adapter spent=2 while the fresh
                            controller ledger reports spent=1
 7 cut recovery double      child os._exit(73) after adapter state is
    spend                   RECORDED but before controller commit;
                            resume => 0 calls (interrupted stop), but
                            a normal no-resume run spends AGAIN
                            (adapter spent=2, controller spent=1)
 8 completed reopen (extra) resume of a completed PASS => 0 calls but
                            REJECTED_UNCONFIRMED_PASS (stored result
                            is not revalidated; checker never ran)
"""
import json
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent          # mission020/lifecycle
REC = HERE.parents[1]                            # recovery/
sys.path.insert(0, str(REC / "mission019" / "runner"))
import gf180_runner019 as runner019  # noqa: E402

PASS = "OFFLINE_FAKE_CONTROL_PASS"
RESULTS = []


def check(name, condition, detail):
    RESULTS.append((name, bool(condition), detail))
    print(f"[{'DEFECT REPRODUCED' if condition else 'NOT REPRODUCED'}] "
          f"{name}: {detail}")
    assert condition, f"{name}: {detail}"


def run(td, **config):
    config.setdefault("checkpoint_path", str(Path(td) / "ckpt.json"))
    config.setdefault("adapter_state_path",
                      str(Path(td) / "adapter_state.json"))
    return runner019.run_offline(config)


def brief(rep):
    return (f"verdict={rep.get('verdict')} fake_calls={rep.get('fake_calls')} "
            f"adapter_spent={rep.get('adapter_spent')} "
            f"controller_spent={rep.get('sims_spent_controller_ledger')}")


def main():
    print("Mission020 lifecycle probe vs frozen mission019 runner "
          "(counting fakes only, 0 real sims)")

    # 1. Owner stop persisted, then entry WITHOUT resume flag: stop lost.
    with tempfile.TemporaryDirectory() as td:
        rep1 = run(td, gate="blocked")
        check("1a gate-blocked stop recorded",
              rep1["verdict"] == "ESCALATED_OWNER_GATE"
              and rep1["fake_calls"] == 0, brief(rep1))
        rep2 = run(td, gate="cleared")            # no resume flag
        check("1 stop-lost-on-no-resume",
              rep2["verdict"] == PASS and rep2["fake_calls"] == 1,
              f"stop then no-resume run: {brief(rep2)} "
              f"(expected fixed: stop persists, 0 calls)")

    # 2. Resume requested but no saved state exists: silently fresh.
    with tempfile.TemporaryDirectory() as td:
        rep = run(td, resume=True)
        check("2 missing-resume pass",
              rep["verdict"] == PASS and rep["fake_calls"] == 1,
              f"resume with no checkpoint: {brief(rep)} "
              f"(expected fixed: refuse, 0 calls)")

    # 3. launch_id mismatch request a / result b; controller ledger
    #    carries no launch_id.
    with tempfile.TemporaryDirectory() as td:
        rep = run(td, request_overrides={"launch_id": "a"},
                  result_overrides={"launch_id": "b"})
        ckpt = json.loads((Path(td) / "ckpt.json").read_text())
        adapter = json.loads((Path(td) / "adapter_state.json").read_text())
        ledger = ckpt.get("ledger") or []
        check("3 launch_id mismatch pass",
              rep["verdict"] == PASS
              and adapter["ledger"][0]["launch_id"] == "a"
              and ledger and all("launch_id" not in e for e in ledger),
              f"request launch_id=a result launch_id=b: {brief(rep)}; "
              f"adapter ledger launch_id="
              f"{adapter['ledger'][0]['launch_id']!r}, controller ledger "
              f"entries carry launch_id: "
              f"{[('launch_id' in e) for e in ledger]} "
              f"(expected fixed: mismatched returned ID rejected, "
              f"debit kept, ID carried in both ledgers)")

    # 4. Contradictory nested permission disposition.
    with tempfile.TemporaryDirectory() as td:
        rep = run(td, permission={"disposition": "cleared",
                                  "detail": {"disposition": "pending"}})
        check("4 nested contradiction pass",
              rep["verdict"] == PASS and rep["fake_calls"] == 1,
              f"permission cleared + nested pending: {brief(rep)} "
              f"(expected fixed: refuse pre-spend, 0 calls)")

    # 5. rc=False is == 0, so it passes every rc check.
    with tempfile.TemporaryDirectory() as td:
        rep = run(td, result_overrides={"rc": False})
        check("5 rc bool pass",
              rep["verdict"] == PASS and rep["fake_calls"] == 1,
              f"result rc=False: {brief(rep)} "
              f"(expected fixed: rc must be int 0, bool excluded; "
              f"rejected, debit kept)")

    # 6. Control rerun on same paths without resume spends adapter again.
    with tempfile.TemporaryDirectory() as td:
        rep1 = run(td)
        rep2 = run(td)                            # rerun, no resume
        check("6 double-spend on rerun",
              rep1["verdict"] == PASS and rep2["verdict"] == PASS
              and rep2["adapter_spent"] == 2
              and rep2["sims_spent_controller_ledger"] == 1,
              f"first {brief(rep1)}; rerun {brief(rep2)} "
              f"(expected fixed: existing run refused/idempotent, "
              f"adapter spent stays 1)")

    # 7. Cut after adapter RECORDED, before controller commit.
    with tempfile.TemporaryDirectory() as td:
        ckpt = str(Path(td) / "ckpt.json")
        adapter_state = str(Path(td) / "adapter_state.json")
        child = Path(td) / "child_cut.py"
        child.write_text(textwrap.dedent(f"""
            import json, os, sys
            sys.path.insert(0, {str(REC / 'mission019' / 'runner')!r})
            import gf180_runner019 as r
            orig = r.check_result
            def patched(req, res):
                # Die at the first checker call after the adapter has
                # durably RECORDED the launch: controller has not
                # committed its ledger/decision yet.
                try:
                    st = json.loads(open({adapter_state!r}).read())
                except FileNotFoundError:
                    st = {{}}
                if any(e.get("status") == "RECORDED"
                       for e in st.get("ledger", [])):
                    os._exit(73)
                return orig(req, res)
            r.check_result = patched
            r.run_offline({{"checkpoint_path": {ckpt!r},
                            "adapter_state_path": {adapter_state!r}}})
            """))
        proc = subprocess.run([sys.executable, str(child)],
                              capture_output=True, text=True, cwd=str(REC))
        adapter = json.loads(Path(adapter_state).read_text())
        ck = json.loads(Path(ckpt).read_text())
        check("7a child cut after adapter RECORDED",
              proc.returncode == 73 and adapter["spent"] == 1
              and adapter["ledger"][0]["status"] == "RECORDED"
              and ck["ledger"][0]["state"] == "DISPATCHED",
              f"child rc={proc.returncode} adapter spent="
              f"{adapter['spent']} status="
              f"{adapter['ledger'][0]['status']} controller ledger "
              f"state={ck['ledger'][0]['state']} "
              f"(debit recorded in adapter, uncommitted in controller)")
        rep_resume = run(td, resume=True)
        check("7b cut resume spends 0",
              rep_resume["fake_calls"] == 0
              and rep_resume["adapter_spent"] == 1,
              f"resume after cut: {brief(rep_resume)}")
        rep_normal = run(td)                      # normal entry, no resume
        check("7 cut recovery double spend",
              rep_normal["verdict"] == PASS
              and rep_normal["adapter_spent"] == 2
              and rep_normal["sims_spent_controller_ledger"] == 1,
              f"normal run after cut: {brief(rep_normal)} "
              f"(expected fixed: reconcile RECORDED evidence exactly "
              f"once in both entry modes, 0 duplicate calls, "
              f"adapter spent stays 1)")

    # 8. Extra: completed job reopened with resume is not revalidated.
    with tempfile.TemporaryDirectory() as td:
        rep1 = run(td)
        rep2 = run(td, resume=True)
        check("8 completed reopen not revalidated (extra)",
              rep1["verdict"] == PASS and rep2["fake_calls"] == 0
              and rep2["verdict"] == "REJECTED_UNCONFIRMED_PASS",
              f"completed {brief(rep1)}; resume reopen {brief(rep2)} "
              f"(expected fixed: stored result revalidated, same "
              f"decision returned, no launch)")

    print(f"\nPROBE020: {len(RESULTS)}/{len(RESULTS)} old-behaviour "
          f"assertions reproduced against mission019 "
          f"(all are defects the Mission020 lifecycle must fix). "
          f"Real sims spent: 0. Production HOLD.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
