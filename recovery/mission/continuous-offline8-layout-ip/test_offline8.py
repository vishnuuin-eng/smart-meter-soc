import copy, math
import gap_model as G, cc_validator as C, phi_clock_contract as P
def test_totals_reconcile_R0():
    t=G.totals(); assert abs(t["total"]-396.89)<0.01 and abs(t["gap_keepout"]-66.89)<0.01
    assert t["fit_claimed"] is False
def test_attribution_sums_to_gap():
    a=G.attribution(); s=sum(r["proportional_cut_kum2"] for r in a["rows"])
    assert abs(s-G.totals()["gap_keepout"])<0.01
def test_top3_dominate():
    rows=[r for r in G.attribution()["rows"] if "routing" not in r["block"]][:3]
    assert {r["block"] for r in rows}=={"bandgap+reference","OTA x6 (mult. 3.25 nom)","Int1 cap array x3"}
    assert sum(r["proportional_cut_kum2"] for r in rows)>0.54*66.89
def test_small_blocks_cannot_close_alone():
    for r in G.attribution()["rows"]:
        if r["nominal"]<53.5 and "routing" not in r["block"]:
            assert not r["single_block_possible"] and r["single_block_closure_pct_of_block"]>100
def test_uncertainty_ota_dominates_and_bandgap_flagged():
    u=G.uncertainty(); assert u["variance_share_pct_S"]["OTA x6 (mult. 3.25 nom)"]>45
    assert any("bandgap" in z and "not zero" in z for z in u["zero_width_rows"])
def test_synthetic_no_fit_and_bandgap_sensitivity():
    a=G.synthetic_landing(0,n=20000); b=G.synthetic_landing(25,n=20000)
    assert a["p_le_keepout_S"]<0.01 and b["p_le_keepout_S"]>=a["p_le_keepout_S"]
    assert a["fit_claimed"] is False
def test_L8_noise_costs():
    c=G.new_levers()["L8_Int1_cap_scale_schematic_change"]["cases"]["s=0.75"]
    assert abs(c["ktc_noise_voltage_x"]-1.155)<0.001 and c["charge_injection_err_x"]==1.333
    assert c["saving_bracket_kum2"][0]<c["saving_bracket_kum2"][1]
def test_L10_is_transfer_arithmetic():
    l=G.new_levers()["L10_frame_transfer_not_saving"]
    assert l["decap_24_north"]["keepout_relief_kum2"]==30.0
def test_ranking_sorted_and_gated():
    r=G.lever_ranking(); idx=[x["index_mid_per_cost_S"] for x in r]
    assert idx==sorted(idx,reverse=True) and all(x["bookable_if"] for x in r)
def _status(rows,rule): return next(r["status"] for r in rows if r["rule"]==rule)
def test_cc_good_example_passes():
    rows=C.check_cc(C.good_example(),["A","B"],max_centroid_offset=1e-9,
                    max_m2_mismatch=1e-9,expected_counts={"A":8,"B":8})
    assert all(r["status"]=="PASS" for r in rows),rows
def test_cc_abstains_without_thresholds():
    rows=C.check_cc(C.good_example(),["A","B"])
    assert _status(rows,"CC-01")=="ABSTAIN" and _status(rows,"CC-02")=="ABSTAIN"
def test_cc_mutation_centroid_swap_fails():
    u=C.good_example()
    for x in u:
        if not x["dummy"] and x["x"]==1 and x["y"]==1: x["group"]="B"
    rows=C.check_cc(u,["A","B"],max_centroid_offset=0.01,max_m2_mismatch=0.01)
    assert _status(rows,"CC-01")=="FAIL"
def test_cc_mutation_finger_width_fails():
    u=C.good_example(); u[0]["finger_um"]=11.0
    assert _status(C.check_cc(u,["A","B"]),"CC-04[A]")=="FAIL"
def test_cc_mutation_orientation_and_dummy_tie_fail():
    u=C.good_example(); u[0]["orientation"]="S"
    assert _status(C.check_cc(u,["A","B"]),"CC-03[A]")=="FAIL"
    u=C.good_example()
    for x in u:
        if x["dummy"]: x["tie"]="VDD"; break
    assert _status(C.check_cc(u,["A","B"]),"CC-07")=="FAIL"
def test_cc_mutation_dummy_hole_fails():
    u=[x for x in C.good_example() if not (x["dummy"] and x["x"]==0 and x["y"]==0)]
    # removing a corner shrinks bbox; instead move it inside
    u=C.good_example()
    for x in u:
        if x["dummy"] and x["x"]==0 and x["y"]==3: x["x"],x["y"]=3,0
    assert _status(C.check_cc(u,["A","B"]),"CC-06")=="FAIL"
def test_cc08_crossing():
    assert C.check_forbidden_crossing([((0,0),(2,2))],[((0,2),(2,0))])["status"]=="FAIL"
    assert C.check_forbidden_crossing([((0,0),(2,0))],[((0,1),(2,1))])["status"]=="PASS"
def test_phi_abstentions():
    assert P.dead_time_budget()["status"]=="ABSTAIN"
    assert P.driver_power_w()["status"]=="ABSTAIN"
    assert P.jitter_aperture_uv()["status"]=="ABSTAIN"
    assert P.CONTRACT["registered"] is False
def test_phi_dead_time_and_window():
    assert P.dead_time_budget(10,20,10)["slack_ns"]==36.0
    assert P.dead_time_budget(40,30,10)["status"]=="FAIL"
    assert P.settling_window_ns(0)["window_ns"]==458.0
def test_phi_equations():
    assert abs(P.driver_power_w(1e-12,3.3,1e6)["p_w"]-1.089e-5)<1e-12
    assert abs(P.rise_time_ns(1000,1e-12)["t_r_ns"]-2.1972)<0.001
    assert P.channel_skew_phase_deg(1e-9,50)["deg"]==0.000018
if __name__=="__main__":
    fns=[v for k,v in sorted(globals().items()) if k.startswith("test_")]
    for f in fns: f(); print("PASS",f.__name__)
    print(f"{len(fns)}/{len(fns)} pass")
