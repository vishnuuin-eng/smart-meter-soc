#!/usr/bin/env python3
"""Plain-python tests (pytest not assumed). Run: python3 test_shelf_model.py"""
import copy, math
import shelf_model as s

def approx(a, b, tol=0.15): assert abs(a - b) <= tol, (a, b)

def test_r0_reconciles_offline2_4():
    approx(s.R0, 396.89); approx(s.R0 - s.KEEPOUT, 66.89)
    approx(s.R0 - s.RESERVE, 99.89)
    approx(sum(a * c for _, a, c, _ in s.BLOCKS), s.SUBTOTAL, 0.02)

def test_trade_width_height_offline2_o7():
    t = s.trade(s.R0)
    approx(t["width_route"]["delta_width_um"], 554.9)
    approx(t["height_route"]["delta_usable_height_um"], 60.5)
    approx(t["height_route_gross_saving_kum2"], 11.1)
    assert t["fit_claim"] is False

def test_marginal_rates_reciprocal_class():
    t = s.trade(s.R0)
    approx(t["marginal_um_width_per_um_height"], -12.25, 0.01)
    # product of the two marginals = (A/(Hu*W))^2 (point is off-hyperbola:
    # A/Hu=2205 != W=1650, which is exactly the overflow statement)
    approx(t["marginal_um_width_per_um_height"] *
           t["marginal_um_height_per_um_width"],
           (396890 / (180 * 1650)) ** 2, 0.01)

def test_int1_fixed_thresholds():
    assert s.int1_width(153.9) is None
    assert s.int1_width(154) == 156 and s.int1_width(156) == 154
    assert s.shelf(150, 4.0)["feasible"] is False

def test_shelf_perfect_reshape_reconciles_offline2():
    sh = s.shelf(180, None)  # offline2: blocks 1825.5, overflow+routing 616.5
    approx(sh["blocks_width_um"], 1825.5); approx(sh["overflow_vs_1650_um"], 616.5)
    approx(sh["packing_waste_kum2_at_hu"], 11.08)

def test_aspect_cap_widens_shelf_monotonic():
    w = [s.shelf(180, r)["shelf_width_um"] for r in (3, 4, 6, None)]
    assert w == sorted(w, reverse=True), w
    assert s.shelf(180, 2)["feasible"] is False  # bandgap too wide at r2
    assert "bandgap+reference" in s.shelf(180, 2)["infeasible_blocks"]

def test_height_growth_diminishing():
    e = s.height_growth_effectiveness(4.0)
    assert e["width_saved_per_um_height"] < e["area_frame_marginal_at_180"]
    assert e["overflow_at_240p5_um"] > 0  # area-frame height != shelf fit
    assert e["packing_waste_kum2_240p5"] > e["packing_waste_kum2_180"]

def test_required_hu_shelf_vs_area_frame():
    assert s.required_hu_shelf(None)["required_hu_um"] == 274
    assert s.required_hu_shelf(4.0)["required_hu_um"] == 342
    assert s.required_hu_shelf(3.0)["required_hu_um"] > \
           s.required_hu_shelf(6.0)["required_hu_um"]

def test_routing_fraction_shelf():
    w = [s.shelf(180, 4.0, f)["shelf_width_um"] for f in (0, 0.5, 1.0)]
    approx(w[2] - w[0], 441.0); approx(w[1] - w[0], 220.5)
    try:
        s.shelf(180, 4.0, 1.5); assert False
    except ValueError: pass

def test_overhead_derivatives_and_grid():
    o = s.overhead_sensitivity()
    approx(o["routing_pt_derivative_kum2_per_pt"], 3.175, 0.001)
    approx(o["joint_grid_total_kum2_E"]["m3.25_f25pct"], 396.89, 0.02)
    assert o["joint_grid_total_kum2_E"]["m2.5_f15pct"] > s.RESERVE

def test_guard_interfaces_pdk_seps():
    approx(s.guard_interface_cost(1, 5.42), 0.976, 0.001)
    g = s.guard_sensitivity()["interface_area_kum2"]
    assert g["DNWELL_diff_5p42"]["instance_row_17"] > \
           g["equipotential_merge_0p6"]["instance_row_17"] * 8

def test_dummy_finger_overhead():
    d = s.dummy_finger_overhead()
    approx(d["input_pair_13f"]["dummies_1_each_end_pct_row_width"], 15.4, 0.05)
    assert d["mirror_src_3f"]["dummies_1_each_end_pct_row_width"] > 60

def test_adder_placement_invariance_and_frames():
    for name, (lo, hi) in s.ADDERS.items():
        p = s.adder_placement(name)
        assert p["approved"] is False and p["fit_claim"] is False
        approx(p["A_in_slice_per_channel"]["width_growth_um_at_Hu180"][1],
               hi * 1000 / 180, 0.1)
        approx(p["C_north_annex_full_width"]["height_growth_um_at_W1650"][1],
               hi * 1000 / 1650, 0.1)
        # height annex um << width annex um (frame aspect), same area
        assert p["C_north_annex_full_width"]["height_growth_um_at_W1650"][1] < \
               p["A_in_slice_per_channel"]["width_growth_um_at_Hu180"][1] / 9

def test_adder_totals_reconcile_offline4():
    approx(s.adder_placement("AZ_CDS")["gap_vs_keepout_kum2"][0], 75.89)
    approx(s.adder_placement("pingpong")["gap_vs_keepout_kum2"][1], 116.89)

def test_clock_power_ppa():
    c = s.clock_power()
    approx(c["all6_uw"][1], 42.6); approx(c["pct_of_afe_4p77mW_all6"][1], 0.89, 0.01)

def test_constraints_validator():
    doc = s.example_constraints()
    assert s.validate_constraints(doc) == []
    bad = copy.deepcopy(doc); bad["fit_claim"] = True
    assert s.validate_constraints(bad)
    bad = copy.deepcopy(doc)
    bad["adders"]["AZ_CDS"]["selected"] = True
    bad["adders"]["pingpong"]["selected"] = True
    v = s.validate_constraints(bad)
    assert any("mutually exclusive" in x for x in v)
    assert any("NOT approved" in x for x in v)
    bad = copy.deepcopy(doc); bad["matching"]["dummy_fingers_each_end"]["value"] = 2
    assert any("[U] numeric" in x for x in s.validate_constraints(bad))
    bad = copy.deepcopy(doc); del bad["frame_trade"]["r_max_P"]
    assert s.validate_constraints(bad)

def test_no_fit_claim_anywhere_in_summary():
    import json
    txt = json.dumps(s.summary())
    assert '"fit_claim": true' not in txt
    assert "NOT approved" in txt

if __name__ == "__main__":
    tests = [(k, v) for k, v in sorted(globals().items())
             if k.startswith("test_")]
    for name, fn in tests:
        fn(); print(f"PASS {name}")
    print(f"ALL_PASS {len(tests)}/{len(tests)}")
