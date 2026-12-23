#!/usr/bin/env python3
"""Tests for gate.py + sensor requirements. Run: python3 -m unittest test_gate -v"""
import json, math, pathlib, unittest
import gate, rules, sensor_adc_requirements as s

HERE = pathlib.Path(__file__).parent


class GateModes(unittest.TestCase):
    def test_artifacts_self_check(self):
        f = gate.artifacts()
        m = gate.metrics(f)
        self.assertEqual(m["false_positives_on_clean"].split("/")[0], "0")
        n_neg, d_neg = m["negative_controls_caught"].split("/")
        self.assertEqual(n_neg, d_neg)
        n_k, d_k = m["known_defects_detected"].split("/")
        self.assertEqual(n_k, d_k)
        self.assertEqual(m["sims_run_by_gate"], 0)
        self.assertIn("UNKNOWN", m["CPA"])

    def test_presim_clean_plan_passes_and_skips_counted(self):
        plan = {"pga_rf": {"rf_ohm": 3e12, "cf_F": 1e-12, "gain": 8,
                           "f_lo_Hz": 40, "f_hi_Hz": 500, "budget_uV": 0.25}}
        f = gate.presim(plan)
        self.assertFalse([x for x in f if x["status"] == "DEFECT"])
        self.assertEqual(len([x for x in f if x["status"] == "SKIP"]), 4)

    def test_presim_defective_plan_blocked(self):
        plan = {"chop_claim": {"label": "CHOP_CHARGE_SETTLING",
                               "base_uV": 664.5},
                "pga_rf": {"rf_ohm": 100e9, "cf_F": 1e-12, "gain": 8,
                           "f_lo_Hz": 40, "f_hi_Hz": 500}}
        f = gate.presim(plan)
        self.assertEqual(len([x for x in f if x["status"] == "DEFECT"]), 2)

    def test_precommit_register_and_budget(self):
        rec = gate.REC
        f = gate.precommit([HERE / "BLOCKER_REGISTER.json",
                            rec / "smrecovery009/adc_budget.json",
                            rec / "smrecovery009/BLOCKER_REGISTER.json"])
        self.assertEqual([x["status"] for x in f],
                         ["PASS", "PASS", "DEFECT"])


class Sensor(unittest.TestCase):
    def test_shunt_mapping(self):
        r = {x["point"]: x for x in s.rows()}
        self.assertAlmostEqual(r["20mVpk point"]["i_rms_A"], 28.284, places=3)
        self.assertAlmostEqual(r["20mVpk point"]["afe_in_mVpk"], 20.0, places=3)
        self.assertAlmostEqual(r["Imax=6Ib"]["afe_in_mVpk"], 42.426, places=3)
        self.assertAlmostEqual(r["Imax=6Ib"]["pga_x8_out_mVpk"], 339.41, places=2)
        self.assertAlmostEqual(r["Ib"]["afe_in_mVpk"], 7.071, places=3)

    def test_budget_arithmetic(self):
        self.assertAlmostEqual(s.nd_for_sndr(20.0), 0.795271, places=6)
        # PGA max 0.683679 + downstream/8 in quadrature = total budget
        self.assertAlmostEqual(math.hypot(0.683679, 3.25 / 8), 0.795271,
                               places=5)
        self.assertGreater(3.25 / 4, s.nd_for_sndr(20.0))  # gain4 impossible

    def test_energy_noise_separation(self):
        # Even at 3.25uV floor, 0.05Ib/PF0.5/1s energy noise << 0.5%
        vpk = math.sqrt(2) * 0.5 * 500e-6 * 1000
        self.assertLess(s.energy_noise_pct(vpk, 3.25, 1, pf=0.5), 0.1)
        # Averaging law: 100x time -> 10x smaller
        a = s.energy_noise_pct(vpk, 3.25, 1)
        self.assertAlmostEqual(s.energy_noise_pct(vpk, 3.25, 100), a / 10,
                               places=9)

    def test_register_011_valid(self):
        reg = json.loads((HERE / "BLOCKER_REGISTER.json").read_text())
        self.assertEqual(rules.audit_blocker_counts(reg), [])
        self.assertEqual(reg["counts"]["open_parents"], 12)


if __name__ == "__main__":
    unittest.main(verbosity=2)
