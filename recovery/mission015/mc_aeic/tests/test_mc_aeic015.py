#!/usr/bin/env python3
"""MISSION015 mc_aeic tests: precondition gate logic (incl boundary,
missing, cross-check vs 014), exact deck list, deck audit/transform,
stats-plan factors, R9 seeded defects + negative controls.
Run: python3 tests/test_mc_aeic015.py (stdlib unittest, 0 sims)."""
import json, subprocess, sys, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "code"))
sys.path.insert(0, str(HERE.parents[1] / "mission014" / "mc_aeic" / "code"))
from mc_gate015 import (CORNERS, M014_CHOP, audit_deck, deck_list,
                        make_mc_deck, precondition, protocol, stats_plan)
from mc_stats import precondition as precondition_014, summarize
from r9_gate import check_r9, required_bits
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("run_all015", HERE / "code" / "run_all.py")
_run_all015 = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_run_all015)
r9_cases, CHOP_REQ, PGA_CORNERS = (_run_all015.r9_cases, _run_all015.CHOP_REQ,
                                   _run_all015.PGA_CORNERS)

NOMINAL = {k: v[4] for k, v in CORNERS.items()}

class TestPrecondition(unittest.TestCase):
    def test_current_blocked_by_ffm40_only(self):
        allowed, d = precondition(NOMINAL)
        self.assertFalse(allowed)
        fails = [k for k, v in d.items() if not v["precondition_pass"]]
        self.assertEqual(fails, ["ffm40"])
        self.assertEqual(d["ffm40"]["margin_to_precond_limit_uV"], -443.24)
        self.assertEqual(d["ffm40"]["margin_to_gate_uV"], -293.24)
    def test_boundary_inclusive(self):
        base = dict(NOMINAL, ffm40=350.0)
        self.assertTrue(precondition(base)[0])
        self.assertTrue(precondition(dict(base, ffm40=-350.0))[0])
        self.assertFalse(precondition(dict(base, ffm40=350.01))[0])
        self.assertFalse(precondition(dict(base, ffm40=-350.01))[0])
    def test_missing_corner_fails(self):
        self.assertFalse(precondition(dict(NOMINAL, ffm40=None))[0])
        self.assertFalse(precondition(dict(NOMINAL, ss125=None,
                                           ffm40=100.0))[0])
    def test_agrees_with_014_gate(self):
        for nom in (NOMINAL,
                    {"tt27": 319.31, "ff125": 349.88, "ffm40": 1444.94,
                     "ssm40": 3050.40, "ss125": None},
                    dict(NOMINAL, ffm40=300.0),
                    dict(NOMINAL, ffm40=350.0)):
            self.assertEqual(precondition(nom)[0],
                             precondition_014(nom)[0], nom)
    def test_sigma_budgets(self):
        _, d = precondition(NOMINAL)
        self.assertEqual(d["ff125"]["sigma_budget_uV_if_mean_eq_nominal"],
                         78.33)
        self.assertEqual(d["ssm40"]["sigma_budget_uV_if_mean_eq_nominal"],
                         86.29)
        self.assertLess(d["ffm40"]["sigma_budget_uV_if_mean_eq_nominal"], 0)
    def test_runner_refuses(self):
        r = subprocess.run([sys.executable,
                            str(HERE / "code" / "mc_gate015.py"),
                            "--run-mc"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("REFUSING MC", r.stdout)

class TestDeckList(unittest.TestCase):
    def test_exact_list(self):
        dl = deck_list()
        self.assertEqual(len(dl), 60)
        self.assertEqual([d["seq"] for d in dl], list(range(1, 61)))
        self.assertEqual(dl[0]["draw_id"], "MC015-FFM40-000")
        self.assertEqual(dl[29]["draw_id"], "MC015-FFM40-029")
        self.assertEqual(dl[30]["draw_id"], "MC015-SSM40-000")
        self.assertEqual(dl[59]["draw_id"], "MC015-SSM40-029")
        self.assertEqual(len({d["draw_id"] for d in dl}), 60)
        self.assertEqual(len({d["deck_file"] for d in dl}), 60)
        self.assertTrue(all(d["stage"] == 1 for d in dl[:30]))
        self.assertTrue(all(d["stage"] == 2 for d in dl[30:]))
    def test_base_deck_audits(self):
        for corner, v in CORNERS.items():
            a = audit_deck((M014_CHOP / "decks" / v[0]).read_text())
            self.assertTrue(a["par_eq_m_ok"], corner)
            self.assertEqual(a["sw_stat_lines"], [], corner)  # mismatch OFF
            self.assertEqual(a["lib_corner"], v[1], corner)
            self.assertEqual(a["temp_C"], float(v[2]), corner)
            self.assertEqual(len(a["ideal_switches"]), 7, corner)
    def test_transform_on_ffm40_base(self):
        base = (M014_CHOP / "decks" / CORNERS["ffm40"][0]).read_text()
        t = make_mc_deck(base, "mc015_ffm40_draw000", "MC015-FFM40-000",
                         "/tmp/mc015_ffm40_draw000.raw")
        a = audit_deck(t)
        self.assertEqual(a["sw_stat_lines"],
                         ["sw_stat_mismatch=1", "sw_stat_global=0"])
        self.assertIn("draw_id=MC015-FFM40-000", t)
        self.assertTrue(a["par_eq_m_ok"])
    def test_protocol_gated_off(self):
        p = protocol()
        self.assertFalse(p["precondition"]["allowed"])
        self.assertFalse(p["mc_run"])
        self.assertEqual(p["decks_run_this_workstream"], 0)

class TestStatsPlan(unittest.TestCase):
    def test_factors_present(self):
        s = stats_plan()
        self.assertIn("0.796", s["n30_factors"]["sigma_ci95"])
        self.assertIn("1.344", s["n30_factors"]["sigma_ci95"])
        self.assertIn("0.373", s["n30_factors"]["mean_ci95_halfwidth"])
        self.assertIn("max|D|", " ".join(s["acceptance_all_must_hold"]))
        self.assertIn("|mean| + 3*sigma",
                      " ".join(s["acceptance_all_must_hold"]))
    def test_014_stats_still_reject_small_n_and_sigma_fail(self):
        self.assertEqual(summarize([218.64, -69.13],
                                   nominal_uV=319.31)["verdict"],
                         "NOT_QUALIFIED")
        # all inside gate but |mean|+3sigma fails (014 seed7 class)
        x = [250.0 + (100 if i % 2 else -100) for i in range(30)]
        self.assertEqual(summarize(x, nominal_uV=250)["verdict"],
                         "NOT_QUALIFIED")

class TestR9(unittest.TestCase):
    def test_seeded_all_match(self):
        cases = r9_cases()
        self.assertEqual(len(cases), 12)
        for c in cases:
            self.assertTrue(c["match"], c)
    def test_shrink_defects_named(self):
        v = check_r9({"claim": "x", "claim_type": "candidate_qualified",
                      "corners": CHOP_REQ,
                      "compensation": {"kind": "fixed_rail"}})
        self.assertEqual(v.status, "DEFECT")
        txt = " ".join(v.defects)
        self.assertIn("sign-flipping", txt)
        self.assertIn("starvation", txt)
        self.assertTrue(v.quantities["sign_flip"])
        self.assertEqual(v.quantities["fold_starved_corners"],
                         ["ss125", "ssm40"])
    def test_pga_unipolar_defect(self):
        v = check_r9({"claim": "x", "claim_type": "trim_qualified",
                      "corners": PGA_CORNERS,
                      "compensation": {"kind": "unipolar_trim",
                                       "range_min": 0, "range_max": 5.11}})
        self.assertEqual(v.status, "DEFECT")
        self.assertEqual(v.quantities["required_span"], [-1.27, 5.11])
    def test_negative_controls_pass(self):
        for ct in ("fail_retained", "screen_only", "direction_only"):
            v = check_r9({"claim": "x", "claim_type": ct,
                          "corners": CHOP_REQ,
                          "compensation": {"kind": "fixed_rail"}})
            self.assertEqual(v.status, "PASS", ct)
    def test_range_boundary(self):
        # span 6.38, 20% = 1.276: need [-2.546, 6.386]
        ok = {"kind": "bipolar_tracking_trim", "range_min": -2.55,
              "range_max": 6.39, "measured_corners": list(PGA_CORNERS)}
        v = check_r9({"claim": "x", "claim_type": "trim_qualified",
                      "corners": PGA_CORNERS, "compensation": ok})
        self.assertEqual(v.status, "PASS", v.defects)
        bad = dict(ok, range_max=6.38)
        v2 = check_r9({"claim": "x", "claim_type": "trim_qualified",
                       "corners": PGA_CORNERS, "compensation": bad})
        self.assertEqual(v2.status, "DEFECT")
    def test_fold_boundary(self):
        corners = {"ssm40": {"temp_C": -40, "D_uV": 100, "gate_uV": 500,
                             "fold_node_V": 0.30, "required_comp": 100},
                   "tt27": {"temp_C": 27, "D_uV": -50, "gate_uV": 500,
                            "fold_node_V": 0.40, "required_comp": -50}}
        v = check_r9({"claim": "x", "claim_type": "candidate_qualified",
                      "corners": corners,
                      "compensation": {"kind": "tracking_rail",
                                       "range_min": -200, "range_max": 200,
                                       "measured_corners": list(corners)}})
        self.assertEqual(v.status, "PASS", v.defects)
    def test_required_bits(self):
        self.assertEqual(required_bits(6.38, 0.0196), 9)   # 014: 9b @1.0
        self.assertEqual(required_bits(6.38, 0.0978), 7)   # 014: 7b @5.0
    def test_abstains(self):
        self.assertEqual(check_r9({"claim": "x"}).status, "ABSTAIN")
        self.assertEqual(check_r9(
            {"claim": "x", "claim_type": "trim_qualified",
             "corners": PGA_CORNERS,
             "compensation": {"kind": "magic"}}).status, "ABSTAIN")

if __name__ == "__main__":
    unittest.main(verbosity=2)
