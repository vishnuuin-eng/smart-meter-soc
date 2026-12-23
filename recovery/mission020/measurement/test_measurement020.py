#!/usr/bin/env python3
"""Mission020 measurement tests: synthetic traces/raw only, 0 sims.

Run: PYTHONPATH=<mission020/measurement> python3 -m unittest \
         test_measurement020 -v
Includes a realistic ngspice ASCII raw generator (headers, point
index, time + multi-line variables in deck order with i(vdd) before
v(out)), a separately implemented reference D, negative controls, and
the four-deck counting-fake path. Frozen 016-019 files are read only
(the 019 extractor is imported to demonstrate its polarity defect).
"""
import hashlib
import importlib.util
import sys
import tempfile
import unittest
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from extractor020 import EXPECTED_SIGNS, T_NS, extract_d, measure_raw_text
from ngspice_reader import RawError, parse_raw_text
import fourdeck_fake as F

# Deck write order (autonomy016 .control), time prepended by ngspice.
DECK_WRITE_VARS = ["i(vdd)", "v(out)", "v(n1)", "v(nb_cascn)",
                   "v(xota.nd1a)", "v(xota.nd2a)", "v(xota.nd1c)",
                   "v(xota.nd2c)", "v(xota.g1)", "v(xota.g2)",
                   "v(xota.nt)", "v(xota.na)", "v(xota.no)", "v(xota.nb)",
                   "v(pb_fold_in)", "v(pb_tail_in)", "v(chop)",
                   "v(chop_b)", "v(chbr)", "v(chbr_b)", "v(xota.cla0)",
                   "v(xota.clb0)"]
MIN_VARS = ["time", "i(vdd)", "v(out)"]     # deck relative order


def _vs(dx, signs):
    """Plateau samples vs[0..11] for retained residuals dx (uV, len 8)
    and retained sign pattern `signs` (first sign = even-cycle step)."""
    if isinstance(dx, (int, float)):
        dx = [float(dx)] * 8
    vs = [1.65 + signs[0] * 0.2]
    for n in range(1, 12):
        step_sign = signs[0] if n % 2 == 0 else -signs[0]
        resid = dx[n - 4] if n >= 4 else 0.0
        vs.append(vs[-1] + step_sign * 0.2 + resid / 1e6)
    return vs


def make_trace(dx=40.0, signs=EXPECTED_SIGNS, dt_ns=0.5, offset_ns=0.0,
               slope_v_per_ns=0.0, t_end_ns=12 * T_NS, t_start_ns=0.0,
               clip=None, scale=1.0, drop_window=None):
    """(times_s, volts): plateau per cycle, exact vs[n] at sample
    instant even with slope (slope pivots on the sample instant)."""
    vs = _vs(dx, signs)
    times, volts = [], []
    t = t_start_ns + offset_ns
    while t <= t_end_ns + 1e-9:
        if drop_window is None or not (drop_window[0] <= t <= drop_window[1]):
            n = min(int(t // T_NS), 11)
            val = vs[n] + slope_v_per_ns * (t - (n * T_NS + 1140.0))
            if clip is not None:
                val = min(max(val, clip[0]), clip[1])
            times.append(t * 1e-9)
            volts.append(val * scale)
        t += dt_ns
    return times, volts


def _type_of(name):
    return ("time" if name == "time" else
            "current" if name.startswith("i(") else "voltage")


def raw_from_columns(times_s, volts, variables=MIN_VARS, title="synthetic020",
                     plotname="Transient Analysis", flags="real",
                     type_overrides=None, points_override=None,
                     index_offset=0, extra_header_line=None,
                     omit_header=None, ivdd=-0.00123):
    """Realistic ngspice ASCII raw: headers, Variables index/name/type,
    Values with point index + one value per line (multi-line points)."""
    cols = []
    for i, name in enumerate(variables):
        if name == "time":
            cols.append(list(times_s))
        elif name == "v(out)":
            cols.append(list(volts))
        elif name == "i(vdd)":
            cols.append([ivdd] * len(times_s))
        else:
            cols.append([0.01 * (i + 1)] * len(times_s))  # distinct filler
    n_points = len(times_s) if points_override is None else points_override
    head = [f"Title: {title}", "Date: Wed Dec 23 00:00:00  2026",
            f"Plotname: {plotname}", f"Flags: {flags}",
            f"No. Variables: {len(variables)}",
            f"No. Points: {n_points}"]
    if omit_header:
        head = [h for h in head if not h.startswith(omit_header)]
    if extra_header_line:
        head.append(extra_header_line)
    head.append("Variables:")
    for i, name in enumerate(variables):
        vtype = (type_overrides or {}).get(name, _type_of(name))
        head.append(f"\t{i}\t{name}\t{vtype}")
    head.append("Values:")
    body = []
    for p in range(len(times_s)):
        body.append(f" {p + index_offset}\t{cols[0][p]:.15e}")
        for c in cols[1:]:
            body.append(f"\t{c[p]:.15e}")
        body.append("")
    return "\n".join(head + body) + "\n"


def make_raw(dx=40.0, variables=MIN_VARS, **trace_kw):
    raw_kw = {k: trace_kw.pop(k) for k in list(trace_kw)
              if k in ("title", "plotname", "flags", "type_overrides",
                       "points_override", "index_offset",
                       "extra_header_line", "omit_header", "ivdd")}
    times, volts = make_trace(dx=dx, **trace_kw)
    return raw_from_columns(times, volts, variables=variables, **raw_kw)


@lru_cache(maxsize=1)
def base_raw_plus40():
    return make_raw(dx=40.0)


def reference_d(times_s, volts):
    """Separately implemented reference (literal constants, linear-scan
    interpolation); no extractor020 code reused."""
    T, off = 1220.7031, 1140.0
    t_ns = [x * 1e9 for x in times_s]
    vs = []
    for n in range(12):
        x = n * T + off
        for i in range(1, len(t_ns)):
            if t_ns[i] >= x:
                f = (x - t_ns[i - 1]) / (t_ns[i] - t_ns[i - 1])
                vs.append(volts[i - 1] + f * (volts[i] - volts[i - 1]))
                break
    signs = [+1, -1, +1, -1, +1, -1, +1, -1]
    dx = [((vs[i + 4] - vs[i + 3]) - signs[i] * 0.2) * 1e6
          for i in range(8)]
    pair = [(dx[2 * j] + dx[2 * j + 1]) / 2.0 for j in range(4)]
    return sum(pair) / 4.0, pair, dx


class TestPolarityKnownAnswer(unittest.TestCase):
    def test_plus40_step_extracts_plus40(self):
        rep = extract_d(*make_trace(dx=40.0))
        self.assertEqual(rep["status"], "OK", rep["errors"])
        self.assertAlmostEqual(rep["D_uv"], 40.0, places=6)
        self.assertEqual(rep["signs"], list(EXPECTED_SIGNS))
        for got in rep["dx_uv"]:
            self.assertAlmostEqual(got, 40.0, places=6)
        self.assertFalse(rep["qualified"])
        self.assertFalse(rep["live_authority"])

    def test_plus40_raw_pipeline_and_identity_order(self):
        rep = measure_raw_text(base_raw_plus40())
        self.assertEqual(rep["status"], "OK", rep["errors"])
        self.assertAlmostEqual(rep["D_uv"], 40.0, places=6)
        trace = parse_raw_text(base_raw_plus40())
        self.assertEqual(trace.names, MIN_VARS)   # i(vdd) before v(out)
        self.assertLess(trace.names.index("i(vdd)"),
                        trace.names.index("v(out)"))

    def test_old_019_rejects_plus40_trace(self):
        # Frozen 019 extractor, imported read-only: inverted signs.
        path = (Path(__file__).resolve().parents[2] / "mission019"
                / "extractor" / "extractor.py")
        spec = importlib.util.spec_from_file_location("extractor019", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        self.assertEqual(mod.EXPECTED_SIGNS,
                         (-1, +1, -1, +1, -1, +1, -1, +1))
        rep = mod.extract_d(*make_trace(dx=40.0))
        self.assertEqual(rep["status"], "INVALID")
        self.assertTrue(any("polarity" in e for e in rep["errors"]))

    def test_swapped_polarity_rejected_never_flipped(self):
        inv = tuple(-s for s in EXPECTED_SIGNS)
        rep = extract_d(*make_trace(dx=40.0, signs=inv))
        self.assertEqual(rep["status"], "INVALID")
        self.assertIsNone(rep["D_uv"])
        self.assertTrue(any("polarity" in e for e in rep["errors"]))
        rep = measure_raw_text(make_raw(dx=40.0, signs=inv))
        self.assertEqual(rep["status"], "INVALID")
        self.assertIsNone(rep["D_uv"])

    def test_varied_dx_matches_reference(self):
        for dx in ([-574.0, -572.0, -573.0, -571.0,
                    -572.5, -571.5, -573.5, -572.5],
                   [38.0, 39.0, 37.0, 38.0, 38.5, 37.5, 39.0, 38.0],
                   [120.0, -80.0, 45.0, 45.0, -10.0, 200.0, 0.0, 33.0]):
            times, volts = make_trace(dx=dx)
            rep = extract_d(times, volts)
            want_d, want_pair, want_dx = reference_d(times, volts)
            self.assertEqual(rep["status"], "OK", rep["errors"])
            self.assertAlmostEqual(rep["D_uv"], want_d, places=6)
            self.assertAlmostEqual(rep["D_uv"], sum(dx) / 8, places=6)
            for got, want in zip(rep["pair_avg_uv"], want_pair):
                self.assertAlmostEqual(got, want, places=6)
            for got, want in zip(rep["dx_uv"], want_dx):
                self.assertAlmostEqual(got, want, places=6)

    def test_sloped_offgrid_interpolation(self):
        dx = [50.0, 30.0, 44.0, 36.0, 41.0, 39.0, 47.0, 33.0]
        times, volts = make_trace(dx=dx, dt_ns=0.5, offset_ns=0.13,
                                  slope_v_per_ns=2.0e-6)
        rep = extract_d(times, volts)
        want_d, _, _ = reference_d(times, volts)
        self.assertEqual(rep["status"], "OK", rep["errors"])
        self.assertAlmostEqual(rep["D_uv"], want_d, places=6)
        self.assertAlmostEqual(rep["D_uv"], 40.0, places=6)

    def test_full_deck_variable_order(self):
        variables = ["time"] + DECK_WRITE_VARS
        rep = measure_raw_text(make_raw(dx=-35.0, variables=variables))
        self.assertEqual(rep["status"], "OK", rep["errors"])
        self.assertAlmostEqual(rep["D_uv"], -35.0, places=6)

    def test_reordered_variables_same_d(self):
        rep = measure_raw_text(make_raw(
            dx=25.0, variables=["time", "v(out)", "i(vdd)"], ivdd=-0.25))
        self.assertEqual(rep["status"], "OK", rep["errors"])
        self.assertAlmostEqual(rep["D_uv"], 25.0, places=6)


class TestReaderNegativeControls(unittest.TestCase):
    def assert_raw_code(self, text, code):
        with self.assertRaises(RawError) as cm:
            parse_raw_text(text)
        self.assertEqual(cm.exception.code, code, str(cm.exception))
        rep = measure_raw_text(text)
        self.assertEqual(rep["status"], "INVALID")
        self.assertIsNone(rep["D_uv"])

    def test_wrong_plotname(self):
        self.assert_raw_code(make_raw(plotname="AC Analysis"),
                             "wrong_plotname")

    def test_complex_flags(self):
        self.assert_raw_code(make_raw(flags="complex"), "wrong_flags")

    def test_missing_and_duplicate_header(self):
        self.assert_raw_code(make_raw(omit_header="No. Points"),
                             "missing_header")
        self.assert_raw_code(
            make_raw(extra_header_line="Plotname: Transient Analysis"),
            "duplicate_header")

    def test_duplicate_variable(self):
        self.assert_raw_code(
            make_raw(variables=["time", "i(vdd)", "v(out)", "v(out)"]),
            "duplicate_variable")

    def test_missing_variable(self):
        self.assert_raw_code(
            make_raw(variables=["time", "i(vdd)", "v(outx)"]),
            "missing_variable")
        self.assert_raw_code(
            make_raw(variables=["i(vdd)", "v(out)"]), "missing_variable")

    def test_wrong_units_types(self):
        self.assert_raw_code(
            make_raw(type_overrides={"v(out)": "current"}),
            "wrong_unit_type")
        self.assert_raw_code(
            make_raw(type_overrides={"time": "voltage"}),
            "wrong_unit_type")
        self.assert_raw_code(
            make_raw(type_overrides={"i(vdd)": "voltage"}),
            "wrong_unit_type")
        self.assert_raw_code(
            make_raw(type_overrides={"v(out)": "power"}), "wrong_type")

    def test_points_mismatch_truncated_and_extra(self):
        n_points = int([l for l in base_raw_plus40().splitlines()
                        if l.startswith("No. Points")][0].split(":")[1])
        self.assert_raw_code(make_raw(points_override=n_points + 10),
                             "points_mismatch")
        self.assert_raw_code(make_raw(points_override=n_points - 10),
                             "points_mismatch")
        truncated = "\n".join(base_raw_plus40().splitlines()[:-40]) + "\n"
        self.assert_raw_code(truncated, "points_mismatch")

    def test_point_index_sequence(self):
        self.assert_raw_code(make_raw(index_offset=1),
                             "point_index_sequence")

    def test_nonfinite_values(self):
        times, volts = make_trace()
        volts = list(volts); volts[5000] = float("nan")
        self.assert_raw_code(raw_from_columns(times, volts),
                             "nonfinite_value")
        volts[5000] = float("inf")
        self.assert_raw_code(raw_from_columns(times, volts),
                             "nonfinite_value")

    def test_time_reversal_and_duplicate(self):
        times, volts = make_trace()
        self.assert_raw_code(
            raw_from_columns(list(reversed(times)),
                             list(reversed(volts))), "time_reversal")
        bad = list(times); bad[100] = bad[99]
        self.assert_raw_code(raw_from_columns(bad, volts),
                             "time_reversal")

    def test_gap_above_deck_max(self):
        # dt=0.52 ns and a dropped hole both exceed 0.51 ns tolerance;
        # dt=0.505 ns (within 2% of 0.5 deck max) parses.
        self.assert_raw_code(make_raw(dt_ns=0.52), "time_gap")
        c = 6 * T_NS + 1140.0
        self.assert_raw_code(make_raw(drop_window=(c - 5, c + 5)),
                             "time_gap")
        trace = parse_raw_text(make_raw(dt_ns=0.505))
        self.assertGreater(trace.n_points, 20000)


class TestExtractorNegativeControls(unittest.TestCase):
    def assert_invalid(self, rep, needle):
        self.assertEqual(rep["status"], "INVALID", rep)
        self.assertIsNone(rep["D_uv"])
        self.assertTrue(any(needle in e for e in rep["errors"]),
                        rep["errors"])

    def test_clipped_rejected(self):
        times, volts = make_trace()
        volts = [3.6 if v > 1.6 else v for v in volts]
        self.assert_invalid(extract_d(times, volts), "clipped")
        self.assert_invalid(
            measure_raw_text(raw_from_columns(times, volts)), "clipped")

    def test_missing_cycles_rejected(self):
        self.assert_invalid(
            measure_raw_text(make_raw(t_end_ns=8 * T_NS)),
            "missing_cycles")
        self.assert_invalid(
            measure_raw_text(make_raw(t_start_ns=2 * T_NS)),
            "missing_cycles")

    def test_wrong_unit_scale_rejected(self):
        times, volts = make_trace()
        self.assert_invalid(extract_d(times, [v * 1000 for v in volts]),
                            "clipped")   # mV-as-V hits rails first
        self.assert_invalid(extract_d([t * 1e9 for t in times], volts),
                            "time_gap")  # ns-as-seconds
        # Half-size steps: right polarity, wrong magnitude.
        self.assert_invalid(extract_d(*make_trace(dx=40.0, scale=0.5)),
                            "step magnitude")

    def test_gap_and_reversal_direct(self):
        c = 6 * T_NS + 1140.0
        self.assert_invalid(
            extract_d(*make_trace(drop_window=(c - 5, c + 5))), "time_gap")
        times, volts = make_trace()
        self.assert_invalid(
            extract_d(list(reversed(times)), list(reversed(volts))),
            "time_reversal")


class TestFourDeckFake(unittest.TestCase):
    EXPECTED = {"pair_core125_s105_ff125": 40.0,
                "pair_core125_s109_ff125": -35.0,
                "pair_core125_s105_ffm40": 25.0,
                "pair_core125_s109_ffm40": 55.0}

    def _fake(self, **kw):
        raw = {name: make_raw(dx=d)
               for name, d in self.EXPECTED.items()}
        return F.CountingFakeSimulator(raw, **kw)

    def test_preparation_paths_and_identity(self):
        for spec in F.DECKS:
            inv = F.prepare_deck(spec)
            self.assertEqual(inv["seed"], spec["seed"])
            self.assertEqual(inv["temp_c"], spec["temp_c"])
            self.assertEqual(
                inv["pdk_include_path"],
                "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/"
                "design.ngspice")
            self.assertEqual(
                inv["pdk_lib_path"],
                "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/"
                "sm141064.ngspice")
            self.assertTrue(inv["deck_raw_path"].endswith(
                f"autonomy016/circuit/decks/{spec['name']}.raw"))
            self.assertEqual(inv["write_variables"], DECK_WRITE_VARS)
            digest = hashlib.sha256(
                Path(inv["deck_path"]).read_bytes()).hexdigest()
            self.assertEqual(inv["deck_sha256"], digest)
            self.assertIn("not rewritten", inv["path_constraint"]
                          .replace("Deck not", "not"))

    def test_four_deck_fake_pass_one_call_each(self):
        fake = self._fake()
        with tempfile.TemporaryDirectory() as td:
            receipt = F.run_four_deck_fake(td, fake, self.EXPECTED)
            self.assertEqual(receipt["status"],
                             "PASS_SYNTHETIC_FAKE_ONLY", receipt)
            self.assertEqual(fake.calls, 4)
            self.assertEqual([i["name"] for i in fake.invocations],
                             [d["name"] for d in F.DECKS])
            self.assertEqual(receipt["fake_calls"], 4)
            self.assertEqual(receipt["sims_spent"], 0)
            self.assertFalse(receipt["live_authority"])
            self.assertFalse(receipt["qualified"])
            for entry in receipt["decks"]:
                self.assertEqual(entry["status"], "PASS_SYNTHETIC")
                self.assertAlmostEqual(
                    entry["measurement"]["D_uv"],
                    self.EXPECTED[entry["name"]], places=6)
                self.assertNotEqual(entry["fake_raw_path"],
                                    entry["deck_raw_path"])
                self.assertTrue(Path(entry["fake_raw_path"]).is_file())
                self.assertEqual(entry["raw_variables"], MIN_VARS)
            self.assertTrue((Path(td) / "receipt.json").is_file())

    def test_first_failure_stops_sequence(self):
        fake = self._fake(rc_by_name={"pair_core125_s109_ff125": 1})
        with tempfile.TemporaryDirectory() as td:
            receipt = F.run_four_deck_fake(td, fake, self.EXPECTED)
            self.assertEqual(receipt["status"], "FAIL_STOPPED")
            self.assertEqual(fake.calls, 2)   # decks 3-4 never invoked
            self.assertEqual([d["status"] for d in receipt["decks"]],
                             ["PASS_SYNTHETIC", "FAIL",
                              "NOT_RUN", "NOT_RUN"])
            self.assertEqual(receipt["decks"][1]["stage"], "invocation")
            self.assertFalse(receipt["live_authority"])

    def test_invalid_raw_and_d_mismatch_stop(self):
        raw = {name: make_raw(dx=d) for name, d in self.EXPECTED.items()}
        inv = tuple(-s for s in EXPECTED_SIGNS)
        raw["pair_core125_s105_ff125"] = make_raw(dx=40.0, signs=inv)
        fake = F.CountingFakeSimulator(raw)
        with tempfile.TemporaryDirectory() as td:
            receipt = F.run_four_deck_fake(td, fake, self.EXPECTED)
            self.assertEqual(fake.calls, 1)
            self.assertEqual(receipt["decks"][0]["stage"], "extractor")
            self.assertEqual([d["status"] for d in receipt["decks"][1:]],
                             ["NOT_RUN"] * 3)
        fake = self._fake()
        wrong = dict(self.EXPECTED, pair_core125_s105_ff125=41.0)
        with tempfile.TemporaryDirectory() as td:
            receipt = F.run_four_deck_fake(td, fake, wrong)
            self.assertEqual(fake.calls, 1)
            self.assertEqual(receipt["decks"][0]["stage"], "verification")

    def test_non_fake_simulator_refused_zero_calls(self):
        class Liveish:
            calls = 0
            def __call__(self, inv, path):
                self.calls += 1
                return {"rc": 0, "stdout": ""}
        sim = Liveish()
        with tempfile.TemporaryDirectory() as td:
            receipt = F.run_four_deck_fake(td, sim, self.EXPECTED)
            self.assertEqual(sim.calls, 0)
            self.assertEqual(receipt["fake_calls"], 0)
            self.assertTrue(all(d["status"] == "NOT_RUN"
                                for d in receipt["decks"]))
            self.assertIn("refused", receipt["error"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
