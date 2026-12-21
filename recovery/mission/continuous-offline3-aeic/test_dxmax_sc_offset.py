#!/usr/bin/env python3
"""Failing-first tests 1-8 for the UNREGISTERED dxmax evaluator.

Spec: mission/continuous-mc-contract/AEIC_SMART_NEXT.md section 3.
Fixture: existing REG C05 MC draws only (no new sim, no ngspice -
pure json/statistics/hashlib). A missing/mutated fixture FAILS, never
skips. Naive K=r and K=1+r forms are asserted to fail the same
thresholds the section-2 form passes.

Fixture location: $DXMAX_FIXTURE, else ../continuous-reg-cold-exec/
results.json relative to this file (smart-meter workspace), else the
smart-meter workspace path under ~/workspace (AEIC-repo mirror copy).
Run: python3 -m unittest test_dxmax_sc_offset -v
"""
import hashlib
import json
import math
import os
import statistics
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from dxmax_sc_offset import (  # noqa: E402
    Abstain, Q, check_reachability, db, dimensionless, dxmax_sc_offset,
    sigma_report, volt, volt_from_mv, volt_from_uv,
)

FIXTURE_SHA256 = ("ee3de9d42001481f0259ce60b5aa4e8886cfebc94cddd19f4"
                  "eae6c3f607ecec8")
SEEDS = {"tt": list(range(20261222001, 20261222061)),
         "cold": list(range(20261222101, 20261222161))}
# Section 1 table [M recomputed]: parity intercepts (uV), slopes uV/mV.
INTERCEPTS_UV = {"tt": (6.8, -10.7), "cold": (9.0, -14.8)}
SLOPE_UV_PER_MV = 666.6
GAIN_DB = 69.5  # [E] within measured ~69-70 dB class; A-term <0.4 uV/mV


def fixture_path() -> Path:
    env = os.environ.get("DXMAX_FIXTURE")
    if env:
        return Path(env)
    rel = HERE.parent / "continuous-reg-cold-exec" / "results.json"
    if rel.is_file():
        return rel
    return (Path.home() / "workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2"
            / "project/meter/recovery/mission/continuous-reg-cold-exec"
            / "results.json")


def verify_fixture(path: Path) -> dict:
    """Raises AssertionError on any identity drift (test 1)."""
    raw = path.read_bytes()  # missing fixture -> error, not skip
    digest = hashlib.sha256(raw).hexdigest()
    if digest != FIXTURE_SHA256:
        raise AssertionError(f"fixture sha256 {digest} != {FIXTURE_SHA256}")
    data = json.loads(raw)
    mc = data["phase4_mc"]
    for cond, seeds in SEEDS.items():
        rows = list(mc[cond].values())
        if len(rows) != 60:
            raise AssertionError(f"{cond}: n={len(rows)} != 60")
        if [r["seed_id"] for r in rows] != seeds:
            raise AssertionError(f"{cond}: seed range drift")
        for r in rows:
            if len(r["dx_err_uv"]) != 8 or "offset_mv" not in r \
                    or "dx_err_absmax_uv" not in r:
                raise AssertionError(f"{cond}: draw schema drift")
    return data


def rows_of(data, cond):
    return list(data["phase4_mc"][cond].values())


def ols(xs, ys):
    mx, my = statistics.mean(xs), statistics.mean(ys)
    slope = (sum((x - mx) * (y - my) for x, y in zip(xs, ys))
             / sum((x - mx) ** 2 for x in xs))
    intercept = my - slope * mx
    resid_max = max(abs(y - (slope * x + intercept))
                    for x, y in zip(xs, ys))
    return slope, intercept, resid_max


def predict_dxmax_uv(offset_mv, cond, k_uv_per_mv=None):
    """Evaluator prediction, or a naive-K prediction if k is forced."""
    c0, c1 = INTERCEPTS_UV[cond]
    if k_uv_per_mv is None:
        return dxmax_sc_offset(
            vos_sys=volt(0.0), vos_rand=volt_from_mv(offset_mv),
            gain_db=db(GAIN_DB), r=dimensionless(0.5),
            c0=volt_from_uv(c0), c1=volt_from_uv(c1)).dxmax_uv
    return max(abs(k_uv_per_mv * offset_mv + c0),
               abs(-k_uv_per_mv * offset_mv + c1))


class TestDxmaxScOffset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = verify_fixture(fixture_path())

    # 1 -----------------------------------------------------------------
    def test_fixture_identity(self):
        self.assertEqual(
            hashlib.sha256(fixture_path().read_bytes()).hexdigest(),
            FIXTURE_SHA256)
        for cond in ("tt", "cold"):
            rows = rows_of(self.data, cond)
            self.assertEqual(len(rows), 60)
            self.assertEqual([r["seed_id"] for r in rows], SEEDS[cond])
        # A mutated fixture must fail identity, not silently pass.
        with tempfile.TemporaryDirectory() as td:
            mutated = Path(td) / "results.json"
            raw = bytearray(fixture_path().read_bytes())
            raw[len(raw) // 2] ^= 0x01
            mutated.write_bytes(bytes(raw))
            with self.assertRaises(AssertionError):
                verify_fixture(mutated)

    # 2 -----------------------------------------------------------------
    def test_signed_slope(self):
        for cond in ("tt", "cold"):
            rows = rows_of(self.data, cond)
            xs = [r["offset_mv"] for r in rows]
            for parity in (0, 1):
                ys = [r["dx_err_uv"][parity] for r in rows]
                slope, intercept, resid_max = ols(xs, ys)
                sign = 1 if parity == 0 else -1
                self.assertAlmostEqual(slope, sign * SLOPE_UV_PER_MV,
                                       delta=3.0,
                                       msg=f"{cond} parity{parity} slope")
                self.assertAlmostEqual(intercept,
                                       INTERCEPTS_UV[cond][parity],
                                       delta=2.0,
                                       msg=f"{cond} parity{parity} intercept")
                self.assertLessEqual(resid_max, 1.5,
                                     f"{cond} parity{parity} residual")
                # Naive forms fail this same slope gate by construction:
                for naive_k in (0.5 * 1000, 1.5 * 1000):  # K=r, K=1+r
                    self.assertGreater(
                        abs(sign * naive_k - slope), 3.0,
                        f"naive K={naive_k} uV/mV must fail slope gate")

    # 3 -----------------------------------------------------------------
    def test_dxmax_prediction(self):
        for cond in ("tt", "cold"):
            rows = rows_of(self.data, cond)
            errs = [abs(predict_dxmax_uv(r["offset_mv"], cond)
                        - r["dx_err_absmax_uv"]) for r in rows]
            self.assertLessEqual(max(errs), 25.0, f"{cond} max err")
            self.assertLessEqual(statistics.mean(errs), 15.0,
                                 f"{cond} mean err")
            # Naive K=r and K=1+r fail the same thresholds decisively.
            for naive_k in (500.0, 1500.0):
                nerrs = [abs(predict_dxmax_uv(r["offset_mv"], cond,
                                              k_uv_per_mv=naive_k)
                             - r["dx_err_absmax_uv"]) for r in rows]
                self.assertGreater(max(nerrs), 25.0,
                                   f"{cond} naive K={naive_k} max must fail")
                self.assertGreater(statistics.mean(nerrs), 15.0,
                                   f"{cond} naive K={naive_k} mean must fail")

    # 4 -----------------------------------------------------------------
    def test_separation(self):
        c0, c1 = INTERCEPTS_UV["cold"]
        res = dxmax_sc_offset(
            vos_sys=volt_from_mv(-0.662), vos_rand=volt(0.0),
            gain_db=db(GAIN_DB), r=dimensionless(0.5),
            c0=volt_from_uv(c0), c1=volt_from_uv(c1))
        # Deterministic cold anchor [M]: 432.5 uV.
        self.assertAlmostEqual(res.dxmax_uv, 432.5, delta=25.0)
        # Components returned separately and compose as stated.
        for j in (0, 1):
            composed = (res.systematic_term_uv[j] + res.random_term_uv[j]
                        + res.dynamic_term_uv[j]) if j == 0 else \
                       (res.systematic_term_uv[j] + res.random_term_uv[j]
                        + res.dynamic_term_uv[j])
            self.assertAlmostEqual(composed, res.dx_signed_uv[j],
                                   delta=1e-9)
        self.assertAlmostEqual(res.random_term_uv[0], 0.0, delta=1e-12)
        self.assertAlmostEqual(abs(res.systematic_term_uv[0]),
                               res.k_uv_per_mv * 0.662, delta=1e-9)
        self.assertEqual(res.dynamic_term_uv, (c0, c1))
        self.assertAlmostEqual(res.vos_total_mv, -0.662, delta=1e-12)
        # Systematic vs random are not collapsed: swapping the split at
        # fixed total changes the separated terms, not the composed value.
        res2 = dxmax_sc_offset(
            vos_sys=volt(0.0), vos_rand=volt_from_mv(-0.662),
            gain_db=db(GAIN_DB), r=dimensionless(0.5),
            c0=volt_from_uv(c0), c1=volt_from_uv(c1))
        self.assertAlmostEqual(res2.dxmax_uv, res.dxmax_uv, delta=1e-9)
        self.assertNotAlmostEqual(res2.systematic_term_uv[0],
                                  res.systematic_term_uv[0], delta=1.0)

    # 5 -----------------------------------------------------------------
    def test_reachability_gate(self):
        # Historical gate [M inputs]: 500 uV vs ~2360 uV required.
        hist = check_reachability(
            budget_uv=500.0, k_uv_per_mv=SLOPE_UV_PER_MV,
            vos_sys_mv=-0.662, sigma_rand_mv=0.954,
            k_sigma=3.0, dyn_uv=15.0)
        self.assertEqual(hist.verdict, "UNREACHABLE")
        self.assertAlmostEqual(hist.required_uv, 2360.0, delta=25.0)
        self.assertLess(hist.headroom_uv, 0.0)
        # Random term alone (1 sigma) already exceeds the whole budget.
        self.assertGreater(SLOPE_UV_PER_MV * 0.954, 500.0)
        # A synthetic reachable gate passes the same checker.
        ok = check_reachability(
            budget_uv=500.0, k_uv_per_mv=SLOPE_UV_PER_MV,
            vos_sys_mv=-0.05, sigma_rand_mv=0.10,
            k_sigma=3.0, dyn_uv=15.0)
        self.assertEqual(ok.verdict, "REACHABLE")
        self.assertGreaterEqual(ok.headroom_uv, 0.0)
        self.assertAlmostEqual(
            ok.required_uv,
            ok.systematic_uv + ok.random_uv + ok.dynamic_uv, delta=1e-9)

    # 6 -----------------------------------------------------------------
    def test_fences_abstain(self):
        good = dict(vos_sys=volt_from_mv(-0.662), vos_rand=volt(0.0),
                    gain_db=db(GAIN_DB), r=dimensionless(0.5),
                    c0=volt_from_uv(9.0), c1=volt_from_uv(-14.8))
        cases = [
            ("OUT_OF_FENCE", dict(good, r=dimensionless(1.0))),
            ("OUT_OF_FENCE", dict(good, gain_db=db(40.0))),
            ("OUT_OF_FENCE", dict(good, gain_db=db(90.0))),
            ("OUT_OF_FENCE", dict(good, vos_rand=volt_from_mv(5.0))),
            ("OUT_OF_FENCE", dict(good, c0=volt_from_uv(200.0))),
            # mV-as-volts: unit-tagged mV, bare float, and 0.662 "volts"
            ("DIMENSION", dict(good, vos_sys=Q(-0.662, "mV"))),
            ("DIMENSION", dict(good, vos_sys=-0.662)),
            ("OUT_OF_FENCE", dict(good, vos_sys=volt(-0.662))),
            # bare linear gain instead of explicit dB
            ("DIMENSION", dict(good, gain_db=dimensionless(3000.0))),
            ("MISSING", {k: v for k, v in good.items() if k != "c1"}),
            ("REGIME", dict(good, chopping=True)),
            ("REGIME", dict(good, regime="auto_zero")),
            ("REGIME", dict(good, multibit_dac=True)),
            ("REGIME", dict(good, extraction="offset_removed")),
        ]
        # NaN/inf abstain at quantity construction (house style).
        for bad in (math.nan, math.inf, -math.inf):
            with self.assertRaises(Abstain) as ctx:
                Q(bad, "V")
            self.assertEqual(ctx.exception.code, "NONFINITE")
        for code, kw in cases:
            with self.assertRaises(Abstain, msg=f"{code} {kw}") as ctx:
                dxmax_sc_offset(**kw)  # abstains: no numeric dxmax returned
            self.assertEqual(ctx.exception.code, code, msg=str(kw))

    # 7 -----------------------------------------------------------------
    def test_no_registration_claim(self):
        res = dxmax_sc_offset(
            vos_sys=volt(0.0), vos_rand=volt_from_mv(0.1),
            gain_db=db(GAIN_DB), r=dimensionless(0.5),
            c0=volt_from_uv(6.8), c1=volt_from_uv(-10.7))
        self.assertEqual(res.label, "UNREGISTERED")
        self.assertEqual(res.fixture, "REG-C05-MC120")
        # Importing/evaluating must not mutate any registry file.
        candidates = [
            HERE.parents[1] / "prototypes/rd010/registry.py",  # AEIC mirror
            Path.home() / "workspace/analog-ai-research"
            / "ai-analog-engineer-research/prototypes/rd010/registry.py",
        ]
        registry_files = [p for p in candidates if p.is_file()]
        self.assertTrue(registry_files,
                        "no registry file found to guard - fail, not skip")

        def hashes():
            return {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in registry_files}
        before = hashes()
        proc = subprocess.run(
            [sys.executable, "-c",
             "import dxmax_sc_offset as m;"
             "m.dxmax_sc_offset(vos_sys=m.volt(0.0),"
             " vos_rand=m.volt_from_mv(0.1), gain_db=m.db(69.5),"
             " r=m.dimensionless(0.5), c0=m.volt_from_uv(6.8),"
             " c1=m.volt_from_uv(-10.7))"],
            cwd=str(HERE), capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(hashes(), before)

    # 8 -----------------------------------------------------------------
    def test_statistics_honesty(self):
        tt_offsets = [r["offset_mv"] for r in rows_of(self.data, "tt")]
        rep = sigma_report(tt_offsets, gate=0.70)
        self.assertEqual(rep["n"], 60)
        self.assertAlmostEqual(rep["sigma_sample_ddof1"], 0.720, delta=0.005)
        self.assertLess(rep["sigma_population_ddof0"],
                        rep["sigma_sample_ddof1"])
        self.assertIn("ddof=1", rep["sigma_basis"])
        lo, hi = rep["sigma_ci"]  # [D] 95% CI [0.610, 0.878] mV
        self.assertAlmostEqual(lo, 0.610, delta=0.01)
        self.assertAlmostEqual(hi, 0.878, delta=0.01)
        # Gate verdict emitted only alongside n + CI, FAIL as written.
        self.assertEqual(rep["gate_verdict_sample_sigma"], "FAIL")
        self.assertIn("n=60", rep["gate_note"])
        cold = sigma_report(
            [r["offset_mv"] for r in rows_of(self.data, "cold")])
        self.assertAlmostEqual(cold["sigma_sample_ddof1"], 0.954,
                               delta=0.005)
        self.assertAlmostEqual(cold["sigma_ci"][0], 0.809, delta=0.01)
        self.assertAlmostEqual(cold["sigma_ci"][1], 1.164, delta=0.01)


if __name__ == "__main__":
    unittest.main()
