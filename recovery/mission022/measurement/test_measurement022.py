#!/usr/bin/env python3
"""Mission022 workstream B measurement tests (0 sims, synthetic).

Covers: full 23-column deck raw format (time + 22 write vars),
single-rule stored-target decision contract incl. the seed-109
discriminating edges 81.838 / 91.838 uV, 12/8/4/D intermediates
(stage-by-stage, D alone insufficient), and the non-GF180 fixture
reuse boundary. Frozen Mission020 extractor/reader and Mission021
reference/decision are imported read-only; nothing outside temp
scratch is written (run with -B / PYTHONDONTWRITEBYTECODE=1).

NON-GF180 FIXTURE REUSE NOTE: every trace/raw here is a hand-built
synthetic plateau fixture (ideal +/-0.2 V steps + chosen uV
residuals, invented sentinel columns). No GF180 device, PDK model,
deck netlist or ngspice run is involved, and the fixture pattern
is reused from Mission020/021 -- so a pass validates parser /
extractor / decision arithmetic only, is NOT independent circuit
evidence, and qualifies nothing (qualified=False throughout).
"""
import sys
import unittest
from decimal import Decimal
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import decision022 as DEC
import format022 as FMT

RECOVERY = HERE.parents[1]
sys.path.insert(0, str(RECOVERY / "mission021" / "measurement"))
sys.path.insert(0, str(RECOVERY / "mission020" / "measurement"))
import decision021 as DEC21          # noqa: E402  (read-only, cross-check)
import reference021 as REF           # noqa: E402  (read-only)
from extractor020 import measure_raw_text  # noqa: E402
from ngspice_reader import RawError, parse_raw_text  # noqa: E402

T = 1220.7031
FULL23 = list(FMT.EXPECTED_VARIABLES)


def make_trace(dx):
    """Synthetic plateau trace (non-GF180 fixture, see docstring).
    Retained residuals dx (uV, len 8); steps into cycles 4..11
    alternate +0.2/-0.2 V plus dx."""
    vs = [1.85]
    for n in range(1, 12):
        s = +1 if n % 2 == 0 else -1
        resid = dx[n - 4] if n >= 4 else 0.0
        vs.append(vs[-1] + s * 0.2 + resid / 1e6)
    times, volts, i = [], [], 0
    while i * 0.5 <= 12 * T + 1e-9:
        t = i * 0.5
        times.append(t * 1e-9)
        volts.append(vs[min(int(t // T), 11)])
        i += 1
    return times, volts


def sentinel(var_index, point):
    """Distinct value per (column, point): catches column shifts."""
    return var_index + point * 1e-6


def raw_text(times_s, volts, variables=FULL23, type_overrides=None,
             n_vars_override=None, drop_token_at=None,
             extra_token=False, nan_column=None):
    cols = []
    for j, name in enumerate(variables):
        if name == "time":
            cols.append(list(times_s))
        elif name == "v(out)":
            cols.append(list(volts))
        elif name == "i(vdd)":
            cols.append([-0.00123 - p * 1e-9
                         for p in range(len(times_s))])
        else:
            cols.append([sentinel(j, p) for p in range(len(times_s))])
    if nan_column in variables:
        cols[variables.index(nan_column)][7] = float("nan")
    head = ["Title: synthetic022-non-gf180-fixture",
            "Date: Wed Dec 23 00:00:00  2026",
            "Plotname: Transient Analysis", "Flags: real",
            f"No. Variables: "
            f"{len(variables) if n_vars_override is None else n_vars_override}",
            f"No. Points: {len(times_s)}", "Variables:"]
    for j, name in enumerate(variables):
        vtype = (type_overrides or {}).get(name, FMT.expected_type(name))
        head.append(f"\t{j}\t{name}\t{vtype}")
    head.append("Values:")
    tokens = []
    for p in range(len(times_s)):
        tokens.append(str(p))
        tokens += [f"{c[p]:.15e}" for c in cols]
    if drop_token_at is not None:
        tokens.pop(drop_token_at)
    if extra_token:
        tokens.append("0.0")
    body = ["\t".join(tokens[k:k + 6])
            for k in range(0, len(tokens), 6)]
    return "\n".join(head + body) + "\n"


class TestFull23Format(unittest.TestCase):
    def test_deck_write_vars_are_22_plus_time_is_23(self):
        # Tie the contract to all four frozen deck bytes.
        for spec in DEC.DECKS:
            deck = (RECOVERY / "autonomy016" / "circuit" / "decks"
                    / f"{spec['name']}.spice").read_text()
            write = [l for l in deck.splitlines()
                     if l.startswith("write ")][0]
            self.assertEqual(write.split()[2:],
                             list(FMT.DECK_WRITE_VARS), spec["name"])
            self.assertIn("set filetype=ascii", deck)
        self.assertEqual(len(FMT.DECK_WRITE_VARS), 22)
        self.assertEqual(len(FMT.EXPECTED_VARIABLES), 23)
        self.assertEqual(FMT.EXPECTED_VARIABLES[0], "time")
        self.assertEqual(FMT.EXPECTED_VARIABLES[1], "i(vdd)")
        self.assertEqual(FMT.EXPECTED_VARIABLES[2], "v(out)")
        self.assertEqual(FMT.EXPECTED_TYPES[:3],
                         ("time", "current", "voltage"))
        self.assertTrue(all(t == "voltage"
                            for t in FMT.EXPECTED_TYPES[3:]))

    def test_full23_raw_parses_columns_exact_and_measures(self):
        dx = [80.0, -20.0, 60.0, 10.0, -40.0, 90.0, 30.0, -50.0]
        times, volts = make_trace(dx)
        text = raw_text(times, volts)
        struct = FMT.validate_full23_text(text)
        self.assertEqual(struct["n_variables"], 23)
        self.assertEqual(struct["tokens_per_point"], 24)
        self.assertEqual(struct["n_points"], len(times))
        trace = parse_raw_text(text)
        self.assertEqual(trace.names, FULL23)
        self.assertEqual(FMT.validate_full23_trace(trace)["status"],
                         "FULL23_OK")
        # Every sentinel column exact: no column shift anywhere.
        for j, name in enumerate(FULL23):
            if name in ("time", "v(out)", "i(vdd)"):
                continue
            col = trace.series(name)
            for p in (0, 1, 100, len(times) - 1):
                self.assertAlmostEqual(col[p], sentinel(j, p),
                                       places=12, msg=(name, p))
        self.assertAlmostEqual(trace.series("i(vdd)")[100],
                               -0.00123 - 100e-9, places=15)
        ext = measure_raw_text(text)
        self.assertEqual(ext["status"], "OK", ext["errors"])
        self.assertAlmostEqual(ext["D_uv"], 20.0, places=6)
        self.assertFalse(ext["qualified"])

    def assert_format_rejected(self, text, code):
        with self.assertRaises(FMT.FormatError) as cm:
            FMT.validate_full23_text(text)
        self.assertEqual(cm.exception.code, code, str(cm.exception))

    def test_22_and_24_column_raws_rejected(self):
        times, volts = make_trace([40.0] * 8)
        # 22 cols: last write variable dropped (subset fixture).
        self.assert_format_rejected(
            raw_text(times, volts, variables=FULL23[:-1]),
            "wrong_variable_count")
        # 3-col Mission020/021-style subset: measurable, not format.
        subset = raw_text(times, volts,
                          variables=["time", "i(vdd)", "v(out)"])
        self.assert_format_rejected(subset, "wrong_variable_count")
        self.assertEqual(measure_raw_text(subset)["status"], "OK")
        # 24 cols: extra variable appended.
        self.assert_format_rejected(
            raw_text(times, volts, variables=FULL23 + ["v(extra)"]),
            "wrong_variable_count")
        # Header lies about the count.
        self.assert_format_rejected(
            raw_text(times, volts, n_vars_override=22),
            "wrong_variable_count")

    def test_reordered_renamed_wrongtype_rejected(self):
        times, volts = make_trace([40.0] * 8)
        swapped = list(FULL23)
        swapped[1], swapped[2] = swapped[2], swapped[1]  # v(out), i(vdd)
        text = raw_text(times, volts, variables=swapped)
        self.assert_format_rejected(text, "wrong_variable_order")
        # Distinction: identity-selected measurement still works --
        # measurable is not deck-format reproduction evidence.
        self.assertEqual(measure_raw_text(text)["status"], "OK")
        renamed = ["v(outx)" if n == "v(out)" else n for n in FULL23]
        self.assert_format_rejected(
            raw_text(times, volts, variables=renamed),
            "wrong_variable_order")
        self.assert_format_rejected(
            raw_text(times, volts,
                     type_overrides={"i(vdd)": "voltage"}),
            "wrong_variable_type")
        self.assert_format_rejected(
            raw_text(times, volts, type_overrides={"time": "voltage"}),
            "wrong_variable_type")

    def test_token_and_nonfinite_defects_rejected(self):
        times, volts = make_trace([40.0] * 8)
        # One token dropped mid-stream / one extra token.
        self.assert_format_rejected(
            raw_text(times, volts, drop_token_at=500),
            "token_count_mismatch")
        self.assert_format_rejected(
            raw_text(times, volts, extra_token=True),
            "token_count_mismatch")
        # Non-finite in a non-v(out) column: format text gate counts
        # tokens only, so the frozen reader must reject it and the
        # trace gate never sees a partial trace.
        text = raw_text(times, volts, nan_column="v(xota.nb)")
        with self.assertRaises(RawError) as cm:
            parse_raw_text(text)
        self.assertEqual(cm.exception.code, "nonfinite_value")
        rep = measure_raw_text(text)
        self.assertEqual(rep["status"], "INVALID")
        self.assertIsNone(rep["D_uv"])


class TestSingleRuleDecision(unittest.TestCase):
    def test_one_verdict_no_pair_mean_verdict_field(self):
        rep = DEC.decide("pair_core125_s109_ffm40", 86.84)
        self.assertEqual(rep["reproduction"], "PASS")
        self.assertNotIn("repro_vs_pair_mean", rep)
        self.assertNotIn("repro_vs_stored", rep)
        self.assertEqual(rep["pair_mean_role"],
                         "informational_only_not_a_target_no_verdict")
        self.assertIn("stored_target_uv ONLY",
                      rep["reproduction_basis"])
        self.assertAlmostEqual(rep["delta_vs_pair_mean_uv"], 0.005,
                               places=9)
        self.assertFalse(rep["qualified"])
        self.assertEqual(rep["sims_spent"], 0)
        # Cross-check: Mission021 decision already used stored basis
        # for its reproduction verdict (its extra pair-mean field is
        # the ambiguity Mission022 removes).
        rep21 = DEC21.decide("pair_core125_s109_ffm40", 86.84)
        self.assertEqual(rep21["reproduction"], rep["reproduction"])

    def test_discriminating_edges_81_838_and_91_838(self):
        name = "pair_core125_s109_ffm40"  # stored 86.84, pair 86.835
        # Arithmetic that discriminates the two bases:
        self.assertEqual(abs(Decimal("81.838") - Decimal("86.84")),
                         Decimal("5.002"))    # stored: outside
        self.assertEqual(abs(Decimal("81.838") - Decimal("86.835")),
                         Decimal("4.997"))    # pair-mean: inside
        self.assertEqual(abs(Decimal("91.838") - Decimal("86.84")),
                         Decimal("4.998"))    # stored: inside
        self.assertEqual(abs(Decimal("91.838") - Decimal("86.835")),
                         Decimal("5.003"))    # pair-mean: outside
        # Single stored rule decides both, opposite to pair-mean rule:
        self.assertEqual(DEC.decide(name, 81.838)["reproduction"],
                         "FAIL")
        self.assertEqual(DEC.decide(name, 91.838)["reproduction"],
                         "PASS")
        # Inclusive stored edges pass; just outside fails.
        for edge in (81.84, 91.84):
            self.assertEqual(DEC.decide(name, edge)["reproduction"],
                             "PASS", edge)
        for outside in (81.839999, 91.840001):
            self.assertEqual(DEC.decide(name, outside)["reproduction"],
                             "FAIL", outside)

    def test_discriminating_edges_hot_seed109(self):
        name = "pair_core125_s109_ff125"  # stored -548.01, pair -548.0125
        # -553.011: stored delta -5.001 FAIL; pair-mean -4.9985 inside.
        self.assertEqual(DEC.decide(name, -553.011)["reproduction"],
                         "FAIL")
        # -543.011: stored delta +4.999 PASS; pair-mean +5.0015 outside.
        rep = DEC.decide(name, -543.011)
        self.assertEqual(rep["reproduction"], "PASS")
        self.assertTrue(rep["hot_exceedance_reproduced"])
        self.assertEqual(rep["circuit_gate"], "FAIL")

    def test_all_decks_stored_edges_and_circuit_gate(self):
        for spec in DEC.DECKS:
            st = spec["stored_target_uv"]
            for edge in (st - 5, st + 5):
                self.assertEqual(
                    DEC.decide(spec["name"], edge)["reproduction"],
                    "PASS", (spec["name"], edge))
            for outside in (st - 5.000001, st + 5.000001):
                self.assertEqual(
                    DEC.decide(spec["name"], outside)["reproduction"],
                    "FAIL", (spec["name"], outside))
        rep = DEC.decide("pair_core125_s105_ff125", -572.86,
                         source_label="SYNTHETIC")
        self.assertEqual((rep["reproduction"], rep["circuit_gate"]),
                         ("PASS", "FAIL"))
        self.assertEqual(rep["qualification"],
                         "UNQUALIFIED_SYNTHETIC")
        with self.assertRaises(ValueError):
            DEC.decide("pair_core125_s105_ff125", -572.86,
                       parity_flip=True)
        self.assertEqual(
            DEC.decide("pair_core125_s105_ff125", -572.86,
                       polarity_ok=False)["reproduction"], "FAIL")

    def test_decide_four_stored_targets(self):
        d = {s["name"]: s["stored_target_uv"] for s in DEC.DECKS}
        rep = DEC.decide_four(d, source_label="SYNTHETIC")
        self.assertEqual(rep["reproduction"], "PASS")
        self.assertEqual(rep["circuit_gate"], "FAIL")  # hot rows
        self.assertFalse(rep["qualified"])
        self.assertEqual(rep["sims_spent"], 0)


class TestIntermediates(unittest.TestCase):
    DX = [80.0, -20.0, 60.0, 10.0, -40.0, 90.0, 30.0, -50.0]
    SAMPLES = [1.85, 1.65, 1.85, 1.65, 1.850080, 1.650060,
               1.850120, 1.650130, 1.850090, 1.650180,
               1.850210, 1.650160]
    PAIRS = [30.0, 35.0, 25.0, -10.0]   # D = 20.0

    def test_12_8_4_d_hand_computed(self):
        times, volts = make_trace(self.DX)
        ref = REF.reference_measure(times, volts)
        self.assertEqual(len(ref["samples_V"]), 12)
        self.assertEqual(len(ref["dx_uv"]), 8)
        self.assertEqual(len(ref["pair_avg_uv"]), 4)
        for got, want in zip(ref["samples_V"], self.SAMPLES):
            self.assertAlmostEqual(got, want, places=9)
        for got, want in zip(ref["dx_uv"], self.DX):
            self.assertAlmostEqual(got, want, places=6)
        for got, want in zip(ref["pair_avg_uv"], self.PAIRS):
            self.assertAlmostEqual(got, want, places=6)
        self.assertAlmostEqual(ref["D_uv"], 20.0, places=6)
        self.assertEqual(ref["derived_signs"],
                         [+1, -1, +1, -1, +1, -1, +1, -1])
        self.assertFalse(ref["qualified"])

    def test_extractor_reference_agree_every_stage(self):
        times, volts = make_trace(self.DX)
        text = raw_text(times, volts)          # full 23-column form
        FMT.validate_full23_text(text)
        ext = measure_raw_text(text)
        ref = REF.reference_measure(times, volts)
        stages = FMT.intermediates_agree(ref, ext)
        self.assertEqual(stages, {"samples_V": True, "dx_uv": True,
                                  "pair_avg_uv": True, "D_uv": True,
                                  "all": True})

    def test_same_d_different_intermediates_fails_stage_check(self):
        # Permuted residuals: same D=20, different 8/4 stages.
        # D-only comparison would pass; stage check must not.
        perm_dx = [-20.0, 80.0, 10.0, 60.0, 90.0, -40.0, -50.0, 30.0]
        a = REF.reference_measure(*make_trace(self.DX))
        b = REF.reference_measure(*make_trace(perm_dx))
        self.assertAlmostEqual(a["D_uv"], b["D_uv"], places=6)
        stages = FMT.intermediates_agree(a, b)
        self.assertTrue(stages["D_uv"])
        self.assertFalse(stages["dx_uv"])
        self.assertFalse(stages["all"])
        with self.assertRaises(ValueError):
            FMT.intermediates_agree(
                a, {"samples_V": [0.0] * 11, "dx_uv": [0.0] * 8,
                    "pair_avg_uv": [0.0] * 4, "D_uv": 0.0})


class TestFixtureBoundaryAndFrozen(unittest.TestCase):
    def test_fixture_is_non_gf180_and_unqualified(self):
        # The fixture builder contains no PDK/device/deck reference:
        # reuse across missions is arithmetic coverage only.
        src = Path(__file__).read_text()
        builder = src.split("def make_trace")[1].split("def sentinel")[0]
        for token in ("gf180mcu", "libs.tech", "ngspice", ".spice",
                      "sm141064"):
            self.assertNotIn(token, builder.lower())
        times, volts = make_trace([40.0] * 8)
        rep = measure_raw_text(raw_text(times, volts),
                               source_label="SYNTHETIC")
        self.assertFalse(rep["qualified"])
        self.assertFalse(rep["live_authority"])
        self.assertEqual(rep["sims_spent"], 0)

    def test_frozen_extractor_reader_hashes_unchanged(self):
        out = REF.verify_frozen()
        self.assertTrue(all(v["match"] for v in out.values()))


if __name__ == "__main__":
    unittest.main(verbosity=2)
