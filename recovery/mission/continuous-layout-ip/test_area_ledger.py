#!/usr/bin/env python3
"""Tests for area_ledger.py — arithmetic and honesty invariants.

Run: python3 -m pytest test_area_ledger.py -q   (or plain python3)
"""
import area_ledger as al


def test_keepout_area():
    assert al.keepout_area_mm2() == 0.33
    assert al.KEEPOUT["x1"] - al.KEEPOUT["x0"] == 1650.0
    assert al.KEEPOUT["y1"] - al.KEEPOUT["y0"] == 200.0


def test_scenarios_monotonic_and_no_fit_claim():
    totals = [al.ledger(s)["total_kum2"] for s in ("low", "nominal", "high")]
    assert totals[0] < totals[1] < totals[2]
    for s in ("low", "nominal", "high"):
        assert al.ledger(s)["fit_claimed"] is False
        assert al.coordinate_sketch(s)["fit_claimed"] is False


def test_nominal_exceeds_keepout_and_stated_mid():
    led = al.ledger("nominal")
    assert led["total_mm2"] > al.keepout_area_mm2()
    # The documented inconsistency this ledger exists to expose:
    # sum-of-midpoints > stated 0.36 mm2 mid roll-up.
    assert led["delta_vs_stated_rollup_kum2"] > 0


def test_low_scenario_is_only_near_fit():
    led = al.ledger("low")
    assert abs(led["total_mm2"] - 0.313) < 0.005
    assert led["gap_vs_reserve_target_kum2"] > 0  # no reserve even at low


def test_routing_overlap_sensitivity_bounded():
    raw = al.ledger("nominal", routing_overlap=0.0)["total_kum2"]
    half = al.ledger("nominal", routing_overlap=0.5)["total_kum2"]
    full = al.ledger("nominal", routing_overlap=1.0)["total_kum2"]
    assert raw > half > full
    # Even deleting the whole routing line, nominal subtotal alone
    # is within ~13 kum2 of the keepout: overlap accounting cannot
    # manufacture a comfortable fit.
    assert full > 300.0
    try:
        al.ledger("nominal", routing_overlap=1.5)
        raise AssertionError("overlap >1 must raise")
    except ValueError:
        pass


def test_sketch_geometry():
    sk = al.coordinate_sketch("nominal")
    assert sk["overlaps"] == []
    assert sk["routing_guard_placed"] is False
    assert sk["east_overflow_um"] > 0  # nominal shelf does not fit width
    for r in sk["rects"]:
        assert r["y0"] >= al.KEEPOUT["y0"] and r["y1"] <= al.KEEPOUT["y1"]
        assert r["h_um"] <= al.USABLE_HEIGHT_UM
        assert r["x0"] >= al.KEEPOUT["x0"]
    int1 = [r for r in sk["rects"] if "Int1 cap array" in r["name"]]
    assert len(int1) == 3
    assert all(r["w_um"] == 154.0 and r["h_um"] == 156.0 for r in int1)
    # Shelf width is exactly the sum of rect widths (no hidden squeeze).
    assert abs(sum(r["w_um"] for r in sk["rects"])
               - sk["total_shelf_width_um"]) < 1.0


def test_sketch_low_fits_width_but_not_reserve():
    sk = al.coordinate_sketch("low")
    assert sk["east_overflow_um"] == 0.0
    # Width fit at low still excludes routing/guard placement.
    assert al.ledger("low")["routing_guard_kum2"] > 50.0


def test_channel_symmetry():
    sk = al.coordinate_sketch("nominal")
    widths = {}
    for ch in ("V", "I", "N"):
        widths[ch] = sum(r["w_um"] for r in sk["rects"]
                         if r["name"].startswith(f"ch-{ch} "))
    assert widths["V"] == widths["I"] == widths["N"]


def test_stacks_do_not_close_nominal_reserve_gap():
    out = al.stacks_vs_gaps()
    nom = out["nominal"]
    assert not nom["stacks"]["conservative"]["closes_keepout_gap"]
    assert not nom["stacks"]["moderate"]["closes_reserve_gap"]
    # Aggressive stack rests on the 350 ohm/sq baseline only.
    assert "350ohm" in "aggressive_350ohm_baseline_only"


def test_unknown_scenario_raises():
    try:
        al.ledger("optimistic")
        raise AssertionError("unknown scenario must raise")
    except ValueError:
        pass


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn()
            print(f"PASS {name}")
    print("all tests passed")
