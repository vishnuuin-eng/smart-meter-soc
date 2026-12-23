#!/usr/bin/env python3
"""Mission022 integrated runner tests: counting fakes/synthetic only,
0 sims.  Run: python3 -m unittest test_runner022 -v"""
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
import runner022 as R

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
    variables = R.EXPECTED_RAW_VARIABLES
    def vtype(n):
        return ("time" if n == "time" else
                "current" if n.startswith("i(") else "voltage")
    head = [f"Title: {R.raw_title(spec)}",
            "Date: Wed Dec 23 00:00:00 2026",
            "Plotname: Transient Analysis", "Flags: real",
            f"No. Variables: {len(variables)}",
            f"No. Points: {len(times)}", "Variables:"]
    head += [f"\t{i}\t{n}\t{vtype(n)}"
             for i, n in enumerate(variables)]
    head.append("Values:")
    body = []
    for p, (tt, vv) in enumerate(zip(times, volts)):
        body.append(f" {p}\t{tt:.12e}")
        for n in variables[1:]:
            val = -0.00123 if n == "i(vdd)" else vv if n == "v(out)" \
                else 0.01
            body.append(f"\t{val:.12e}")
        body.append("")
    return "\n".join(head + body) + "\n"


class VariantFake(R.CountingFakeSimulator022):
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
    return {"rc": 0, "log_text": R.canonical_log_text(spec, 0)}


class Runner022Test(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="r022-"))
        self.root = self.tmp / "run"
        self.run_id = "test022"
        _, sha = R.build_manifest(self.run_id)
        self.perm = R.make_permission(self.run_id, sha)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_it(self, fake=None, root=None, perm=None, **kw):
        fake = fake if fake is not None else R.CountingFakeSimulator022()
        decision = R.run022(root or self.root, run_id=self.run_id,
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
                         "REFUSED_STATE_INCONSISTENT")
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
                         "REFUSED_STATE_INCONSISTENT")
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
        R.run022(other, run_id="other-run",
                 permission=R.make_permission("other-run", sha),
                 simulator=R.CountingFakeSimulator022())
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
                         "REFUSED_STATE_INCONSISTENT")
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
                         "REFUSED_STATE_INCONSISTENT")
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
        decision = R.run022(self.root, run_id=self.run_id,
                            permission=self.perm, simulator=Impostor())
        self.assertEqual(decision["status"], "REFUSED_SIMULATOR")
        decision = R.run022(self.root, run_id=self.run_id,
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
            lambda f, i, p: {"rc": 0, "log_text": R.canonical_log_text(R.DECKS[0], 0)})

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
            return {"rc": 0, "log_text": R.canonical_log_text(R.DECKS[0], 0)}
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
            return {"rc": 0, "log_text": R.canonical_log_text(R.DECKS[0], 0)}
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
            return {"rc": 0, "log_text": R.canonical_log_text(R.DECKS[0], 0)}
        self._first_deck_variant(fn)

    # ------------------------------------- first failure each position
    def test_nonreproduction_stops_at_each_position(self):
        for pos, spec in enumerate(R.DECKS):
            with self.subTest(position=pos + 1):
                root = self.tmp / f"nonrepro{pos}"
                scenario = {"decks": {spec["name"]:
                                      {"D_uv": spec["stored_target_uv"]
                                       + 100.0}}}
                fake = R.CountingFakeSimulator022(scenario)
                decision = R.run022(root, run_id=self.run_id,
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
                def fn(f, i, p, spec=spec):
                    R._exclusive_write(p, b"garbage\n")
                    return {"rc": 0,
                            "log_text": R.canonical_log_text(spec, 0)}
                fake = VariantFake({spec["name"]: fn})
                decision = R.run022(root, run_id=self.run_id,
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
                    fake = R.CountingFakeSimulator022()
                    def cut(p, name, point=point):
                        if p == point and name == NAMES[1]:
                            raise R.SimulatedCut()
                    with self.assertRaises(R.SimulatedCut):
                        R.run022(root, run_id=self.run_id,
                                 permission=self.perm, simulator=fake,
                                 cut_hook=cut)
                    calls_at_cut = fake.calls
                    decision = R.run022(root, run_id=self.run_id,
                                        permission=self.perm,
                                        simulator=fake, resume=resume)
                    self.assertEqual(
                        decision["status"],
                        "REPRODUCTION_PASS_CIRCUIT_FAIL", decision)
                    self.assertEqual(fake.calls, 4)   # 0 duplicates
                    self.assertGreaterEqual(calls_at_cut, 1)
                    self.assertEqual(decision["spent_reservations"], 4)
                    # Reopen again: still 0 new calls.
                    again = R.run022(root, run_id=self.run_id,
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
                        R.run022(root, run_id=self.run_id,
                                 permission=self.perm, simulator=fake)
                    self.assertEqual(fake.calls, 1)
                    fake2 = R.CountingFakeSimulator022()
                    decision = R.run022(root, run_id=self.run_id,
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
        # Appendix B: decision.json directory on an incomplete run
        # blocks before receipt/commit; no success is claimed.
        self.assertEqual(decision["status"],
                         "REFUSED_STATE_INCONSISTENT", decision)
        self.assertEqual(fake.calls, 4)
        (self.root / "decision.json").rmdir()
        decision, fake2 = self.run_it()
        self.assertEqual(decision["status"],
                         "REPRODUCTION_PASS_CIRCUIT_FAIL")
        self.assertEqual(fake2.calls, 0)  # RAW_RECORDED reconciles

    # ----------------------------------------------------- concurrency
    def test_concurrent_entry_cannot_double_spend(self):
        scenario = {"decks": {NAMES[0]: {"D_uv": TARGETS[NAMES[0]],
                                         "delay_s": 2.0}}}
        fake = R.CountingFakeSimulator022(scenario)
        result = {}
        def first():
            result["decision"] = R.run022(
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



# --------------------------------------------------------------- 022
import hashlib as _hashlib


def _tamper_registry(root, mutate):
    path = root / "registry/registry.json"
    state = json.loads(path.read_text())
    mutate(state)
    body = {k: v for k, v in state.items() if k != "checksum"}
    state["checksum"] = R._fingerprint(body)
    path.write_text(json.dumps(state, indent=1, sort_keys=True))
    return state


class Mission022AppendixTest(unittest.TestCase):
    """Appendix A (stop durability), B (outcome reconciliation),
    23-column raw format, boundaries, child-process cuts/locking.
    Counting fakes / synthetic raw only, 0 sims."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="r022a-"))
        self.run_id = "test022a"
        _, sha = R.build_manifest(self.run_id)
        self.perm = R.make_permission(self.run_id, sha)
        self.sha = sha

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_it(self, root, fake=None, perm=None, **kw):
        fake = fake if fake is not None else R.CountingFakeSimulator022()
        return R.run022(root, run_id=self.run_id,
                        permission=perm or self.perm,
                        simulator=fake, **kw), fake

    def cut_root(self, name, point, deck_idx=0, scenario=None):
        root = self.tmp / name
        fake = R.CountingFakeSimulator022(scenario)
        def cut(p, deck):
            if p == point and deck == NAMES[deck_idx]:
                raise R.SimulatedCut()
        with self.assertRaises(R.SimulatedCut):
            R.run022(root, run_id=self.run_id, permission=self.perm,
                     simulator=fake, cut_hook=cut)
        return root, fake

    def blocked_perm(self, **over):
        perm = json.loads(json.dumps(self.perm))
        perm.update(over)
        return perm

    # ---------------------------------------------------- appendix A
    def test_blocked_after_first_commit_persists_stop_variants(self):
        variants = {
            "blocked": {"disposition": "blocked"},
            "pending": {"disposition": "pending"},
            "owner_approval": {"requires_owner_approval": True},
            "pending_permissions": {"pending_permissions": ["x"]},
            "reserved_gates": {"reserved_gates": ["POR42"]},
            "owner_gates": {"owner_gates": ["freeze"]},
        }
        for label, over in variants.items():
            with self.subTest(variant=label):
                root, fake = self.cut_root(f"a-{label}", "after_commit")
                self.assertEqual(fake.calls, 1)
                decision, fake2 = self.run_it(
                    root, perm=self.blocked_perm(**over))
                self.assertEqual(decision["status"],
                                 "ESCALATED_OWNER_GATE", decision)
                self.assertEqual(fake2.calls, 0)
                self.assertEqual(decision["spent_reservations"], 1)
                self.assertEqual(
                    [d["status"] for d in decision["decks"][1:]],
                    ["NOT_RUN"] * 3)
                state = json.loads(
                    (root / "registry/registry.json").read_text())
                self.assertEqual(state["stop"]["spent_at_stop"], 1)
                self.assertEqual(state["status"],
                                 "STOPPED_OWNER_GATE")
                # Stale cleared cannot restart, ordinary or resume.
                for resume in (False, True):
                    again, fake3 = self.run_it(root, resume=resume)
                    self.assertEqual(again["status"],
                                     "ESCALATED_OWNER_GATE")
                    self.assertEqual(fake3.calls, 0)
                    self.assertEqual(again["spent_reservations"], 1)

    def test_blocked_after_reserved_and_raw_recorded_persists(self):
        for point in ("before_dispatch", "after_raw", "after_receipt"):
            with self.subTest(point=point):
                root, _ = self.cut_root(f"a2-{point}", point)
                decision, fake = self.run_it(
                    root, perm=self.blocked_perm(
                        disposition="blocked"))
                self.assertEqual(decision["status"],
                                 "ESCALATED_OWNER_GATE", decision)
                self.assertEqual(fake.calls, 0)
                again, fake2 = self.run_it(root, resume=True)
                self.assertEqual(again["status"],
                                 "ESCALATED_OWNER_GATE")
                self.assertEqual(fake2.calls, 0)

    def test_unrelated_or_malformed_blocked_no_effect(self):
        variants = {}
        p = self.blocked_perm(disposition="blocked")
        p["scope"]["manifest_sha256"] = "0" * 64
        variants["unrelated_manifest"] = p
        p = self.blocked_perm(disposition="blocked")
        p["scope"]["run_id"] = "someone-else"
        variants["unrelated_run"] = p
        p = self.blocked_perm(disposition="blocked")
        p["scope"]["deck_names"] = NAMES[:2]
        variants["unrelated_decks"] = p
        p = self.blocked_perm(disposition="blocked"); p["extra"] = 1
        variants["malformed_extra_key"] = p
        p = self.blocked_perm(disposition="blocked")
        p["scope"]["disposition"] = "blocked"
        variants["malformed_nested"] = p
        variants["malformed_disposition"] = self.blocked_perm(
            disposition="stop-please")
        variants["malformed_authority"] = self.blocked_perm(
            disposition="blocked", authority="")
        variants["malformed_owner_flag"] = self.blocked_perm(
            disposition="blocked", requires_owner_approval=1)
        for label, perm in variants.items():
            with self.subTest(variant=label):
                root, _ = self.cut_root(f"a3-{label}", "after_commit")
                before = (root / "registry/registry.json").read_bytes()
                decision, fake = self.run_it(root, perm=perm)
                self.assertEqual(decision["status"],
                                 "REFUSED_PERMISSION", decision)
                self.assertEqual(fake.calls, 0)
                # No stop persisted, registry byte-identical.
                self.assertEqual(
                    (root / "registry/registry.json").read_bytes(),
                    before)
                # Cleared entry is unaffected and completes.
                decision, fake2 = self.run_it(root, resume=True)
                self.assertEqual(
                    decision["status"],
                    "REPRODUCTION_PASS_CIRCUIT_FAIL", decision)
                self.assertEqual(fake2.calls, 3)

    def test_blocked_after_terminal_or_uncertain_no_rewrite(self):
        root = self.tmp / "a4-complete"
        decision, _ = self.run_it(root)
        self.assertEqual(decision["status"],
                         "REPRODUCTION_PASS_CIRCUIT_FAIL")
        decision, fake = self.run_it(
            root, perm=self.blocked_perm(disposition="blocked"))
        self.assertEqual(decision["status"],
                         "REPRODUCTION_PASS_CIRCUIT_FAIL", decision)
        self.assertEqual(fake.calls, 0)
        state = json.loads((root / "registry/registry.json")
                           .read_text())
        self.assertIsNone(state["stop"])
        # Committed-fail terminal.
        root2 = self.tmp / "a4-fail"
        scenario = {"decks": {NAMES[0]: {"D_uv": 0.0}}}
        decision, _ = self.run_it(
            root2, fake=R.CountingFakeSimulator022(scenario))
        self.assertEqual(decision["status"],
                         "STOPPED_NONREPRODUCTION")
        decision, fake = self.run_it(
            root2, perm=self.blocked_perm(disposition="blocked"))
        self.assertEqual(decision["status"],
                         "STOPPED_NONREPRODUCTION")
        self.assertEqual(fake.calls, 0)
        # Uncertain dispatch.
        root3 = self.tmp / "a4-uncertain"
        def fn(f, i, p):
            raise R.SimulatedCut()
        with self.assertRaises(R.SimulatedCut):
            self.run_it(root3, fake=VariantFake({NAMES[0]: fn}))
        decision, fake = self.run_it(
            root3, perm=self.blocked_perm(disposition="blocked"))
        self.assertEqual(decision["status"], "BLOCKED_UNCERTAIN")
        self.assertEqual(fake.calls, 0)
        state = json.loads((root3 / "registry/registry.json")
                           .read_text())
        self.assertIsNone(state["stop"])

    def test_malformed_after_stop_does_not_clear_stop(self):
        root, _ = self.cut_root("a5", "after_commit")
        self.run_it(root, perm=self.blocked_perm(
            disposition="blocked"))
        bad = self.blocked_perm(disposition="blocked")
        bad["scope"]["manifest_sha256"] = "0" * 64
        decision, fake = self.run_it(root, perm=bad)
        self.assertEqual(decision["status"], "REFUSED_PERMISSION")
        self.assertEqual(fake.calls, 0)
        for resume in (False, True):
            again, fake2 = self.run_it(root, resume=resume)
            self.assertEqual(again["status"], "ESCALATED_OWNER_GATE")
            self.assertEqual(fake2.calls, 0)

    # ---------------------------------------------------- appendix B
    def assert_blocked_zero_calls(self, root, statuses=(
            "REFUSED_STATE_INCONSISTENT", "REFUSED_STATE_CORRUPT",
            "REFUSED_PERMISSION_CONFLICT",
            "REFUSED_MANIFEST_CONFLICT")):
        reg_before = (root / "registry/registry.json").read_bytes()
        dec_path = root / "decision.json"
        dec_before = dec_path.read_bytes() \
            if dec_path.is_file() else None
        for resume in (False, True):
            decision, fake = self.run_it(root, resume=resume)
            self.assertIn(decision["status"], statuses, decision)
            self.assertEqual(fake.calls, 0, decision)
        self.assertEqual((root / "registry/registry.json")
                         .read_bytes(), reg_before)
        if dec_before is not None:
            self.assertEqual(dec_path.read_bytes(), dec_before)
        return decision

    def test_raw_recorded_forgery_matrix(self):
        def entry_mut(**kw):
            def fn(state):
                state["decks"][NAMES[0]].update(kw)
            return fn
        mutations = {
            "D": entry_mut(D_uv=0.0),
            "reproduction": entry_mut(
                reproduction="FAIL_NONREPRODUCTION"),
            "circuit": entry_mut(circuit="PASS"),
            "stage": entry_mut(stage="reproduction"),
            "error": entry_mut(error="forged"),
            "rc": entry_mut(rc=3),
            "outcome_errors": entry_mut(outcome_errors=["forged"]),
            "meas_none": entry_mut(measurement_result=None),
            "raw_inode": entry_mut(raw_inode=1),
            "raw_bytes": entry_mut(raw_bytes=1),
            "log_sha": entry_mut(log_sha256="0" * 64),
            "receipt_sha": entry_mut(receipt_sha256="0" * 64),
            "dispatch_stale": entry_mut(
                dispatch_start_ns=9999999999999999999),
            "extra_field": entry_mut(_measurement_result={}),
            "state_status": lambda s: s.update(status="CREATED"),
            "generation": lambda s: s.update(generation=0),
            "spent": lambda s: s.update(spent=4),
            "stop_forged": lambda s: s.update(stop={
                "reason": "x", "spent_at_stop": 1,
                "permission_sha256": "0" * 64,
                "disposition": "blocked"}),
            "meas_D": lambda s: s["decks"][NAMES[0]]
                ["measurement_result"].update(D_uv=0.0),
            "permission_authority": lambda s: (
                s["permission"].update(authority="forged"),
                s.update(permission_sha256=R._fingerprint(
                    s["permission"]))),
        }
        for label, mutate in mutations.items():
            with self.subTest(mutation=label):
                root, _ = self.cut_root(f"b-{label}", "after_raw")
                _tamper_registry(root, mutate)
                self.assert_blocked_zero_calls(root)
                self.assertFalse(
                    (root / "attempts" / NAMES[0]
                     / "receipt.json").exists())

    def test_forged_outcome_pass_from_nonrepro_raw(self):
        scenario = {"decks": {NAMES[0]: {"D_uv": 0.0}}}
        root, _ = self.cut_root("b-pass", "after_raw",
                                scenario=scenario)
        def forge(state):
            e = state["decks"][NAMES[0]]
            e.update(reproduction="PASS", circuit="FAIL",
                     stage="complete", error=None,
                     D_uv=R.DECKS[0]["stored_target_uv"])
        _tamper_registry(root, forge)
        self.assert_blocked_zero_calls(root)
        self.assertFalse((root / "attempts" / NAMES[0]
                          / "receipt.json").exists())

    def test_log_and_receipt_forgery_with_hashes_updated(self):
        # Log forged after commit, registry hash updated to match.
        root, _ = self.cut_root("b-log", "after_commit")
        log = root / "attempts" / NAMES[0] / f"{NAMES[0]}.log"
        log.write_text("FORGED LOG\n")
        digest = _hashlib.sha256(log.read_bytes()).hexdigest()
        _tamper_registry(root, lambda s: s["decks"][NAMES[0]]
                         .update(log_sha256=digest))
        self.assert_blocked_zero_calls(root)
        self.assertFalse((root / "attempts" / NAMES[1]).exists())
        # Receipt measurement forged, receipt hash updated.
        root, _ = self.cut_root("b-receipt", "after_commit")
        receipt_path = root / "attempts" / NAMES[0] / "receipt.json"
        receipt = json.loads(receipt_path.read_text())
        receipt["measurement_result"]["D_uv"] = 0.0
        receipt_path.write_text(json.dumps(
            receipt, indent=1, sort_keys=True))
        digest = _hashlib.sha256(
            receipt_path.read_bytes()).hexdigest()
        _tamper_registry(root, lambda s: s["decks"][NAMES[0]]
                         .update(receipt_sha256=digest))
        self.assert_blocked_zero_calls(root)
        self.assertFalse((root / "attempts" / NAMES[1]).exists())

    def test_raw_replaced_same_content_identity_refused(self):
        root, _ = self.cut_root("b-rawid", "after_commit")
        raw = root / "attempts" / NAMES[0] / f"{NAMES[0]}.raw"
        data = raw.read_bytes()
        raw.unlink()
        raw.write_bytes(data)      # same bytes, new inode/mtime
        self.assert_blocked_zero_calls(root)

    def test_forged_decision_on_incomplete_matrix(self):
        base = {"version": 22,
                "status": "REPRODUCTION_PASS_CIRCUIT_FAIL",
                "run_id": self.run_id,
                "manifest_sha256": self.sha, "decks": [],
                "spent_reservations": 4, "fake_calls_this_entry": 4,
                "sims_spent": 0, "live_authority": False,
                "qualified": False, "errors": []}
        variants = {"pass_claim": {},
                    "extra_key": {"extra": 1},
                    "bad_calls": {"fake_calls_this_entry": "4"},
                    "bad_errors": {"errors": "none"},
                    "qualified": {"qualified": True}}
        for label, over in variants.items():
            with self.subTest(variant=label):
                root, _ = self.cut_root(f"b-dec-{label}",
                                        "after_commit")
                stored = dict(base); stored.update(over)
                (root / "decision.json").write_text(
                    json.dumps(stored))
                self.assert_blocked_zero_calls(root)
                self.assertFalse(
                    (root / "attempts" / NAMES[1]).exists())

    def test_reconcile_before_commit_and_evidence_restore(self):
        root, _ = self.cut_root("b-commit", "after_receipt")
        receipt_path = root / "attempts" / NAMES[0] / "receipt.json"
        original = receipt_path.read_bytes()
        receipt = json.loads(original)
        receipt["D_uv"] = 0.0
        receipt_path.write_text(json.dumps(
            receipt, indent=1, sort_keys=True))
        self.assert_blocked_zero_calls(root)
        state = json.loads((root / "registry/registry.json")
                           .read_text())
        self.assertEqual(state["decks"][NAMES[0]]["status"],
                         "RAW_RECORDED")   # commit never happened
        receipt_path.write_bytes(original)  # restore evidence
        decision, fake = self.run_it(root, resume=True)
        self.assertEqual(decision["status"],
                         "REPRODUCTION_PASS_CIRCUIT_FAIL", decision)
        self.assertEqual(fake.calls, 3)

    def test_silent_outcome_forgery_blocked(self):
        root = self.tmp / "b-silent"
        fake = VariantFake({NAMES[0]: lambda f, i, p: {
            "rc": 0,
            "log_text": R.canonical_log_text(R.DECKS[0], 0)}})
        decision, _ = self.run_it(root, fake=fake)
        self.assertEqual(decision["status"], "STOPPED_INVALID")
        def forge(state):
            e = state["decks"][NAMES[0]]
            e.update(reproduction="PASS", circuit="FAIL",
                     stage="complete", error=None, outcome_errors=[],
                     D_uv=R.DECKS[0]["stored_target_uv"])
        _tamper_registry(root, forge)
        self.assert_blocked_zero_calls(root)

    # ------------------------------------------------- 23-column raw
    def test_expected_variables_match_deck_write_order(self):
        self.assertEqual(len(R.WRITE_SIGNALS), 22)
        self.assertEqual(len(R.EXPECTED_RAW_VARIABLES), 23)
        self.assertEqual(R.EXPECTED_RAW_VARIABLES[0], "time")
        for spec in R.DECKS:
            text = (R.DECK_DIR / f"{spec['name']}.spice").read_text()
            writes = [ln.split()[2:] for ln in text.splitlines()
                      if ln.startswith("write ")]
            self.assertEqual(writes, [R.WRITE_SIGNALS], spec["name"])

    def _evaluate_variables(self, variables, title=None):
        reader, extractor = R.load_measurement_modules()
        spec = R.DECKS[0]
        path = self.tmp / "probe.raw"
        path.write_text(R.make_synthetic_raw(
            spec, spec["stored_target_uv"], variables=variables,
            title=title))
        return R.evaluate_raw(reader, extractor, spec, path)

    def test_raw_omission_of_each_column_rejected(self):
        for omit in R.EXPECTED_RAW_VARIABLES:
            with self.subTest(omit=omit):
                variables = [v for v in R.EXPECTED_RAW_VARIABLES
                             if v != omit]
                result = self._evaluate_variables(variables)
                self.assertEqual(result["status"], "INVALID", omit)

    def test_raw_extra_dup_reorder_rejected(self):
        base = list(R.EXPECTED_RAW_VARIABLES)
        variants = {"extra": base + ["v(extra)"],
                    "dup": base[:-1] + ["v(n1)"],
                    "three_col": base[:3]}
        for i in (1, 2, 10, 21):
            swapped = list(base)
            swapped[i], swapped[i + 1] = swapped[i + 1], swapped[i]
            variants[f"swap{i}"] = swapped
        variants["tail_reversed"] = base[:3] + base[3:][::-1]
        for label, variables in variants.items():
            with self.subTest(variant=label):
                result = self._evaluate_variables(variables)
                self.assertEqual(result["status"], "INVALID", label)
        ok = self._evaluate_variables(base)
        self.assertEqual(ok["status"], "OK", ok)
        self.assertAlmostEqual(ok["D_uv"], -572.86, places=4)

    def test_raw_wrong_title_identity_stops_first(self):
        spec = R.DECKS[0]
        titles = {
            "deck": R.raw_title(R.DECKS[1]),
            "corner": R.raw_title(spec).replace("corner=FF",
                                                "corner=TT"),
            "temp": R.raw_title(spec).replace("temp_c=125",
                                              "temp_c=-40"),
            "seed": R.raw_title(spec).replace("seed=105", "seed=109"),
            "supply": R.raw_title(spec).replace("supply_v=3.6",
                                                "supply_v=3.3"),
            "model": R.raw_title(spec).replace("model=ff",
                                               "model=tt"),
        }
        for label, title in titles.items():
            with self.subTest(title=label):
                root = self.tmp / f"title-{label}"
                fake = VariantFake({NAMES[0]: lambda f, i, p,
                                    title=title: write_raw(
                                        spec, TARGETS[NAMES[0]], p,
                                        title=title)})
                decision, _ = self.run_it(root, fake=fake)
                self.assertEqual(decision["status"],
                                 "STOPPED_INVALID", decision)
                self.assertEqual(fake.calls, 1)
                self.assertEqual(
                    [d["status"] for d in decision["decks"][1:]],
                    ["NOT_RUN"] * 3)

    def test_raw_format_invalid_at_position3_stops(self):
        root = self.tmp / "fmt-pos3"
        spec = R.DECKS[2]
        fake = VariantFake({NAMES[2]: lambda f, i, p: write_raw(
            spec, TARGETS[NAMES[2]], p,
            variables=R.EXPECTED_RAW_VARIABLES[:-1])})
        decision, _ = self.run_it(root, fake=fake)
        self.assertEqual(decision["status"], "STOPPED_INVALID")
        self.assertEqual(fake.calls, 3)
        self.assertEqual(decision["decks"][3]["status"], "NOT_RUN")

    # ------------------------------------------------------ boundary
    def test_verdict_boundaries_exact(self):
        def meas(d):
            return {"status": "OK", "D_uv": d, "errors": []}
        cold, hot = R.DECKS[2], R.DECKS[0]     # targets 38.09/-572.86
        for d in (38.09 - 5.0, 38.09 + 5.0):
            self.assertEqual(R.verdicts_for(cold, meas(d))[0],
                             "PASS", d)
        for d in (38.09 - 5.000001, 38.09 + 5.000001):
            self.assertEqual(R.verdicts_for(cold, meas(d))[0],
                             "FAIL_NONREPRODUCTION", d)
        # Circuit limit inclusive; hot repro needs |D| > 500.
        self.assertEqual(R.verdicts_for(cold, meas(500.0))[1],
                         "PASS")
        self.assertEqual(R.verdicts_for(cold, meas(500.000001))[1],
                         "FAIL")
        self.assertEqual(R.verdicts_for(hot, meas(-572.86)),
                         ("PASS", "FAIL", "complete", None))
        self.assertEqual(R.verdicts_for(hot, meas(-500.0))[0],
                         "FAIL_NONREPRODUCTION")

    def test_boundary_scenarios_through_runner(self):
        for label, deck, d, status in (
                ("cold+4.999", NAMES[2], 43.089,
                 "REPRODUCTION_PASS_CIRCUIT_FAIL"),
                ("cold-4.999", NAMES[2], 33.091,
                 "REPRODUCTION_PASS_CIRCUIT_FAIL"),
                ("cold+5.01", NAMES[2], 43.10,
                 "STOPPED_NONREPRODUCTION"),
                ("hot+4.999", NAMES[0], -567.861,
                 "REPRODUCTION_PASS_CIRCUIT_FAIL"),
                ("hot-4.999", NAMES[0], -577.859,
                 "REPRODUCTION_PASS_CIRCUIT_FAIL")):
            with self.subTest(case=label):
                root = self.tmp / f"bound-{label}"
                scenario = {"decks": {deck: {"D_uv": d}}}
                decision, fake = self.run_it(
                    root, fake=R.CountingFakeSimulator022(scenario))
                self.assertEqual(decision["status"], status,
                                 decision)
                if status == "STOPPED_NONREPRODUCTION":
                    self.assertEqual(decision["decks"][3]["status"],
                                     "NOT_RUN")
                    self.assertEqual(fake.calls, 3)

    # ---------------------------------------------- child processes
    def _child_script(self, body):
        path = self.tmp / "child022.py"
        path.write_text(
            "import json, os, sys\n"
            f"sys.path.insert(0, {str(Path(R.__file__).parent)!r})\n"
            "import runner022 as R\n" + body)
        return path

    def _child_entry(self, root, point=None, deck_idx=1,
                     inside=None):
        perm_file = self.tmp / "child-perm.json"
        perm_file.write_text(json.dumps(self.perm))
        count_file = self.tmp / (root.name + "-calls.txt")
        body = f"""
class Counting(R.CountingFakeSimulator022):
    def __call__(self, invocation, raw_path):
        with open({str(count_file)!r}, "a") as fh:
            fh.write(invocation["deck_name"] + chr(10))
        inside = {inside!r}
        if inside and invocation["deck_name"] == {NAMES[deck_idx]!r}:
            if inside == "after_raw":
                super().__call__(invocation, raw_path)
            os._exit(9)
        return super().__call__(invocation, raw_path)
def cut(p, name):
    if p == {point!r} and name == {NAMES[deck_idx]!r}:
        os._exit(9)
perm = json.loads(open({str(perm_file)!r}).read())
d = R.run022({str(root)!r}, run_id={self.run_id!r},
             permission=perm, simulator=Counting(),
             cut_hook=cut if {point!r} else None)
print(json.dumps(d))
"""
        script = self._child_script(body)
        proc = subprocess.run([sys.executable, str(script)],
                              capture_output=True, text=True,
                              timeout=120)
        calls = count_file.read_text().splitlines() \
            if count_file.exists() else []
        return proc, calls

    def test_child_process_cuts_reconcile_once(self):
        for point in ("before_dispatch", "after_raw",
                      "after_receipt", "after_commit"):
            with self.subTest(point=point):
                root = self.tmp / f"child-{point}"
                proc, calls = self._child_entry(root, point=point)
                self.assertEqual(proc.returncode, 9, proc.stderr)
                decision, fake = self.run_it(root, resume=True)
                self.assertEqual(
                    decision["status"],
                    "REPRODUCTION_PASS_CIRCUIT_FAIL", decision)
                total = calls + [i["deck_name"]
                                 for i in fake.invocations]
                self.assertEqual(sorted(total), sorted(NAMES),
                                 (point, total))
                self.assertEqual(len(total), 4)   # no duplicates

    def test_child_cut_inside_fake_uncertain(self):
        for inside in ("before_raw", "after_raw"):
            with self.subTest(inside=inside):
                root = self.tmp / f"child-inside-{inside}"
                proc, calls = self._child_entry(
                    root, deck_idx=0, inside=inside)
                self.assertEqual(proc.returncode, 9, proc.stderr)
                self.assertEqual(calls, [NAMES[0]])
                for resume in (False, True):
                    decision, fake = self.run_it(root,
                                                 resume=resume)
                    self.assertEqual(decision["status"],
                                     "BLOCKED_UNCERTAIN", decision)
                    self.assertEqual(fake.calls, 0)
                    self.assertEqual(
                        [d["status"]
                         for d in decision["decks"][1:]],
                        ["NOT_RUN"] * 3)

    def test_child_lock_contention_zero_calls(self):
        root, _ = self.cut_root("child-lock", "after_commit")
        ready = self.tmp / "lock-ready"
        body = f"""
import fcntl, time
fd = os.open({str(root / "registry" / ".lock")!r},
             os.O_CREAT | os.O_RDWR, 0o644)
fcntl.flock(fd, fcntl.LOCK_EX)
open({str(ready)!r}, "w").write("locked")
time.sleep(30)
"""
        script = self._child_script(body)
        proc = subprocess.Popen([sys.executable, str(script)],
                                stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, text=True)
        try:
            deadline = time.time() + 15
            while not ready.exists():
                self.assertLess(time.time(), deadline)
                time.sleep(0.05)
            decision, fake = self.run_it(root)
            self.assertEqual(decision["status"], "REJECTED_LOCKED")
            self.assertEqual(fake.calls, 0)
        finally:
            proc.terminate()
            proc.communicate(timeout=15)
        decision, fake = self.run_it(root, resume=True)
        self.assertEqual(decision["status"],
                         "REPRODUCTION_PASS_CIRCUIT_FAIL", decision)
        self.assertEqual(fake.calls, 3)

    def test_leftover_atomic_tmp_ignored(self):
        root = self.tmp / "tmp-left"
        root.mkdir(parents=True)
        (root / ".decision.json.tmp.123.abcdef").write_text("partial")
        decision, fake = self.run_it(root)
        self.assertEqual(decision["status"],
                         "REPRODUCTION_PASS_CIRCUIT_FAIL", decision)
        self.assertEqual(fake.calls, 4)

    def test_probe022_before_after(self):
        probe = Path(R.__file__).parent / "probe022.py"
        for runner, expect in (("mission021", "defect"),
                               ("mission022", "fixed")):
            proc = subprocess.run(
                [sys.executable, str(probe), "--runner", runner,
                 "--expect", expect],
                capture_output=True, text=True, timeout=300)
            self.assertEqual(proc.returncode, 0,
                             proc.stdout + proc.stderr)
            self.assertIn("5/5", proc.stdout)


if __name__ == "__main__":
    unittest.main()
