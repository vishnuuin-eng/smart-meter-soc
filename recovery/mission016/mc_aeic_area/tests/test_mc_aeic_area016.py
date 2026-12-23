#!/usr/bin/env python3
"""MISSION016 mc_aeic_area tests (stdlib unittest, 0 sims).
Run: python3 tests/test_mc_aeic_area016.py"""
import json, subprocess, sys, unittest
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "code"))
from area_mc016 import (GATE_DELTA_PER_OTA, area_ledger, deck_list,
                        mc_gate, precondition, protocol,
                        resistor_delta_um2, CORNERS)
from r10_gate import check_r10
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("run_all016", HERE / "code/run_all.py")
_run = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_run)


class TestArea(unittest.TestCase):
    def test_gate_delta(self):
        self.assertEqual(GATE_DELTA_PER_OTA, 1084.8)  # 960+120+4.8
        a = area_ledger()
        self.assertEqual(a["gate_delta_frac_of_ledger_OTA_gate"], 0.2881)
        self.assertEqual(a["layout_delta_per_OTA_um2"]["nominal"], 3525.6)

    def test_scenarios(self):
        s = area_ledger()["scenarios_excl_resistor_sequencer"]
        x3 = s["x3_Int1_only_primary"]["nominal"]
        self.assertEqual(x3["total_delta_kum2_incl_routing25"], 13.221)
        self.assertEqual(x3["optionC_usable_margin_kum2"], -5.357)
        self.assertEqual(x3["optionC_reserve90_margin_kum2"], -17.732)
        self.assertEqual(x3["gap_vs_keepout330_kum2"], 80.107)
        x6 = s["x6_all_OTA_upper_bound"]["nominal"]
        self.assertEqual(x6["total_delta_kum2_incl_routing25"], 26.442)
        self.assertEqual(x6["optionC_usable_margin_kum2"], -18.578)
        # even low multiplier x3 kills OptionC usable; gate-only x6 too
        self.assertLess(s["x3_Int1_only_primary"]["low"]
                        ["optionC_usable_margin_kum2"], 0)
        self.assertLess(s["x6_all_OTA_upper_bound"]["gate_only_floor"]
                        ["optionC_usable_margin_kum2"], 0)
        self.assertGreater(s["x3_Int1_only_primary"]["gate_only_floor"]
                           ["optionC_usable_margin_kum2"], 0)

    def test_multiplier_ceiling(self):
        c = area_ledger()["multiplier_ceiling_preserving_optionC_usable"]
        self.assertAlmostEqual(c["x3"], 1.933, places=3)
        self.assertAlmostEqual(c["x6"], 0.967, places=3)  # <1: impossible

    def test_resistor(self):
        self.assertEqual(resistor_delta_um2(1000, 2.0), 192.0)
        self.assertAlmostEqual(resistor_delta_um2(350, 4.0), 2194.3,
                               places=1)
        self.assertEqual(resistor_delta_um2(3000, 1.0), 16.0)
        a = area_ledger()["headline_nominal_incl_resistor_sequencer"]
        self.assertEqual(a["x3_total_delta_kum2"], 14.316)
        self.assertEqual(a["x6_total_delta_kum2"], 28.257)


class TestMCPrep(unittest.TestCase):
    def test_d_precondition_met_but_mc_blocked(self):
        g = mc_gate()
        self.assertTrue(g["d_precondition_met"])       # worst 295.05<=350
        self.assertFalse(g["mc_allowed"])              # excursion unknown
        self.assertEqual(len(g["blockers"]), 2)
        self.assertTrue(mc_gate(excursion_dispositioned=True,
                                candidate_frozen=True)["mc_allowed"])

    def test_sigma_budgets(self):
        _, d = precondition({k: v[4] for k, v in CORNERS.items()})
        self.assertEqual(d["ff125"]["sigma_budget_uV_if_mean_eq_nominal"],
                         68.32)
        self.assertEqual(d["ffm40"]["sigma_budget_uV_if_mean_eq_nominal"],
                         69.59)
        self.assertEqual(d["ssm40"]["sigma_budget_uV_if_mean_eq_nominal"],
                         136.1)
        self.assertFalse(d["ff125"]["advisory_absD_le_200"])
        self.assertTrue(d["ssm40"]["advisory_absD_le_200"])

    def test_deck_list_exact(self):
        dl = deck_list()
        self.assertEqual(len(dl), 60)
        self.assertEqual(dl[0]["draw_id"], "MC016-FFM40-000")
        self.assertEqual(dl[29]["draw_id"], "MC016-FFM40-029")
        self.assertEqual(dl[30]["draw_id"], "MC016-SSM40-000")
        self.assertEqual(dl[59]["draw_id"], "MC016-SSM40-029")
        self.assertIn("r45w3pcas_broff300", dl[0]["base_deck"])
        self.assertEqual(len({d["deck_file"] for d in dl}), 60)

    def test_base_audit_and_runner_refusal(self):
        audit = protocol()["base_deck_audit"]
        for corner, a in audit.items():
            self.assertTrue(a["exists"], corner)
            self.assertEqual(a["sw_stat_lines"], [], corner)
            self.assertEqual(len(a["sha256"]), 64, corner)
        r = subprocess.run([sys.executable,
                            str(HERE / "code" / "area_mc016.py"),
                            "--run-mc"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn("REFUSING MC", r.stdout)


class TestR10(unittest.TestCase):
    def test_seeded(self):
        cases = _run.r10_cases()
        self.assertEqual(len(cases), 13)
        self.assertTrue(all(c["ok"] for c in cases),
                        [c for c in cases if not c["ok"]])

    def test_015_defect_reasons(self):
        v = check_r10(_run.claim("x", "candidate_qualified",
                                 area=_run.AREA_015))
        self.assertEqual(v.status, "DEFECT")
        self.assertEqual(len(v.defects), 3)  # excursion+timing+area

    def test_boundary_excursion_eq_supply_rating_unknown_abstains(self):
        c = _run.claim("b", "candidate_qualified",
                       exc={"max_terminal_V": 3.3,
                            "nominal_supply_V": 3.3, "rating_V": None,
                            "rating_dispositioned": False},
                       tim=dict(_run.CAND_TIM, jitter_evidence=True,
                                skew_evidence=True, mc_n=30))
        self.assertEqual(check_r10(c).status, "ABSTAIN")

    def test_generated_json_consistent(self):
        _run.main()
        res = json.loads((HERE / "results.json").read_text())
        self.assertEqual(res["r10_seeded_pass"], "13/13")
        self.assertEqual(res["sims_run"], 0)
        kb = json.loads((HERE / "knowledge_entry.json").read_text())
        self.assertEqual(kb["entries"][0]["id"], "KB-CHOP-007")


if __name__ == "__main__":
    unittest.main(verbosity=2)
