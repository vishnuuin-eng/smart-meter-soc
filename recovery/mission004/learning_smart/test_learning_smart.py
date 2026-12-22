#!/usr/bin/env python3
"""Offline tests (0 ngspice): protocol/no-leakage, accounting, chop, AFE."""
import hashlib, json, os, unittest
import run_all as r

HERE = os.path.dirname(os.path.abspath(__file__))
RES = json.load(open(os.path.join(HERE, "results.json")))
PRED = json.load(open(os.path.join(HERE, "predictions_frozen.json")))

class TestProtocol(unittest.TestCase):
    def test_tasks_unseen(self):
        for _, i, ratio in r.TASKS:
            self.assertNotIn((i, ratio), r.MISSION003_SEEN)
        self.assertEqual(len(r.TASKS), 4)
    def test_frozen_hash(self):
        sha = hashlib.sha256(open(os.path.join(
            HERE, "predictions_frozen.json"), "rb").read()).hexdigest()
        self.assertEqual(sha, RES["predictions_frozen_sha256"])
    def test_sizing_reproduces_frozen(self):
        rows = r.load_pareto()
        for name, iref, ratio in r.TASKS:
            b, _ = r.size_B(iref, ratio); c, _ = r.size_C(rows, iref, ratio)
            self.assertAlmostEqual(b["wref"], PRED["tasks"][name]["B"]["wref"], places=9)
            self.assertAlmostEqual(c["wref"], PRED["tasks"][name]["C"]["wref"], places=9)
            self.assertEqual(b["L"], PRED["tasks"][name]["B"]["L"])
            self.assertEqual(c["L"], PRED["tasks"][name]["C"]["L"])
    def test_no_reserved(self):
        self.assertEqual(RES["reserved_not_run"],
                         ["POR42", "C35", "PhaseB", "screen14"])
        self.assertLessEqual(RES["ngspice_invocations"], RES["cap_ngspice"])
        self.assertEqual(RES["ngspice_invocations"], len(RES["ledger"]))

class TestAccounting(unittest.TestCase):
    def test_evals(self):
        a = RES["accounting"]
        self.assertEqual(a["marginal_evals"]["A_per_task"], [1, 3, 6, 3])
        self.assertEqual(a["marginal_evals"]["A_total"], 13)
        self.assertEqual(a["marginal_evals"]["B_total"], 4)
        self.assertEqual(a["marginal_evals"]["C_total"], 4)
        self.assertEqual(a["amortized_total_4tasks"], {"A": 13, "B": 5, "C": 15})
    def test_pass_counts(self):
        a = RES["accounting"]
        self.assertEqual(a["first_shot_pass"], {"A": 1, "B": 3, "C": 4, "n_tasks": 4})
        self.assertEqual(a["final_pass"], {"A": 4, "B": 3, "C": 4})
    def test_b_t3_rout_fail_preserved(self):
        m = RES["tasks"]["T3_60u_1to3"]["B"]["measured"]
        self.assertFalse(m["pass"]); self.assertLess(m["rout_gds_kohm"], 500)
        self.assertGreater(m["rout_gds_kohm"], 490)  # borderline, not relaxed
    def test_c_rout_prediction_accuracy(self):
        for t in RES["tasks"].values():
            self.assertLessEqual(abs(t["C"]["pred_err_rout_pct"]), 2.0)
    def test_area_order(self):
        a = RES["accounting"]["area_totals_um2"]
        self.assertLess(a["A"], a["C"]); self.assertLess(a["C"], a["B"])

class TestChop(unittest.TestCase):
    def test_replicate_cold_and_tt(self):
        self.assertAlmostEqual(RES["chop"]["chop_cold_both"]["pair_avg_absmax_uv"],
                               4953.6, delta=1.0)
        self.assertLess(RES["chop"]["chop_tt_both"]["pair_avg_absmax_uv"], 500)
    def test_h1_discriminators(self):
        ch = RES["chop"]
        # stiff nb at cold voltage does NOT fix; tt nb voltage does
        self.assertGreater(ch["chop_cold_idealnb1791"]["pair_avg_absmax_uv"], 4000)
        self.assertLess(ch["chop_cold_idealnb1458"]["pair_avg_absmax_uv"], 500)
        # direct pre-swap nd asymmetry: cold ~-210mV, tt ~0, ideal-nb-tt ~-2mV
        asym = lambda n: sum(a["nd_c_diff_mV"] for a in ch[n]["preswap_asym"]) / 4
        self.assertLess(asym("chop_cold_both"), -200)
        self.assertGreater(asym("chop_tt_both"), -5)
        self.assertGreater(asym("chop_cold_idealnb1458"), -5)
    def test_bbm_helps_not_sufficient(self):
        ch = RES["chop"]
        self.assertLess(ch["chop_cold_bbm20"]["pair_avg_absmax_uv"],
                        0.25 * ch["chop_cold_both"]["pair_avg_absmax_uv"])
        self.assertGreater(ch["chop_cold_bbm20"]["pair_avg_absmax_uv"], 500)
        self.assertAlmostEqual(ch["chop_cold_bbm50"]["pair_avg_absmax_uv"],
                               ch["chop_cold_bbm20"]["pair_avg_absmax_uv"], delta=20)
    def test_ablation_invalid(self):
        # single-path chop flips polarity and rails: not a valid pair-avg ablation
        for n in ("chop_cold_gate_only", "chop_cold_nd_only"):
            self.assertGreater(RES["chop"][n]["pair_avg_absmax_uv"], 1e6)

class TestAFE(unittest.TestCase):
    def test_ledger_arithmetic(self):
        a = RES["afe"]
        self.assertAlmostEqual(a["subtotal_kum2"] + a["routing_guard_kum2"],
                               a["nominal_total_kum2"], places=6)
        self.assertAlmostEqual(a["gap_keepout_kum2"], 66.25, places=6)
        self.assertAlmostEqual(a["shared_kum2"] + a["per_channel_blocks_total_kum2"],
                               a["subtotal_kum2"], places=6)
        self.assertEqual(a["by_confidence_label_kum2"], {"U": 90.0, "E": 155.0, "M": 72.0})
    def test_no_stack_closes_reserve(self):
        for v in RES["afe"]["stack_vs_gap"].values():
            self.assertFalse(v["closes_reserve_gap"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
