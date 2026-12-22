import json, pathlib, unittest
HERE = pathlib.Path(__file__).parent
R = json.loads((HERE/"results.json").read_text())
class T(unittest.TestCase):
    def test_offline_no_claims(self):
        self.assertTrue(R["offline_only"]); self.assertFalse(R["fit_claim"])
        self.assertFalse(R["adoption_claim"]); self.assertFalse(R["freeze_signed"])
        self.assertEqual(sum(R["live_spend"].values()), 0)
    def test_item5_cut(self):
        a=R["item5_afe"]; self.assertEqual(a["cut_needed_gross_kum2"],66.89)
        self.assertEqual(a["cut_needed_usable_kum2"],99.89)
        self.assertFalse(a["strip"]["geometry_clean"])
    def test_item5_expanded_vs_stacked(self):
        a=R["item5_afe"]
        self.assertEqual(a["expanded"]["displaced_kum2"],108.9)
        self.assertEqual(a["stacked"]["extra_vs_expanded_kum2"],36.3)
        self.assertEqual(a["expanded"]["pct_die_3p3x3p3"],1.0)
    def test_item5_d1d2_cannot_close(self):
        d=R["item5_afe"]["d1d2"]; self.assertEqual(d["relief_total_max_kum2"],8.025)
        self.assertLess(d["relief_total_max_kum2"],45.06); self.assertFalse(d["closes_gap_alone"])
    def test_item5_bias_row(self):
        b=R["item5_afe"]["bias_row_reg"]
        self.assertEqual(b["layout_at_mult_kum2"]["2.5"],23.57)
        self.assertEqual(b["deficit_at_mult_kum2"]["4.0"],26.72)
    def test_item5_bandgap_upside(self):
        self.assertEqual(R["item5_afe"]["bandgap"]["upside_extra_height_at_1650_um"],39.4)
    def test_item6_reserve(self):
        s=R["item6_sec_dft_por"]; self.assertEqual(s["fw_bytes"]+s["reserve_bytes"],s["imem_bytes"])
        self.assertEqual(s["command_paths"],17); self.assertIsNone(s["por"]["thresholds"])
        self.assertIsNone(s["dft"]["pad_budget"])
    def test_item6_dft_por_numbers(self):
        s=R["item6_sec_dft_por"]; self.assertEqual(s["dft"]["pins_by_chains"]["8"],18)
        self.assertEqual(s["por"]["save_write_ratio"],800.0)
    def test_item7_kickback_table(self):
        k=R["item7_aeic"]["kickback"]; self.assertEqual(k["qmax_fC"],0.1)
        self.assertEqual(k["qmax_table_fC"]["50uV_0.9pF"],0.045)
        self.assertEqual(k["qmax_table_fC"]["200uV_1.1pF"],0.22); self.assertIsNone(k["measured_q"])
    def test_item7_q8(self):
        self.assertEqual(R["item7_aeic"]["q8_kmax"]["slow_125C"],1.319)
        self.assertEqual(R["item7_aeic"]["combined_example_uV"]["sum"],60)
    def test_item8_push_default(self):
        p=R["item8_push"]; self.assertEqual(p["default"],"NO PUSH")
        self.assertIn("FOUNDRY_DRAFT_PRIVATE.md",p["exclude_always"])
        self.assertEqual(p["prior_separate_push_M"]["files_each_verified"],161)
    def test_caps_present(self):
        self.assertEqual(R["item5_afe"]["pilot_cap_proposed_P"]["slices"],1)
        self.assertEqual(R["item6_sec_dft_por"]["host_build_cap_proposed_P"]["builds_max"],1)
        self.assertEqual(R["item7_aeic"]["adoption_cap_proposed_P"]["registry_mutation_now"],0)
if __name__=="__main__": unittest.main()
