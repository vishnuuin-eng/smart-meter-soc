"""Mission047 SAR cal tests: quantization / noise / PVT / convergence /
failure handling. Run: python3 -m unittest test_sar_cal_hw -v
All analog values are model inputs (labelled), not silicon measurements."""
import math, random, statistics, unittest
from sar_cal_hw import (MeasurementChannel, SarFsmModel, calibrate,
                        analytic_residual_sigma, direct_code, PVT_NOMINAL_046)

class TestQuantization(unittest.TestCase):
    def test_residual_within_half_lsb_noiseless(self):
        for lsb in (51.5, 73.7, 74.8, 85.0):
            for d0 in range(-2200, 2201, 37):
                ch = MeasurementChannel(float(d0), lsb, target_uV=-150.0)
                res, resid = calibrate(ch)
                self.assertTrue(res.success)
                if not (res.clip_hi or res.clip_lo):
                    self.assertLessEqual(abs(resid), lsb / 2 + 1e-9, (lsb, d0, resid))
                self.assertLessEqual(res.decisions, 7)  # 6 search + limit check

    def test_decisions_le6_when_not_clipped(self):
        for d0 in range(-2000, 2001, 53):
            ch = MeasurementChannel(float(d0), 74.8, target_uV=0.0)
            res, _ = calibrate(ch)
            if not (res.clip_hi or res.clip_lo):
                self.assertLessEqual(res.decisions, 6, (d0, res))

    def test_within1_of_direct_code(self):  # 046 agreement criterion
        for d0 in range(-2200, 2201, 29):
            ch = MeasurementChannel(float(d0), 74.8, target_uV=-224.0)
            res, _ = calibrate(ch)
            self.assertLessEqual(abs(res.code - direct_code(d0, 74.8, -224.0)), 1)

    def test_half_lsb_centring_mean_zero(self):
        # without threshold-LSB/2 centring mean residual would be +LSB/2
        rng = random.Random(1); resids = []
        for _ in range(4000):
            ch = MeasurementChannel(rng.gauss(-1100, 250), 74.8, target_uV=0.0, rng=rng)
            _, r = calibrate(ch); resids.append(r)
        self.assertLess(abs(statistics.mean(resids)), 3.0)
        self.assertAlmostEqual(statistics.stdev(resids), 74.8 / math.sqrt(12), delta=2.0)

class TestNoise(unittest.TestCase):
    def test_sigma_vs_meas_noise(self):
        # reproduce 046 analytic curve shape at LSB85 (24.5/26.5/35.0/52.3)
        for sig_m, expect in ((0, 24.5), (10, 26.5), (25, 35.0), (50, 52.3)):
            rng = random.Random(46); resids = []
            for _ in range(20000):
                ch = MeasurementChannel(rng.gauss(-1100, 250), 85.0, target_uV=-40.0,
                                        meas_noise_uV=sig_m, rng=rng)
                _, r = calibrate(ch); resids.append(r)
            sd = statistics.stdev(resids)
            print(f"meas_noise {sig_m}uV resid sigma {sd:.1f} (046 analytic {expect})")
            self.assertAlmostEqual(sd, expect, delta=4.0)
            self.assertLessEqual(sd, analytic_residual_sigma(85.0, sig_m) + 2.0)

    def test_noise_tolerant_to_25uV(self):
        rng = random.Random(7); resids = []
        for _ in range(20000):
            ch = MeasurementChannel(rng.gauss(-1452, 220), 73.7, target_uV=-250.0,
                                    meas_noise_uV=25.0, rng=rng)
            res, r = calibrate(ch); resids.append(r)
            self.assertLessEqual(res.decisions, 7)
        p99 = sorted(abs(x) for x in resids)[int(0.99 * len(resids))]
        print(f"ff-like LSB73.7 meas25uV sigma {statistics.stdev(resids):.1f} p99 {p99:.1f}")
        self.assertLess(p99, 120.0)  # << 500uV D gate

class TestPVT(unittest.TestCase):
    def test_pvt_table_converges(self):
        for corner, (d0, lsb) in PVT_NOMINAL_046.items():
            for target in (0.0, -224.0, -328.0):
                ch = MeasurementChannel(d0, lsb, target_uV=target)
                res, resid = calibrate(ch)
                self.assertTrue(res.success, corner)
                self.assertLessEqual(abs(resid), lsb / 2 + 1e-9, (corner, target, resid))

    def test_cal_at_hot_eval_cold_drift(self):
        # cal at ff105 (D0-1452,LSB73.7) to target T*, then D drifts to ff-40:
        # D_cold(code)=D0_cold+code*LSB_cold; periodic re-SAR at cold re-centres.
        d0h, lsbh = PVT_NOMINAL_046["ff105"]; d0c, lsbc = PVT_NOMINAL_046["ffm40"]
        r = lsbc / lsbh; t_star = (-d0c + r * d0h) / (1 + r)
        ch = MeasurementChannel(d0h, lsbh, target_uV=t_star)
        res, resid_hot = calibrate(ch)
        d_hot = resid_hot + t_star            # trimmed D at hot ~= T*
        d_cold = d0c + res.code * lsbc        # trimmed D at cold ~= -T* (centred)
        print(f"T* {t_star:.0f} code {res.code} D hot {d_hot:.0f} cold {d_cold:.0f}")
        self.assertLess(abs(d_hot - t_star), 40)
        self.assertLess(abs(d_cold + t_star), 60)   # opposite-sign centring
        self.assertLess(max(abs(d_hot), abs(d_cold)), 350)  # vs 500 gate
        ch2 = MeasurementChannel(d0c, lsbc, target_uV=0.0)  # re-SAR at cold, target 0
        res2, resid2 = calibrate(ch2)
        self.assertLessEqual(abs(resid2), lsbc / 2 + 1e-9)

    def test_lsb_variation_robust(self):
        # sign-only search needs no LSB knowledge: +-30% LSB error still centres
        for lsb_true in (52.0, 74.8, 97.0):
            ch = MeasurementChannel(-1200.0, lsb_true, target_uV=-100.0)
            res, resid = calibrate(ch)
            self.assertLessEqual(abs(resid), lsb_true / 2 + 1e-9)

class TestFailureHandling(unittest.TestCase):
    def test_clip_hi(self):
        ch = MeasurementChannel(-3000.0, 74.8, target_uV=0.0)  # needs code 40
        res, resid = calibrate(ch)
        self.assertEqual(res.code, 31); self.assertTrue(res.clip_hi)
        self.assertLess(resid, -500)  # honestly out of gate, flagged not hidden

    def test_clip_lo(self):
        ch = MeasurementChannel(3000.0, 74.8, target_uV=0.0)
        res, _ = calibrate(ch)
        self.assertEqual(res.code, -31); self.assertTrue(res.clip_lo)

    def test_timeout_restores_committed(self):
        fsm = SarFsmModel(reset_code=12)
        ch = MeasurementChannel(-1100.0, 74.8, no_response=True)
        res, resid = calibrate(ch, fsm)
        self.assertFalse(res.success); self.assertTrue(res.err_timeout)
        self.assertEqual(res.code, 12); self.assertEqual(fsm.committed_code, 12)
        self.assertIsNone(resid)

    def test_abort_restores_committed(self):
        fsm = SarFsmModel(reset_code=-5)
        ch = MeasurementChannel(-1100.0, 74.8)
        res, _ = calibrate(ch, fsm, abort_after=3)
        self.assertFalse(res.success); self.assertTrue(res.err_abort)
        self.assertEqual(res.code, -5); self.assertEqual(fsm.committed_code, -5)

    def test_stuck_sign_terminates_flagged_at_limit(self):
        for stuck, code, clip in ((0, 31, "clip_hi"), (1, -31, "clip_lo")):
            ch = MeasurementChannel(-1100.0, 74.8, stuck_sign=stuck)
            res, _ = calibrate(ch)
            self.assertEqual(res.code, code); self.assertTrue(getattr(res, clip))
            self.assertLessEqual(res.decisions, 7)

    def test_unit_mismatch_inl(self):
        # thermometer DAC unit sigma 10% of LSB: monotonic w.h.p., residual
        # degrades gracefully (INL at code k ~ sqrt(k)*0.1*LSB)
        rng = random.Random(3); resids = []; nonmono = 0
        for _ in range(3000):
            ch = MeasurementChannel(rng.gauss(-1100, 220), 74.8, target_uV=-150.0,
                                    unit_mismatch_frac=0.10, rng=rng)
            if not ch.monotonic():
                nonmono += 1
            res, r = calibrate(ch); resids.append(r)
            self.assertLessEqual(res.decisions, 7)
        print(f"INL unit10% resid sigma {statistics.stdev(resids):.1f} nonmono {nonmono}/3000")
        self.assertLess(statistics.stdev(resids), 45.0)

    def test_verify_correction(self):
        # meas noise flips a search decision -> final sign negative at verify
        found = 0
        for seed in range(200):
            rng = random.Random(seed)
            ch = MeasurementChannel(-1100.0, 74.8, target_uV=0.0,
                                    meas_noise_uV=60.0, rng=rng)
            res, _ = calibrate(ch, SarFsmModel(verify_en=True))
            if res.verify_corrected:
                found += 1
                self.assertLessEqual(res.decisions, 8)
        print(f"verify_corrected in {found}/200 noisy runs")
        self.assertGreater(found, 0)

    def test_recal_after_drift(self):
        fsm = SarFsmModel()
        ch = MeasurementChannel(-1452.0, 73.7, target_uV=0.0)
        res1, _ = calibrate(ch, fsm)
        ch.d0_uV = -610.0; ch.lsb_uV = 55.0  # temperature moved
        ch.threshold_uV = -27.5
        res2, resid2 = calibrate(ch, fsm)
        self.assertNotEqual(res1.code, res2.code)
        self.assertLessEqual(abs(resid2), 27.5 + 1e-9)

if __name__ == "__main__":
    unittest.main(verbosity=2)
