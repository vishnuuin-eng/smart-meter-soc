#!/usr/bin/env python3
"""Offline5-IP tests: synthetic inputs only, plain python3 -m unittest.
These are the regression benchmark: golden vectors must not drift
without a contract version bump."""
import math
import unittest

import ldo_contract as L
import rtc_contract as R


class Ldo(unittest.TestCase):
    def test_setpoint_and_divider_synthetic(self):
        # SYNTHETIC: 1.2V ref, Rtop/Rbot=1.75 -> 3.3V; divider 330k
        self.assertAlmostEqual(L.vout_setpoint_v(1.2, 210e3, 120e3), 3.3)
        self.assertAlmostEqual(L.divider_current_a(3.3, 210e3, 120e3), 10e-6)

    def test_accuracy_rss_requires_declaration(self):
        terms = {"ref": 0.01, "divider": 0.005, "vos": 0.004}
        a = L.accuracy_budget(3.3, terms, independence_declared=True)
        self.assertAlmostEqual(a["worst_case_v"], 3.3 * 0.019)
        self.assertLess(a["rss_v"], a["worst_case_v"])
        b = L.accuracy_budget(3.3, terms, independence_declared=False)
        self.assertIsNone(b["rss_v"])  # not faked
        self.assertEqual(b["worst_case_v"], a["worst_case_v"])

    def test_dropout_headroom_efficiency(self):
        self.assertAlmostEqual(L.dropout_v(0.1, 2.0), 0.2)
        self.assertAlmostEqual(L.headroom_margin_v(3.6, 3.3, 0.2), 0.1)
        self.assertAlmostEqual(L.efficiency(3.6, 3.3, 0.1, 0.001),
                               3.3 * 0.1 / (3.6 * 0.101))
        with self.assertRaises(L.Abstain):  # Vout>=Vin is spec error
            L.efficiency(3.3, 3.3, 0.1, 0.001)

    def test_pass_wl_regime_fences(self):
        # saturation golden: Id=.5*100u*WL*0.2^2 -> WL=50 for 100mA... check
        wl = L.pass_wl_square_law(0.1, 100e-6, 0.2, regime="saturation",
                                  vds_v=0.3)
        self.assertAlmostEqual(wl, 0.1 / (0.5 * 100e-6 * 0.04))
        wl_t = L.pass_wl_square_law(0.1, 100e-6, 1.0, regime="triode",
                                    vds_v=0.2)
        self.assertAlmostEqual(wl_t, 0.1 / (100e-6 * (0.2 - 0.02)))
        self.assertLess(wl_t, wl)  # dropout sizing differs: fence matters
        for kw in (dict(regime="saturation", vds_v=0.1),   # Vds<Vov
                   dict(regime="triode", vds_v=1.5),       # Vds>Vov
                   dict(regime="unknown", vds_v=0.3),
                   dict(regime="saturation")):             # vds missing
            with self.assertRaises(L.Abstain, msg=str(kw)):
                L.pass_wl_square_law(0.1, 100e-6, 0.2 if "triode" not in
                                     str(kw) else 1.0, **kw)

    def test_psrr_cascade_bypass_caps(self):
        seq = L.psrr_cascade_bound_db(40, 30)
        self.assertEqual((seq["best_db"], seq["worst_db"]), (70, 70))
        # bypass at 0 dB (divider ~1.0x class): cascade capped ~0 dB
        # no matter how good the LDO is -- the D-31 trap, quantified
        byp = L.psrr_cascade_bound_db(60, 30, bypass_transfer_db=0)
        self.assertLess(byp["worst_db"], 0.01)
        self.assertGreater(byp["best_db"], -0.01)
        # improving LDO 60->90 dB barely moves worst bound with bypass
        byp2 = L.psrr_cascade_bound_db(90, 30, bypass_transfer_db=0)
        self.assertAlmostEqual(byp["worst_db"], byp2["worst_db"], places=3)

    def test_transient_and_poles(self):
        dv = L.load_step_dv_v(0.05, 0.1, 10e-6, 2e-6)
        self.assertAlmostEqual(dv, 0.005 + 0.01)
        c = L.cout_needed_f(0.05, 2e-6, 0.01)
        self.assertAlmostEqual(L.load_step_dv_v(0.05, 0.0, c, 2e-6), 0.01)
        self.assertAlmostEqual(L.pole_zero_hz(1e3, 1e-9),
                               1 / (2 * math.pi * 1e-6))

    def test_window_unknown_rows_none(self):
        ok = L.check_operating_window(3.6, 4.0, 3.3, 0.1, 2.0,
                                      rail_vout="vout_avdd")
        self.assertEqual(ok["verdict"], "PASS_PARAMETRIC_HEADROOM_ONLY")
        self.assertIsNone(ok["psrr_meets_d31"])
        self.assertIsNone(ok["stable_all_cout_esr_load"])
        bad = L.check_operating_window(3.4, 4.0, 3.3, 0.1, 2.0)
        self.assertEqual(bad["verdict"], "FAIL_PARAMETRIC_HEADROOM")
        with self.assertRaises(L.Abstain):  # undeclared rail
            L.check_operating_window(3.6, 4.0, 3.3, 0.1, 2.0, rail_vin="?")

    def test_state_machine_por_coupling(self):
        s = L.transition("OFF", "enable")
        self.assertFalse(s["por_release_allowed"])
        s = L.transition("STARTUP", "power_good")
        self.assertTrue(s["por_release_allowed"])
        s = L.transition("REGULATED", "dropout_entered")
        self.assertEqual((s["dropout_warn"], s["por_release_allowed"]), (1, False))
        with self.assertRaises(L.Abstain):  # no silent OFF->REGULATED
            L.transition("OFF", "power_good")


class Rtc(unittest.TestCase):
    # SYNTHETIC crystal-class numbers, not a chosen part [U]
    CM, C0, CL, ESR = 2e-15, 1e-12, 12.5e-12, 50e3

    def test_loaded_freq_and_pulling(self):
        f = R.loaded_freq_hz(32768, self.CM, self.C0, self.CL)
        self.assertAlmostEqual(f, 32768 * (1 + 2e-15 / (2 * 13.5e-12)),
                               places=6)
        ppm_pf = R.pulling_ppm_per_pf(32768, self.CM, self.C0, self.CL)
        self.assertLess(ppm_pf, 0)
        # numeric derivative cross-check (independent path)
        # small step: 1 pF finite difference has ~7% curvature error
        df = (R.loaded_freq_hz(32768, self.CM, self.C0, self.CL + 1e-14)
              - f) / f * 1e6 / 0.01
        self.assertAlmostEqual(ppm_pf, df, delta=abs(df) * 0.01)
        with self.assertRaises(R.Abstain):  # Cm fence
            R.loaded_freq_hz(32768, 5e-12, self.C0, self.CL)

    def test_tc_and_ppm_conversion(self):
        self.assertAlmostEqual(R.tc_ppm(0.035, 85, 25), -0.035 * 3600)
        self.assertAlmostEqual(R.ppm_to_seconds_per_day(20), 1.728)

    def test_startup_margin_and_tau(self):
        gm5 = R.gm_crit_s(self.ESR, 32768, 25e-12, 25e-12, margin=5.0)
        chk = R.check_startup(gm5, self.ESR, 25e-12, 25e-12,
                              topology="pierce", margin_target=5.0)
        self.assertAlmostEqual(chk["margin_vs_esr_max"], 5.0, places=6)
        self.assertEqual(chk["verdict"], "PASS_PARAMETRIC_START_ONLY")
        self.assertIsNone(chk["ppm_meets_metering_spec"])  # [U]
        weak = R.check_startup(gm5 / 10, self.ESR, 25e-12, 25e-12,
                               topology="pierce")
        self.assertEqual(weak["verdict"], "FAIL_NO_START")
        tau = R.startup_tau_s(self.CM, 32768, 5 * self.ESR, self.ESR)
        self.assertGreater(tau, 0)
        with self.assertRaises(R.Abstain):  # no-start != slow-start
            R.startup_tau_s(self.CM, 32768, self.ESR, self.ESR)
        with self.assertRaises(R.Abstain):  # topology fence
            R.check_startup(gm5, self.ESR, 25e-12, 25e-12, topology="ring")

    def test_drive_backup_and_states(self):
        self.assertAlmostEqual(R.drive_power_w(1e-6, 50e3), 5e-8)
        self.assertAlmostEqual(R.backup_life_s(3600, 1e-6), 3.6e9)
        s = R.transition("MAIN", "main_lost")
        self.assertTrue(s["counting"])
        self.assertFalse(s["por_assert_allowed"])  # no spurious POR
        s = R.transition("BACKUP", "backup_exhausted")
        self.assertFalse(s["time_valid"])
        with self.assertRaises(R.Abstain):
            R.transition("MAIN", "backup_exhausted")


if __name__ == "__main__":
    unittest.main()
