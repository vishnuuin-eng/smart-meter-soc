#!/usr/bin/env python3
import math
from foundry_review import (breakeven, guardband_area, sndr_db,
    n_for_percentile_bound, n_for_mean_relerr, redaction_scan,
    test_structure_matrix, costing_template, PACK)

def close(a, b, tol=0.01): assert abs(a - b) <= tol, (a, b)

def test_breakeven():  # policy-C C4 k*=1.520 [M/D]
    b = breakeven(); close(b["k_star"], 1.520, 0.002); close(b["flicker_allow_uv"], 7.30, 0.02)

def test_sndr():  # C4 table: 87.8 / 85.0 / 78.7 dB
    close(sndr_db(1), 87.8, 0.15); close(sndr_db(1.52), 85.0, 0.15); close(sndr_db(3.371), 78.7, 0.15)

def test_guardband():
    assert guardband_area(1.0) == 1.0 and guardband_area(1.52) <= 1.01
    close(guardband_area(3.371), 4.92, 0.05)   # ~x5 dominant-area: PPA-implausible class
    close(guardband_area(2.0), 1.73, 0.02)
    ks = [guardband_area(k) for k in (1.52, 2, 2.5, 3.371)]
    assert ks == sorted(ks)

def test_sample_sizes():  # nonparametric max order-statistic bound
    assert n_for_percentile_bound(0.90) == 29
    assert n_for_percentile_bound(0.95) == 59
    assert n_for_percentile_bound(0.99) == 299
    assert n_for_percentile_bound(0.999) == 2995
    assert n_for_mean_relerr(0.5, 0.10) == 97

def test_redaction_pack():
    s = redaction_scan(PACK.read_text())
    assert s["forbidden_hits"] == [] and s["emails"] == [] and s["urls"] == []
    assert len(s["amber_present"]) >= 8          # sizing/product disclosure present
    assert s["public_safe_as_is"] is False       # => private/NDA channel only

def test_redaction_catches_leaks():
    s = redaction_scan("mail me at a@b.com, repo smart-meter-soc, DLMS key")
    assert s["emails"] and s["forbidden_hits"] and not s["public_safe_as_is"]

def test_matrix_and_costing():
    d = test_structure_matrix(); assert len(d) == 15  # 5 devices x 3 area scales
    assert {x["area_scale"] for x in d} == {0.25, 1.0, 4.0}
    c = costing_template({}); assert not c["complete"] and c["known_subtotal"] == 0
    full = costing_template({"mpw_or_mask_share": 100, "wafer_lot_share": 0,
        "package_per_die": 2, "n_die": 60, "pcb_and_fixture": 10,
        "lab_rate_per_hour": 10, "lab_hours": 8, "lna_psd_analyser_access": 0,
        "design_rate_per_hour": 5, "design_hours": 20, "respins_or_remeasure": 0})
    assert full["complete"] and full["known_subtotal"] == 410

if __name__ == "__main__":
    for n, f in sorted(list(globals().items())):
        if n.startswith("test_"): f(); print("PASS", n)
    print("ALL_PASS")
