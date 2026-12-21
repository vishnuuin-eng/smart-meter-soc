#!/usr/bin/env python3
"""Offline4 tests: synthetic inputs only, plain python3 -m unittest."""
import unittest

import area_levers as AL
import por_contract as POR
import dxmax_triple_gate as TG


class Area(unittest.TestCase):
    def test_r0_gap(self):
        s = AL.summary()
        self.assertEqual(s["gap_nominal_vs_keepout"], 66.89)
        self.assertEqual(s["gap_nominal_vs_usable"], 99.89)
        self.assertFalse(s["stacks_on_compatible_baselines"]
                         ["moderate_on_R0"]["fit_claim"])

    def test_moderate_on_r0_still_over_keepout(self):
        r = AL.apply_stack((396.89, 396.89), (35.0, 48.0))
        self.assertEqual(r["total_kum2"], [348.89, 361.89])
        self.assertGreater(r["gap_vs_keepout"][0], 0)

    def test_aggressive_pairing_discipline(self):
        incl = AL.apply_stack((396.89, 396.89), (60.0, 95.0))
        excl = AL.apply_stack((421.89, 446.89), (60.0, 95.0))
        # optimistic corner crosses keepout, neither reaches reserve
        self.assertLess(incl["gap_vs_keepout"][0], 0)
        self.assertGreater(incl["gap_vs_usable_reserve"][0], 0)
        self.assertGreater(excl["gap_vs_usable_reserve"][0], 0)
        self.assertGreater(excl["total_kum2"][1], 330.0)

    def test_ovl45_moderate_without_o5(self):
        self.assertEqual(AL.moderate_without_o5(), (23.2, 30.96))
        r = AL.apply_stack((361.17, 361.17), AL.moderate_without_o5())
        self.assertGreaterEqual(r["total_kum2"][0], 330.0)  # no fit

    def test_adders_raise_required_saving(self):
        base = AL.required_saving(396.89)["to_keepout"]
        az = AL.required_saving(396.89, (9.0, 15.0))["to_keepout"]
        self.assertEqual(base, [66.89, 66.89])
        self.assertEqual(az, [75.89, 81.89])

    def test_resize_sensitivity(self):
        self.assertAlmostEqual(AL.resize_adder_sensitivity(1.51, 0.2),
                               7.49, places=2)
        with self.assertRaises(ValueError):
            AL.resize_adder_sensitivity(0.9, 0.2)


class Por(unittest.TestCase):
    def test_threshold_and_current_synthetic(self):
        # SYNTHETIC: 1.2V ref, 1:1 divider -> 2.4V; 3.3V/2Mohm
        self.assertAlmostEqual(POR.threshold_from_divider(1.2, 1e6, 1e6), 2.4)
        self.assertAlmostEqual(POR.divider_current_a(3.3, 1e6, 1e6), 1.65e-6)

    def test_holdup_inverse(self):
        c = POR.holdup_cap_needed_f(10e-3, 5e-3, 0.3)
        self.assertAlmostEqual(POR.warn_lead_time_s(c, 0.3, 10e-3), 5e-3)

    def test_window_and_unknown_bias_row(self):
        ok = POR.check_threshold_window(2.7, 2.9, 2.85, 0.05, 0.02)
        self.assertEqual(ok["verdict"], "PASS_PARAMETRIC")
        self.assertIsNone(ok["assert_before_bias_invalid"])  # [U], not faked
        bad = POR.check_threshold_window(2.88, 2.90, 2.85, 0.05, 0.02)
        self.assertEqual(bad["verdict"], "FAIL_PARAMETRIC")

    def test_state_machine(self):
        s = POR.transition("OFF", "rail_present")
        self.assertEqual((s["state"], s["por_n"], s["gates_default_off"]),
                         ("ASSERTED", 0, True))
        s = POR.transition("ASSERTED", "rail_above_rise_deglitched")
        self.assertEqual(s["state"], "WAIT_BIAS")
        with self.assertRaises(POR.Abstain):  # no release w/o bias_valid
            POR.transition("WAIT_BIAS", "rail_above_rise_deglitched")
        s = POR.transition("WAIT_BIAS", "bias_valid")
        self.assertEqual((s["state"], s["por_n"]), ("RELEASED", 1))
        s = POR.transition("RELEASED", "rail_below_warn")
        self.assertEqual(s["brownout_warn"], 1)
        s = POR.transition("RELEASED_WARN", "rail_below_fall")
        self.assertEqual(s["state"], "ASSERTED")

    def test_abstains(self):
        for fn in (lambda: POR.threshold_from_divider(float("nan"), 1, 1),
                   lambda: POR.warn_lead_time_s(1e-6, 0.3, 0),
                   lambda: POR.threshold_error_budget(2.4, {})):
            with self.assertRaises(POR.Abstain):
                fn()


def tg_kwargs(**over):
    kw = dict(vos_sys=TG.volt_from_mv(-0.662),
              sigma_rand=TG.volt_from_mv(0.954), sigma_n=60,
              sigma_basis="sample", sigma_policy="sample", k_sigma=3.0,
              gain_db=TG.db(69.5), r=TG.dimensionless(0.5), dyn_uv=15.0,
              dyn_source="synthetic", limit_sys_uv=500.0,
              limit_rand_uv=500.0, limit_dyn_uv=50.0,
              corner="synthetic-cold-like", cal_state="none")
    kw.update(over)
    return kw


class TripleGate(unittest.TestCase):
    def test_historical_class_rows_separated(self):
        r = TG.dxmax_triple_gate(**tg_kwargs())
        self.assertEqual(r.label, "UNREGISTERED")
        self.assertAlmostEqual(r.k_uv_per_mv, 666.4, delta=1.0)
        self.assertEqual(r.gates["sys"]["verdict"], "PASS")   # ~441 uV
        self.assertEqual(r.gates["rand"]["verdict"], "FAIL")  # ~1908 uV
        self.assertEqual(r.gates["dyn"]["verdict"], "PASS")
        self.assertEqual(r.overall, "FAIL")
        self.assertAlmostEqual(r.composed_dxmax_uv, 2364.0, delta=5.0)

    def test_composed_cannot_mask_gate_fail(self):
        # generous composed limit, tight sys limit: still FAIL overall
        r = TG.dxmax_triple_gate(**tg_kwargs(
            vos_sys=TG.volt_from_mv(0.3), sigma_rand=TG.volt_from_mv(0.01),
            limit_sys_uv=100.0, limit_composed_uv=10000.0))
        self.assertEqual(r.gates["composed_derived"]["verdict"], "PASS")
        self.assertEqual(r.overall, "FAIL")

    def test_all_pass_synthetic(self):
        r = TG.dxmax_triple_gate(**tg_kwargs(
            vos_sys=TG.volt_from_mv(0.05), sigma_rand=TG.volt_from_mv(0.05),
            dyn_uv=10.0))
        self.assertEqual(r.overall, "PASS")
        self.assertFalse(r.composed_gated)

    def test_ci_upper_policy_uses_upper(self):
        r = TG.dxmax_triple_gate(**tg_kwargs(
            sigma_policy="ci_upper", sigma_ci_upper=TG.volt_from_mv(1.164),
            limit_rand_uv=10000.0))
        self.assertAlmostEqual(r.gates["rand"]["value_uv"],
                               r.k_uv_per_mv * 3 * 1.164, delta=1.0)

    def test_cal_drift_added_to_sys_row(self):
        a = TG.dxmax_triple_gate(**tg_kwargs(limit_rand_uv=10000.0))
        b = TG.dxmax_triple_gate(**tg_kwargs(
            limit_rand_uv=10000.0, cal_state="post_cal_residual",
            drift_uv=120.0))
        self.assertAlmostEqual(b.gates["sys"]["value_uv"]
                               - a.gates["sys"]["value_uv"], 120.0)

    def test_fences_abstain(self):
        cases = [
            dict(r=TG.dimensionless(1.0)),                 # OUT_OF_FENCE
            dict(gain_db=TG.db(40.0)),
            dict(gain_db=TG.dimensionless(3000.0)),        # DIMENSION
            dict(vos_sys=TG.Q(-0.662, "mV")),              # mV trap
            dict(vos_sys=-0.662e-3),                       # bare number
            dict(regime="chopped"), dict(chopping=True),
            dict(extraction="offset_removed"),
            dict(sigma_policy=None), dict(sigma_basis=None),
            dict(sigma_n=None), dict(corner=""),
            dict(cal_state="post_cal_residual"),           # drift missing
            dict(dyn_source="unknown"), dict(dyn_uv=80.0),
            dict(limit_sys_uv=None), dict(k_sigma=None),
        ]
        for over in cases:
            with self.assertRaises(TG.Abstain, msg=str(over)):
                TG.dxmax_triple_gate(**tg_kwargs(**over))


if __name__ == "__main__":
    unittest.main()
