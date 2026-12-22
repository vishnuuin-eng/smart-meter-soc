#!/usr/bin/env python3
"""Failing-first: naive interlock must violate; contract must not."""
import unittest
from sec_dft_por_calc import (THREATS, threat_summary, interlock,
                              naive_interlock, invariant_violations,
                              exit_transition, relay_vs_holdup,
                              rtc_backup_life, save_and_recharge, build)


class TestThreatMatrix(unittest.TestCase):
    def test_18_rows_unique_ids(self):
        self.assertEqual(len(THREATS), 18)
        self.assertEqual(len({t[0] for t in THREATS}), 18)

    def test_every_row_has_verification_and_gate(self):
        for t in THREATS:
            self.assertTrue(t[6] and t[8], t[0])
            self.assertEqual(set(t[5]), {"A", "B_rom", "B_hyb", "C", "D"})

    def test_dlms_row_high_under_all_options(self):
        # RoT choice cannot close comms-auth row T-07
        self.assertIn("T-07", threat_summary()["rows_high_under_every_option"])

    def test_option_A_worst_high_count(self):
        s = threat_summary()
        self.assertGreater(s["A"]["H"], s["B_hyb"]["H"])
        self.assertGreater(s["A"]["H"], s["D"]["H"])

    def test_cmac_scan_rows_worse_than_hash(self):
        # device secret on-die (C) raises scan/debug/readback residual vs B
        s = threat_summary()
        self.assertGreater(s["C"]["H"], s["B_hyb"]["H"])


class TestInterlock(unittest.TestCase):
    def test_naive_fails_first(self):
        combos, viol, _ = invariant_violations(naive_interlock)
        self.assertEqual(combos, 1024)
        self.assertGreater(viol, 100)  # wired-through is badly broken

    def test_contract_P1_zero_violations(self):
        combos, viol, _ = invariant_violations(interlock, "P1")
        self.assertEqual((combos, viol), (1024, 0))

    def test_contract_P2_zero_violations(self):
        _, viol, _ = invariant_violations(interlock, "P2")
        self.assertEqual(viol, 0)

    def test_locked_scan_denied_even_with_auth_P1(self):
        o = interlock("LOCKED_FIELD", True, False, False, False,
                      True, True, False, True, "P1")
        self.assertFalse(o["scan_en"])

    def test_P2_needs_auth_and_zeroize_and_no_secrets(self):
        base = dict(lifecycle="LOCKED_FIELD", scan_req=True, debug_req=False,
                    mbist_req=False, mux_req=False, por_released=True,
                    policy="P2")
        self.assertTrue(interlock(auth_ok=True, secrets_present=False,
                                  zeroized=True, **base)["scan_en"])
        self.assertFalse(interlock(auth_ok=False, secrets_present=False,
                                   zeroized=True, **base)["scan_en"])
        self.assertFalse(interlock(auth_ok=True, secrets_present=True,
                                   zeroized=True, **base)["scan_en"])
        self.assertFalse(interlock(auth_ok=True, secrets_present=False,
                                   zeroized=False, **base)["scan_en"])

    def test_provisioned_unlocked_window_closed_when_secrets_present(self):
        # ordering window: keys in, lock bit not yet set -> scan still denied
        o = interlock("PROVISIONED_UNLOCKED", True, True, True, True,
                      True, True, True, False, "P2")
        self.assertFalse(any(o[k] for k in
                             ("scan_en", "debug_en", "mbist_en", "mux_en")))

    def test_virgin_scan_allowed_but_relay_cpu_efuse_off(self):
        o = interlock("VIRGIN", True, False, False, False,
                      False, True, False, False)
        self.assertTrue(o["scan_en"])
        self.assertFalse(o["relay_drive_en"] or o["cpu_run_en"]
                         or o["efuse_prog_en"])

    def test_por_assert_kills_everything(self):
        o = interlock("VIRGIN", True, True, True, True,
                      True, False, False, True)
        self.assertFalse(any(o.values()))

    def test_exit_requires_por_cycle_and_verify(self):
        s = exit_transition("TEST_ACTIVE", "exit_req")
        self.assertEqual(s, "RESET_REQUIRED")
        self.assertEqual(exit_transition(s, "verify_ok"), "RESET_REQUIRED")
        s = exit_transition(s, "por_cycle")
        self.assertEqual(exit_transition(s, "verify_ok"), "FIELD_RUN")
        self.assertEqual(exit_transition(s, "verify_fail"), "LOCKED_OUT")


class TestPorRtcRelay(unittest.TestCase):
    def test_relay_pulse_dwarfs_holdup(self):
        r = relay_vs_holdup()
        self.assertAlmostEqual(r["cap470uF_dV0.3"]["charge_uC_[S]"], 141.0)
        # 50mA x 30ms latching-relay-class pulse = 10.6x that charge
        self.assertAlmostEqual(
            r["relay_50mA_30ms"]["x_470uF_dV0.3_charge"], 10.64, places=2)

    def test_rtc_supercap_vs_battery_span(self):
        r = rtc_backup_life()
        self.assertAlmostEqual(
            r["supercap_0.47F_dV1.0"]["days_at_5uA_[S]"], 1.09, places=2)
        self.assertGreater(r["battery_220mAh"]["days_at_5uA_[S]"], 1000)

    def test_switchover_decoupling_is_tiny(self):
        r = rtc_backup_life()["switchover_decoupling_uF_[S]"]
        self.assertLess(max(r.values()), 10)  # uF class, not board-cap class

    def test_save_write_span_800x(self):
        s = save_and_recharge()["save_write_ms_[S]"]
        self.assertAlmostEqual(s["rec256B_10kBps"], 25.6)
        self.assertAlmostEqual(s["rec32B_1000kBps"], 0.032)

    def test_sensitivity_elasticities(self):
        s = save_and_recharge()["cap_sensitivity_[S]"]
        self.assertAlmostEqual(s["dV_minus10pct_C_change_pct"], 11.11, places=2)
        self.assertAlmostEqual(
            s["usable_energy_frac_3.3to3.0V_pct_of_stored"], 17.36, places=2)

    def test_build_unknowns_stay_null(self):
        b = build()
        self.assertIsNone(b["anchors"]["relay_type"])
        self.assertIsNone(b["anchors"]["rtc_backup_source"])
        self.assertIsNone(b["die_slack_claim"])
        self.assertFalse(b["approved"])
        self.assertEqual(b["live_evals"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
