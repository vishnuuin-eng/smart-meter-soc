#!/usr/bin/env python3
"""Tests for area_ledger_v2.py -- arithmetic + honesty invariants.
Run: python3 -m pytest test_area_ledger_v2.py -q  (or plain python3)"""
import area_ledger_v2 as al


def test_frame():
    assert al.keepout_area_kum2() == 330.0
    assert al.usable_area_kum2() == 297.0
    assert abs(al.reserve_target_kum2() - 297.0) < 1e-9


def test_r0_totals_and_no_fit_claim():
    totals = [al.ledger(s)["total_kum2"] for s in ("low", "nominal", "high")]
    assert totals[0] < totals[1] < totals[2]
    assert abs(totals[1] - 396.89) < 0.05
    for s in ("low", "nominal", "high"):
        assert al.ledger(s)["fit_claimed"] is False
        assert al.ledger(s)["routing_overlap_kum2"] == 0.0  # R0 disjoint
    # Nominal and high exceed keepout; low exceeds usable/reserve.
    assert al.ledger("nominal")["gap_vs_keepout_kum2"] > 60
    assert al.ledger("low")["gap_vs_usable_kum2"] > 0
    assert al.ledger("low")["gap_vs_reserve_kum2"] > 0


def test_exact_arithmetic_corrections():
    assert abs(al.INT1_DRAWN_KUM2_PER_CH - 24.024) < 1e-9
    assert abs(al.OTA_GATE_KUM2 - 22.596) < 1e-9
    ota = [b for b in al.BLOCKS if b.name.startswith("OTA")][0]
    assert abs(ota.area_kum2("nominal") - 22.596 * 3.25) < 1e-9
    rec = al.v1_reconciliation()
    assert 0 < rec["delta_kum2"] < 1.0  # corrections only, no range change


def test_every_row_states_includes_excludes():
    for b in al.BLOCKS:
        assert b.includes and b.excludes and b.source
        assert b.label in ("M", "E", "U")
    # Only Int1 is [M]; bandgap/comparator stay [U].
    labels = {b.name: b.label for b in al.BLOCKS}
    assert labels["Int1 cap array"] == "M"
    assert labels["bandgap+reference"] == "U"
    assert labels["comparator"] == "U"


def test_excluded_items_never_zero():
    for e in al.EXCLUDED_NO_ROW:
        assert e["area_kum2"] is None or e["area_kum2"][0] > 0
    names = " ".join(e["item"] for e in al.EXCLUDED_NO_ROW)
    for token in ("AZ/CDS", "ESD", "POR", "OTP", "phi"):
        assert token in names


def test_overlap_caps():
    ov = al.overlap_scenarios("nominal")
    caps = ov["_caps"]
    # Routing line exceeds entire OTA non-gate allowance at nominal:
    # 100% overlap cannot be physical double-counting.
    assert caps["routing_gross_kum2"] > caps["ota_multiplier_allowance_kum2"]
    assert caps["max_overlap_fraction_within_ota_ceiling"] < 1.0
    assert ov["OVL-100 arithmetic bound"]["within_ota_allowance_ceiling"] is False
    assert ov["OVL-0 disjoint (R0)"]["total_kum2"] == \
        al.ledger("nominal")["total_kum2"]
    # Even OVL-50 nominal still exceeds keepout.
    assert ov["OVL-50"]["gap_vs_keepout_kum2"] > 0
    # Overlap totals strictly decrease with fraction.
    seq = [ov[k]["total_kum2"] for k in
           ("OVL-0 disjoint (R0)", "OVL-25", "OVL-45 stated-mid-like",
            "OVL-50", "OVL-100 arithmetic bound")]
    assert seq == sorted(seq, reverse=True)


def test_stated_mid_not_identifiable():
    r = al.stated_mid_reconciliations()
    assert r["delta_kum2"] > 30
    a = r["A_routing_overlap_only"]
    assert 0.40 < a["required_overlap_fraction"] < 0.50
    # Reproducing stated mid by overlap alone consumes most of the
    # OTA allowance, leaving little for dummies/wells/local routing.
    assert a["as_fraction_of_ota_allowance"] > 0.65
    b = r["B_routing_fraction_only"]
    assert b["required_routing_fraction_of_subtotal"] < 0.15
    c = r["C_subtotal_only_correlated_low"]
    assert c["reduction_from_midpoints_kum2"] > 25


def test_baseline_variants_ambiguity_swing():
    v = al.baseline_variants("nominal")
    base = al.ledger("nominal")["total_kum2"]
    excl350 = v["F5 + ppolyf_u 350ohm pair, pair EXCLUDED from bias row"]
    assert excl350["total_kum2"][1] - base == 50.0
    reg = v["REG (pair deleted), replica incr. EXCLUDED from bias row"]
    assert reg["delta_vs_r0_kum2"] == [1.6, 2.5]
    # Every variant still exceeds keepout at nominal.
    for var in v.values():
        assert var["gap_vs_keepout_kum2"][0] > 0


def test_bandgap_sensitivity():
    s = al.bandgap_sensitivity()
    assert s["-50%"]["total_kum2"] < s["+0%"]["total_kum2"] < s["+50%"]["total_kum2"]
    # Even bandgap at -50% does not close nominal keepout gap alone.
    assert s["-50%"]["gap_vs_keepout_kum2"] > 0


def test_floorplan_placement_invariant_width():
    orders = [("S", "V", "I", "N"), ("V", "S", "I", "N"),
              ("V", "I", "S", "N"), ("V", "I", "N", "S")]
    vs = [al.floorplan_variant(o) for o in orders]
    # Placement cannot create area: shelf width + overflow identical.
    assert len({v["shelf_width_blocks_only_um"] for v in vs}) == 1
    assert len({v["east_overflow_blocks_only_um"] for v in vs}) == 1
    assert vs[0]["east_overflow_blocks_only_um"] > 150  # nominal, blocks only
    for v in vs:
        assert v["fit_claimed"] is False
        assert v["routing_guard_placed"] is False
        assert v["east_overflow_if_routing_in_strip_um"] > \
            v["east_overflow_blocks_only_um"]


def test_centre_shared_trades_star_for_adjacency():
    west = al.floorplan_variant(("S", "V", "I", "N"))
    centre = al.floorplan_variant(("V", "S", "I", "N"))
    assert centre["bias_star_max_um"] < west["bias_star_max_um"]
    assert centre["bias_star_spread_um"] < west["bias_star_spread_um"]
    assert west["channel_adjacencies_retained"] == 2
    assert west["channels_contiguous"] is True
    assert centre["channel_adjacencies_retained"] == 1
    assert centre["channels_contiguous"] is False
    assert west["shared_channel_interfaces"] == 1
    assert centre["shared_channel_interfaces"] == 2
    # Int1 drawn height 156 < usable 180 wastes strip footprint.
    assert 10 < west["packing_waste_kum2"] < 12
    # Channel slices identical width in both (matching discipline kept).
    assert west["channel_width_um"] == centre["channel_width_um"]


def test_low_shelf_blocks_fit_but_routing_does_not():
    low = al.floorplan_variant(("S", "V", "I", "N"), "low")
    assert low["east_overflow_blocks_only_um"] == 0.0
    assert low["east_overflow_if_routing_in_strip_um"] > 100
    assert al.ledger("low")["total_kum2"] < al.keepout_area_kum2()
    assert al.ledger("low")["total_kum2"] > al.usable_area_kum2()


def test_keepout_renegotiation():
    kr = al.keepout_renegotiation("nominal")
    w = kr["width_growth_usable_frame"]
    h = kr["height_growth_usable_frame"]
    assert w["delta_width_um"] > 500 and w["delta_width_pct"] > 30
    assert 55 < h["delta_usable_height_um"] < 65
    # Height growth is more keepout-area-efficient than width growth.
    assert h["new_keepout_kum2"] < w["new_keepout_kum2"]
    assert kr["reserve_frame"]["required_keepout_kum2"] > 440
    # Gross frame is optimistic vs usable frame.
    assert kr["gross_area_frame_optimistic"]["delta_width_um"] < \
        w["delta_width_um"]
    assert kr["fit_claimed"] is False
    # Low scenario needs no width growth in gross frame, some in usable.
    low = al.keepout_renegotiation("low")
    assert low["width_growth_usable_frame"]["delta_width_um"] > 0


def test_invalid_inputs_raise():
    for fn in (lambda: al.ledger("optimistic"),
               lambda: al.ledger("nominal", routing_overlap_fraction=1.5),
               lambda: al.floorplan_variant(("S", "V", "I", "I"))):
        try:
            fn()
            raise AssertionError("must raise")
        except ValueError:
            pass


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print(f"PASS {name}")
    print("all tests passed")
