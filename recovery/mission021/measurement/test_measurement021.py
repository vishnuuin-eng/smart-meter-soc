#!/usr/bin/env python3
"""Mission021 child B measurement/decision tests (0 sims, synthetic).

Run: PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. python3 -B -m unittest \
         test_measurement021 -v
Frozen Mission020 extractor/reader are imported read-only as the
system under test; reference021 recomputes independently (no
extractor sign constant). Nothing outside temp scratch is written.
"""
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import decision021 as DEC
import reference021 as REF

RECOVERY = REF.recovery_root()
sys.path.insert(0, str(RECOVERY / "mission020" / "measurement"))
from extractor020 import extract_d, measure_raw_text  # noqa: E402
from ngspice_reader import RawError, parse_raw_text   # noqa: E402

T = 1220.7031
# Deck .control write order (autonomy016), time prepended by ngspice.
DECK_WRITE_VARS = ["i(vdd)", "v(out)", "v(n1)", "v(nb_cascn)",
                   "v(xota.nd1a)", "v(xota.nd2a)", "v(xota.nd1c)",
                   "v(xota.nd2c)", "v(xota.g1)", "v(xota.g2)",
                   "v(xota.nt)", "v(xota.na)", "v(xota.no)", "v(xota.nb)",
                   "v(pb_fold_in)", "v(pb_tail_in)", "v(chop)",
                   "v(chop_b)", "v(chbr)", "v(chbr_b)", "v(xota.cla0)",
                   "v(xota.clb0)"]


def make_trace(dx=40.0, first_sign=+1, dt_ns=0.5, offset_ns=0.0,
               slope_v_per_ns=0.0, t_end_ns=12 * T):
    """Plateau trace; retained residuals dx (uV, len 8 or scalar).
    Step into cycle n has sign first_sign if n even else -first_sign,
    so first_sign=-1 is the polarity-inverted trace."""
    if isinstance(dx, (int, float)):
        dx = [float(dx)] * 8
    vs = [1.65 + first_sign * 0.2]
    for n in range(1, 12):
        s = first_sign if n % 2 == 0 else -first_sign
        resid = dx[n - 4] if n >= 4 else 0.0
        vs.append(vs[-1] + s * 0.2 + resid / 1e6)
    times, volts = [], []
    i = 0
    while True:
        t = offset_ns + i * dt_ns
        if t > t_end_ns + 1e-9:
            break
        n = min(int(t // T), 11)
        times.append(t * 1e-9)
        volts.append(vs[n] + slope_v_per_ns * (t - (n * T + 1140.0)))
        i += 1
    return times, volts


def _type_of(name):
    return ("time" if name == "time" else
            "current" if name.startswith("i(") else "voltage")


def raw_text(times_s, volts, variables=("time", "i(vdd)", "v(out)"),
             plotname="Transient Analysis", flags="real",
             type_overrides=None, points_override=None,
             index_offset=0, omit_header=None, duplicate_header=False):
    cols = []
    for i, name in enumerate(variables):
        if name == "time":
            cols.append(list(times_s))
        elif name == "v(out)":
            cols.append(list(volts))
        elif name == "i(vdd)":
            cols.append([-0.00123] * len(times_s))
        else:
            cols.append([0.01 * (i + 1)] * len(times_s))
    n_points = len(times_s) if points_override is None else points_override
    head = ["Title: synthetic021", "Date: Wed Dec 23 00:00:00  2026",
            f"Plotname: {plotname}", f"Flags: {flags}",
            f"No. Variables: {len(variables)}",
            f"No. Points: {n_points}"]
    if omit_header:
        head = [h for h in head if not h.startswith(omit_header)]
    if duplicate_header:
        head.append("Plotname: Transient Analysis")
    head.append("Variables:")
    for i, name in enumerate(variables):
        vtype = (type_overrides or {}).get(name, _type_of(name))
        head.append(f"\t{i}\t{name}\t{vtype}")
    head.append("Values:")
    body = []
    for p in range(len(times_s)):
        body.append(f" {p + index_offset}\t{cols[0][p]:.15e}")
        body += [f"\t{c[p]:.15e}" for c in cols[1:]]
        body.append("")
    return "\n".join(head + body) + "\n"


def short_raw(**kw):
    times = [i * 0.5e-9 for i in range(21)]
    return raw_text(times, [1.65] * 21, **kw)


class TestFrozenHashes(unittest.TestCase):
    def test_frozen_hashes_match_mission021_freeze(self):
        out = REF.verify_frozen()
        self.assertEqual(
            out["mission020/measurement/extractor020.py"]["actual"],
            "4b7e2f8d372ed1e2bc1074451931f8e307a7f1402ae05a8d37966c"
            "4232f0d828")
        self.assertEqual(
            out["mission020/measurement/ngspice_reader.py"]["actual"],
            "9c4ab5f592576cd6180434970bb047cc4cc94a7e2b7b2035555244"
            "3669862d31")
        self.assertTrue(all(v["match"] for v in out.values()))

    def test_tampered_frozen_copy_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            meas = root / "mission020" / "measurement"
            meas.mkdir(parents=True)
            for rel in REF.FROZEN_SHA256:
                (root / rel).write_bytes((RECOVERY / rel).read_bytes())
            REF.verify_frozen(root)          # faithful copy passes
            p = meas / "extractor020.py"
            p.write_bytes(p.read_bytes() + b"\n# tamper\n")
            with self.assertRaises(REF.ReferenceError) as cm:
                REF.verify_frozen(root)
            self.assertEqual(cm.exception.code, "frozen_hash_mismatch")

    def test_relocated_root_mapping(self):
        # Whole-tree relocation: ancestor search finds the new root.
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "recovery"
            (root / "mission020" / "measurement").mkdir(parents=True)
            (root / "mission020" / "measurement"
             / "extractor020.py").write_text("# marker\n")
            (root / "autonomy016" / "circuit" / "decks").mkdir(
                parents=True)
            start = (root / "mission021" / "measurement"
                     / "reference021.py")
            start.parent.mkdir(parents=True)
            start.write_text("# marker\n")
            self.assertEqual(REF.recovery_root(start), root.resolve())
        # Lone relocated copy (stage-style, siblings absent): the
        # Mission020 parents[2] scheme would silently repoint to a
        # tree without mission019/autonomy016; here it fails closed.
        with tempfile.TemporaryDirectory() as td:
            lone = Path(td) / "measurement" / "reference021.py"
            lone.parent.mkdir(parents=True)
            lone.write_text("# marker\n")
            with self.assertRaises(REF.ReferenceError) as cm:
                REF.recovery_root(lone)
            self.assertEqual(cm.exception.code,
                             "recovery_root_not_found")


class TestIndependentReference(unittest.TestCase):
    def test_no_extractor_sign_constant_or_import(self):
        src = (HERE / "reference021.py").read_text()
        self.assertNotIn("EXPECTED_SIGNS", src)
        self.assertIsNone(re.search(r"^\s*(from|import)\s+extractor020",
                                    src, flags=re.M))
        # Signs are derived from Vin phase, not a stored tuple.
        self.assertEqual([REF.derived_sign(n) for n in range(4, 12)],
                         [+1, -1, +1, -1, +1, -1, +1, -1])
        self.assertAlmostEqual(REF.ideal_step_v(4), +0.2, places=12)
        self.assertAlmostEqual(REF.ideal_step_v(5), -0.2, places=12)

    def test_twelve_samples_eight_residuals_four_pairs(self):
        dx = [50.0, 30.0, 44.0, 36.0, 41.0, 39.0, 47.0, 33.0]
        rep = REF.reference_measure(*make_trace(dx=dx))
        self.assertEqual(len(rep["samples_V"]), 12)
        self.assertEqual(len(rep["dx_uv"]), 8)
        self.assertEqual(len(rep["pair_avg_uv"]), 4)
        for got, want in zip(rep["sample_times_ns"],
                             [1140.0, 2360.7031, 3581.4062, 4802.1093,
                              6022.8124, 7243.5155, 8464.2186,
                              9684.9217, 10905.6248, 12126.3279,
                              13347.0310, 14567.7341]):
            self.assertAlmostEqual(got, want, places=4)
        for got, want in zip(rep["dx_uv"], dx):
            self.assertAlmostEqual(got, want, places=6)
        for got, want in zip(rep["pair_avg_uv"],
                             [40.0, 40.0, 40.0, 40.0]):
            self.assertAlmostEqual(got, want, places=6)
        self.assertAlmostEqual(rep["D_uv"], 40.0, places=6)
        self.assertFalse(rep["qualified"])

    def test_reference_agrees_with_frozen_extractor(self):
        for dx in (-572.86, 38.09,
                   [-574.0, -572.0, -573.0, -571.0,
                    -572.5, -571.5, -573.5, -572.5],
                   [120.0, -80.0, 45.0, 45.0, -10.0, 200.0, 0.0, 33.0]):
            times, volts = make_trace(dx=dx)
            ref = REF.reference_measure(times, volts)
            ext = extract_d(times, volts)
            self.assertEqual(ext["status"], "OK", ext["errors"])
            self.assertAlmostEqual(ref["D_uv"], ext["D_uv"], places=6)
            for a, b in zip(ref["dx_uv"], ext["dx_uv"]):
                self.assertAlmostEqual(a, b, places=6)
            for a, b in zip(ref["pair_avg_uv"], ext["pair_avg_uv"]):
                self.assertAlmostEqual(a, b, places=6)

    def test_sloped_offgrid_interpolation(self):
        dx = [50.0, 30.0, 44.0, 36.0, 41.0, 39.0, 47.0, 33.0]
        for offset in (0.13, 0.37, 0.499):
            times, volts = make_trace(dx=dx, offset_ns=offset,
                                      slope_v_per_ns=3.0e-6)
            ref = REF.reference_measure(times, volts)
            ext = extract_d(times, volts)
            self.assertAlmostEqual(ref["D_uv"], 40.0, places=6)
            self.assertAlmostEqual(ext["D_uv"], 40.0, places=6)


class TestFullDeckVariablesAndMalformed(unittest.TestCase):
    def test_full_deck_variable_names_and_order(self):
        # Tie the expected order to the actual frozen deck bytes.
        deck = (RECOVERY / "autonomy016" / "circuit" / "decks"
                / "pair_core125_s105_ff125.spice").read_text()
        write = [l for l in deck.splitlines()
                 if l.startswith("write ")][0]
        self.assertEqual(write.split()[2:], DECK_WRITE_VARS)
        variables = ["time"] + DECK_WRITE_VARS
        times, volts = make_trace(dx=-35.0)
        text = raw_text(times, volts, variables=variables)
        trace = parse_raw_text(text)
        self.assertEqual(trace.names, variables)   # exact names/order
        self.assertEqual(trace.names.index("i(vdd)"), 1)
        self.assertEqual(trace.names.index("v(out)"), 2)
        ext = measure_raw_text(text)
        self.assertEqual(ext["status"], "OK", ext["errors"])
        self.assertAlmostEqual(ext["D_uv"], -35.0, places=6)
        cols = {name: trace.series(name) for name in trace.names}
        ref = REF.reference_from_columns(cols)
        self.assertAlmostEqual(ref["D_uv"], -35.0, places=6)
        # Identity selection: permuted order, same D.
        perm = ["time", "v(out)", "v(n1)", "i(vdd)"]
        ext2 = measure_raw_text(raw_text(times, volts, variables=perm))
        self.assertAlmostEqual(ext2["D_uv"], -35.0, places=6)

    def assert_malformed(self, text, code):
        with self.assertRaises(RawError) as cm:
            parse_raw_text(text)
        self.assertEqual(cm.exception.code, code, str(cm.exception))
        rep = measure_raw_text(text)
        self.assertEqual(rep["status"], "INVALID")
        self.assertIsNone(rep["D_uv"])
        self.assertFalse(rep["qualified"])

    def test_malformed_raws_rejected(self):
        self.assert_malformed("", "empty_raw")
        self.assert_malformed("Title: x\x00\nValues:\n", "binary_raw")
        self.assert_malformed(short_raw(plotname="AC Analysis"),
                              "wrong_plotname")
        self.assert_malformed(short_raw(flags="complex"), "wrong_flags")
        self.assert_malformed(short_raw(omit_header="No. Points"),
                              "missing_header")
        self.assert_malformed(short_raw(duplicate_header=True),
                              "duplicate_header")
        self.assert_malformed(
            short_raw(variables=("time", "i(vdd)", "v(out)", "v(out)")),
            "duplicate_variable")
        self.assert_malformed(
            short_raw(variables=("time", "i(vdd)", "v(outx)")),
            "missing_variable")
        self.assert_malformed(
            short_raw(type_overrides={"v(out)": "current"}),
            "wrong_unit_type")
        self.assert_malformed(
            short_raw(type_overrides={"time": "voltage"}),
            "wrong_unit_type")
        self.assert_malformed(short_raw(points_override=31),
                              "points_mismatch")     # truncated claim
        self.assert_malformed(short_raw(points_override=11),
                              "points_mismatch")     # extra data
        self.assert_malformed(short_raw(index_offset=1),
                              "point_index_sequence")
        times = [i * 0.5e-9 for i in range(21)]
        volts = [1.65] * 21
        volts[10] = float("nan")
        self.assert_malformed(raw_text(times, volts), "nonfinite_value")
        volts[10] = float("inf")
        self.assert_malformed(raw_text(times, volts), "nonfinite_value")
        bad = list(times)
        bad[10] = bad[9]                              # duplicate time
        self.assert_malformed(raw_text(bad, [1.65] * 21),
                              "time_reversal")
        # Truncated full-length raw: token count no longer matches.
        full = raw_text(*make_trace(dx=40.0))
        truncated = "\n".join(full.splitlines()[:-40]) + "\n"
        self.assert_malformed(truncated, "points_mismatch")

    def test_reference_rejects_bad_timebase_and_coverage(self):
        times, volts = make_trace(dx=40.0)
        with self.assertRaises(REF.ReferenceError) as cm:
            REF.reference_measure(list(reversed(times)),
                                  list(reversed(volts)))
        self.assertEqual(cm.exception.code, "time_reversal")
        short_t, short_v = make_trace(dx=40.0, t_end_ns=8 * T)
        with self.assertRaises(REF.ReferenceError) as cm:
            REF.reference_measure(short_t, short_v)
        self.assertEqual(cm.exception.code, "missing_cycles")
        with self.assertRaises(REF.ReferenceError) as cm:
            REF.reference_from_columns({"time": times})
        self.assertEqual(cm.exception.code, "missing_variable")


class TestPolarityInversionRejected(unittest.TestCase):
    def test_inverted_trace_rejected_everywhere(self):
        times, volts = make_trace(dx=40.0, first_sign=-1)
        ext = extract_d(times, volts)
        self.assertEqual(ext["status"], "INVALID")
        self.assertIsNone(ext["D_uv"])
        self.assertTrue(any("polarity" in e for e in ext["errors"]))
        with self.assertRaises(REF.ReferenceError) as cm:
            REF.reference_measure(times, volts)
        self.assertEqual(cm.exception.code, "polarity_mismatch")

    def test_019_parity_exception_rejected_in_decision(self):
        with self.assertRaises(ValueError) as cm:
            DEC.decide("pair_core125_s105_ff125", -572.86,
                       parity_flip=True)
        self.assertIn("019 parity exception", str(cm.exception))
        with self.assertRaises(ValueError):
            DEC.decide_four({}, parity_flip=True)
        # Sign-flipped D does not reproduce, even though |D| > 500.
        rep = DEC.decide("pair_core125_s105_ff125", +572.86)
        self.assertEqual(rep["reproduction"], "FAIL")
        self.assertTrue(rep["hot_exceedance_reproduced"])
        self.assertEqual(rep["circuit_gate"], "FAIL")
        # Exact numeric target with bad polarity still blocks.
        rep = DEC.decide("pair_core125_s105_ff125", -572.86,
                         polarity_ok=False)
        self.assertEqual(rep["reproduction"], "FAIL")
        self.assertFalse(rep["qualified"])


class TestTimeGapTolerance(unittest.TestCase):
    def test_ascii_precision_justification_arithmetic(self):
        # Quantum at t ~ 1.46e-5 s for d mantissa decimals.
        for d, quantum_ns in ((15, 1e-11), (8, 1e-4), (6, 0.01),
                              (5, 0.1)):
            self.assertAlmostEqual(10 ** (4 - d), quantum_ns, places=12)
        # 0.51 = 0.5 deck max + 0.01 allowance = worst gap distortion
        # for a >=6-decimal print; %.15e rounding is negligible.
        self.assertAlmostEqual(REF.MAX_GAP_NS - 0.5, 0.01, places=12)

    def test_gap_boundary_pass_and_fail(self):
        for dt, ok in ((0.5, True), (0.505, True), (0.509, True),
                       (0.511, False), (0.52, False)):
            times, volts = make_trace(dx=40.0, dt_ns=dt)
            ext = extract_d(times, volts)
            if ok:
                self.assertEqual(ext["status"], "OK", (dt, ext["errors"]))
                self.assertAlmostEqual(
                    REF.reference_measure(times, volts)["D_uv"],
                    40.0, places=6)
            else:
                self.assertEqual(ext["status"], "INVALID")
                self.assertTrue(any("time_gap" in e
                                    for e in ext["errors"]))
                with self.assertRaises(REF.ReferenceError) as cm:
                    REF.reference_measure(times, volts)
                self.assertEqual(cm.exception.code, "time_gap")

    def test_ascii_rounded_timebase_accepted(self):
        # Worst covered print (%.6e) on an off-grid trace: endpoint
        # rounding distorts gaps by <=0.01 ns, inside the tolerance.
        times, volts = make_trace(dx=40.0, offset_ns=0.1337)
        for fmt in ("%.15e", "%.8e", "%.6e"):
            rounded = [float(fmt % t) for t in times]
            gaps = [(b - a) * 1e9
                    for a, b in zip(rounded, rounded[1:])]
            self.assertLessEqual(max(gaps), REF.MAX_GAP_NS, fmt)
            rep = REF.reference_measure(rounded, volts)
            self.assertAlmostEqual(rep["D_uv"], 40.0, places=6)
        # A dropped point (~1.0 ns gap) is never interpolated across.
        keep = [i for i in range(len(times)) if i % 997 != 500]
        with self.assertRaises(REF.ReferenceError) as cm:
            REF.reference_measure([times[i] for i in keep],
                                  [volts[i] for i in keep])
        self.assertEqual(cm.exception.code, "time_gap")


class TestDecision(unittest.TestCase):
    def test_stored_targets_and_pair_means_kept_separate(self):
        self.assertEqual([d["stored_target_uv"] for d in DEC.DECKS],
                         [-572.86, -548.01, 38.09, 86.84])
        self.assertEqual([d["pair_mean_uv"] for d in DEC.DECKS],
                         [-572.86, -548.0125, 38.09, 86.835])
        # Seed-109 rows: rounding offset is explicit, not absorbed.
        rep = DEC.decide("pair_core125_s109_ff125", -548.01)
        self.assertAlmostEqual(rep["delta_vs_stored_uv"], 0.0, places=9)
        self.assertAlmostEqual(rep["delta_vs_pair_mean_uv"], 0.0025,
                               places=9)
        rep = DEC.decide("pair_core125_s109_ffm40", 86.84)
        self.assertAlmostEqual(rep["delta_vs_pair_mean_uv"], 0.005,
                               places=9)

    def test_inclusive_plusminus5_edges_and_just_outside(self):
        for spec in DEC.DECKS:
            name = spec["name"]
            for basis_key, field in (
                    ("stored_target_uv", "repro_vs_stored"),
                    ("pair_mean_uv", "repro_vs_pair_mean")):
                target = spec[basis_key]
                for edge in (target - 5, target + 5):
                    with self.subTest(deck=name, basis=basis_key,
                                      edge=edge):
                        self.assertTrue(DEC.decide(name, edge)[field])
                for outside in (target - 5.000001, target + 5.000001,
                                target - 5.01, target + 5.01):
                    with self.subTest(deck=name, basis=basis_key,
                                      outside=outside):
                        self.assertFalse(
                            DEC.decide(name, outside)[field])
            # Reproduction basis is stored target (Mission021):
            # its inclusive edges pass, just outside fails.
            st = spec["stored_target_uv"]
            for edge in (st - 5, st + 5):
                self.assertEqual(DEC.decide(name, edge)["reproduction"],
                                 "PASS", (name, edge))
            for outside in (st - 5.000001, st + 5.000001):
                self.assertEqual(
                    DEC.decide(name, outside)["reproduction"], "FAIL",
                    (name, outside))
        # Pair-mean asymmetry explicit: stored+5 seed109 is
        # 5.0025/5.005 from pair mean, yet reproduction PASSes
        # on stored basis; repro_vs_pair_mean reported separately.
        for name, stored in (("pair_core125_s109_ff125", -548.01),
                             ("pair_core125_s109_ffm40", 86.84)):
            rep = DEC.decide(name, stored + 5)
            self.assertTrue(rep["repro_vs_stored"])
            self.assertFalse(rep["repro_vs_pair_mean"])
            self.assertEqual(rep["reproduction"], "PASS")

    def test_hot_repro_requires_exceedance(self):
        for name in ("pair_core125_s105_ff125",
                     "pair_core125_s109_ff125"):
            self.assertFalse(
                DEC.decide(name, -500.0)["hot_exceedance_reproduced"])
            self.assertFalse(
                DEC.decide(name, +500.0)["hot_exceedance_reproduced"])
            self.assertTrue(DEC.decide(
                name, -500.000001)["hot_exceedance_reproduced"])
            self.assertTrue(DEC.decide(
                name, +500.000001)["hot_exceedance_reproduced"])
            # Inside circuit gate on a hot deck = failed baseline.
            self.assertEqual(
                DEC.decide(name, -499.0)["reproduction"], "FAIL")
        for name in ("pair_core125_s105_ffm40",
                     "pair_core125_s109_ffm40"):
            self.assertIsNone(
                DEC.decide(name, 38.09)["hot_exceedance_reproduced"])

    def test_circuit_gate_both_signs_inclusive_500(self):
        name = "pair_core125_s105_ffm40"
        for d in (-500.0, -499.999999, 0.0, 499.999999, 500.0):
            self.assertEqual(DEC.decide(name, d)["circuit_gate"],
                             "PASS", d)
        for d in (-500.000001, -572.86, 500.000001, 572.86):
            self.assertEqual(DEC.decide(name, d)["circuit_gate"],
                             "FAIL", d)

    def test_minus572_repro_pass_circuit_fail_synthetic_unqualified(self):
        rep = DEC.decide("pair_core125_s105_ff125", -572.86,
                         source_label="SYNTHETIC")
        self.assertEqual(rep["reproduction"], "PASS")
        self.assertEqual(rep["circuit_gate"], "FAIL")
        self.assertTrue(rep["hot_exceedance_reproduced"])
        self.assertFalse(rep["qualified"])
        self.assertEqual(rep["qualification"],
                         "UNQUALIFIED_SYNTHETIC")
        self.assertFalse(rep["live_authority"])
        self.assertEqual(rep["sims_spent"], 0)
        # Even a synthetic all-pass cold row is unqualified; and a
        # live-labelled single D still cannot qualify from here.
        rep = DEC.decide("pair_core125_s105_ffm40", 38.09,
                         source_label="SYNTHETIC_FAKE")
        self.assertEqual((rep["reproduction"], rep["circuit_gate"]),
                         ("PASS", "PASS"))
        self.assertFalse(rep["qualified"])
        rep = DEC.decide("pair_core125_s105_ffm40", 38.09,
                         source_label="LIVE")
        self.assertFalse(rep["qualified"])

    def test_decide_four_exact_pair_means(self):
        d = {spec["name"]: spec["pair_mean_uv"] for spec in DEC.DECKS}
        rep = DEC.decide_four(d, source_label="SYNTHETIC")
        self.assertEqual(rep["reproduction"], "PASS")
        self.assertTrue(rep["hot_exceedance_reproduced"])
        self.assertEqual(rep["circuit_gate"], "FAIL")  # hot rows fail
        self.assertEqual([r["circuit_gate"] for r in rep["decks"]],
                         ["FAIL", "FAIL", "PASS", "PASS"])
        self.assertFalse(rep["qualified"])
        self.assertEqual(rep["sims_spent"], 0)
        with self.assertRaises(ValueError):
            DEC.decide_four({"pair_core125_s105_ff125": -572.86})
        with self.assertRaises(ValueError):
            DEC.decide("pair_core125_s999_ff125", 0.0)
        with self.assertRaises(ValueError):
            DEC.decide("pair_core125_s105_ff125", float("nan"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
