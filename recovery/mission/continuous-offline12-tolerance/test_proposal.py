"""Offline synthetic tests for tolerance-fence proposal. No simulator."""
import json, pathlib, unittest
P = json.loads((pathlib.Path(__file__).parent / "proposal.json").read_text())

def m_max(e_base, e_plus, e_minus):
    return max(abs((p + m) / 2 - b) for b, p, m in zip(e_base, e_plus, e_minus))

def convergence_ok(e_tol1, e_tol2, limit=5.0):
    return max(abs(a - b) for a, b in zip(e_tol1, e_tol2)) <= limit

class TestProposal(unittest.TestCase):
    def test_cap_arithmetic(self):
        decks = P["decks_T19_ordered"]
        self.assertEqual(len(decks), 19)
        self.assertEqual([d["n"] for d in decks], list(range(1, 20)))
        self.assertEqual(len({d["name"] for d in decks}), 19)
        self.assertEqual(P["cost"]["cap_evals"], 19)
        self.assertEqual(P["cost"]["contingency"], 0)
        self.assertEqual(sum(d["stage"] == "TA" for d in decks), 5)
        self.assertEqual(sum(d["stage"] == "TB" for d in decks), 14)

    def test_mandated_bundle_exact_tested_settings(self):
        self.assertEqual(P["mandated_tol1"]["options"],
                         ".options reltol=1e-5 abstol=1e-12 vntol=1e-7")
        self.assertIn("0.1n", P["mandated_tol1"]["tran"])
        # ultra is check-only, strictly tighter in every term
        self.assertIn("reltol=3e-6", P["convergence_tol2_ultra_check_only"]["options"])

    def test_gated_rows_at_vos_gate_no_extrapolation(self):
        v = {(d["row"], d["vinj_mv"]) for d in P["decks_T19_ordered"]}
        for row, d in [("C05_tt", 1.493502), ("C05_cold", 2.256561)]:
            self.assertIn((row, d), v); self.assertIn((row, -d), v); self.assertIn((row, 0.0), v)

    def test_controls_present(self):
        rows = {d["row"] for d in P["decks_T19_ordered"]}
        # sensitivity-demonstrating row + F4 verdict controls + holdout + candB
        self.assertTrue({"F5_hot", "F5_cold", "candB_cold", "candB_hot",
                         "F5_tt", "candB_tt", "C05_tt", "C05_cold"} <= rows)

    def test_synthetic_shift_fence(self):
        base = [-472.8, -677.8] * 4
        plus = [b + 102.3 for b in base]          # linear, no shift
        minus_clean = [b - 102.3 for b in base]
        minus_shifted = [b - 102.3 + 124.6 for b in base]  # cap8 default-tol pattern
        self.assertLessEqual(m_max(base, plus, minus_clean), 5.0)   # T2 PASS case
        self.assertAlmostEqual(m_max(base, plus, minus_shifted), 62.3, places=6)
        self.assertGreater(m_max(base, plus, minus_shifted), 5.0)   # T2 STOP case

    def test_synthetic_convergence_gate(self):
        e1 = [-983.9, -198.5, -987.6, -203.6]
        self.assertTrue(convergence_ok(e1, [x + 0.6 for x in e1]))   # tight-like residual
        self.assertFalse(convergence_ok(e1, [x + 124.6 for x in e1]))  # unconverged STOP
        self.assertFalse(convergence_ok(e1, [x + 5.001 for x in e1]))

    def test_retained_holds(self):
        self.assertEqual(P["basis"]["phase_b147"], "HOLD")
        self.assertIn("retained", P["basis"]["f6"])
        self.assertEqual(P["basis"]["limits_uv"]["Q"], 500)
        self.assertTrue(P["offline_only"]); self.assertEqual(P["live_simulator_runs"], 0)

    def test_wall_arithmetic(self):
        self.assertAlmostEqual(19 * 34.748 / 60, 11.0, delta=0.1)
        self.assertAlmostEqual(147 * 34.748 / 60, 85.1, delta=1.0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
