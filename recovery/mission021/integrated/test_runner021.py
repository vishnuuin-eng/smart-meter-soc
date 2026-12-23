#!/usr/bin/env python3
"""Mission021 integrated runner tests: counting fakes/synthetic only,
0 sims.  Run: python3 -m unittest test_runner021 -v"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import runner021 as R

NAMES = [d["name"] for d in R.DECKS]
TARGETS = {d["name"]: d["stored_target_uv"] for d in R.DECKS}


def inverted_raw(spec, dx=40.0):
    vs = [1.45]
    for n in range(1, 12):
        step = -0.2 if n % 2 == 0 else 0.2
        vs.append(vs[-1] + step + (dx / 1e6 if n >= 4 else 0.0))
    times, volts, t = [], [], 0.0
    while t <= 12 * 1220.7031 + 1e-9:
        times.append(t * 1e-9)
        volts.append(vs[min(int(t // 1220.7031), 11)])
        t += 0.5
    head = [f"Title: {R.raw_title(spec)}",
            "Date: Wed Dec 23 00:00:00 2026",
            "Plotname: Transient Analysis", "Flags: real",
            "No. Variables: 3", f"No. Points: {len(times)}",
            "Variables:", "\t0\ttime\ttime", "\t1\ti(vdd)\tcurrent",
            "\t2\tv(out)\tvoltage", "Values:"]
    body = []
    for p, (tt, vv) in enumerate(zip(times, volts)):
        body += [f" {p}\t{tt:.12e}", f"\t{-0.00123:.12e}",
                 f"\t{vv:.12e}", ""]
    return "\n".join(head + body) + "\n"


class VariantFake(R.CountingFakeSimulator021):
    """behaviors: {deck_name: fn(fake, invocation, raw_path)->outcome
    or None for default behaviour}."""
    def __init__(self, behaviors=None, scenario=None):
        super().__init__(scenario)
        self.behaviors = behaviors or {}

    def __call__(self, invocation, raw_path):
        fn = self.behaviors.get(invocation["deck_name"])
        if fn is None:
            return super().__call__(invocation, raw_path)
        self.calls += 1
        self.invocations.append(dict(invocation))
        return fn(self, invocation, Path(raw_path))


def write_raw(spec, dx, raw_path, **kw):
    R._exclusive_write(Path(raw_path),
                       R.make_synthetic_raw(spec, dx, **kw).encode())
    return {"rc": 0, "log_text": "FAKE021 variant\n"}


class Runner021Test(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="r021-"))
        self.root = self.tmp / "run"
        self.run_id = "test021"
        _, sha = R.build_manifest(self.run_id)
        self.perm = R.make_permission(self.run_id, sha)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_it(self, fake=None, root=None, perm=None, **kw):
        fake = fake if fake is not None else R.CountingFakeSimulator021()
        decision = R.run021(root or self.root, run_id=self.run_id,
                            permission=perm or self.perm,
                            simulator=fake, **kw)
        return decision, fake

    def complete(self):
        decision, fake = self.run_it()
        self.assertEqual(decision["status"],
                         "REPRODUCTION_PASS_CIRCUIT_FAIL", decision)
        return decision, fake

    # ---------------------------------------------------------- happy
    def test_full_sequence_repro_pass_circuit_fail_continues(self):
        decision, fake = self.complete()
        self.assertEqual(fake.calls, 4)
        self.assertEqual(decision["spent_reservations"], 4)
        self.assertEqual(decision["sims_spent"], 0)
        self.assertFalse(decision["live_authority"])
        self.assertFalse(decision["qualified"])
        self.assertEqual([i["deck_name"] for i in fake.invocations],
                         NAMES)                      # contractual order
        expect_circuit = ["FAIL", "FAIL", "PASS", "PASS"]
        for deck, circuit in zip(decision["decks"], expect_circuit):
            self.assertEqual(deck["status"], "COMMITTED")
            self.assertEqual(deck["reproduction"], "PASS")
            self.assertEqual(deck["circuit"], circuit)
            self.assertAlmostEqual(deck["D_uv"],
                                   deck["stored_target_uv"], places=4)
        # Hot -572.86: reproduction PASS, circuit FAIL, continued.
        self.assertAlmostEqual(decision["decks"][0]["D_uv"], -572.86,
                               places=4)
        stored = json.loads((self.root / "decision.json").read_text())
        self.assertEqual(stored["status"], decision["status"])
        # Registry outside attempt dirs; receipts durable per deck.
        self.assertTrue((self.root / "registry/registry.json").is_file())
        for name in NAMES:
            self.assertTrue(
                (self.root / "attempts" / name / "receipt.json").is_file())

    def test_receipt_and_invocation_bindings(self):
        _, fake = self.complete()
        for spec, inv in zip(R.DECKS, fake.invocations):
            self.assertEqual(inv["deck_sha256"], spec["deck_sha256"])
            self.assertEqual(inv["temp_c"], spec["temp_c"])
            self.assertEqual(inv["corner"], "FF")
            self.assertEqual(inv["supply_v"], 3.6)
            self.assertEqual(inv["seed"], spec["seed"])
            self.assertEqual(inv["stored_target_uv"],
                             spec["stored_target_uv"])
            self.assertEqual(inv["measurement"], R.MEASUREMENT)
            receipt = json.loads((self.root / "attempts" / spec["name"]
                                  / "receipt.json").read_text())
            self.assertEqual(set(receipt), R._RECEIPT_KEYS)
            self.assertEqual(receipt["attempt_id"], inv["attempt_id"])
            self.assertEqual(receipt["manifest_sha256"],
                             inv["manifest_sha256"])
            self.assertEqual(receipt["measurement"]["id"],
                             "D_pair_mean")
            self.assertEqual(receipt["measurement"]["unit"], "uV")
            self.assertIn("4b7e2f8d", receipt["measurement"]["version"])
            # pair-mean target and pair averages are separate fields
            self.assertEqual(receipt["stored_target_uv"],
                             spec["stored_target_uv"])
            self.assertEqual(
                len(receipt["measurement_result"]["pair_avg_uv"]), 4)
            self.assertEqual(receipt["fake_calls"], 1)
            self.assertEqual(receipt["sims_spent"], 0)

    def test_varied_pair_averages_separate_from_target(self):
        spec = R.DECKS[2]
        dx = [30.0, 40.0, 36.0, 41.0, 37.0, 39.0, 40.18, 41.54]
        self.assertAlmostEqual(sum(dx) / 8, 38.09, places=6)
        fake = VariantFake({spec["name"]: lambda f, i, p:
                            write_raw(spec, dx, p)})
        decision, _ = self.run_it(fake)
        self.assertEqual(decision["status"],
                         "REPRODUCTION_PASS_CIRCUIT_FAIL", decision)
        receipt = json.loads((self.root / "attempts" / spec["name"]
                              / "receipt.json").read_text())
        pairs = receipt["measurement_result"]["pair_avg_uv"]
        self.assertEqual(len(set(round(x, 3) for x in pairs)), 4)
        self.assertAlmostEqual(sum(pairs) / 4, 38.09, places=4)

    def test_reopen_revalidates_zero_calls_both_modes(self):
        self.complete()
        for resume in (False, True):
            decision, fake = self.run_it(resume=resume)
            self.assertEqual(decision["status"],
                             "REPRODUCTION_PASS_CIRCUIT_FAIL")
            self.assertEqual(fake.calls, 0)
            self.assertEqual(decision["spent_reservations"], 4)

    # ------------------------------------------- one attempt / state
    def test_second_attempt_same_deck_refused_even_new_attempt_id(self):
        self.complete()
        _, sha = R.build_manifest(self.run_id,
                                  ["x1", "x2", "x3", "x4"])
        perm = R.make_permission(self.run_id, sha)
        decision, fake = self.run_it(
            perm=perm, attempt_ids=["x1", "x2", "x3", "x4"])
        self.assertEqual(decision["status"],
                         "REFUSED_MANIFEST_CONFLICT")
        self.assertEqual(fake.calls, 0)

    def test_lost_registry_no_second_debit(self):
        self.complete()
        (self.root / "registry/registry.json").unlink()
        decision, fake = self.run_it()
        self.assertEqual(decision["status"], "REFUSED_MISSING_STATE")
        self.assertEqual(fake.calls, 0)

    def test_resume_missing_state_creates_nothing(self):
        decision, fake = self.run_it(resume=True)
        self.assertEqual(decision["status"], "REFUSED_NO_SAVED_STATE")
        self.assertEqual(fake.calls, 0)
        self.assertFalse(self.root.exists())

    def test_orphan_stale_sentinel_refused_and_preserved(self):
        sentinel = self.root / "attempts" / NAMES[0] / f"{NAMES[0]}.raw"
        sentinel.parent.mkdir(parents=True)
        sentinel.write_text("STALE-SENTINEL\n")
        decision, fake = self.run_it()
        self.assertEqual(decision["status"], "REFUSED_MISSING_STATE")
        self.assertEqual(fake.calls, 0)
        self.assertEqual(sentinel.read_text(), "STALE-SENTINEL\n")

    def test_preexisting_next_attempt_dir_refused_pre_debit(self):
        def cut(point, name):
            if point == "after_commit" and name == NAMES[0]:
                raise R.SimulatedCut()
        with self.assertRaises(R.SimulatedCut):
            self.run_it(cut_hook=cut)
        stale = self.root / "attempts" / NAMES[1] / f"{NAMES[1]}.raw"
        stale.parent.mkdir(parents=True)
        stale.write_text("STALE\n")
        decision, fake = self.run_it()
        self.assertEqual(decision["status"],
                         "REFUSED_CONFLICTING_STATE")
        self.assertEqual(fake.calls, 0)
        self.assertEqual(decision["spent_reservations"], 1)
        self.assertEqual(stale.read_text(), "STALE\n")

    def test_preexisting_link_refused(self):
        def cut(point, name):
            if point == "after_commit" and name == NAMES[0]:
                raise R.SimulatedCut()
        with self.assertRaises(R.SimulatedCut):
            self.run_it(cut_hook=cut)
        (self.root / "attempts" / NAMES[1]).symlink_to(self.tmp)
        decision, fake = self.run_it()
        self.assertEqual(decision["status"],
                         "REFUSED_CONFLICTING_STATE")
        self.assertEqual(fake.calls, 0)

    def test_registry_tamper_and_swapped_registry_refused(self):
        self.complete()
        reg = self.root / "registry/registry.json"
        state = json.loads(reg.read_text())
        state["decks"][NAMES[0]]["D_uv"] = 0.0     # forged summary
        reg.write_text(json.dumps(state))
        decision, fake = self.run_it()
        self.assertEqual(decision["status"], "REFUSED_STATE_CORRUPT")
        self.assertEqual(fake.calls, 0)

    def test_swapped_registry_from_other_run_refused(self):
        self.complete()
        other = self.tmp / "other"
        _, sha = R.build_manifest("other-run")
        R.run021(other, run_id="other-run",
                 permission=R.make_permission("other-run", sha),
                 simulator=R.CountingFakeSimulator021())
        shutil.copy(other / "registry/registry.json",
                    self.root / "registry/registry.json")
        decision, fake = self.run_it()
        self.assertIn(decision["status"],
                      ("REFUSED_MANIFEST_CONFLICT",
                       "REFUSED_STATE_CORRUPT",
                       "REFUSED_STATE_INCONSISTENT",
                       "REFUSED_CONFLICTING_STATE"))
        self.assertEqual(fake.calls, 0)

    def test_missing_committed_raw_and_extra_artifact_refused(self):
        self.complete()
        (self.root / "attempts" / NAMES[1]
         / f"{NAMES[1]}.raw").unlink()
        decision, fake = self.run_it()
        self.assertEqual(decision["status"],
                         "REFUSED_CONFLICTING_STATE")
        self.assertEqual(fake.calls, 0)

    def test_forged_decision_and_receipt_refused_on_reopen(self):
        self.complete()
        path = self.root / "decision.json"
        stored = json.loads(path.read_text())
        stored["decks"][0]["D_uv"] = 0.0
        stored["status"] = "REPRODUCTION_PASS_CIRCUIT_PASS"
        path.write_text(json.dumps(stored))
        decision, fake = self.run_it()
        self.assertEqual(decision["status"],
                         "REFUSED_STATE_INCONSISTENT")
        self.assertEqual(fake.calls, 0)

    def test_swapped_receipts_refused_on_reopen(self):
        self.complete()
        a = self.root / "attempts" / NAMES[0] / "receipt.json"
        b = self.root / "attempts" / NAMES[1] / "receipt.json"
        a_bytes, b_bytes = a.read_bytes(), b.read_bytes()
        a.write_bytes(b_bytes)
        b.write_bytes(a_bytes)
        decision, fake = self.run_it()
        self.assertEqual(decision["status"],
                         "REFUSED_CONFLICTING_STATE")
        self.assertEqual(fake.calls, 0)

    # ---------------------------------------------------- permission
    def test_owner_stop_persists_pre_debit(self):
        _, sha = R.build_manifest(self.run_id)
        pending = R.make_permission(self.run_id, sha,
                                    disposition="pending")
        decision, fake = self.run_it(perm=pending)
        self.assertEqual(decision["status"], "ESCALATED_OWNER_GATE")
        self.assertEqual(fake.calls, 0)
        self.assertEqual(decision["spent_reservations"], 0)
        # Later cleared permission does not bypass the persisted stop.
        decision, fake = self.run_it()
        self.assertEqual(decision["status"], "ESCALATED_OWNER_GATE")
        self.assertEqual(fake.calls, 0)

    def test_unresolved_flags_persist_stop(self):
        perm = json.loads(json.dumps(self.perm))
        perm["reserved_gates"] = ["POR42"]
        decision, fake = self.run_it(perm=perm)
        self.assertEqual(decision["status"], "ESCALATED_OWNER_GATE")
        self.assertEqual(fake.calls, 0)

    def test_permission_exact_schema(self):
        variants = []
        p = json.loads(json.dumps(self.perm)); p["extra"] = 1
        variants.append(p)
        p = json.loads(json.dumps(self.perm))
        p["scope"]["disposition"] = "blocked"      # nested contradiction
        variants.append(p)
        p = json.loads(json.dumps(self.perm))
        p["scope"]["deck_names"] = list(reversed(NAMES))   # reordered
        variants.append(p)
        p = json.loads(json.dumps(self.perm)); p["authority"] = ""
        variants.append(p)
        p = json.loads(json.dumps(self.perm))
        p["requires_owner_approval"] = 0           # not literal bool
        variants.append(p)
        p = json.loads(json.dumps(self.perm))
        p["scope"]["manifest_sha256"] = "0" * 64
        variants.append(p)
        for perm in variants:
            with self.subTest(perm=perm):
                decision, fake = self.run_it(perm=perm)
                self.assertEqual(decision["status"],
                                 "REFUSED_PERMISSION")
                self.assertEqual(fake.calls, 0)
                self.assertFalse(self.root.exists())  # no state created
        # Corrected entry can still start.
        decision, _ = self.run_it()
        self.assertEqual(decision["status"],
                         "REPRODUCTION_PASS_CIRCUIT_FAIL")

    # ---------------------------------------------------------- pins
    def test_changed_deck_and_model_refused_pre_debit(self):
        deck_dir = self.tmp / "decks"
        deck_dir.mkdir()
        for spec in R.DECKS:
            shutil.copy(R.DECK_DIR / f"{spec['name']}.spice", deck_dir)
        victim = deck_dir / f"{NAMES[0]}.spice"
        victim.write_text(victim.read_text().replace(" ff\n", " tt\n"))
        decision, fake = self.run_it(deck_dir=deck_dir)
        self.assertEqual(decision["status"], "REFUSED_DECK_PIN")
        self.assertEqual(fake.calls, 0)
        self.assertFalse(self.root.exists())

    def test_changed_extractor_pin_refused_pre_debit(self):
        old = R.EXTRACTOR_SHA256
        R.EXTRACTOR_SHA256 = "0" * 64
        try:
            _, sha = R.build_manifest(self.run_id)
            perm = R.make_permission(self.run_id, sha)
            decision, fake = self.run_it(perm=perm)
        finally:
            R.EXTRACTOR_SHA256 = old
        self.assertEqual(decision["status"],
                         "REFUSED_MEASUREMENT_PIN")
        self.assertEqual(fake.calls, 0)
        self.assertFalse(self.root.exists())

    def test_non_fake_simulator_and_scenario_schema_refused(self):
        class Impostor:
            is_fake = True
            calls = 0
            def __call__(self, *a):
                self.calls += 1
        decision = R.run021(self.root, run_id=self.run_id,
                            permission=self.perm, simulator=Impostor())
        self.assertEqual(decision["status"], "REFUSED_SIMULATOR")
        decision = R.run021(self.root, run_id=self.run_id,
                            permission=self.perm,
                            scenario={"decks": {NAMES[0]:
                                                {"D_uv": 1, "x": 2}}})
        self.assertEqual(decision["status"], "REFUSED_SCENARIO")
        self.assertFalse(self.root.exists())

    def test_no_live_backend_in_runner_source(self):
        src = (Path(R.__file__).read_text())
        self.assertNotIn("import subprocess", src)
        self.assertNotIn("os.system", src)
        self.assertNotIn("Popen", src)

    # ------------------------------------------- invocation failures
    def _first_deck_variant(self, fn):
        fake = VariantFake({NAMES[0]: fn})
        decision, _ = self.run_it(fake)
        self.assertEqual(decision["status"], "STOPPED_INVALID",
                         decision)
        self.assertEqual(fake.calls, 1)
        self.assertEqual(decision["decks"][0]["status"],
                         "COMMITTED_FAIL")
        self.assertEqual([d["status"] for d in decision["decks"][1:]],
                         ["NOT_RUN"] * 3)
        # Retry in either mode spends nothing more.
        for resume in (False, True):
            again, fake2 = self.run_it(resume=resume)
            self.assertEqual(again["status"], "STOPPED_INVALID")
            self.assertEqual(fake2.calls, 0)
        return decision

    def test_silent_rc0_no_artifact_fails(self):
        self._first_deck_variant(
            lambda f, i, p: {"rc": 0, "log_text": "silent\n"})

    def test_bool_rc_false_fails(self):
        def fn(f, i, p):
            out = write_raw(R.DECKS[0], TARGETS[NAMES[0]], p)
            out["rc"] = False
            return out
        decision = self._first_deck_variant(fn)
        self.assertIn("bool excluded", decision["decks"][0]["error"])

    def test_nonzero_rc_fails(self):
        def fn(f, i, p):
            out = write_raw(R.DECKS[0], TARGETS[NAMES[0]], p)
            out["rc"] = 3
            return out
        self._first_deck_variant(fn)

    def test_forged_summary_extra_field_fails(self):
        def fn(f, i, p):
            out = write_raw(R.DECKS[0], 0.0, p)   # raw says D=0
            out["summary"] = {"D_uv": TARGETS[NAMES[0]]}  # forged
            return out
        self._first_deck_variant(fn)

    def test_swapped_raw_fails(self):
        self._first_deck_variant(
            lambda f, i, p: write_raw(R.DECKS[1],
                                      TARGETS[NAMES[1]], p))

    def test_polarity_inversion_fails(self):
        def fn(f, i, p):
            R._exclusive_write(p, inverted_raw(R.DECKS[0]).encode())
            return {"rc": 0, "log_text": "x\n"}
        decision = self._first_deck_variant(fn)
        self.assertIn("polarity", decision["decks"][0]["error"])

    def test_reordered_variables_fail(self):
        self._first_deck_variant(
            lambda f, i, p: write_raw(
                R.DECKS[0], TARGETS[NAMES[0]], p,
                variables=["time", "v(out)", "i(vdd)"]))

    def test_changed_model_title_fails(self):
        title = R.raw_title(R.DECKS[0]).replace("model=ff", "model=tt")
        self._first_deck_variant(
            lambda f, i, p: write_raw(R.DECKS[0],
                                      TARGETS[NAMES[0]], p,
                                      title=title))

    def test_stale_raw_mtime_fails(self):
        def fn(f, i, p):
            out = write_raw(R.DECKS[0], TARGETS[NAMES[0]], p)
            old = time.time() - 86400
            os.utime(p, (old, old))
            return out
        decision = self._first_deck_variant(fn)
        self.assertIn("stale", decision["decks"][0]["error"])

    def test_garbage_raw_and_precreated_log_fail(self):
        def fn(f, i, p):
            R._exclusive_write(p, b"not a raw\n")
            return {"rc": 0, "log_text": "x\n"}
        self._first_deck_variant(fn)

    def test_fake_precreated_log_fails(self):
        def fn(f, i, p):
            (p.parent / f"{NAMES[0]}.log").write_text("forged log\n")
            return write_raw(R.DECKS[0], TARGETS[NAMES[0]], p)
        self._first_deck_variant(fn)

    def test_raw_link_fails(self):
        target = self.tmp / "elsewhere.raw"
        target.write_text(R.make_synthetic_raw(R.DECKS[0],
                                               TARGETS[NAMES[0]]))
        def fn(f, i, p):
            p.symlink_to(target)
            return {"rc": 0, "log_text": "x\n"}
        self._first_deck_variant(fn)

    # ------------------------------------- first failure each position
    def test_nonreproduction_stops_at_each_position(self):
        for pos, spec in enumerate(R.DECKS):
            with self.subTest(position=pos + 1):
                root = self.tmp / f"nonrepro{pos}"
                scenario = {"decks": {spec["name"]:
                                      {"D_uv": spec["stored_target_uv"]
                                       + 100.0}}}
                fake = R.CountingFakeSimulator021(scenario)
                decision = R.run021(root, run_id=self.run_id,
                                    permission=self.perm,
                                    simulator=fake)
                self.assertEqual(decision["status"],
                                 "STOPPED_NONREPRODUCTION", decision)
                self.assertEqual(fake.calls, pos + 1)
                self.assertEqual(
                    decision["decks"][pos]["reproduction"],
                    "FAIL_NONREPRODUCTION")
                self.assertEqual(
                    [d["status"] for d in decision["decks"][pos + 1:]],
                    ["NOT_RUN"] * (3 - pos))

    def test_invalid_stops_at_each_position(self):
        for pos, spec in enumerate(R.DECKS):
            with self.subTest(position=pos + 1):
                root = self.tmp / f"invalid{pos}"
                def fn(f, i, p):
                    R._exclusive_write(p, b"garbage\n")
                    return {"rc": 0, "log_text": "x\n"}
                fake = VariantFake({spec["name"]: fn})
                decision = R.run021(root, run_id=self.run_id,
                                    permission=self.perm,
                                    simulator=fake)
                self.assertEqual(decision["status"], "STOPPED_INVALID")
                self.assertEqual(fake.calls, pos + 1)
                self.assertEqual(
                    [d["status"] for d in decision["decks"][pos + 1:]],
                    ["NOT_RUN"] * (3 - pos))

    # ------------------------------------------------------------ cuts
    def test_cuts_reconcile_once_both_modes(self):
        for point in ("before_dispatch", "after_raw",
                      "after_receipt", "after_commit"):
            for resume in (False, True):
                with self.subTest(point=point, resume=resume):
                    root = self.tmp / f"cut-{point}-{resume}"
                    fake = R.CountingFakeSimulator021()
                    def cut(p, name, point=point):
                        if p == point and name == NAMES[1]:
                            raise R.SimulatedCut()
                    with self.assertRaises(R.SimulatedCut):
                        R.run021(root, run_id=self.run_id,
                                 permission=self.perm, simulator=fake,
                                 cut_hook=cut)
                    calls_at_cut = fake.calls
                    decision = R.run021(root, run_id=self.run_id,
                                        permission=self.perm,
                                        simulator=fake, resume=resume)
                    self.assertEqual(
                        decision["status"],
                        "REPRODUCTION_PASS_CIRCUIT_FAIL", decision)
                    self.assertEqual(fake.calls, 4)   # 0 duplicates
                    self.assertGreaterEqual(calls_at_cut, 1)
                    self.assertEqual(decision["spent_reservations"], 4)
                    # Reopen again: still 0 new calls.
                    again = R.run021(root, run_id=self.run_id,
                                     permission=self.perm,
                                     simulator=fake, resume=resume)
                    self.assertEqual(fake.calls, 4)
                    self.assertEqual(again["status"],
                                     "REPRODUCTION_PASS_CIRCUIT_FAIL")

    def test_cut_inside_fake_uncertain_blocked_both_modes(self):
        for after_raw in (False, True):
            for resume in (False, True):
                with self.subTest(after_raw=after_raw, resume=resume):
                    root = self.tmp / f"inside-{after_raw}-{resume}"
                    def fn(f, i, p, after_raw=after_raw):
                        if after_raw:
                            write_raw(R.DECKS[0], TARGETS[NAMES[0]], p)
                        raise R.SimulatedCut()
                    fake = VariantFake({NAMES[0]: fn})
                    with self.assertRaises(R.SimulatedCut):
                        R.run021(root, run_id=self.run_id,
                                 permission=self.perm, simulator=fake)
                    self.assertEqual(fake.calls, 1)
                    fake2 = R.CountingFakeSimulator021()
                    decision = R.run021(root, run_id=self.run_id,
                                        permission=self.perm,
                                        simulator=fake2, resume=resume)
                    self.assertEqual(decision["status"],
                                     "BLOCKED_UNCERTAIN", decision)
                    self.assertEqual(fake2.calls, 0)
                    self.assertEqual(decision["spent_reservations"], 1)
                    self.assertEqual(
                        [d["status"] for d in decision["decks"][1:]],
                        ["NOT_RUN"] * 3)

    # ---------------------------------------------- receipt / decision
    def test_receipt_dir_persistence_failure_no_success(self):
        def fn(f, i, p):
            out = write_raw(R.DECKS[0], TARGETS[NAMES[0]], p)
            (p.parent / "receipt.json").mkdir()
            return out
        fake = VariantFake({NAMES[0]: fn})
        decision, _ = self.run_it(fake)
        self.assertNotEqual(decision["status"],
                            "REPRODUCTION_PASS_CIRCUIT_FAIL")
        self.assertEqual(decision["status"], "STOPPED_INVALID")
        self.assertIn("receipt", decision["decks"][0]["error"] +
                      " ".join(decision["errors"]))
        self.assertEqual([d["status"] for d in decision["decks"][1:]],
                         ["NOT_RUN"] * 3)

    def test_decision_persistence_failure_no_success_then_reopen(self):
        def fn(f, i, p):
            out = write_raw(R.DECKS[3], TARGETS[NAMES[3]], p)
            (self.root / "decision.json").mkdir()
            return out
        fake = VariantFake({NAMES[3]: fn})
        decision, _ = self.run_it(fake)
        self.assertEqual(decision["status"],
                         "FAIL_DECISION_PERSISTENCE", decision)
        self.assertEqual(fake.calls, 4)
        (self.root / "decision.json").rmdir()
        decision, fake2 = self.run_it()
        self.assertEqual(decision["status"],
                         "REPRODUCTION_PASS_CIRCUIT_FAIL")
        self.assertEqual(fake2.calls, 0)

    # ----------------------------------------------------- concurrency
    def test_concurrent_entry_cannot_double_spend(self):
        scenario = {"decks": {NAMES[0]: {"D_uv": TARGETS[NAMES[0]],
                                         "delay_s": 2.0}}}
        fake = R.CountingFakeSimulator021(scenario)
        result = {}
        def first():
            result["decision"] = R.run021(
                self.root, run_id=self.run_id, permission=self.perm,
                simulator=fake)
        thread = threading.Thread(target=first)
        thread.start()
        time.sleep(0.5)
        decision2, fake2 = self.run_it()
        self.assertEqual(decision2["status"], "REJECTED_LOCKED")
        self.assertEqual(fake2.calls, 0)
        thread.join(timeout=30)
        self.assertEqual(result["decision"]["status"],
                         "REPRODUCTION_PASS_CIRCUIT_FAIL")
        self.assertEqual(fake.calls, 4)
        self.assertEqual(result["decision"]["spent_reservations"], 4)

    def test_cli_single_command_and_concurrent_process_lock(self):
        perm_file = self.tmp / "perm.json"
        perm_file.write_text(json.dumps(self.perm))
        scen_file = self.tmp / "scen.json"
        scen_file.write_text(json.dumps(
            {"decks": {NAMES[0]: {"D_uv": TARGETS[NAMES[0]],
                                  "delay_s": 2.0}}}))
        runner = str(Path(R.__file__))
        cmd = [sys.executable, runner, "--root", str(self.root),
               "--run-id", self.run_id,
               "--permission-file", str(perm_file),
               "--scenario-file", str(scen_file)]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True)
        try:
            deadline = time.time() + 10
            while not (self.root / "registry/registry.json").exists():
                self.assertLess(time.time(), deadline)
                time.sleep(0.05)
            time.sleep(0.3)
            second = subprocess.run(cmd, capture_output=True,
                                    text=True, timeout=30)
            self.assertEqual(second.returncode, 3, second.stdout)
            self.assertIn("REJECTED_LOCKED", second.stdout)
        finally:
            out, _ = proc.communicate(timeout=30)
        self.assertEqual(proc.returncode, 0, out)
        self.assertIn("REPRODUCTION_PASS_CIRCUIT_FAIL", out)
        # Reopen via CLI: 0-call revalidation, same verdict.
        again = subprocess.run(cmd, capture_output=True, text=True,
                               timeout=30)
        self.assertEqual(again.returncode, 0)
        self.assertEqual(json.loads(again.stdout)
                         ["fake_calls_this_entry"], 0)
        # No live/callable flag exists.
        bad = subprocess.run([sys.executable, runner, "--run-id", "x",
                              "--live"], capture_output=True, text=True,
                             timeout=30)
        self.assertNotEqual(bad.returncode, 0)


if __name__ == "__main__":
    unittest.main()
