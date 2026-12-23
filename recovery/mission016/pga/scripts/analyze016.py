#!/usr/bin/env python3
"""Merge mission016 batch results, compute labelled estimates (no ngspice).
Combo C estimate [E crude]: WLx2 + foldWLx4 @102.4k, unrun (cap spent).
Fold PSD^2 at base from n0 vs n11: quartering fold flicker (WLx4) gives
drop D = psd0^2-psd11^2 = 0.75*P_fold  =>  P_fold = D/0.75.
At WLx2, fold referral scales ~1/gm^2; gm proxy = BW ratio n1/n0.
Combo psd^2 = psd_n1^2 - 0.75*P_fold/(BW_n1/BW_n0)^2; factor from n1."""
import json, math
from pathlib import Path
HERE = Path(__file__).resolve().parent.parent
rows = []
for b in ("b1", "b2", "b3", "b5", "b4"):
    rows += json.loads((HERE / f"results_{b}.json").read_text())
by = {r["name"]: r for r in rows}
n0, n1, n11 = by["n0_ss125_base_f1"], by["n1_ss125_wlx2_f1"], by["n11_ss125_foldWLx4_f1"]
p = lambda r: r["est"][0]["psd_nV"]
p_fold = (p(n0)**2 - p(n11)**2) / 0.75
gm_ratio = n1["bw_3db_Hz"] / n0["bw_3db_Hz"]
combo_psd = math.sqrt(max(p(n1)**2 - 0.75 * p_fold / gm_ratio**2, 0))
factor = n1["est"][0]["factor"]
combo_pga = combo_psd * factor / 1000
combo_total = math.hypot(combo_pga, 0.40625, 0.11847)
est = dict(
    fold_psd2_frac_at_102k_base=round(p_fold / p(n0)**2, 4),
    fold_psd_nV_E=round(math.sqrt(p_fold), 2),
    gm_proxy_bw_ratio_wlx2=round(gm_ratio, 3),
    comboC_wlx2_foldWLx4_fc102_E=dict(
        psd_nV=round(combo_psd, 2), pga_nd_uV=round(combo_pga, 4),
        sndr20_dB=round(20*math.log10(20/math.sqrt(2)*1000/combo_total), 2),
        status="UNRUN estimate, cap exhausted; needs confirmation deck"),
    area_um2=dict(
        input_pair_base=2*10*1.8*13, input_pair_wlx2=2*10*1.8*26,
        input_pair_wlx4=2*10*1.8*52,
        fold_pair_base=2*10*7.9*11, fold_pair_WLx4=2*10*15.8*22,
        delta_wlx2=2*10*1.8*13, delta_wlx4=2*10*1.8*39,
        delta_foldWLx4=2*10*15.8*22 - 2*10*7.9*11),
)
out = dict(cap="18/18 ngspice counted", estimates=est, decks=rows)
(HERE / "results.json").write_text(json.dumps(out, indent=1))
print(json.dumps(est, indent=1))
for r in rows:
    if "est" in r:
        e = r["est"]
        print(r["name"], "fc102", e[0]["pga_nd_uV"], e[0]["sndr20_dB"],
              "| fc204", e[1]["pga_nd_uV"], e[1]["sndr20_dB"],
              "| P", r.get("power_op_mW"))
    else:
        print(r["name"], "drift", r["drift_uV_per_us"], "Qreq",
              r["Q_req_fC_per_cycle_E"], "ripple", r["late_cycle_pp_mV"],
              "P", r["power_mW"])
