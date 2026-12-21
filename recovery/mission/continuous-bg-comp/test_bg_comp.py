"""Failing-first tests for offline bandgap+comparator analytic contracts.
No ngspice / live data. Measured inputs are only those in the two C3 contracts."""
import math
import unittest

import bg_comp_model as m


class TestAbstain(unittest.TestCase):
    def test_nan_abstains_everywhere(self):
        for fn, args in [
            (m.delta_veb, (float("nan"),)),
            (m.psrr_dc_db, (float("nan"),)),
            (m.servo_offset_vref, (float("nan"),)),
            (m.kickback_dv, (float("nan"), 1e-12)),
            (m.fit_regen_tau, (float("nan"), 237.1)),
            (m.probit_p, (float("nan"), 0.0, 0.72e-3)),
        ]:
            with self.assertRaises(m.AbstainError):
                fn(*args)

    def test_inf_and_none_and_nonphysical_abstain(self):
        with self.assertRaises(m.AbstainError):
            m.delta_veb(float("inf"))
        with self.assertRaises(m.AbstainError):
            m.delta_veb(None)
        with self.assertRaises(m.AbstainError):
            m.delta_veb(-300.0)
        with self.assertRaises(m.AbstainError):
            m.kickback_dv(1e-15, 0.0)
        with self.assertRaises(m.AbstainError):
            m.fit_regen_tau(200.0, 237.1)  # delay must fall with Vid


class TestBandgap(unittest.TestCase):
    def test_delta_veb_1to8_at_300k(self):
        self.assertAlmostEqual(m.delta_veb(300.0), 0.05376, delta=2e-5)
        # PTAT: proportional to T
        self.assertAlmostEqual(m.delta_veb(600.0) / m.delta_veb(300.0), 2.0, places=12)

    def test_ratio_and_implied_veb_labelled(self):
        r = m.brokaw_decomposition()  # coeff=1 assumed, contract: exact coeff from deck
        self.assertAlmostEqual(r["r2_over_r1"], 1072 / 114, places=12)
        self.assertAlmostEqual(r["ptat_term_v"], 0.5055, delta=5e-4)
        self.assertAlmostEqual(r["implied_veb_v"], 1.2162 - r["ptat_term_v"], places=12)
        self.assertIn("assumed", r["coefficient_status"])

    def test_psrr_dc_minus35db_check(self):
        # 17 mV/V [M] -> -35.39 dB, contract rounds to -35 dB
        self.assertAlmostEqual(m.psrr_dc_db(0.017), -35.39, delta=0.01)
        self.assertAlmostEqual(m.psrr_dc_db(1.0), 0.0, places=12)

    def test_energy_supply_sensitivity_factor2(self):
        # 17mV/V * 100mV = 1.7mV = 0.1398% of 1.2162V; energy ~Vref^2 -> 0.28% [M R-EN row]
        s = m.supply_sensitivity(0.100)
        self.assertAlmostEqual(s["dvref_v"], 0.0017, places=12)
        self.assertAlmostEqual(s["dvref_pct"], 0.1398, delta=1e-3)
        self.assertAlmostEqual(s["energy_pct_if_vref_squared"], 0.2796, delta=2e-3)

    def test_servo_offset_and_noise_gain(self):
        self.assertAlmostEqual(m.noise_gain(), 1 + 1072 / 114, places=12)
        self.assertAlmostEqual(m.servo_offset_vref(1e-3), 10.4035e-3, delta=1e-6)
        # sign preserved
        self.assertLess(m.servo_offset_vref(-1e-3), 0)

    def test_tc_curvature_zero_slope_at_t0_and_box_tc(self):
        r = m.tc_curvature()  # analytic Veb(T) curvature model [E], eta stated
        self.assertAlmostEqual(r["slope_at_t0_v_per_k"], 0.0, delta=1e-9)
        self.assertGreater(r["box_tc_ppm_per_k"], 0)
        self.assertLess(r["box_tc_ppm_per_k"], 29.0)  # model below measured ±29: gap is the point
        self.assertEqual(r["measured_box_tc_ppm_per_k"], 29.0)
        self.assertIn("not a regression pass", r["status"])

    def test_resistor_tc_common_mode_cancels_in_ratio(self):
        # both -90 ppm/K [M model] -> ratio TC zero; mismatch enters 1:1
        self.assertAlmostEqual(m.ratio_tc_ppm(-90.0, -90.0), 0.0, places=12)
        self.assertAlmostEqual(m.ratio_tc_ppm(-90.0, -80.0), 10.0, places=12)

    def test_trim_segmentation_arithmetic(self):
        t = m.trim_segmentation()
        self.assertEqual(t["full_units"], 9)
        self.assertAlmostEqual(t["remainder_um"], 46.0, places=9)
        self.assertAlmostEqual(9 * 114 + t["remainder_um"], 1072.0, places=9)
        # 1 um of R2 length: dVref and dTC steps
        self.assertAlmostEqual(t["dvref_per_um_v"], m.delta_veb(300.0) / 114, places=12)
        self.assertAlmostEqual(t["dtc_ppm_per_k_per_um"], 1.29, delta=0.02)

    def test_trim_range_vs_poly_corner(self):
        # R +20% -> I -16.7% -> Veb shift kT/q ln(1/1.2); ratio/PTAT unchanged
        r = m.poly_corner_trim(0.20)
        self.assertAlmostEqual(r["dveb_v"], (m.K_OVER_Q * 300) * math.log(1 / 1.2), places=12)
        self.assertAlmostEqual(r["trim_um_to_compensate"], -r["dveb_v"] / (m.delta_veb(300.0) / 114), places=9)
        self.assertGreater(r["trim_um_to_compensate"], 0)
        r2 = m.poly_corner_trim(-0.20)
        self.assertLess(r2["trim_um_to_compensate"], 0)

    def test_noise_psd_requires_resistance_inputs(self):
        with self.assertRaises(m.AbstainError):
            m.output_noise_psd(en_v_per_sqrt_hz=10e-9, r1_ohm=None, r2_ohm=None)
        psd = m.output_noise_psd(en_v_per_sqrt_hz=10e-9, r1_ohm=10e3, r2_ohm=94e3)
        self.assertGreater(psd["total_v2_per_hz"], (10e-9 * m.noise_gain()) ** 2)
        self.assertAlmostEqual(psd["servo_term_v_per_sqrt_hz"], 10e-9 * m.noise_gain(), places=15)

    def test_mirror_replica_formula(self):
        # dI/I = (gm/I)dVth + lambda dVds ; inputs required, no invented values in results
        self.assertAlmostEqual(m.mirror_di_over_i(10.0, 1e-3, 0.05, 0.1), 0.015, places=12)


class TestComparator(unittest.TestCase):
    def test_tau_fit_measured_points(self):
        for corner, (t5, t20), tau in [
            ("ss", (253.3, 237.1), 11.686), ("tt", (86.5, 80.7), 4.184), ("ff", (40.3, 36.3), 2.885)]:
            f = m.fit_regen_tau(t5, t20)
            self.assertAlmostEqual(f["tau_ns"], tau, delta=0.01, msg=corner)
            # 2 points, 2 params (tau, intercept): residuals zero BY CONSTRUCTION, DOF=0
            self.assertEqual(f["dof"], 0)
            self.assertAlmostEqual(f["residual_5mv_ns"], 0.0, places=9)
            self.assertAlmostEqual(f["residual_20mv_ns"], 0.0, places=9)
            self.assertIn("no goodness-of-fit", f["status"])

    def test_delay_extrapolation_labelled(self):
        f = m.fit_regen_tau(253.3, 237.1)
        d = m.delay_at_vid(f, 1.0)  # 1 mV, below measured range
        self.assertAlmostEqual(d["delay_ns"], 253.3 + f["tau_ns"] * math.log(5.0), places=9)
        self.assertEqual(d["label"], "EXTRAPOLATED")
        d2 = m.delay_at_vid(f, 10.0)
        self.assertEqual(d2["label"], "INTERPOLATED")
        # Vid that just meets 381 ns ss: ~90 nV, extrapolated far outside data
        v = m.vid_at_delay(f, 381.0)
        self.assertAlmostEqual(v["vid_mv"], 8.98e-5, delta=2e-6)
        self.assertEqual(v["label"], "EXTRAPOLATED")

    def test_metastability_conditional_factor_only(self):
        f = m.fit_regen_tau(253.3, 237.1)
        r = m.metastability_conditional(f, t_resolve_ns=128.0)  # 381-253.3 margin [M arithmetic]
        self.assertAlmostEqual(r["exp_factor"], math.exp(-128.0 / f["tau_ns"]), places=15)
        self.assertAlmostEqual(r["exp_factor"], 1.76e-5, delta=1e-6)
        self.assertIn("not errors/decision", r["status"])
        with self.assertRaises(m.AbstainError):
            m.metastability_conditional(f, t_resolve_ns=float("nan"))

    def test_probit_and_separation(self):
        self.assertAlmostEqual(m.probit_p(0.0, 0.0, 0.72e-3), 0.5, places=12)
        self.assertAlmostEqual(m.probit_p(0.72e-3, 0.0, 0.72e-3), 0.84134, delta=1e-4)
        # sigma_total^2 = sigma_offset^2 + sigma_noise^2
        s = m.separate_sigma(sigma_total=1.0e-3, sigma_offset=0.72e-3)
        self.assertAlmostEqual(s["sigma_noise"], math.sqrt(1e-6 - 0.72e-3 ** 2), places=15)
        bad = m.separate_sigma(sigma_total=0.5e-3, sigma_offset=0.72e-3)
        self.assertEqual(bad["status"], "ABSTAIN_NEGATIVE_VARIANCE")

    def test_probit_fit_recovers_synthetic_estimator_only(self):
        # Estimator validation on exact probit probabilities (NOT measured data)
        vids = [x * 1e-3 for x in (-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5)]
        ps = [m.probit_p(v, 0.2e-3, 0.8e-3) for v in vids]
        fit = m.probit_fit(vids, ps)
        self.assertAlmostEqual(fit["vos_v"], 0.2e-3, delta=1e-9)
        self.assertAlmostEqual(fit["sigma_v"], 0.8e-3, delta=1e-9)
        self.assertLess(fit["max_abs_residual_p"], 1e-9)
        with self.assertRaises(m.AbstainError):
            m.probit_fit(vids, [0.0] + ps[1:])  # p=0 has no finite probit

    def test_probit_sample_size_plan(self):
        plan = m.probit_plan(n_per_point=1000)
        self.assertAlmostEqual(plan["se_p_at_half"], math.sqrt(0.25 / 1000), places=12)
        self.assertGreaterEqual(len(plan["vid_grid_in_sigma"]), 7)

    def test_kickback_budget(self):
        self.assertAlmostEqual(m.kickback_dv(1e-15, 1e-12), 1e-3, places=15)  # 1fC/1pF=1mV
        b = m.kickback_budget()
        self.assertAlmostEqual(b["q_max_100uv_c"], 1e-16, places=20)   # 0.1 fC
        self.assertAlmostEqual(b["q_max_500uv_c"], 5e-16, places=20)   # 0.5 fC
        self.assertAlmostEqual(b["headroom_after_84uv_c"], (500 - 84) * 1e-6 * 1e-12, places=20)

    def test_energy_per_mhz_fs_unknown(self):
        e = m.energy_power()
        self.assertAlmostEqual(e["uw_per_mhz_3ch"], 66.0, places=9)  # 22pJ*1MHz*3
        self.assertIn("fs unknown", e["status"])


class TestResults(unittest.TestCase):
    def test_build_results_no_nan_and_labels(self):
        r = m.build_results()
        s = repr(r)
        self.assertNotIn("nan", s.lower())
        self.assertEqual(r["meta"]["live_or_ngspice"], "none - offline analytic only")
        self.assertEqual(r["meta"]["adoption"], "none")
        for c in ("ss", "tt", "ff"):
            self.assertEqual(r["comparator"]["tau_fit"][c]["dof"], 0)


if __name__ == "__main__":
    unittest.main()
