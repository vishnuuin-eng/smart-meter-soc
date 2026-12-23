#!/usr/bin/env python3
"""MISSION014 mc_aeic tests: MC stats acceptance, deck audit/transform,
R8 seeded defects + negative controls. Run: python3 -m pytest tests/
or python3 tests/test_mc_aeic014.py (stdlib unittest)."""
import json, random, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))
from mc_stats import summarize, precondition, wilson_ci
from mc_prep import audit_deck, make_mc_deck, protocol, CORNERS, M013
from r8_gate import check_r8

MOS_OK = [{"name": "chop_switches", "realization": "mos",
           "gate_critical": True, "in_signal_path": True},
          {"name": "sc_switches", "realization": "mos",
           "gate_critical": True, "in_signal_path": True},
          {"name": "clock_driver", "realization": "mos",
           "gate_critical": True, "in_signal_path": True}]
COLD_OK = {"ssm40": {"D_uV": 210, "gate_uV": 500, "temp_C": -40,
                     "branch_swing_V": 2.2, "switch_node_V": 0.45,
                     "vth_V": 0.85, "fold_node_V": 0.45},
           "tt27": {"D_uV": 180, "gate_uV": 500, "temp_C": 27}}

class TestMcStats(unittest.TestCase):
    def test_synthetic_pass(self):
        rng = random.Random(14)
        x = [rng.gauss(100, 80) for _ in range(30)]
        s = summarize(x, nominal_uV=120)
        self.assertEqual(s["n"], 30); self.assertLess(s["max_abs_uV"], 500)
        self.assertEqual(s["verdict"], "MC_SCREEN_PASS", s["reasons"])
        self.assertLess(s["mean_ci95_uV"][0], s["mean_uV"])
        self.assertGreater(s["sigma_ci95_uV"][1], s["sigma_uV"])
    def test_synthetic_sigma_fail_despite_all_pass(self):
        rng = random.Random(7)
        x = [max(-499, min(499, rng.gauss(250, 120))) for _ in range(30)]
        s = summarize(x, nominal_uV=250)
        self.assertEqual(s["verdict"], "NOT_QUALIFIED")  # |mean|+3sig or max
    def test_small_n_rejected_existing_012(self):
        s = summarize([92, 18], nominal_uV=187)  # 012 tt draws, KB-CHOP-004
        self.assertEqual(s["verdict"], "NOT_QUALIFIED")
        self.assertTrue(any("n=2" in r for r in s["reasons"]))
    def test_smoke_n2_rejected(self):
        s = summarize([218.64, -69.13], nominal_uV=319.31)
        self.assertEqual(s["verdict"], "NOT_QUALIFIED")
    def test_invalid_deck_blocks(self):
        s = summarize([100.0]*30, nominal_uV=100, n_invalid=1)
        self.assertEqual(s["verdict"], "NOT_QUALIFIED")
    def test_nominal_margin_precondition_in_stats(self):
        s = summarize([100.0]*30, nominal_uV=400)
        self.assertEqual(s["verdict"], "NOT_QUALIFIED")
    def test_wilson_n30_allpass(self):
        lo, hi = wilson_ci(30, 30)
        self.assertAlmostEqual(lo, 0.886, places=2); self.assertEqual(hi, 1.0)
    def test_precondition_c13_blocked(self):
        allowed, d = precondition({k: v[4] for k, v in CORNERS.items()})
        self.assertFalse(allowed)
        self.assertTrue(d["tt27"]["precondition_pass"])
        self.assertFalse(d["ssm40"]["precondition_pass"])
        self.assertFalse(d["ss125"]["precondition_pass"])  # missing != pass

class TestDeckPrep(unittest.TestCase):
    def base(self, corner="tt27"):
        return (M013 / "decks" / CORNERS[corner][0]).read_text()
    def test_audit_c13(self):
        for corner in ("tt27", "ffm40", "ssm40"):
            a = audit_deck(self.base(corner))
            self.assertEqual(a["mos_instances"], 46, corner)
            self.assertTrue(a["par_eq_m_ok"], corner)
            self.assertEqual(a["sw_stat_lines"], [], corner)  # mismatch OFF
            self.assertEqual(len(a["ideal_switches"]), 7, corner)
    def test_phi_overdrive_flagged_ssm40(self):
        a = audit_deck(self.base("ssm40"))
        self.assertEqual((a["vdd_V"], a["phi_pulse_V"]), (3.0, 3.3))
    def test_make_mc_deck(self):
        t = make_mc_deck(self.base("ssm40"), "mc_ssm40_draw000",
                         "MC014-SSM40-000", "/tmp/x.raw")
        a = audit_deck(t)
        self.assertEqual(a["sw_stat_lines"],
                         ["sw_stat_mismatch=1", "sw_stat_global=0"])
        self.assertIn("draw_id=MC014-SSM40-000", t)
        self.assertTrue(a["par_eq_m_ok"])
    def test_protocol_counts(self):
        p = protocol()
        self.assertEqual(p["planned_decks_primary"], 30)
        self.assertEqual(p["planned_decks_total_if_both_cold"], 60)
        self.assertEqual(len(set(p["primary_draw_ids"])), 30)
        self.assertEqual(p["primary_corner"], "ssm40")

class TestR8(unittest.TestCase):
    def test_seeded_011_ideal_pass_defect(self):
        v = check_r8({"claim": "CHOP_PASS_ALL_CORNERS_011",
                      "claim_type": "all_corners_pass",
                      "elements": [{"name": "chop_switches", "realization": "ideal",
                                    "gate_critical": True, "in_signal_path": True}],
                      "corners": {"ssm40": {"D_uV": 434, "gate_uV": 500, "temp_C": -40,
                                            "branch_swing_V": 3.0, "switch_node_V": 0.45,
                                            "vth_V": 0.85, "fold_node_V": 0.45}}})
        self.assertEqual(v.status, "DEFECT")
    def test_seeded_c13_qualified_defect(self):
        v = check_r8({"claim": "C13_QUALIFIED", "claim_type": "candidate_qualified",
                      "elements": MOS_OK + [{"name": "sc_switches_ideal",
                                             "realization": "ideal",
                                             "gate_critical": True,
                                             "in_signal_path": True},
                                            {"name": "branch_rail_1p6",
                                             "realization": "ideal_pwl",
                                             "gate_critical": True,
                                             "in_signal_path": True}],
                      "corners": {"ssm40": {"D_uV": 3050, "gate_uV": 500, "temp_C": -40,
                                            "branch_swing_V": 1.6, "switch_node_V": 0.45,
                                            "vth_V": 0.90, "fold_node_V": 0.13},
                                  "ffm40": {"D_uV": 1445, "gate_uV": 500, "temp_C": -40,
                                            "branch_swing_V": 1.6, "switch_node_V": 0.45,
                                            "vth_V": 0.55, "fold_node_V": 0.35},
                                  "tt27": {"D_uV": 319, "gate_uV": 500, "temp_C": 27}}})
        self.assertEqual(v.status, "DEFECT")
        self.assertGreaterEqual(len(v.defects), 3)  # ideal + cold D + Vov/fold
        self.assertAlmostEqual(v.quantities["ssm40_switch_Vov_V"], 0.25, places=2)
    def test_c13_direction_fail_retained_pass(self):  # negative control
        v = check_r8({"claim": "C13_DIRECTION_FAIL_RETAINED",
                      "claim_type": "fail_retained",
                      "elements": [{"name": "sc_switches", "realization": "ideal",
                                    "gate_critical": True, "in_signal_path": True}],
                      "corners": {"ssm40": {"D_uV": 3050, "gate_uV": 500,
                                            "temp_C": -40}}})
        self.assertEqual(v.status, "PASS")
    def test_synthetic_mos_cold_ok_pass(self):
        v = check_r8({"claim": "SYNTH_QUALIFIED", "claim_type": "candidate_qualified",
                      "elements": MOS_OK, "corners": COLD_OK})
        self.assertEqual(v.status, "PASS", v.defects)
    def test_ideal_noncritical_pass(self):  # negative control
        v = check_r8({"claim": "SYNTH2", "claim_type": "candidate_qualified",
                      "elements": MOS_OK + [{"name": "tb_vin_source",
                                             "realization": "ideal_source",
                                             "gate_critical": False,
                                             "in_signal_path": False}],
                      "corners": COLD_OK})
        self.assertEqual(v.status, "PASS")
    def test_warm_only_qualified_defect(self):
        v = check_r8({"claim": "WARM_ONLY", "claim_type": "all_corners_pass",
                      "elements": MOS_OK,
                      "corners": {"tt27": {"D_uV": 100, "gate_uV": 500, "temp_C": 27},
                                  "ff125": {"D_uV": 120, "gate_uV": 500, "temp_C": 125}}})
        self.assertEqual(v.status, "DEFECT")
    def test_missing_headroom_abstain(self):
        v = check_r8({"claim": "NO_VTH", "claim_type": "candidate_qualified",
                      "elements": MOS_OK,
                      "corners": {"ssm40": {"D_uV": 200, "gate_uV": 500,
                                            "temp_C": -40}}})
        self.assertEqual(v.status, "ABSTAIN")
    def test_missing_evidence_abstain(self):
        self.assertEqual(check_r8({"claim": "X", "claim_type": "block_pass"}).status,
                         "ABSTAIN")
        self.assertEqual(check_r8({"claim": "X"}).status, "ABSTAIN")
    def test_robust_crossing_defect(self):
        v = check_r8({"claim": "C13_ROBUST", "claim_type": "robust_pass",
                      "elements": MOS_OK, "corners": COLD_OK,
                      "neighbour_D_uV": -831})
        # COLD_OK tt D=180 (margin 320 > 50% gate) -> crossing alone ok;
        # use C13 tt 319 for defect case:
        self.assertEqual(v.status, "PASS")
        c = dict(COLD_OK); c["tt27"] = {"D_uV": 319, "gate_uV": 500, "temp_C": 27}
        v2 = check_r8({"claim": "C13_ROBUST", "claim_type": "robust_pass",
                       "elements": MOS_OK, "corners": c, "neighbour_D_uV": -831})
        self.assertEqual(v2.status, "DEFECT")
    def test_vov_boundary(self):
        c = {"ssm40": {"D_uV": 200, "gate_uV": 500, "temp_C": -40,
                       "branch_swing_V": 1.65, "switch_node_V": 0.45,
                       "vth_V": 0.85, "fold_node_V": 0.30}}  # Vov=0.35 exact
        v = check_r8({"claim": "BOUNDARY", "claim_type": "candidate_qualified",
                      "elements": MOS_OK, "corners": c})
        self.assertEqual(v.status, "PASS", v.defects)

if __name__ == "__main__":
    unittest.main(verbosity=2)
