#!/usr/bin/env python3
"""Failing-first property tests for switch_model (analytic, no simulator).

Each test states a property the model MUST have; several encode the known
failure modes (both-devices-off, NaN, non-physical inputs) as abstentions.
Run: python3 -m unittest test_switch_model -v   (from this directory)
"""
import math
import unittest

import switch_model as sm

TT, SS, FF = sm.CORNERS["tt"], sm.CORNERS["ss"], sm.CORNERS["ff"]
VIN_LO, VIN_HI, VCM = 0.97, 2.33, 1.65


class TestRon(unittest.TestCase):
    def test_flat_ratio_makes_ron_vin_independent(self):
        r = sm.flat_ratio(TT)
        rons = [sm.ron(TT, 100.0, 100.0 * r, v, 3.3)
                for v in (VIN_LO, 1.251, VCM, 2.049, VIN_HI)]
        self.assertLess(max(rons) / min(rons), 1.0 + 1e-9)

    def test_ron_decreases_monotonically_with_width(self):
        vals = [sm.ron(TT, w, w * sm.flat_ratio(TT), VCM, 3.3)
                for w in (10, 50, 100, 200, 400)]
        self.assertTrue(all(a > b for a, b in zip(vals, vals[1:])))

    def test_ron_doubling_width_halves_ron(self):
        a = sm.ron(TT, 80, 200, VCM, 3.3)
        b = sm.ron(TT, 160, 400, VCM, 3.3)
        self.assertAlmostEqual(a / b, 2.0, places=9)

    def test_off_ratio_worst_at_vin_extreme(self):
        # Undersized PMOS (r=1 << flat 2.6): Ron must peak at high Vin.
        rons = {v: sm.ron(TT, 100, 100, v, 3.3) for v in (VIN_LO, VCM, VIN_HI)}
        self.assertGreater(rons[VIN_HI], rons[VCM])
        self.assertGreater(rons[VIN_HI], rons[VIN_LO])

    def test_ss_hot_worse_than_tt_and_ff(self):
        ss_hot = sm.hot(SS, 125)
        args = (100, 260, VCM)
        self.assertGreater(sm.ron(ss_hot, *args, 3.0), sm.ron(TT, *args, 3.3))
        self.assertGreater(sm.ron(TT, *args, 3.3), sm.ron(FF, *args, 3.6))

    def test_both_devices_off_abstains(self):
        # Vdd=1.2 < Vthn+|Vthp|=1.4: dead zone around mid-rail.
        with self.assertRaises(ValueError):
            sm.ron(TT, 100, 260, 0.6, 1.2)

    def test_sizing_meets_target_over_full_range(self):
        for p, vdd in ((TT, 3.3), (sm.hot(SS, 125), 3.0), (FF, 3.6)):
            s = sm.size_for_ron(p, 30.0, vdd, VIN_LO, VIN_HI)
            for i in range(41):
                v = VIN_LO + (VIN_HI - VIN_LO) * i / 40
                self.assertLessEqual(sm.ron(p, s["wn_um"], s["wp_um"], v, vdd),
                                     30.0 * (1 + 1e-9))

    def test_hot_derate_direction(self):
        h = sm.hot(TT, 125)
        self.assertLess(h.kn_prime, TT.kn_prime)
        self.assertLess(h.vthn, TT.vthn)
        c = sm.hot(TT, -40)
        self.assertGreater(c.kn_prime, TT.kn_prime)
        self.assertGreater(c.vthn, TT.vthn)


class TestSettling(unittest.TestCase):
    def test_contract_budget_arithmetic(self):
        # Contract Sec.3 states Ron <= ~30 ohm for Cs=2pF, eps=2.5e-4,
        # t~500ns. That is a 1000x arithmetic error in the contract:
        # 500e-9/(2e-12*ln(4000)) = 30.1 kOhm (tau=30ohm*2pF=60ps).
        # This test pins the CORRECT arithmetic; acceptance-number
        # correction is an owner decision, not made here.
        self.assertAlmostEqual(sm.ron_budget(500e-9, 2e-12, 2.5e-4),
                               30142.0, delta=1.0)

    def test_int2_budget_is_8x_int1(self):
        a = sm.ron_budget(500e-9, 2e-12, 2.5e-4)
        b = sm.ron_budget(500e-9, 0.25e-12, 2.5e-4)
        self.assertAlmostEqual(b / a, 8.0, places=9)

    def test_residual_limits(self):
        self.assertAlmostEqual(sm.settling_residual(30, 2e-12, 0.0), 1.0)
        self.assertLess(sm.settling_residual(30142, 2e-12, 500e-9), 2.6e-4)
        self.assertGreater(sm.settling_residual(60000, 2e-12, 500e-9),
                           sm.settling_residual(30000, 2e-12, 500e-9))


class TestInjectionFeedthrough(unittest.TestCase):
    def test_injection_signs_oppose(self):
        d = sm.injection_dv(TT, 100, 260, VCM, 3.3, 2e-12)
        self.assertLess(d["dv_nmos_v"], 0)
        self.assertGreater(d["dv_pmos_v"], 0)

    def test_slope_positive_and_scales_with_width_over_cs(self):
        s1 = sm.injection_slope(TT, 100, 260, 2e-12)
        s2 = sm.injection_slope(TT, 200, 520, 2e-12)   # 2x width
        s3 = sm.injection_slope(TT, 100, 260, 0.25e-12)  # Cs/8
        self.assertGreater(s1, 0)
        self.assertAlmostEqual(s2 / s1, 2.0, places=9)
        self.assertAlmostEqual(s3 / s1, 8.0, places=9)

    def test_slope_matches_finite_difference(self):
        wn, wp, cs = 120, 300, 2e-12
        fd = (sm.injection_dv(TT, wn, wp, VCM + 1e-4, 3.3, cs)["dv_net_v"]
              - sm.injection_dv(TT, wn, wp, VCM - 1e-4, 3.3, cs)["dv_net_v"]) / 2e-4
        self.assertAlmostEqual(fd, sm.injection_slope(TT, wn, wp, cs), places=6)

    def test_int2_scaled_switch_same_injection_dv(self):
        # Width /8 and Cs /8 (same Ron*Cs) -> identical injection step:
        # Int2 is NOT automatically safer on injection.
        a = sm.injection_dv(TT, 160, 416, VCM, 3.3, 2e-12)["dv_net_v"]
        b = sm.injection_dv(TT, 20, 52, VCM, 3.3, 0.25e-12)["dv_net_v"]
        self.assertAlmostEqual(a, b, places=12)

    def test_feedthrough_zero_when_overlap_caps_balance(self):
        d = sm.feedthrough_dv(TT, 100, 100, 2e-12, 3.3)  # Wn=Wp -> cn=cp
        self.assertAlmostEqual(d["dv_net_v"], 0.0, places=15)

    def test_cancellation_residual_bounds(self):
        self.assertEqual(sm.residual_after_cancellation(1e-3, 1.0), 1e-3)
        self.assertEqual(sm.residual_after_cancellation(1e-3, 0.0), 0.0)
        with self.assertRaises(ValueError):
            sm.residual_after_cancellation(1e-3, 1.5)


class TestNoiseLeakage(unittest.TestCase):
    def test_ktc_contract_arithmetic(self):
        # Contract: 45 uVrms/sample at 2 pF, 300 K [E arithmetic].
        self.assertAlmostEqual(sm.ktc_noise_vrms(2e-12) * 1e6, 45.5, delta=0.5)

    def test_ktc_scaling(self):
        ratio = sm.ktc_noise_vrms(0.25e-12) / sm.ktc_noise_vrms(2e-12)
        self.assertAlmostEqual(ratio, math.sqrt(8), places=9)
        self.assertAlmostEqual(
            sm.ktc_noise_vrms(2e-12, differential=True)
            / sm.ktc_noise_vrms(2e-12), math.sqrt(2), places=9)

    def test_leakage_budget_inverse(self):
        i = sm.leakage_budget_a(100e-6, 500e-9, 2e-12)
        self.assertAlmostEqual(sm.leakage_droop_v(i, 500e-9, 2e-12), 100e-6,
                               places=12)


class TestDriverLevelShifter(unittest.TestCase):
    def test_driver_delay_monotonic_in_width_and_load(self):
        t = [sm.driver_delay_s(TT, w, 1e-12, 3.3) for w in (5, 20, 80)]
        self.assertTrue(all(a > b for a, b in zip(t, t[1:])))
        self.assertGreater(sm.driver_delay_s(TT, 20, 2e-12, 3.3),
                           sm.driver_delay_s(TT, 20, 1e-12, 3.3))

    def test_driver_width_inverts_delay(self):
        w = sm.driver_width_for_delay(TT, 50e-9, 1e-12, 3.3, "n")
        self.assertAlmostEqual(sm.driver_delay_s(TT, w, 1e-12, 3.3), 50e-9,
                               places=15)

    def test_pmos_driver_wider_than_nmos(self):
        wn = sm.driver_width_for_delay(TT, 50e-9, 1e-12, 3.3, "n")
        wp = sm.driver_width_for_delay(TT, 50e-9, 1e-12, 3.3, "p")
        self.assertGreater(wp, wn)

    def test_ls_ratio_gt_1_and_worse_at_ss(self):
        # 1.8 V gate vs 3.3 V keeper: pull-down must be relatively wide.
        self.assertGreater(sm.ls_flip_ratio(TT), 1.0)
        self.assertGreater(sm.ls_flip_ratio(SS), sm.ls_flip_ratio(FF))

    def test_dynamic_power_scaling(self):
        self.assertAlmostEqual(sm.dynamic_power_w(1e-12, 3.3, 256e3),
                               1e-12 * 3.3 ** 2 * 256e3, places=15)


class TestAbstention(unittest.TestCase):
    def test_nan_and_inf_abstain_everywhere(self):
        bad = [math.nan, math.inf, -math.inf]
        for x in bad:
            with self.assertRaises(ValueError):
                sm.ron(TT, x, 260, VCM, 3.3)
            with self.assertRaises(ValueError):
                sm.ron_budget(x, 2e-12, 2.5e-4)
            with self.assertRaises(ValueError):
                sm.injection_dv(TT, 100, 260, x, 3.3, 2e-12)
            with self.assertRaises(ValueError):
                sm.ktc_noise_vrms(x)
            with self.assertRaises(ValueError):
                sm.driver_width_for_delay(TT, x, 1e-12, 3.3)

    def test_nonphysical_inputs_abstain(self):
        with self.assertRaises(ValueError):
            sm.ron(TT, -100, 260, VCM, 3.3)          # negative width
        with self.assertRaises(ValueError):
            sm.ron_budget(500e-9, 2e-12, 1.5)        # eps >= 1
        with self.assertRaises(ValueError):
            sm.injection_dv(TT, 100, 260, VCM, 3.3, 2e-12, alpha=1.5)
        with self.assertRaises(ValueError):
            sm.size_for_ron(TT, 30, 3.3, VIN_HI, VIN_LO)  # inverted range
        with self.assertRaises(ValueError):
            sm.ProcessAssumptions(-1e-6, 50e-6, 0.7, 0.7, 4.9e-15, 0.3e-15, 0.35)
        with self.assertRaises(ValueError):
            sm.hot(TT, -300)                          # below absolute zero
        with self.assertRaises(ValueError):
            sm.driver_delay_s(TT, 20, 1e-12, 0.5)     # Vdd below Vth

    def test_results_build_and_are_finite(self):
        res = sm.build_results()
        stack = [res]
        while stack:
            v = stack.pop()
            if isinstance(v, dict):
                stack.extend(v.values())
            elif isinstance(v, float):
                self.assertTrue(math.isfinite(v))


if __name__ == "__main__":
    unittest.main(verbosity=2)
