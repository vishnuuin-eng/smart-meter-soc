#!/usr/bin/env python3
"""AUTONOMY-014 tests: each group names the defect it catches.
Run: python3 -m pytest test_autonomy014.py -q (or unittest)."""
import copy
import json
import math
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from artifacts import Artifact, ArtifactError, ArtifactStore, thaw
from fidelity import check_claim, select_tier
from gates import evaluate_all, gate_e, gate_j
from knowledge import KnowledgeError, KnowledgeStore
from ngspice_adapter import cross_check, probe, rc_expected, \
    rc_step_deck, run_deck, screen_deck
from orchestrator import Node, Orchestrator, RecordLog, \
    default_pipeline, replay
import recovery
from run_demo import SECTIONS


def tmp():
    return tempfile.mkdtemp(prefix="aeic014-test-")


class TestArtifacts(unittest.TestCase):
    def test_hash_deterministic_key_order_free(self):
        a = Artifact("claim", "t", {"x": 1, "y": [1.5, None]})
        b = Artifact("claim", "t", {"y": [1.5, None], "x": 1})
        self.assertEqual(a.artifact_id, b.artifact_id)

    def test_payload_immutable(self):
        a = Artifact("claim", "t", {"x": {"y": 1}})
        with self.assertRaises(TypeError):
            a.payload["x"]["y"] = 2
        with self.assertRaises(Exception):
            a.kind = "spec"

    def test_nan_rejected_unknown_is_none(self):
        with self.assertRaises(ArtifactError):
            Artifact("claim", "t", {"x": float("nan")})
        Artifact("claim", "t", {"x": None})   # UNKNOWN, legal

    def test_tampered_id_rejected(self):
        a = Artifact("claim", "t", {"x": 1})
        d = a.to_dict()
        d["payload"]["x"] = 2                 # edit, keep old id
        with self.assertRaises(ArtifactError):
            Artifact.from_dict(d)

    def test_bad_kind_and_version_and_oversize(self):
        with self.assertRaises(ArtifactError):
            Artifact("nonsense", "t", {})
        with self.assertRaises(ArtifactError):
            Artifact("claim", "t", {}, schema_version="0.1")
        with self.assertRaises(ArtifactError):
            Artifact("claim", "t", {"x": "y" * 300_000})

    def test_store_bounded_and_idempotent(self):
        s = ArtifactStore(max_artifacts=1)
        a = Artifact("claim", "t", {"x": 1})
        _, new1 = s.add(a)
        _, new2 = s.add(a)
        self.assertTrue(new1)
        self.assertFalse(new2)
        with self.assertRaises(ArtifactError):
            s.add(Artifact("claim", "t", {"x": 2}))


class TestOrchestrator(unittest.TestCase):
    def _run(self, sections=SECTIONS, **kw):
        d = tmp()
        orch = Orchestrator(d, default_pipeline(sections), **kw)
        return d, orch, orch.run()

    def test_ten_agents_complete_worst_fail_retained(self):
        _, _, s = self._run()
        self.assertEqual(s["run_status"], "COMPLETED")
        self.assertEqual(len(s["node_states"]), 10)
        # layout + system product FAILs retained, not laundered
        self.assertEqual(s["worst_result_status"], "FAIL")
        self.assertEqual(s["node_states"]["n6_layout"], "FAILED")
        self.assertEqual(s["node_states"]["n1_spec"], "ABSTAINED")

    def test_float_quantities_stay_float(self):
        # regression: sanitizer once repr-stringified floats
        _, orch, _ = self._run()
        art = orch.store.get(orch.nodes["n7_diag"].artifact_id)
        score = thaw(art.payload)["outputs"]["top"]["score"]
        self.assertIsInstance(score, float)

    def test_interrupt_resume_matches_reference(self):
        d1, orch, first = tmp(), None, None
        orch = Orchestrator(d1, default_pipeline(SECTIONS))
        first = orch.run(interrupt_after_steps=4)
        self.assertEqual(first["run_status"], "INTERRUPTED")
        self.assertEqual(first["steps_used"], 4)
        resumed = Orchestrator.resume(d1).run()
        _, _, reference = self._run()
        self.assertEqual(resumed["artifact_ids"],
                         reference["artifact_ids"])
        self.assertEqual(resumed["steps_used"], 10)  # no re-execution

    def test_input_dict_order_cannot_diverge_resume(self):
        # regression: insertion order leaked into diagnosis evidence
        sec = copy.deepcopy(SECTIONS)
        sec["7_diagnosis"]["hypotheses"][0]["supports"] = {
            "ideal_passes": 2, "sign_flip_with_size": 3}
        _, _, a = self._run(sec)
        sec2 = copy.deepcopy(SECTIONS)
        sec2["7_diagnosis"]["hypotheses"][0]["supports"] = {
            "sign_flip_with_size": 3, "ideal_passes": 2}
        _, _, b = self._run(sec2)
        self.assertEqual(a["artifact_ids"], b["artifact_ids"])

    def test_deterministic_replay(self):
        d, _, _ = self._run()
        rep = replay(d, tmp())
        self.assertEqual(rep["status"], "OK")
        self.assertTrue(all(rep["per_node_match"].values()))

    def test_tampered_checkpoint_resume_refused(self):
        d = tmp()
        orch = Orchestrator(d, default_pipeline(SECTIONS))
        orch.run(interrupt_after_steps=2)
        path = os.path.join(d, "checkpoint.json")
        with open(path) as f:
            snap = json.load(f)
        snap["steps_used"] = 0                # pretend no work done
        with open(path, "w") as f:
            json.dump(snap, f)
        with self.assertRaises(ValueError):
            Orchestrator.resume(d)

    def test_tampered_record_log_detected(self):
        d, orch, _ = self._run()
        records = RecordLog.read_all(os.path.join(d, "records.jsonl"))
        ok, _ = RecordLog.verify_records(records)
        self.assertTrue(ok)
        forged = copy.deepcopy(records)
        forged[2]["data"]["state"] = "SUCCEEDED"
        ok, detail = RecordLog.verify_records(forged)
        self.assertFalse(ok)
        deleted = records[:2] + records[3:]
        self.assertFalse(RecordLog.verify_records(deleted)[0])
        self.assertEqual(gate_e(records)["status"], "PASS")
        self.assertEqual(gate_e(forged)["status"], "FAIL")

    def test_step_bound_stops_run(self):
        d = tmp()
        orch = Orchestrator(d, default_pipeline(SECTIONS), max_steps=3)
        s = orch.run()
        self.assertEqual(s["run_status"], "BOUND_EXCEEDED")
        self.assertEqual(s["steps_used"], 3)

    def test_blocked_downstream_of_abstain_with_reason(self):
        nodes = [Node("a", "1_spec_feasibility", {"vin_pk_v": 0.02}),
                 Node("b", "4_sizing", {"gbw_hz": 1e6, "cl_f": 1e-12,
                                        "gm_id_grid": [10],
                                        "id_per_w_a_per_um": 1e-5},
                      depends_on=("a",))]
        s = Orchestrator(tmp(), nodes).run()
        self.assertEqual(s["node_states"]["a"], "ABSTAINED")
        self.assertEqual(s["node_states"]["b"], "BLOCKED")
        self.assertIn("not invented", s["blocked_reasons"]["b"])

    def test_cycle_and_unknown_dependency_rejected(self):
        with self.assertRaises(ValueError):
            Orchestrator(tmp(), [Node("a", "x", {}, ("b",)),
                                 Node("b", "x", {}, ("a",))])
        with self.assertRaises(ValueError):
            Orchestrator(tmp(), [Node("a", "x", {}, ("ghost",))])

    def test_agent_exception_quarantined_not_crash(self):
        def boom(name):
            class A:
                def run(self, inp):
                    raise RuntimeError("kaboom")
            return A()
        s = Orchestrator(tmp(), [Node("a", "any", {})],
                         agent_factory=boom).run()
        self.assertEqual(s["node_states"]["a"], "FAILED")
        self.assertEqual(s["worst_result_status"], "DEFECT")


class TestNgspiceAdapter(unittest.TestCase):
    def test_probe_real_binary(self):
        info = probe()
        if info["status"] == "OK":
            self.assertTrue(info["version"].startswith("ngspice-"))
        else:
            self.assertEqual(info["status"], "ABSTAIN")

    def test_missing_binary_abstains_never_fakes(self):
        r = run_deck(rc_step_deck(), binary="/nonexistent/ngspice")
        self.assertEqual(r["status"], "ABSTAIN")
        self.assertEqual(r["failure_class"], "tool_missing")
        self.assertEqual(r["measurements"], {})

    def test_known_answer_rc(self):
        r = run_deck(rc_step_deck())
        if r["status"] == "ABSTAIN":
            self.skipTest("ngspice not present in this environment")
        self.assertEqual(r["status"], "OK")
        self.assertEqual(r["tier"], "T2_sim_nominal")
        cross = cross_check(r["measurements"], rc_expected(),
                            rel_tol=0.01)
        self.assertEqual(cross["status"], "OK")
        self.assertAlmostEqual(r["measurements"]["vout_1tau"],
                               1 - math.exp(-1), places=2)

    def test_forbidden_deck_constructs_refused(self):
        for deck in ("x\n.include /home/x/models.lib\n.end\n",
                     "x\n.control\nshell rm -rf /\n.endc\n.end\n",
                     "x\nR1 a 0 1k\n"):       # no .end
            r = run_deck(deck)
            self.assertEqual(r["status"], "FAIL")
            self.assertEqual(r["failure_class"], "deck_rejected")
        self.assertTrue(screen_deck("x\n.lib foo\n.end\n"))

    def test_cross_check_catches_wrong_numbers(self):
        bad = cross_check({"vout_1tau": 0.99, "vout_3tau": 0.95},
                          rc_expected())
        self.assertEqual(bad["status"], "DEFECT")
        missing = cross_check({}, rc_expected())
        self.assertEqual(missing["status"], "DEFECT")

    def test_broken_deck_classified_not_measured(self):
        r = run_deck("bad\nR1 a b notanumber\n.tran 1n 1u\n"
                     ".meas tran v1 FIND v(a) AT=1u\n.end\n")
        self.assertIn(r["status"], ("FAIL", "ABSTAIN"))
        self.assertEqual(r["measurements"], {})


class TestRecovery(unittest.TestCase):
    def test_identical_retry_refused(self):
        d = recovery.decide("convergence", attempts=["tighten_tol"],
                            strategy="tighten_tol")
        self.assertFalse(d["retry_allowed"])
        self.assertIn("identical retry refused", d["reason"])

    def test_changed_strategy_retry_allowed_within_bound(self):
        d = recovery.decide("convergence", attempts=["tighten_tol"],
                            strategy="stagger_stimulus_edge")
        self.assertTrue(d["retry_allowed"])

    def test_retry_without_strategy_change_refused(self):
        d = recovery.decide("convergence", attempts=[])
        self.assertFalse(d["retry_allowed"])
        self.assertEqual(d["action"], "require_strategy_change")

    def test_attempt_bound_escalates(self):
        d = recovery.decide("timeout", attempts=["a", "b", "c"],
                            strategy="d", max_attempts=3)
        self.assertFalse(d["retry_allowed"])
        self.assertEqual(d["action"], "escalate_owner_gate")

    def test_missing_and_tool_and_infeasible_never_retry(self):
        for cls, action in (("missing_input",
                             "abstain_and_request_input"),
                            ("tool_missing", "escalate_blocked"),
                            ("constraint_infeasible",
                             "escalate_owner_gate")):
            d = recovery.decide(cls, strategy="anything")
            self.assertEqual(d["action"], action)
            self.assertFalse(d["retry_allowed"])

    def test_classification(self):
        self.assertEqual(recovery.classify(
            "FAIL", ["timestep too small at pb_fold"]), "convergence")
        self.assertEqual(recovery.classify(
            "ABSTAIN", [], ["sndr_db"]), "missing_input")
        self.assertEqual(recovery.classify(
            "DEFECT", ["stated SNDR contradicts its own powers"]),
            "claim_defect")
        self.assertEqual(recovery.classify("FAIL", ["???"]), "unknown")


class TestKnowledge(unittest.TestCase):
    def _store(self):
        s = KnowledgeStore()
        s.add("K1", "stmt", status="hypothesis",
              applicability_limits=["tt"], invalidation="new data",
              falsification_test="deck X")
        return s

    def test_hypothesis_needs_falsification_test(self):
        with self.assertRaises(KnowledgeError):
            KnowledgeStore().add("K", "s", status="hypothesis")

    def test_verified_needs_two_independent_producers(self):
        s = self._store()
        s.transition("K1", "provisional", "one sim",
                     evidence=[{"ref": "d1", "producer": "ngspice"}])
        with self.assertRaises(KnowledgeError):
            s.transition("K1", "verified", "same tool again",
                         evidence=[{"ref": "d2",
                                    "producer": "ngspice"}])
        s.transition("K1", "verified", "analytic agrees",
                     evidence=[{"ref": "eq", "producer": "analytic"}])
        self.assertEqual(s.get("K1").status, "verified")

    def test_no_hypothesis_to_verified_jump(self):
        s = self._store()
        with self.assertRaises(KnowledgeError):
            s.transition("K1", "verified", "trust me",
                         evidence=[{"ref": "a", "producer": "x"},
                                   {"ref": "b", "producer": "y"}])

    def test_rejected_terminal_and_uncitable_supersede_only(self):
        s = self._store()
        s.transition("K1", "rejected", "real switches FAIL")
        self.assertFalse(s.cite("K1")["usable"])
        with self.assertRaises(KnowledgeError):
            s.transition("K1", "provisional", "revive by edit")
        s.add("K2", "stmt v2", status="hypothesis",
              falsification_test="deck Y", supersedes="K1")
        self.assertEqual(s.by_status()["rejected"], 1)

    def test_duplicate_id_and_audit_catches_mutation(self):
        s = self._store()
        with self.assertRaises(KnowledgeError):
            s.add("K1", "other", status="hypothesis",
                  falsification_test="t")
        s.get("K1").status = "verified"       # smuggled promotion
        self.assertTrue(s.audit())


class TestFidelity(unittest.TestCase):
    def test_question_min_tier_and_escalation_on_thin_margin(self):
        self.assertEqual(select_tier("feasibility").tier,
                         "T0_analytic")
        self.assertEqual(select_tier("mismatch_yield").tier,
                         "T3_sim_qualified")
        thin = select_tier("nominal_performance", margin_frac=0.05)
        self.assertEqual(thin.tier, "T3_sim_qualified")
        fat = select_tier("nominal_performance", margin_frac=0.5)
        self.assertEqual(fat.tier, "T2_sim_nominal")

    def test_unavailable_tier_abstains_not_relabels(self):
        d = select_tier("drc_lvs",
                        available=("T0_analytic", "T2_sim_nominal"))
        self.assertEqual(d.status, "ABSTAIN")
        self.assertIn("must not be relabelled", d.missing)

    def test_claim_ceiling(self):
        self.assertEqual(check_claim("T4_physical",
                                     ["T2_sim_nominal"])["status"],
                         "DEFECT")
        self.assertEqual(check_claim("T2_sim_nominal",
                                     ["T3_sim_qualified"])["status"],
                         "PASS")
        self.assertEqual(check_claim("T2_sim_nominal", [])["status"],
                         "ABSTAIN")


class TestGates(unittest.TestCase):
    def test_missing_evidence_abstains_not_passes(self):
        out = evaluate_all()
        self.assertEqual(out["pass"], [])
        self.assertEqual(sorted(out["abstain"]),
                         list("ABCDEFGHIJ"))

    def test_gate_j_overclaim_fails(self):
        g = gate_j([{"claim": "DRC clean", "claim_tier": "T4_physical",
                     "evidence_tiers": ["T2_sim_nominal"]}])
        self.assertEqual(g["status"], "FAIL")


if __name__ == "__main__":
    unittest.main(verbosity=1)
