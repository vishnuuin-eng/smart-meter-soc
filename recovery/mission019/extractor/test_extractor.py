#!/usr/bin/env python3
"""Mission019 extractor tests: synthetic traces with known answers.
Run from a neutral dir: PYTHONPATH=<mission019/extractor> python3 -m unittest test_extractor -v
Offline; 0 sims. All traces SYNTHETIC."""
import unittest

from extractor import extract_d, T_NS, EXPECTED_SIGNS

# Known dx (uV) -> pair_avg -> D, mirroring a hot-exceedance shape.
DX = [-574.0, -572.0, -573.0, -571.0, -572.5, -571.5, -573.5, -572.5]
PAIR = [(DX[i] + DX[i + 1]) / 2 for i in range(0, 8, 2)]   # -573,-572,-572,-573
D_KNOWN = sum(PAIR) / 4                                     # -572.5


def make_trace(dx=DX, t_end_ns=12 * T_NS, dt_ns=5.0, clip=None,
               invert=False, drop_window=None):
    """Plateau trace: v(out)=vs[n] during cycle n, so the point sample at
    n*T+1140 ns equals vs[n] exactly. vs built from the known dx."""
    vs = [1.85]
    # 3 discarded diffs: alternating -0.2/+0.2/-0.2 (settling, ignored)
    for s in (-1, +1, -1):
        vs.append(vs[-1] + s * 0.2)
    for s, d in zip(EXPECTED_SIGNS, dx):
        vs.append(vs[-1] + s * 0.2 + d / 1e6)
    assert len(vs) == 12
    times, volts, t = [], [], 0.0
    while t <= t_end_ns:
        n = min(int(t // T_NS), 11)
        val = vs[n]
        if invert:
            val = 3.3 - val
        if clip is not None:
            val = min(max(val, clip[0]), clip[1])
        if drop_window is None or not (drop_window[0] <= t <= drop_window[1]):
            times.append(t * 1e-9)
            volts.append(val)
        t += dt_ns
    return times, volts


class TestExtractor(unittest.TestCase):
    def test_known_answer(self):
        rep = extract_d(*make_trace())
        self.assertEqual(rep["status"], "OK", rep["errors"])
        self.assertAlmostEqual(rep["D_uv"], D_KNOWN, places=6)
        for got, want in zip(rep["pair_avg_uv"], PAIR):
            self.assertAlmostEqual(got, want, places=6)
        for got, want in zip(rep["dx_uv"], DX):
            self.assertAlmostEqual(got, want, places=6)
        self.assertEqual(rep["source_label"], "SYNTHETIC")

    def test_known_answer_cold_positive(self):
        dx = [38.0, 39.0, 37.0, 38.0, 38.5, 37.5, 39.0, 38.0]
        rep = extract_d(*make_trace(dx=dx))
        self.assertEqual(rep["status"], "OK", rep["errors"])
        self.assertAlmostEqual(rep["D_uv"], sum(dx) / 8, places=6)

    def test_clipped_rejected(self):
        # Rail-clipped output (plateaus driven to 3.6 V rail).
        times, volts = make_trace()
        volts = [3.6 if v > 1.6 else v for v in volts]
        rep = extract_d(times, volts)
        self.assertEqual(rep["status"], "INVALID")
        self.assertIsNone(rep["D_uv"])
        self.assertTrue(any("clipped" in e for e in rep["errors"]))

    def test_missing_cycles_rejected(self):
        rep = extract_d(*make_trace(t_end_ns=8 * T_NS))   # truncated
        self.assertEqual(rep["status"], "INVALID")
        self.assertTrue(any("missing cycles" in e for e in rep["errors"]))
        times, volts = make_trace()                        # starts late
        cut = next(i for i, t in enumerate(times) if t * 1e9 > 2 * T_NS)
        rep = extract_d(times[cut:], volts[cut:])
        self.assertEqual(rep["status"], "INVALID")
        self.assertIsNone(rep["D_uv"])

    def test_invalid_timebase_rejected(self):
        times, volts = make_trace()
        bad = list(times); bad[100] = bad[99]              # duplicate time
        self.assertEqual(extract_d(bad, volts)["status"], "INVALID")
        rep = extract_d(list(reversed(times)), list(reversed(volts)))
        self.assertEqual(rep["status"], "INVALID")
        self.assertTrue(any("timebase" in e for e in rep["errors"]))
        # 400 ns hole around a sample instant: interpolation refused.
        c = 6 * T_NS + 1140.0
        rep = extract_d(*make_trace(drop_window=(c - 200, c + 200)))
        self.assertEqual(rep["status"], "INVALID")
        self.assertTrue(any("gap" in e for e in rep["errors"]))
        # ns-valued timebase passed as seconds: coverage/step checks fail.
        rep = extract_d([t * 1e9 for t in times], volts)
        self.assertEqual(rep["status"], "INVALID")

    def test_swapped_polarity_rejected(self):
        rep = extract_d(*make_trace(invert=True))
        self.assertEqual(rep["status"], "INVALID")
        self.assertIsNone(rep["D_uv"])     # never a sign-flipped D
        self.assertTrue(any("polarity" in e for e in rep["errors"]))

    def test_wrong_unit_rejected(self):
        times, volts = make_trace()
        rep = extract_d(times, [v * 1000 for v in volts])  # mV as V
        self.assertEqual(rep["status"], "INVALID")
        self.assertIsNone(rep["D_uv"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
