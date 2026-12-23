#!/usr/bin/env python3
"""AUTONOMY-013 tests. Failing-first style: each group names the defect
it exists to catch (seeded defects, negative controls, NaN abstention).
Run: python3 -m pytest test_autonomy013.py -q  (or unittest)."""
import json
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from constraint_engine import (Constraint, ConstraintSet,
                               propagate_adc_chain, SCHEMA_VERSION)
from agents import (SpecFeasibilityAgent, ArchitectureRankingAgent,
                    PDKDeviceCharAgent, SizingAgent, VerificationAgent,
                    LayoutAgent, DiagnosisAgent, SystemIntegrationAgent,
                    QualificationAgent, KnowledgeMetricsAgent, AGENTS)
from adapter import (make_request, validate_request, run_request,
                     sanitize, sanitized_feedback, ADAPTER_VERSION)


def C(**kw):
    base = dict(id="X", level="circuit", quantity="q", unit="uV",
                source="test", authority="owner")
    base.update(kw)
    return Constraint(**base)


class TestConstraintSchema(unittest.TestCase):
    def test_valid_constraint(self):
        self.assertEqual(C(value=500).validate(), [])

    def test_nan_value_is_defect_not_unknown(self):
        self.assertTrue(any("non-finite" in e
                            for e in C(value=float("nan")).validate()))

    def test_unknown_value_is_legal_and_never_passes(self):
        c = C(value=None)
        self.assertEqual(c.validate(), [])
        self.assertEqual(c.check(1.0)["status"], "UNKNOWN")
        self.assertEqual(C(value=5).check(float("nan"))["status"],
                         "UNKNOWN")

    def test_hard_on_assumed_authority_rejected(self):
        self.assertTrue(C(value=1, authority="assumed").validate())

    def test_derived_without_dependencies_rejected(self):
        self.assertTrue(C(value=1, authority="derived").validate())

    def test_bad_schema_version_rejected(self):
        self.assertTrue(C(value=1, schema_version="0.9").validate())

    def test_unit_dimension_mismatch_is_defect(self):
        self.assertEqual(C(value=500).check(0.0004, "V")["status"], "PASS")
        self.assertEqual(C(value=500).check(3.3, "V")["status"], "FAIL")
        self.assertEqual(C(value=500).check(3.3, "mW")["status"], "DEFECT")

    def test_check_margin_quantitative(self):
        r = C(value=500).check(650)  # <=500 uV, measured 650
        self.assertEqual(r["status"], "FAIL")
        self.assertAlmostEqual(r["margin_si"], -150e-6)

    def test_roundtrip(self):
        c = C(value=(1.0, 2.0), comparator="range", unit="V")
        self.assertEqual(Constraint.from_dict(
            json.loads(json.dumps(c.to_dict()))).value, (1.0, 2.0))


class TestConflicts(unittest.TestCase):
    def test_infeasible_hard_pair_quantitative_gap(self):
        cs = ConstraintSet([
            C(id="A", quantity="nb", unit="V", comparator=">=", value=1.20),
            C(id="B", quantity="nb", unit="V", comparator="<=", value=1.15)])
        rep = cs.conflicts()
        self.assertEqual(len(rep["conflicts"]), 1)
        self.assertEqual(rep["conflicts"][0]["status"], "INFEASIBLE")
        self.assertAlmostEqual(rep["conflicts"][0]["gap_si"], 0.05)

    def test_soft_conflict_is_not_infeasible(self):
        cs = ConstraintSet([
            C(id="A", quantity="p", unit="mW", comparator="<=", value=1.0),
            C(id="B", quantity="p", unit="mW", comparator=">=", value=2.0,
              kind="soft", authority="assumed")])
        self.assertEqual(cs.conflicts()["conflicts"][0]["status"],
                         "SOFT_CONFLICT")

    def test_different_conditions_no_conflict(self):
        cs = ConstraintSet([
            C(id="A", quantity="nb", unit="V", comparator=">=", value=1.20,
              conditions={"corner": "ss"}),
            C(id="B", quantity="nb", unit="V", comparator="<=", value=1.15,
              conditions={"corner": "ff"})])
        self.assertEqual(cs.conflicts()["conflicts"], [])

    def test_unknown_reported_not_dropped_not_conflict(self):
        cs = ConstraintSet([C(id="U", value=None),
                            C(id="A", value=5)])
        rep = cs.conflicts()
        self.assertEqual(rep["unknown_or_invalid_ids"], ["U"])
        self.assertEqual(rep["conflicts"], [])

    def test_dependency_cycle_detected(self):
        cs = ConstraintSet([
            C(id="A", value=1, authority="derived", dependencies=["B"]),
            C(id="B", value=1, authority="derived", dependencies=["A"])])
        _, cycle = cs.dependency_order()
        self.assertEqual(set(cycle), {"A", "B"})

    def test_duplicate_id_rejected(self):
        cs = ConstraintSet([C(id="A", value=1)])
        with self.assertRaises(ValueError):
            cs.add(C(id="A", value=2))


class TestPropagation(unittest.TestCase):
    def test_known_point_20mv_85db(self):
        # Known from SM-RECOVERY-008: 20 mVpk, 85 dB -> nd <= 0.795 uVrms
        r = propagate_adc_chain(sndr_db=85, vin_pk_v=0.020,
                                ota_share_frac=1.0)
        self.assertAlmostEqual(
            r["quantities"]["total_noise_budget_vrms"] * 1e6, 0.795,
            places=2)

    def test_known_point_201mv(self):
        r = propagate_adc_chain(sndr_db=85, vin_pk_v=0.201,
                                ota_share_frac=0.5)
        self.assertAlmostEqual(
            r["quantities"]["total_noise_budget_vrms"] * 1e6, 7.99,
            places=1)
        self.assertAlmostEqual(
            r["quantities"]["ota_noise_budget_vrms"] * 1e6, 4.0, places=1)

    def test_missing_sndr_abstains_not_invents(self):
        r = propagate_adc_chain(vin_pk_v=0.02)
        self.assertEqual(r["status"], "ABSTAIN")
        self.assertIn("sndr_db", r["missing"])
        self.assertEqual(r["derived"], [])

    def test_nan_input_abstains(self):
        r = propagate_adc_chain(sndr_db=float("nan"), vin_pk_v=0.02)
        self.assertEqual(r["status"], "ABSTAIN")

    def test_other_noise_over_budget_infeasible(self):
        r = propagate_adc_chain(sndr_db=85, vin_pk_v=0.020,
                                other_noise_vrms=2e-6)
        self.assertEqual(r["status"], "INFEASIBLE")
        self.assertTrue(any("INFEASIBLE" in d for d in r["defects"]))

    def test_flicker_geometry_area_conflict(self):
        # current integrated 2x budget -> WL x4; budget too small
        r = propagate_adc_chain(
            sndr_db=85, vin_pk_v=0.201, ota_share_frac=1.0,
            current_wl_um2=100.0,
            current_integrated_noise_vrms=16e-6, area_budget_um2=200.0)
        self.assertEqual(r["status"], "INFEASIBLE")
        self.assertTrue(any("AREA CONFLICT" in d for d in r["defects"]))
        self.assertGreater(r["quantities"]["required_wl_um2"], 200)

    def test_flicker_model_and_white_infeasible(self):
        r = propagate_adc_chain(
            sndr_db=85, vin_pk_v=0.020, ota_share_frac=1.0, bw_hz=500,
            f_low_hz=1, white_density_v_sqrt_hz=100e-9,
            flicker_corner_hz=10000)
        # white alone: 100nV*sqrt(499)=2.23uV > 0.795uV budget
        self.assertTrue(any("white noise alone" in d
                            for d in r["defects"]))

    def test_derived_constraints_have_dependencies(self):
        r = propagate_adc_chain(sndr_db=85, vin_pk_v=0.201,
                                ota_share_frac=0.5, current_wl_um2=50,
                                current_integrated_noise_vrms=3e-6,
                                area_budget_um2=1000)
        for c in r["derived"]:
            self.assertEqual(c.validate(), [])
            self.assertTrue(c.dependencies)


class TestAgents(unittest.TestCase):
    def test_ten_agents_registered(self):
        self.assertEqual(len(AGENTS), 10)

    # 1
    def test_spec_agent_fail_and_abstain(self):
        a = SpecFeasibilityAgent()
        self.assertEqual(a.run({"vin_pk_v": 0.02}).status, "ABSTAIN")
        r = a.run({"sndr_db": 85, "vin_pk_v": 0.02, "ota_share_frac": 1,
                   "est_power_mw": 5, "power_budget_mw": 1})
        self.assertEqual(r.status, "FAIL")

    # 2
    def test_architecture_hard_fail_never_ranked(self):
        r = ArchitectureRankingAgent().run({
            "weights": {"power": (1, "min"), "sndr": (1, "max")},
            "candidates": [
                {"name": "chop", "metrics": {"power": 0.9, "sndr": 88}},
                {"name": "ideal_only", "hard_fail": True,
                 "hard_fail_reason": "MOS switches FAIL",
                 "metrics": {"power": 0.1, "sndr": 99}},
                {"name": "nan_cand",
                 "metrics": {"power": float("nan"), "sndr": 90}}]})
        self.assertEqual(r.outputs["ranking_best_first"], ["chop"])
        self.assertEqual(len(r.outputs["excluded"]), 2)

    def test_architecture_all_excluded_abstains(self):
        r = ArchitectureRankingAgent().run({
            "weights": {"p": (1, "min")},
            "candidates": [{"name": "x", "metrics": {}}]})
        self.assertEqual(r.status, "ABSTAIN")

    # 3
    def test_lut_real_query_or_honest_abstain(self):
        r = PDKDeviceCharAgent().run(
            {"device": "nfet_03v3", "corner": "typical", "l_um": 1.0,
             "vds_v": 1.0, "vgs_v": 1.0})
        if r.status == "OK":  # CP008 LUT present in this workspace
            self.assertEqual(r.quantities["lut_rows_total"], 40986)
            self.assertGreater(r.quantities["gm_id_per_v"], 0)
            self.assertLess(r.quantities["gm_id_per_v"], 40)
        else:
            self.assertEqual(r.status, "ABSTAIN")

    def test_lut_no_extrapolation(self):
        r = PDKDeviceCharAgent().run(
            {"device": "nfet_03v3", "corner": "typical", "l_um": 100.0,
             "vds_v": 1.0, "vgs_v": 1.0})
        self.assertEqual(r.status, "ABSTAIN")

    def test_lut_missing_file_abstains(self):
        r = PDKDeviceCharAgent("/nonexistent/lut.csv").run(
            {"device": "nfet_03v3", "corner": "typical", "l_um": 1,
             "vds_v": 1, "vgs_v": 1})
        self.assertEqual(r.status, "ABSTAIN")

    # 4
    def test_sizing_gm_and_ranking(self):
        r = SizingAgent().run({"gbw_hz": 1e6, "cl_f": 2e-12,
                               "gm_id_grid": [10, 20],
                               "id_per_w_a_per_um": 5e-6})
        self.assertEqual(r.status, "OK")
        self.assertAlmostEqual(r.quantities["gm_required_s"],
                               2 * math.pi * 1e6 * 2e-12)
        best = r.outputs["candidates_ranked_by_w"][0]
        self.assertEqual(best["gm_id_per_v"], 20)  # less Id -> less W

    def test_sizing_noise_can_dominate(self):
        r = SizingAgent().run({"gbw_hz": 1e3, "cl_f": 1e-12,
                               "en_v_sqrt_hz": 5e-9, "gm_id_grid": [15],
                               "id_per_w_a_per_um": 5e-6})
        self.assertIn("noise", r.outputs["gm_basis"])

    def test_sizing_nan_abstains(self):
        r = SizingAgent().run({"gbw_hz": float("nan"), "cl_f": 1e-12,
                               "gm_id_grid": [15],
                               "id_per_w_a_per_um": 5e-6})
        self.assertEqual(r.status, "ABSTAIN")

    # 5 seeded defects
    def test_verification_catches_inflated_sndr(self):
        r = VerificationAgent().run({
            "kind": "sndr_value", "claim": "SNDR 91dB",
            "evidence": {"stated_sndr_db": 91, "signal_power": 1.0,
                         "noise_power": 1e-7}})  # actually 70 dB
        self.assertEqual(r.status, "DEFECT")

    def test_verification_clean_sndr_passes(self):
        r = VerificationAgent().run({
            "kind": "sndr_value", "claim": "SNDR 85dB",
            "evidence": {"stated_sndr_db": 85.0, "signal_power": 1.0,
                         "noise_power": 10 ** -8.5,
                         "method": "tran_noise", "fnoicor": 1}})
        self.assertEqual(r.status, "OK")

    def test_verification_noncoherent_fft_and_fnoicor(self):
        r = VerificationAgent().run({
            "kind": "sndr_value", "claim": "x",
            "evidence": {"stated_sndr_db": 85, "signal_power": 1,
                         "noise_power": 10 ** -8.5,
                         "fft_coherent": False, "window_applied": False,
                         "fnoicor": 0, "flicker_claimed": True}})
        self.assertEqual(r.status, "DEFECT")
        self.assertEqual(len(r.defects), 2)

    def test_verification_settling_ideal_basis(self):
        r = VerificationAgent().run({
            "kind": "settling", "claim": "pass",
            "evidence": {"v_final_v": 1.0, "v_sampled_v": 1.0001,
                         "gate_uv": 500, "claimed_pass": True,
                         "basis": "ideal_elements",
                         "realization_measured": False}})
        self.assertEqual(r.status, "DEFECT")

    # 6
    def test_layout_area_and_unproven(self):
        r = LayoutAgent().run({
            "keepout_um2": 330000,
            "cells": [{"name": "afe", "area_um2": 396200,
                       "proven": False}]})
        self.assertEqual(r.status, "FAIL")

    def test_layout_pattern_symmetry(self):
        base = {"keepout_um2": 10000,
                "cells": [{"name": "pair", "area_um2": 100,
                           "proven": True}], "dummies": True}
        self.assertEqual(LayoutAgent().run(
            {**base, "pattern": "ABBA"}).status, "OK")
        self.assertEqual(LayoutAgent().run(
            {**base, "pattern": "AABB"}).status, "FAIL")

    def test_layout_matching_without_avt_abstains(self):
        r = LayoutAgent().run({
            "keepout_um2": 10000, "matching_claimed": True,
            "cells": [{"name": "pair", "area_um2": 100, "proven": True}]})
        self.assertEqual(r.status, "ABSTAIN")

    def test_layout_pelgrom_quantitative(self):
        r = LayoutAgent().run({
            "keepout_um2": 10000, "avt_mv_um": 5.0, "w_um": 10,
            "l_um": 1, "sigma_vth_budget_mv": 1.0,
            "cells": [{"name": "pair", "area_um2": 100, "proven": True}]})
        self.assertEqual(r.status, "FAIL")  # 5/sqrt(10)=1.58 > 1.0
        self.assertAlmostEqual(r.quantities["sigma_vth_mv"], 1.581,
                               places=2)

    # 7
    def test_diagnosis_ranking_and_ablation_cap(self):
        r = DiagnosisAgent().run({
            "signatures": {"sign_flip_with_size": True,
                           "ideal_passes": True},
            "ablations_done": [],
            "hypotheses": [
                {"name": "switch_ron_injection",
                 "supports": {"sign_flip_with_size": 3,
                              "ideal_passes": 2},
                 "required_ablations": ["corner_screen"]},
                {"name": "bias_topology",
                 "supports": {"ideal_passes": -1},
                 "contradicts": {"ideal_passes": 3}}]})
        self.assertEqual(r.outputs["top"]["hypothesis"],
                         "switch_ron_injection")
        self.assertEqual(r.outputs["top"]["state"], "UNCONFIRMED")

    def test_diagnosis_no_evidence_abstains(self):
        r = DiagnosisAgent().run({"signatures": {},
                                 "hypotheses": [{"name": "h",
                                                 "supports": {"x": 1}}]})
        self.assertEqual(r.status, "ABSTAIN")

    # 8
    def test_system_budgets_and_fw_reserve(self):
        r = SystemIntegrationAgent().run({
            "blocks": [{"name": "afe", "power_mw": 4.77,
                        "area_um2": 396200, "noise_uvrms": 0.6},
                       {"name": "dig", "power_mw": 1.0,
                        "area_um2": 100000, "noise_uvrms": 0.3}],
            "budgets": {"power_mw": 10, "area_um2": 330000,
                        "noise_uvrms": 0.795},
            "fw_size_b": 16016, "imem_b": 16384})
        self.assertEqual(r.status, "FAIL")  # area + FW reserve
        self.assertAlmostEqual(r.quantities["total_noise_uvrms"],
                               math.hypot(0.6, 0.3))

    def test_system_missing_block_field_abstains_not_zero(self):
        r = SystemIntegrationAgent().run({
            "blocks": [{"name": "afe", "power_mw": None}],
            "budgets": {"power_mw": 10}})
        self.assertEqual(r.status, "ABSTAIN")

    # 9 negative controls
    def test_qualification_controls_all_caught(self):
        r = QualificationAgent().run({"claims": []})
        self.assertEqual(r.quantities["false_negatives"], [])
        self.assertEqual(r.quantities["false_positives"], [])
        self.assertEqual(r.quantities["controls_defect_caught"],
                         r.quantities["controls_defect_total"])

    def test_qualification_seeded_defect_claim(self):
        r = QualificationAgent().run({"claims": [
            {"claim": "EXCURSION_OK", "kind": "excursion",
             "evidence": {"max_terminal_v": 3.49,
                          "nominal_supply_v": 3.3, "rating_v": None,
                          "rating_dispositioned": False}}]})
        self.assertEqual(r.status, "DEFECT")

    def test_qualification_unknown_kind_abstains(self):
        r = QualificationAgent().run({"claims": [
            {"claim": "?", "kind": "nonsense", "evidence": {}}]})
        self.assertEqual(r.status, "ABSTAIN")

    # 10
    def test_knowledge_cpa_unknown_without_baseline(self):
        r = KnowledgeMetricsAgent().run({"entries": [
            {"id": "KB-1", "statement": "s", "status": "MEASURED",
             "evidence": "e", "applicability_limits": ["x"],
             "invalidation": "y"}],
            "kpi": {"done": 31, "total": 51}})
        self.assertEqual(r.quantities["cpa"], "UNKNOWN")
        self.assertEqual(r.quantities["kpi"], "31/51")

    def test_knowledge_invalidated_cited_as_current(self):
        r = KnowledgeMetricsAgent().run({"entries": [
            {"id": "KB-1", "statement": "s",
             "status": "INVALIDATED_AS_REALIZABLE_IDEAL_ONLY",
             "evidence": "e", "applicability_limits": ["x"],
             "invalidation": "y", "cited_as_current": True}]})
        self.assertEqual(r.status, "DEFECT")


class TestAdapter(unittest.TestCase):
    def _req(self, **kw):
        return make_request("smart_meter_to_aeic", "REQ-1", "ota",
                            "size input pair?", **kw)

    def test_version_mismatch_abstains(self):
        req = self._req()
        req["adapter_version"] = "0.1"
        self.assertTrue(validate_request(req))
        self.assertEqual(run_request(req)["status"], "ABSTAIN")

    def test_non_whitelisted_field_rejected(self):
        req = self._req()
        req["github_token"] = "x"
        self.assertTrue(validate_request(req))

    def test_end_to_end_screening_candidate(self):
        req = self._req(spec={
            "sndr_db": 85, "vin_pk_v": 0.201, "ota_share_frac": 0.5,
            "sizing": {"gbw_hz": 1e6, "cl_f": 2e-12,
                       "gm_id_grid": [10, 15, 20],
                       "id_per_w_a_per_um": 5e-6}},
            constraints=[C(id="SPEC-SNDR", level="system",
                           quantity="sndr", unit="dB", comparator=">=",
                           value=85)])
        resp = run_request(req)
        self.assertIn(resp["status"], ("OK", "ABSTAIN"))
        self.assertEqual(resp["candidate"]["state"],
                         "SCREEN_ONLY_NOT_QUALIFIED")
        self.assertEqual(
            resp["reserved_gates"]["production_adoption"],
            "NOT_AUTHORIZED_BY_ADAPTER")
        json.dumps(resp)  # must be JSON-clean (no NaN)

    def test_conflicting_constraints_fail(self):
        req = self._req(constraints=[
            C(id="A", quantity="nb", unit="V", comparator=">=", value=1.2),
            C(id="B", quantity="nb", unit="V", comparator="<=", value=1.1)])
        self.assertEqual(run_request(req)["status"], "FAIL")

    def test_sanitize_strips_secrets_paths_emails_nan(self):
        clean, redactions = sanitize({
            "api_token": "abc", "note": "mail me a@b.com /home/x/y.py",
            "value": float("nan"), "commit": "a" * 40})
        self.assertNotIn("api_token", clean)
        self.assertNotIn("@", clean["note"])
        self.assertNotIn("/home/", clean["note"])
        self.assertIsNone(clean["value"])
        self.assertTrue(redactions)
        json.dumps(clean)

    def test_feedback_whitelist(self):
        resp = run_request(self._req(spec={"sndr_db": 85,
                                           "vin_pk_v": 0.201,
                                           "ota_share_frac": 0.5}))
        fb = sanitized_feedback(resp)
        self.assertNotIn("results", fb)
        self.assertIn("status", fb)


if __name__ == "__main__":
    unittest.main(verbosity=1)
