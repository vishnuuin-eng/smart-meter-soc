#!/usr/bin/env python3
"""Independent verification of Candidate C (verifier != solver).
Parses the generated deck geometry from spice text (not candidate_c.json),
recomputes equation/LUT model margins fresh, and checks identical-
condition ngspice results (compare_results.json) against acceptance:
SNDR>=85dB median+pass at 201mV fnoicor=0 tt/ss/ff (fnoicor=1 reported
FAIL retained), 20mV FAIL retained, PM>=28deg tt/ss/ff, gain>=65dB,
GBW>=20MHz, offset sigma<=0.8mV tt, power<=0.55mW, SC settle dx err
<=500uV, follower 100ppm <=490ns, systematic offset <=5mV.
Writes verify_results.json. Smart-meter-side pilot, not AEIC qual."""
import json, math, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
CANDC = os.path.join(HERE, "..", "candidate-c")
sys.path.insert(0, CANDC)
import generate_candidate_c as G  # noqa: E402  (fresh model, no solver state)

deck = open(os.path.join(CANDC, "ota_fc_v3_aeic_c_exp.spice")).read()
def geom(dev):
    m = re.search(rf"^{dev} .* w=([\d.]+)u l=([\d.]+)u m=(\d+)", deck, re.M)
    w, l, mm = float(m.group(1)), float(m.group(2)), int(m.group(3))
    return w * mm, l
Win, Lin = geom("Xmp1"); Wf, Lf = geom("Xmnf1")
Wms, _ = geom("Xmpref"); Wmc, _ = geom("Xmpc1")
s = np.array([Win, Lin, Wf, Lf, Wms, Wmc])
cj = json.load(open(os.path.join(CANDC, "candidate_c.json")))
checks = {}
checks["deck_matches_json_quantized"] = bool(
    np.allclose(s, cj["candidate_c_quantized_um"]))
m = G.model(s); mg = G.margins(m)
checks["model_margins_all_ge_0"] = bool(np.all(mg >= 0))
checks["model_worst_margin"] = float(np.min(mg))

R = json.load(open(os.path.join(HERE, "compare_results.json")))
def sndr(v, cond, amp=201):
    return R["predict"][f"{v}_{cond}_{amp}mV"]
acc = {}
for v in ("A", "B", "C"):
    acc[v] = dict(
        sndr201_tt_f0=sndr(v, "typical_fnoicor0"),
        sndr201_ss_f0=sndr(v, "ss_fnoicor0"),
        sndr201_ff_f0=sndr(v, "ff_fnoicor0"),
        sndr201_tt_f1=sndr(v, "typical_fnoicor1"),
        sndr20_tt_f0=sndr(v, "typical_fnoicor0", 20),
        pm_deg={c: R["ac"][f"{v}_{c}"]["pm_deg"]
                for c in ("typical", "ss", "ff")},
        gain_db={c: R["ac"][f"{v}_{c}"]["gain_db"]
                 for c in ("typical", "ss", "ff")},
        gbw_mhz={c: R["ac"][f"{v}_{c}"]["gbw_hz"] / 1e6
                 for c in ("typical", "ss", "ff")},
        flicker_nd_uv_tt_f0=R["noise"][f"{v}_typical_fnoicor0"]["flicker_nd_uv"],
        flicker_nd_uv_tt_f1=R["noise"][f"{v}_typical_fnoicor1"]["flicker_nd_uv"],
        ew_nv_tt=R["noise"][f"{v}_typical_fnoicor0"]["ew_nv"],
        power_mw_tt=R["noise"][f"{v}_typical_fnoicor0"]["power_mw"],
        syst_offset_mv_tt=R["noise"][f"{v}_typical_fnoicor0"]["follower_offset_mv"],
        na_nd1_mv_ss=R["noise"][f"{v}_ss_fnoicor0"]["na_minus_nd1_mv"],
        offset_sigma_mv_tt=R["mismatch_mc"][f"{v}_typical"]["offset_mv"]["sigma"],
        offset_sigma_mv_ss=R["mismatch_mc"][f"{v}_ss"]["offset_mv"]["sigma"],
        offset_sigma_mv_ff=R["mismatch_mc"][f"{v}_ff"]["offset_mv"]["sigma"],
        sc_dx_err_uv={c: R["settle"]["sc"][f"{v}_{c}"]["dx_err_absmax_uv"]
                      for c in ("typical", "ss", "ff")},
        fol_100ppm_ns={c: R["settle"]["follower"][f"{v}_{c}"]["settle_100ppm_ns"]
                       for c in ("typical", "ss", "ff")},
        gate_area_um2=(R["noise"][f"{v}_typical_fnoicor0"]["ota_gate_area_um2"]
                       + R["noise"][f"{v}_typical_fnoicor0"]["bias_gate_area_um2"]))
c = acc["C"]
checks["C_sndr201_f0_pass_tt_ss_ff"] = bool(all(
    c[k]["sndr_med"] >= 85 and c[k]["pass85"] >= 28
    for k in ("sndr201_tt_f0", "sndr201_ss_f0", "sndr201_ff_f0")))
checks["C_sndr201_f1_fail_retained"] = bool(c["sndr201_tt_f1"]["sndr_med"] < 85)
checks["C_sndr20_fail_retained"] = bool(c["sndr20_tt_f0"]["sndr_med"] < 85)
checks["C_pm_ge_28_tt_ss_ff"] = bool(all(v >= 28 for v in c["pm_deg"].values()))
checks["C_gain_ge_65"] = bool(all(v >= 65 for v in c["gain_db"].values()))
checks["C_gbw_ge_20mhz"] = bool(all(v >= 20 for v in c["gbw_mhz"].values()))
checks["C_offset_sigma_le_0p8mv_tt"] = bool(c["offset_sigma_mv_tt"] <= 0.8)
checks["C_power_le_0p55mw"] = bool(c["power_mw_tt"] <= 0.55)
checks["C_sc_settle_le_500uv"] = bool(
    all(v <= 500 for v in c["sc_dx_err_uv"].values()))
checks["C_follower_100ppm_le_490ns"] = bool(
    all(v is not None and v <= 490 for v in c["fol_100ppm_ns"].values()))
checks["C_syst_offset_le_5mv"] = bool(abs(c["syst_offset_mv_tt"]) <= 5)
out = dict(scope="independent verification, smart-meter-side pilot",
           deck_geometry_um=dict(Win=Win, Lin=Lin, Wfold=Wf, Lfold=Lf,
                                 Wmsrc=Wms, Wmcasc=Wmc),
           model=m, margins=dict(zip(G.MARGIN_NAMES, mg.tolist())),
           acceptance_abc=acc, checks=checks,
           C_acceptance_pass=bool(all(v for k, v in checks.items()
                                      if isinstance(v, bool)
                                      and not k.endswith("retained"))))
json.dump(out, open(os.path.join(HERE, "verify_results.json"), "w"), indent=1)
print(json.dumps(checks, indent=1))
print("C_acceptance_pass", out["C_acceptance_pass"])
for v in ("A", "B", "C"):
    a = acc[v]
    print(v, "SNDR201 tt/ss/ff f0", [round(a[k]["sndr_med"], 2) for k in
          ("sndr201_tt_f0", "sndr201_ss_f0", "sndr201_ff_f0")],
          "pass", [a[k]["pass85"] for k in
                   ("sndr201_tt_f0", "sndr201_ss_f0", "sndr201_ff_f0")],
          "f1", round(a["sndr201_tt_f1"]["sndr_med"], 2),
          "20mV", round(a["sndr20_tt_f0"]["sndr_med"], 2),
          "PM", {k: round(x, 1) for k, x in a["pm_deg"].items()},
          "area", a["gate_area_um2"], "P", round(a["power_mw_tt"], 4),
          "off_sig", round(a["offset_sigma_mv_tt"], 3))
