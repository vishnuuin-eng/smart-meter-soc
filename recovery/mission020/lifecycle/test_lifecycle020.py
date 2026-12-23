#!/usr/bin/env python3
"""Mission020 lifecycle tests (unittest, offline, counting fakes only).

Exact command:
  cd ~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery
  PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \\
      -s mission020/lifecycle -p 'test_lifecycle020.py' -v
"""
import copy
import json
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REC = HERE.parents[1]
sys.path.insert(0, str(HERE))
import run_lifecycle as lc  # noqa: E402

PASS = "OFFLINE_FAKE_CONTROL_PASS"


def entry(storage, fake=None, run_id="run-1", resume=False,
          attempt_id="attempt-1", deck_id="deck-1", permission=None,
          request=None, gate_checker=lambda: "cleared", **kw):
    if fake is None:
        fake = lc.CountingFakeLauncher()
    if request is None:
        request = lc.make_request(attempt_id, deck_id)
    if permission is None:
        permission = lc.make_permission(run_id, attempt_id, deck_id)
    return lc.run_lifecycle(storage, run_id=run_id, resume=resume,
                            permission=permission, request=request,
                            launcher=fake, gate_checker=gate_checker,
                            **kw)


def state_of(storage):
    return json.loads((Path(storage) / lc.STATE_NAME).read_text())


class Lifecycle020Test(unittest.TestCase):
    def assert_no_pass(self, rep):
        self.assertNotEqual(rep["verdict"], PASS, rep)
        self.assertFalse(rep["qualified"], rep)
        self.assertFalse(rep["adopted"], rep)
        self.assertEqual(rep["real_sims_spent"], 0, rep)

    # ---------------------------------------------------------- happy path
    def test_happy_pass_ids_carried_everywhere(self):
        with tempfile.TemporaryDirectory() as td:
            storage = Path(td) / "run"
            fake = lc.CountingFakeLauncher(metric_value_uv=123.0)
            rep = entry(storage, fake)
            self.assertEqual(rep["verdict"], PASS, rep)
            self.assertEqual(rep["calls_this_entry"], 1)
            self.assertEqual((rep["spent"], rep["controller_spent"]),
                             (1, 1))
            self.assertFalse(rep["qualified"])
            # request sent to launcher carries stable IDs
            sent = fake.requests[0]
            self.assertEqual((sent["run_id"], sent["attempt_id"],
                              sent["deck_id"]),
                             ("run-1", "attempt-1", "deck-1"))
            st = state_of(storage)
            for ledger in (st["adapter_ledger"], st["controller_ledger"]):
                self.assertEqual(len(ledger), 1)
                self.assertEqual((ledger[0]["run_id"],
                                  ledger[0]["attempt_id"],
                                  ledger[0]["deck_id"]),
                                 ("run-1", "attempt-1", "deck-1"))
            attempt = st["attempts"]["attempt-1"]
            self.assertEqual(attempt["receipt"]["attempt_id"],
                             "attempt-1")
            self.assertEqual(attempt["decision"]["attempt_id"],
                             "attempt-1")
            self.assertEqual(rep["decision"]["metric_value_uv"], 123.0)

    def test_metric_fail_is_valid_measured_failure(self):
        with tempfile.TemporaryDirectory() as td:
            storage = Path(td) / "run"
            fake = lc.CountingFakeLauncher(metric_value_uv=714.79)
            rep = entry(storage, fake)
            self.assertEqual(rep["verdict"], "FAIL_METRIC", rep)
            self.assertEqual(rep["spent"], 1)
            rep2 = entry(storage, fake)   # duplicate: idempotent
            self.assertEqual(rep2["verdict"], "FAIL_METRIC")
            self.assertTrue(rep2["idempotent"] and rep2["revalidated"])
            self.assertEqual(fake.calls, 1)

    # ------------------------------------------------- entry mode / storage
    def test_resume_with_no_saved_state_refuses(self):
        with tempfile.TemporaryDirectory() as td:
            fake = lc.CountingFakeLauncher()
            missing = Path(td) / "does-not-exist"
            rep = entry(missing, fake, resume=True)
            self.assertEqual(rep["verdict"], "REFUSED_NO_SAVED_STATE")
            self.assertEqual(fake.calls, 0)
            self.assertFalse(missing.exists())   # nothing created
            empty = Path(td) / "empty"
            empty.mkdir()
            rep = entry(empty, fake, resume=True)
            self.assertEqual(rep["verdict"], "REFUSED_NO_SAVED_STATE")
            self.assertEqual(fake.calls, 0)
            self.assertFalse((empty / lc.STATE_NAME).exists())
            # A subsequent genuine new run on that storage works.
            rep = entry(empty, fake, resume=False)
            self.assertEqual(rep["verdict"], PASS, rep)
            self.assertEqual(fake.calls, 1)

    def test_existing_run_never_replaced_without_resume(self):
        with tempfile.TemporaryDirectory() as td:
            storage, other = Path(td) / "run", Path(td) / "other"
            fake = lc.CountingFakeLauncher()
            self.assertEqual(entry(storage, fake, budget=2)["verdict"],
                             PASS)
            # New attempt, no resume flag: refused, no spend.
            rep = entry(storage, fake, attempt_id="attempt-2",
                        deck_id="deck-2")
            self.assertEqual(rep["verdict"], "REJECTED_EXISTING_RUN")
            self.assertEqual(fake.calls, 1)
            self.assertEqual(rep["spent"], 1)
            # New run_id on the same (used) storage: refused.
            rep = entry(storage, fake, run_id="run-2")
            self.assertEqual(rep["verdict"], "REJECTED_EXISTING_RUN")
            self.assertEqual(fake.calls, 1)
            # New run_id + unused storage: the only way to start new.
            rep = entry(other, fake, run_id="run-2")
            self.assertEqual(rep["verdict"], PASS, rep)
            self.assertEqual(fake.calls, 2)
            # New attempt on existing run WITH resume + budget: works.
            rep = entry(storage, fake, resume=True,
                        attempt_id="attempt-2", deck_id="deck-2")
            self.assertEqual(rep["verdict"], PASS, rep)
            self.assertEqual((rep["spent"], rep["controller_spent"]),
                             (2, 2))

    def test_bad_entry_inputs_refuse(self):
        with tempfile.TemporaryDirectory() as td:
            fake = lc.CountingFakeLauncher()
            rep = entry(Path(td) / "a", fake, run_id="")
            self.assertEqual(rep["verdict"], "REFUSED_RUN_ID")
            rep = entry(Path(td) / "b", fake, resume="yes")
            self.assertEqual(rep["verdict"], "REFUSED_ENTRY_MODE")
            req = lc.make_request("attempt-1", "deck-1")
            req["surprise"] = True
            rep = entry(Path(td) / "c", fake, request=req)
            self.assertEqual(rep["verdict"], "REFUSED_REQUEST")
            self.assertEqual(fake.calls, 0)

    # ---------------------------------------------------------- owner stop
    def test_gate_stop_persisted_before_debit_any_entry_mode(self):
        with tempfile.TemporaryDirectory() as td:
            storage = Path(td) / "run"
            fake = lc.CountingFakeLauncher()
            rep = entry(storage, fake, gate_checker=lambda: "blocked")
            self.assertEqual(rep["verdict"], "ESCALATED_OWNER_GATE")
            self.assertEqual((rep["spent"], fake.calls), (0, 0))
            for resume in (False, True):   # gate now cleared: stop stays
                rep = entry(storage, fake, resume=resume)
                self.assertEqual(rep["verdict"], "ESCALATED_OWNER_GATE",
                                 rep)
                self.assertEqual((rep["spent"], fake.calls), (0, 0))
            # Different run_id is not a bypass around the stop.
            rep = entry(storage, fake, run_id="run-2")
            self.assertEqual(rep["verdict"], "REJECTED_EXISTING_RUN")
            self.assertEqual(fake.calls, 0)

    def test_pending_permission_stop_survives_flag_edit(self):
        with tempfile.TemporaryDirectory() as td:
            storage = Path(td) / "run"
            fake = lc.CountingFakeLauncher()
            perm = lc.make_permission("run-1", "attempt-1", "deck-1",
                                      disposition="pending")
            rep = entry(storage, fake, permission=perm)
            self.assertEqual(rep["verdict"], "ESCALATED_OWNER_GATE")
            self.assertEqual((rep["spent"], fake.calls), (0, 0))
            # Editing the disposition to cleared does not clear it.
            rep = entry(storage, fake)
            self.assertEqual(rep["verdict"], "ESCALATED_OWNER_GATE")
            rep = entry(storage, fake, resume=True)
            self.assertEqual(rep["verdict"], "ESCALATED_OWNER_GATE")
            self.assertEqual(fake.calls, 0)

    def test_unresolved_flags_persist_stop(self):
        for mutate in (
                lambda p: p.update(requires_owner_approval=True),
                lambda p: p.update(pending_permissions=["diag"]),
                lambda p: p.update(reserved_gates=["POR42"]),
                lambda p: p.update(owner_gates=["foundry"])):
            with tempfile.TemporaryDirectory() as td:
                storage = Path(td) / "run"
                fake = lc.CountingFakeLauncher()
                perm = lc.make_permission("run-1", "attempt-1", "deck-1")
                mutate(perm)
                rep = entry(storage, fake, permission=perm)
                self.assertEqual(rep["verdict"], "ESCALATED_OWNER_GATE",
                                 rep)
                self.assertEqual((rep["spent"], fake.calls), (0, 0))
                rep = entry(storage, fake, resume=True)
                self.assertEqual(rep["verdict"], "ESCALATED_OWNER_GATE")
                self.assertEqual(fake.calls, 0)

    def test_missing_gate_checker_refuses_no_state(self):
        with tempfile.TemporaryDirectory() as td:
            storage = Path(td) / "run"
            fake = lc.CountingFakeLauncher()
            rep = entry(storage, fake, gate_checker=None)
            self.assertEqual(rep["verdict"], "REFUSED_PERMISSION")
            self.assertEqual(fake.calls, 0)
            self.assertFalse((storage / lc.STATE_NAME).exists())

    # ------------------------------------------------- strict permission
    def test_malformed_permission_refuses_pre_spend_no_state(self):
        def variants():
            base = lambda: lc.make_permission("run-1", "attempt-1",
                                              "deck-1")
            p = base(); p["detail"] = {"disposition": "pending"}
            yield "nested contradiction (extra field)", p
            p = base(); p["scope"] = dict(p["scope"],
                                          disposition="pending")
            yield "nested contradiction in scope", p
            p = base(); p["unknown_field"] = 1
            yield "unknown field", p
            p = base(); p["scope"]["attempt_id"] = "attempt-OTHER"
            yield "scope mismatch attempt", p
            p = base(); p["scope"]["run_id"] = "run-OTHER"
            yield "scope mismatch run", p
            p = base(); p["authority"] = ""
            yield "missing authority", p
            p = base(); del p["authority"]
            yield "authority field absent", p
            p = base(); p["disposition"] = "unknown"
            yield "unknown disposition", p
            p = base(); p["requires_owner_approval"] = "no"
            yield "non-bool owner flag", p
            yield "permission not a dict", "cleared"
        for name, perm in variants():
            with self.subTest(name=name), \
                    tempfile.TemporaryDirectory() as td:
                storage = Path(td) / "run"
                fake = lc.CountingFakeLauncher()
                rep = entry(storage, fake, permission=perm)
                self.assertEqual(rep["verdict"], "REFUSED_PERMISSION",
                                 rep)
                self.assert_no_pass(rep)
                self.assertEqual(fake.calls, 0)
                # Malformed != owner stop: no state, corrected entry
                # on the same storage can still start.
                self.assertFalse((storage / lc.STATE_NAME).exists())
                rep = entry(storage, fake)
                self.assertEqual(rep["verdict"], PASS, rep)
                self.assertEqual(fake.calls, 1)

    # ------------------------------------------------------- receipt checks
    def test_returned_id_mismatch_rejected_debit_kept(self):
        for field, bad in (("attempt_id", "b"), ("run_id", "run-b"),
                           ("deck_id", "deck-b")):
            with self.subTest(field=field), \
                    tempfile.TemporaryDirectory() as td:
                storage = Path(td) / "run"
                fake = lc.CountingFakeLauncher([{field: bad}])
                rep = entry(storage, fake)
                self.assertEqual(rep["verdict"], "REJECTED_RECEIPT", rep)
                self.assert_no_pass(rep)
                self.assertEqual((rep["spent"],
                                  rep["controller_spent"]), (1, 1))
                self.assertTrue(any("mismatch" in e
                                    for e in rep["errors"]), rep)
                # Duplicate is idempotent: same rejection, no respawn.
                rep2 = entry(storage, fake, resume=True)
                self.assertEqual(rep2["verdict"], "REJECTED_RECEIPT")
                self.assertTrue(rep2["idempotent"])
                self.assertEqual(fake.calls, 1)

    def test_rc_must_be_int_zero_bool_excluded(self):
        for bad_rc in (False, True, "0", 1, 0.0, None):
            with self.subTest(rc=bad_rc), \
                    tempfile.TemporaryDirectory() as td:
                storage = Path(td) / "run"
                fake = lc.CountingFakeLauncher([{"rc": bad_rc}])
                rep = entry(storage, fake)
                self.assertEqual(rep["verdict"], "REJECTED_RECEIPT", rep)
                self.assertEqual(rep["spent"], 1)   # debit kept
                self.assertEqual(fake.calls, 1)

    def test_other_receipt_violations_rejected_debit_kept(self):
        def variants():
            yield "metric bool", {"metric_value_uv": True}
            yield "evidence_complete 1", {"evidence_complete": 1}
            yield "unknown receipt field", {"surprise": 1}
            yield "wrong unit", {"measurement": {"id": "D_pair_mean",
                                                 "unit": "mV"}}
            perm = lc.make_permission("run-1", "attempt-1", "deck-1")
            perm["detail"] = {"disposition": "pending"}
            yield "nested permission contradiction", {"permission": perm}
            perm = lc.make_permission("run-1", "attempt-1", "deck-1",
                                      authority="someone-else")
            yield "permission authority changed", {"permission": perm}
            perm = lc.make_permission("run-1", "attempt-1", "deck-1",
                                      disposition="pending")
            yield "receipt permission pending", {"permission": perm}
        for name, outcome in variants():
            with self.subTest(name=name), \
                    tempfile.TemporaryDirectory() as td:
                storage = Path(td) / "run"
                fake = lc.CountingFakeLauncher([outcome])
                rep = entry(storage, fake)
                self.assertEqual(rep["verdict"], "REJECTED_RECEIPT",
                                 (name, rep))
                self.assertEqual(rep["spent"], 1)
                self.assertEqual(fake.calls, 1)
        # Non-dict receipt.
        with tempfile.TemporaryDirectory() as td:
            fake = lc.CountingFakeLauncher([lambda req: "pass"])
            rep = entry(Path(td) / "run", fake)
            self.assertEqual(rep["verdict"], "REJECTED_RECEIPT", rep)
            self.assertEqual(rep["spent"], 1)

    def test_launcher_exception_rejected_debit_kept_idempotent(self):
        with tempfile.TemporaryDirectory() as td:
            storage = Path(td) / "run"
            fake = lc.CountingFakeLauncher([RuntimeError("boom")])
            rep = entry(storage, fake)
            self.assertEqual(rep["verdict"], "REJECTED_LAUNCHER_ERROR")
            self.assertEqual(rep["spent"], 1)
            rep2 = entry(storage, fake)
            self.assertEqual(rep2["verdict"], "REJECTED_LAUNCHER_ERROR")
            self.assertTrue(rep2["idempotent"] and rep2["revalidated"])
            self.assertEqual(fake.calls, 1)

    # ------------------------------------------------------------- cut points
    def test_cut_after_recorded_reconciles_exactly_once_both_modes(self):
        for resume in (True, False):
            with self.subTest(resume=resume), \
                    tempfile.TemporaryDirectory() as td:
                storage = Path(td) / "run"
                fake = lc.CountingFakeLauncher()
                def cut(point):
                    if point == "after_recorded":
                        raise lc.SimulatedCut()
                with self.assertRaises(lc.SimulatedCut):
                    entry(storage, fake, cut_hook=cut)
                self.assertEqual(fake.calls, 1)
                st = state_of(storage)
                self.assertEqual(st["spent"], 1)
                self.assertEqual(
                    st["attempts"]["attempt-1"]["status"], "RECORDED")
                self.assertEqual(st["controller_ledger"][0]["state"],
                                 "RESERVED")
                # Next entry (either mode): reconcile, 0 duplicate calls.
                fake2 = lc.CountingFakeLauncher()
                rep = entry(storage, fake2, resume=resume)
                self.assertEqual(rep["verdict"], PASS, rep)
                self.assertTrue(rep["reconciled"])
                self.assertEqual((rep["calls_this_entry"], fake2.calls),
                                 (0, 0))
                self.assertEqual((rep["spent"],
                                  rep["controller_spent"]), (1, 1))
                st = state_of(storage)
                attempt = st["attempts"]["attempt-1"]
                self.assertEqual(attempt["reconcile_count"], 1)
                self.assertTrue(st["controller_ledger"][0]
                                ["reconciled_from_recorded"])
                # Third entry: idempotent reopen, still exactly once.
                rep = entry(storage, fake2, resume=not resume)
                self.assertEqual(rep["verdict"], PASS)
                self.assertTrue(rep["idempotent"] and rep["revalidated"])
                self.assertFalse(rep["reconciled"])
                self.assertEqual(state_of(storage)["attempts"]
                                 ["attempt-1"]["reconcile_count"], 1)
                self.assertEqual(fake2.calls, 0)

    def test_cut_after_recorded_mismatched_receipt_reconciles_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            storage = Path(td) / "run"
            fake = lc.CountingFakeLauncher([{"attempt_id": "b"}])
            def cut(point):
                if point == "after_recorded":
                    raise lc.SimulatedCut()
            with self.assertRaises(lc.SimulatedCut):
                entry(storage, fake, cut_hook=cut)
            fake2 = lc.CountingFakeLauncher()
            rep = entry(storage, fake2)          # normal entry mode
            self.assertEqual(rep["verdict"], "REJECTED_RECEIPT", rep)
            self.assertTrue(rep["reconciled"])
            self.assertEqual((rep["spent"], fake2.calls), (1, 0))

    def test_child_exit_after_recorded_then_reconcile(self):
        with tempfile.TemporaryDirectory() as td:
            storage = Path(td) / "run"
            child = Path(td) / "child.py"
            child.write_text(textwrap.dedent(f"""
                import os, sys
                sys.path.insert(0, {str(HERE)!r})
                import run_lifecycle as lc
                def cut(point):
                    if point == "after_recorded":
                        os._exit(73)
                lc.run_lifecycle(
                    {str(storage)!r}, run_id="run-1", resume=False,
                    permission=lc.make_permission(
                        "run-1", "attempt-1", "deck-1"),
                    request=lc.make_request("attempt-1", "deck-1"),
                    launcher=lc.CountingFakeLauncher(),
                    gate_checker=lambda: "cleared", cut_hook=cut)
                """))
            proc = subprocess.run([sys.executable, str(child)],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 73, proc.stderr)
            self.assertEqual(state_of(storage)["spent"], 1)
            fake = lc.CountingFakeLauncher()
            rep = entry(storage, fake, resume=True)
            self.assertEqual(rep["verdict"], PASS, rep)
            self.assertTrue(rep["reconciled"])
            self.assertEqual(fake.calls, 0)      # lock released by OS
            self.assertEqual(rep["spent"], 1)

    def test_cut_after_reserve_escalates_never_respawns(self):
        with tempfile.TemporaryDirectory() as td:
            storage = Path(td) / "run"
            fake = lc.CountingFakeLauncher()
            def cut(point):
                if point == "after_reserve":
                    raise lc.SimulatedCut()
            with self.assertRaises(lc.SimulatedCut):
                entry(storage, fake, cut_hook=cut)
            self.assertEqual(fake.calls, 0)      # launcher never ran
            self.assertEqual(state_of(storage)["spent"], 1)  # debit kept
            for resume in (True, False):
                fake2 = lc.CountingFakeLauncher()
                rep = entry(storage, fake2, resume=resume)
                self.assertEqual(rep["verdict"],
                                 "ESCALATED_INTERRUPTED_UNKNOWN", rep)
                self.assertEqual(fake2.calls, 0)
                self.assertEqual(rep["spent"], 1)

    # ---------------------------------------------- duplicate / reopen / lock
    def test_duplicate_completed_idempotent_revalidated_both_modes(self):
        with tempfile.TemporaryDirectory() as td:
            storage = Path(td) / "run"
            fake = lc.CountingFakeLauncher()
            rep1 = entry(storage, fake)
            self.assertEqual(rep1["verdict"], PASS)
            for resume in (False, True):
                rep = entry(storage, fake, resume=resume)
                self.assertEqual(rep["verdict"], PASS, rep)
                self.assertTrue(rep["idempotent"])
                self.assertTrue(rep["revalidated"])
                self.assertEqual(rep["calls_this_entry"], 0)
                self.assertEqual(rep["decision"], rep1["decision"])
            self.assertEqual(fake.calls, 1)      # never relaunched
            # Same attempt_id, different request: conflict, 0 calls.
            req = lc.make_request("attempt-1", "deck-1",
                                  metric_limit_uv=999.0)
            rep = entry(storage, fake, request=req)
            self.assertEqual(rep["verdict"], "REJECTED_ATTEMPT_CONFLICT")
            self.assertEqual(fake.calls, 1)

    def test_tampered_state_refused_not_repaired(self):
        with tempfile.TemporaryDirectory() as td:
            storage = Path(td) / "run"
            fake = lc.CountingFakeLauncher()
            self.assertEqual(entry(storage, fake)["verdict"], PASS)
            path = storage / lc.STATE_NAME
            st = json.loads(path.read_text())
            st["attempts"]["attempt-1"]["receipt"]["metric_value_uv"] = 1
            path.write_text(json.dumps(st))      # checksum now stale
            rep = entry(storage, fake, resume=True)
            self.assertEqual(rep["verdict"], "REFUSED_STATE_CORRUPT")
            self.assertEqual(fake.calls, 1)

    def test_two_writers_cannot_both_spend_last_reservation(self):
        with tempfile.TemporaryDirectory() as td:
            storage = Path(td) / "run"
            inner = {}
            inner_fake = lc.CountingFakeLauncher()
            def reentrant(request):
                # Second writer tries to spend the same last
                # reservation (budget=1) while the first holds the lock.
                inner["rep"] = entry(storage, inner_fake, resume=True)
                return lc.CountingFakeLauncher()(request)
            outer_fake = lc.CountingFakeLauncher([reentrant])
            rep = entry(storage, outer_fake, budget=1)
            self.assertEqual(rep["verdict"], PASS, rep)
            self.assertEqual(inner["rep"]["verdict"], "REJECTED_LOCKED")
            self.assertEqual(inner_fake.calls, 0)
            self.assertEqual(rep["spent"], 1)
            self.assertEqual(outer_fake.calls, 1)

    def test_budget_exhausted_and_no_silent_budget_increase(self):
        with tempfile.TemporaryDirectory() as td:
            storage = Path(td) / "run"
            fake = lc.CountingFakeLauncher()
            self.assertEqual(entry(storage, fake, budget=1)["verdict"],
                             PASS)
            rep = entry(storage, fake, resume=True,
                        attempt_id="attempt-2", deck_id="deck-2")
            self.assertEqual(rep["verdict"], "REFUSED_BUDGET_EXHAUSTED")
            self.assertEqual(fake.calls, 1)
            rep = entry(storage, fake, resume=True, budget=99,
                        attempt_id="attempt-2", deck_id="deck-2")
            self.assertEqual(rep["verdict"], "REFUSED_BUDGET_MISMATCH")
            self.assertEqual(fake.calls, 1)
            self.assertEqual(rep["spent"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
