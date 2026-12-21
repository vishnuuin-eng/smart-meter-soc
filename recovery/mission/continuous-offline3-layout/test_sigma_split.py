#!/usr/bin/env python3
"""Plain-python3 tests for sigma_split.py (no pytest dependency)."""
import math
import sigma_split as s

def approx(a, b, tol):
    assert abs(a - b) <= tol, f"{a} != {b} (tol {tol})"

def main():
    n = 0
    for cond, sig, const in (("tt", 0.7202, 0.0), ("cold", 0.9543, -0.6628)):
        a = s.analyse(cond)
        assert a["n"] == 60; n += 1
        approx(a["offset_sigma_mv"], sig, 0.001); n += 1
        approx(a["const_mv"], const, 0.01); n += 1   # cold = deterministic -0.662
        assert a["r2"] > 0.999 and a["loo_r2"] > 0.999; n += 1
        assert a["resid_sigma_mv"] < 0.02; n += 1
        approx(sum(a["group_share"].values()), a["r2"], 1e-6); n += 1
        approx(sum(a["group_share_norm_raw"].values()), 1.0, 1e-9); n += 1
        g = a["group_share_norm_raw"]
        assert 0.5 < g["input"] < 0.7, g; n += 1
        assert 0.15 < g["fold"] < 0.35, g; n += 1
        assert 0.08 < g["pmirr_src"] < 0.25, g; n += 1
        assert abs(g["ncasc"]) < 0.01 and abs(g["pmirr_casc"]) < 0.01; n += 1
        # beta ratios track gm ratios (input-referral validation)
        gm = a["gm_us"]
        approx(a["beta"]["fold_dV"] / a["beta"]["input_dV"],
               gm["m.xota.xmnf1.m0"] / gm["m.xota.xmp1.m0"], 0.08); n += 1
        approx(a["beta"]["pmirr_src_dV"] / a["beta"]["input_dV"],
               gm["m.xota.xmpref.m0"] / gm["m.xota.xmp1.m0"], 0.05); n += 1
    # scaling arithmetic
    approx(s.wl_factor_input_only(1.0, 0.7202, 0.61), 1.395, 0.01); n += 1
    assert s.wl_factor_input_only(0.6, 0.7202, 0.40) is None; n += 1
    approx(s.wl_factor_input_only(0.6, 0.7202, 0.70), 1.10, 0.02); n += 1
    # baseline variants
    v = {r["label"]: r for r in s.baseline_variants()}
    approx(v["F5 pair 350ohm/sq EXCLUDED from bias row"]["total"][1],
           446.89, 0.01); n += 1
    approx(v["OVL-45"]["gap_keepout"][0], 31.17, 0.01); n += 1
    for r in v.values():  # no variant claims fit at nominal
        assert r["gap_keepout"][0] > 0 or "overlap" in r["label"].lower()
    n += 1
    print(f"ALL {n} TESTS PASS")

if __name__ == "__main__":
    main()
