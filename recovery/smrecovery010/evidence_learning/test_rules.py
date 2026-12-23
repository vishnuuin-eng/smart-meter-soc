#!/usr/bin/env python3
"""Regression tests for AEIC rules R1-R5.

Each rule is tested three ways: (a) 009 regression values, (b) an
independent synthetic/parameter variant the rule was not fitted to,
(c) a negative control that must NOT trigger / must be flagged.
Run: python3 -m unittest test_rules -v   (or python3 test_rules.py)
"""
import json, math, pathlib, random, unittest
import rules

HERE = pathlib.Path(__file__).parent

class R1Chop(unittest.TestCase):
    def test_009_regression(self):
        label, ev = rules.diagnose_chop_error(
            664.5, zero_sig_uV=653.5, chop_off_uV=15.3, ron_variant_uV=684.6,
            cl_variant_uV=661.0, stiff_bias_uV=654.6,
            bias2x_uV=157.3, bias4x_uV=-58.9)
        self.assertEqual(label, "CHOP_CHARGE_SETTLING")
        self.assertTrue(all(ev.values()))

    def test_synthetic_variant(self):
        # Different OTA/corner scale: -2100 uV base, same pattern.
        label, _ = rules.diagnose_chop_error(
            -2100, zero_sig_uV=-1980, chop_off_uV=-40, ron_variant_uV=-2050,
            cl_variant_uV=-2150, stiff_bias_uV=-2000, bias2x_uV=-500)
        self.assertEqual(label, "CHOP_CHARGE_SETTLING")

    def test_negative_controls(self):
        # Signal-dependent: zero-signal clean -> not chop charge.
        self.assertEqual(rules.diagnose_chop_error(664, 20, 15, bias2x_uV=150)[0],
                         "SIGNAL_DEPENDENT_NOT_CHOP_CHARGE")
        # Present chop-off -> static offset, not chop-created.
        self.assertEqual(rules.diagnose_chop_error(664, 650, 600, bias2x_uV=150)[0],
                         "PRESENT_WITHOUT_CHOP_NOT_CHOP_CREATED")
        # No ablation -> refuse to diagnose.
        self.assertEqual(rules.diagnose_chop_error(664, None, None)[0],
                         "INSUFFICIENT_EVIDENCE")
        # Ron-sensitive -> unresolved, not the 009 mechanism.
        self.assertEqual(rules.diagnose_chop_error(
            664, 650, 15, ron_variant_uV=100, bias2x_uV=150)[0],
            "UNRESOLVED_ABLATION_PATTERN")

    def test_settling_budget_variant(self):
        # fchop 51.2 kHz variant: half-period 9.77 us, step 50 mV, budget 100 uV.
        tau = rules.tau_for_residual(50_000, 100, 1 / (2 * 51_200))
        self.assertAlmostEqual(rules.chop_settling_residual_uV(50_000, 1 / 102_400, tau),
                               100, places=6)
        # Halving tau costs 2x bias (weak inv.) or 4x (strong inv.).
        self.assertAlmostEqual(rules.bias_factor_for_tau(2e-6, 1e-6, 1.0), 2.0)
        self.assertAlmostEqual(rules.bias_factor_for_tau(2e-6, 1e-6, 0.5), 4.0)

class R2RfNoise(unittest.TestCase):
    def test_009_regression(self):
        nd = rules.pseudo_rf_input_noise_uV(100e9, 1e-12, gain=8, f_lo_Hz=40, f_hi_Hz=500)
        self.assertAlmostEqual(nd, 1.23, delta=0.03)          # 009: 1.23 uV
        self.assertGreater(nd, 0.68368)                        # busts PGA max budget
        rf = rules.rf_min_for_budget(0.25, 1e-12, 8, 40, 500)
        self.assertAlmostEqual(rf / 1e12, 2.4, delta=0.15)     # 009: >=2.4 Tohm

    def test_parameter_variant(self):
        # Cf 2p, gain 4, band 10-1000 Hz, 125 C: check vs numeric integration.
        rf, cf, gain, t = 50e9, 2e-12, 4, 398.15
        analytic = rules.pseudo_rf_input_noise_uV(rf, cf, gain, 10, 1000, t)
        n, var = 200_000, 0.0
        for i in range(n):  # log-spaced numeric integral, independent method
            f0, f1 = 10 * 100 ** (i / n), 10 * 100 ** ((i + 1) / n)
            fm = math.sqrt(f0 * f1)
            var += 4 * rules.K_B * t * rf / (1 + (2 * math.pi * fm * rf * cf) ** 2) * (f1 - f0)
        self.assertAlmostEqual(analytic, math.sqrt(var) / gain * 1e6, delta=0.02 * analytic)
        # Scaling law variant: 4x Rf -> ~half noise (corner below band).
        ratio = rules.pseudo_rf_input_noise_uV(400e9, 1e-12, 8, 40, 500) / \
                rules.pseudo_rf_input_noise_uV(100e9, 1e-12, 8, 40, 500)
        self.assertAlmostEqual(ratio, 0.5, delta=0.02)

    def test_negative_control(self):
        # A small Rf (corner in-band) is far worse; budget solver must
        # not return a value that actually fails the budget.
        rf = rules.rf_min_for_budget(0.50, 1e-12, 8, 40, 500)
        self.assertLessEqual(rules.pseudo_rf_input_noise_uV(rf, 1e-12, 8, 40, 500), 0.50)
        # Non-monotonic trap: 1 Mohm passes noise alone (0.345 uV) but
        # fails the DC-corner rule; solver must stay in the valid region.
        self.assertLess(rules.pseudo_rf_input_noise_uV(1e6, 1e-12, 8, 40, 500), 0.50)
        self.assertFalse(rules.rf_dc_ok(1e6, 1e-12, 40))
        self.assertTrue(rules.rf_dc_ok(rf, 1e-12, 40))

class R3Hex(unittest.TestCase):
    def test_009_regression(self):
        data = bytes(random.Random(9).randrange(256) for _ in range(14_718))
        img = rules.pad_image(data, 16_384)
        self.assertEqual(len(img), 16_384)
        self.assertEqual(rules.audit_padded_image(data, img, 16_384), [])
        # Pre-fix algorithm (whole words, no align) must be flagged.
        bad = data + rules.NOP * ((16_384 - len(data)) // 4)
        self.assertTrue(rules.audit_padded_image(data, bad, 16_384))
        # Repeating-byte-stream attempt must also be flagged.
        stream = (rules.NOP * 5000)[:16_384 - len(data)]
        self.assertTrue(rules.audit_padded_image(data, data + stream, 16_384))
        # pack_boot tail defect: 13 13 instead of 13 00.
        tail_bad = data + b"\x13\x13"
        self.assertTrue(rules.audit_padded_image(data, tail_bad, 14_720))

    def test_synthetic_variants(self):
        rng = random.Random(10)
        for size in (256, 4096, 24_576):           # incl. non-16K imem variant
            for ln in list(range(0, 65)) + [size - 5, size - 1, size]:
                data = bytes(rng.randrange(256) for _ in range(ln))
                img = rules.pad_image(data, size)
                self.assertEqual(rules.audit_padded_image(data, img, size), [],
                                 f"size={size} len={ln}")
        with self.assertRaises(ValueError):
            rules.pad_image(b"x" * 17, 16)

class R4Ledger(unittest.TestCase):
    def test_009_regression(self):
        rows = [75.0, 11.0, 24.0, 72.072, 27.0, 73.437, 15.0, 20.0]  # nominal k um2
        a = rules.audit_area_ledger(rows, 0.25, stated_total_kum2=360.0,
                                    keepout_kum2=330.0, usable_kum2=297.0)
        self.assertAlmostEqual(a["computed_total_kum2"], 396.886, delta=0.01)
        self.assertFalse(a["rollup_ok"])                 # 0.360 defect caught
        self.assertAlmostEqual(a["rollup_defect_kum2"], 36.886, delta=0.01)
        self.assertFalse(a["fits_keepout"])
        self.assertTrue(a["subtotal_exceeds_usable"])    # 317.5 > 297
        self.assertFalse(a["accounting_can_fit_usable"])
        self.assertAlmostEqual(a["overlap_frac_needed_for_keepout"], 0.843, delta=0.01)

    def test_synthetic_variant(self):
        # A ledger that honestly fits: checker must pass it (no false FAIL).
        a = rules.audit_area_ledger([40, 30, 20], 0.20, stated_total_kum2=108.0,
                                    keepout_kum2=150.0, usable_kum2=135.0)
        self.assertTrue(a["rollup_ok"] and a["fits_keepout"] and a["fits_usable"])
        # Double-count variant: subsumed cell added on top inflates total
        # and breaks a previously-correct stated roll-up -> flagged.
        b = rules.audit_area_ledger([40, 30, 20, 19.548], 0.20,
                                    stated_total_kum2=108.0,
                                    keepout_kum2=150.0, usable_kum2=135.0)
        self.assertFalse(b["rollup_ok"])

class R5BlockerCounts(unittest.TestCase):
    def test_register_010(self):
        reg = json.loads((HERE / "BLOCKER_REGISTER.json").read_text())
        self.assertEqual(rules.audit_blocker_counts(reg), [])
        self.assertEqual(reg["counts"]["open_parents"], 12)

    def test_arithmetic_variant_and_negative(self):
        reg = {"counts": {"start_parents": 5, "new_parents": 1, "retired_parents": 2,
                          "open_parents": 4, "open_children": 1, "corrected_children": 1},
               "blockers": [{"id": f"P{i}", "children": []} for i in range(4)]}
        reg["blockers"][0]["children"] = [{"id": "C1"}, {"id": "C2"}]
        self.assertEqual(rules.audit_blocker_counts(reg), [])
        reg["counts"]["open_parents"] = 6  # the 009-style ambiguity, as an error
        self.assertTrue(rules.audit_blocker_counts(reg))

if __name__ == "__main__":
    unittest.main(verbosity=2)
