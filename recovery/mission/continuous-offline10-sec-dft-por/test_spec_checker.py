"""Tests for offline10 spec checker. Run: python3 -m pytest -q (or unittest)."""
import unittest
from spec_checker import (authz_decide, authz_exhaustive, check_mutation_trace,
    counter_fresh_check, dft_outputs, dft_exhaustive, check_fsm_trace, DFT_FSM,
    POR_FSM, POR_OUTPUTS, check_por_trace, save_record_pick, por_window,
    holdup_nominal_uf, budget_ledger, directed_vectors, DENY,
    FW_RESERVE_B_M, MMIO_FREE_WINDOWS_M, MUTATION_ORDER)

class Sec(unittest.TestCase):
    def test_exhaustive_zero_violations(self):
        r = authz_exhaustive(); self.assertEqual(r["combos"], 3200)
        self.assertEqual(r["violations"], 0); self.assertGreater(r["allowed"], 0)
    def test_relay_happy_and_each_gate_denies(self):
        base = dict(cmd="relay_control", role=2, auth_ok=1, counter_fresh=1,
                    lifecycle="LOCKED_FIELD", audit_ready=1)
        self.assertEqual(authz_decide(**base), (True, 0))
        for k, v, bit in [("auth_ok", 0, "UNAUTHENTICATED"), ("role", 1, "ROLE"),
                          ("counter_fresh", 0, "COUNTER_NOT_FRESH"),
                          ("audit_ready", 0, "AUDIT_NOT_READY"),
                          ("lifecycle", "DECOMMISSIONED", "DECOMMISSIONED")]:
            ok, mask = authz_decide(**{**base, k: v})
            self.assertFalse(ok); self.assertTrue(mask & DENY[bit], (k, mask))
    def test_brownout_denies_mutation_not_read(self):
        self.assertFalse(authz_decide("relay_control", 2, 1, 1,
                                      "LOCKED_FIELD", 1, brownout=True)[0])
        self.assertTrue(authz_decide("read_energy", 1, 1, 0,
                                     "LOCKED_FIELD", 0, brownout=True)[0])
    def test_factory_closed_in_field_any_role(self):
        for role in range(5):
            self.assertFalse(authz_decide("trim_write", role, 1, 1,
                                          "LOCKED_FIELD", 1)[0])
        self.assertTrue(authz_decide("trim_write", 4, 1, 1, "VIRGIN", 1)[0])
    def test_unknown_command_denied(self):
        ok, mask = authz_decide("erase_all", 4, 1, 1, "VIRGIN", 1)
        self.assertFalse(ok); self.assertEqual(mask, DENY["UNKNOWN_COMMAND"])
    def test_read_needs_no_counter_or_audit(self):
        self.assertTrue(authz_decide("read_log", 2, 1, 0, "LOCKED_FIELD", 0)[0])
    def test_mutation_ordering(self):
        self.assertTrue(check_mutation_trace(list(MUTATION_ORDER))[0])
        self.assertTrue(check_mutation_trace(["RECEIVED", "DENIED"])[0])
        self.assertFalse(check_mutation_trace(
            ["RECEIVED", "AUTHZ_OK", "EXECUTED", "DENIED"])[0])
        self.assertFalse(check_mutation_trace(
            ["RECEIVED", "AUTHZ_OK", "AUDIT_RESERVED", "COUNTER_PERSISTED",
             "EXECUTED", "REPLIED"])[0])  # reply before audit commit
    def test_counter_freshness(self):
        self.assertTrue(counter_fresh_check(10, 9, 3, 3)[0])
        self.assertFalse(counter_fresh_check(9, 9, 3, 3)[0])       # replay
        self.assertFalse(counter_fresh_check(10, 9, 4, 3)[0])      # stale seq
        self.assertFalse(counter_fresh_check(2**32 - 10, 9, 3, 3)[0])  # wrap
        self.assertTrue(counter_fresh_check(0, None, 3, 3)[0])     # first

class Dft(unittest.TestCase):
    def test_exhaustive_both_policies(self):
        r = dft_exhaustive()
        self.assertEqual(r["violations"], {"P1": 0, "P2": 0})
        self.assertEqual(r["combos_per_policy"], {"P1": 256, "P2": 256})
    def test_provisioned_unlocked_window_fenced(self):
        # keys in, lock bit not set: secrets_present denies under both
        for p in ("P1", "P2"):
            o = dft_outputs("PROVISIONED_UNLOCKED", 1, 1, 1, 1, p, 1, 0)
            self.assertFalse(o["scan_en"])
    def test_p1_vs_p2_locked(self):
        self.assertFalse(dft_outputs("LOCKED_FIELD", 0, 1, 1, 1, "P1", 1, 0)["scan_en"])
        self.assertTrue(dft_outputs("LOCKED_FIELD", 0, 1, 1, 1, "P2", 1, 0)["scan_en"])
        self.assertFalse(dft_outputs("LOCKED_FIELD", 0, 1, 0, 1, "P2", 1, 0)["scan_en"])
    def test_por_kills_and_secret_never_readable(self):
        o = dft_outputs("VIRGIN", 0, 0, 0, 0, "P1", 1, 1)
        self.assertFalse(o["scan_en"] or o["efuse_prog_en"] or o["secret_read_en"])
    def test_efuse_never_concurrent_or_locked(self):
        self.assertFalse(dft_outputs("VIRGIN", 0, 0, 0, 1, "P1", 1, 1)["efuse_prog_en"])
        self.assertFalse(dft_outputs("LOCKED_FIELD", 0, 0, 0, 1, "P1", 0, 1)["efuse_prog_en"])
        self.assertTrue(dft_outputs("VIRGIN", 0, 0, 0, 1, "P1", 0, 1)["efuse_prog_en"])
    def test_unknown_policy_abstains(self):
        self.assertIsNone(dft_outputs("VIRGIN", 0, 0, 0, 1, "P3", 1, 0))
    def test_no_scan_then_resume(self):
        self.assertFalse(check_fsm_trace(DFT_FSM,
            ["TEST_ACTIVE", "FIELD_RUN"])[0])
        self.assertTrue(check_fsm_trace(DFT_FSM,
            ["TEST_ACTIVE", "RESET_REQUIRED", "BOOT_VERIFY", "FIELD_RUN"])[0])

class Por(unittest.TestCase):
    def test_relay_only_field_run(self):
        for s, o in POR_OUTPUTS.items():
            self.assertEqual(o["relay_coil_en"], s == "FIELD_RUN", s)
            self.assertFalse(o["test_en"])
    def test_trace_happy_and_holdup_relay_illegal(self):
        happy = ["FIELD_RUN", "WARN_SAVE", "WARN_SAVED", "BROWNOUT",
                 "BACKUP", "WAIT_BIAS", "BOOT_VERIFY", "FIELD_RUN"]
        self.assertTrue(check_por_trace(happy, ["FIELD_RUN"], ["WARN_SAVE"])[0])
        self.assertFalse(check_por_trace(happy, ["WARN_SAVE"], ["WARN_SAVE"])[0])
    def test_save_once_latch(self):
        t = ["FIELD_RUN", "WARN_SAVE", "WARN_SAVED", "BROWNOUT"]
        self.assertFalse(check_por_trace(t, [], ["WARN_SAVE", "WARN_SAVE"])[0])
    def test_illegal_transition(self):
        self.assertFalse(check_por_trace(["OFF", "FIELD_RUN"])[0])
        self.assertFalse(check_fsm_trace(POR_FSM, ["BROWNOUT", "FIELD_RUN"])[0])
    def test_save_record_pick(self):
        recs = [{"seq": 5, "committed": True, "crc_ok": True},
                {"seq": 6, "committed": False, "crc_ok": True}]  # torn newest
        self.assertEqual(save_record_pick(recs)["seq"], 5)
        self.assertIsNone(save_record_pick(
            [{"seq": 6, "committed": True, "crc_ok": False}]))
        recs.append({"seq": 7, "committed": True, "crc_ok": True})
        self.assertEqual(save_record_pick(recs)["seq"], 7)
    def test_window_abstains_and_illustrations(self):
        self.assertEqual(por_window()["verdict"], "ABSTAIN")
        self.assertEqual(por_window(vmin_op=2.7, ripple_pp=0.05, hyst=0.05,
                                    warn_sep=0.3, tol=0.05)["slack_V"], 0.15)
        self.assertEqual(por_window(vmin_op=3.0, ripple_pp=0.1, hyst=0.1,
                                    warn_sep=0.1, tol=0.05)["verdict"], "FAIL")
    def test_holdup_derating(self):
        self.assertIsNone(holdup_nominal_uf(None))
        self.assertEqual(holdup_nominal_uf(0.5), 1666)

class BudgetsAndVectors(unittest.TestCase):
    def test_recorded_arithmetic(self):
        b = budget_ledger()
        self.assertEqual(b["die_mm2_S"], 10.89)
        self.assertEqual(b["sram_pct_die_S"], 28.5)
        self.assertEqual(b["scan_pct_logic_S"], 5.0)
        self.assertIn("ABSTAIN", b["fw_verdict"])
        self.assertIn("ABSTAIN", b["pin_verdict"])
    def test_fw_ledger_when_measured(self):
        fits = budget_ledger(fw_additions_b={"a": FW_RESERVE_B_M})
        self.assertEqual(fits["fw_verdict"], "FITS_RESERVE")
        over = budget_ledger(fw_additions_b={"a": FW_RESERVE_B_M + 1})
        self.assertEqual(over["fw_verdict"], "EXCEEDS_RESERVE")
        partial = budget_ledger(fw_additions_b={"a": 10, "b": None})
        self.assertIn("ABSTAIN", partial["fw_verdict"])
    def test_no_free_mmio_window(self):
        self.assertEqual(MMIO_FREE_WINDOWS_M, [])
    def test_vectors_self_consistent(self):
        v = directed_vectors()
        self.assertEqual(len(v["sec"]), 13)
        for row in v["sec"]:
            ok, mask = authz_decide(row["cmd"], row["role"], row["auth_ok"],
                row["counter_fresh"], row["lifecycle"], row["audit_ready"],
                row["brownout"])
            self.assertEqual((ok, mask),
                             (row["expect_allow"], row["expect_deny_mask"]))
        names = {r["name"]: r["expect_ok"] for r in v["por_traces"]}
        self.assertTrue(names["por_warn_save_restore_intent"])
        self.assertFalse(names["por_relay_on_holdup_illegal"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
