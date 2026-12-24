"""Mission045 extra: SC tt105/ttm40 (temp cal table), SC+RC-LPF combo,
trnoise retry with soft clock edges."""
import json, math
import numpy as np
import run045 as M
R, CORN, kB, FCHOP = M.R, M.CORN, M.kB, M.FCHOP

def main():
    decks = {}
    for c in ("tt105", "ttm40"):
        for lab, vin in M.VINS:
            n = f"sc4_{c}_tran_{lab}"; decks[n] = M.sc_deck(n, c, vin)
    # SC sampler after passive RC LPF (R100k/C31.8p fc50k): sampler input = lpf node
    for c in ("ss105", "ffm40"):
        for lab, vin in M.VINS:
            n = f"scrclpf_{c}_tran_{lab}"; t = M.base_tran(n, c, vin); vdd = CORN[c][3]
            blk = "Rlpf out lpf 100k\nClpf lpf 0 31.8p\n" + M.sc_block(vdd).replace("Xs1n out", "Xs1n lpf").replace("Xs1p out", "Xs1p lpf").replace("Xs2n out", "Xs2n lpf").replace("Xs2p out", "Xs2p lpf")
            t = t.replace(".tran", blk + ".tran", 1)
            t = t.replace("v(mid)", "v(mid) v(sh1) v(sh2) v(lpf)")
            t = t.replace(".ic ", ".ic v(sh1)=1.45 v(sh2)=1.45 v(lpf)=1.45 ")
            decks[n] = t
    # trnoise retry: 10n clock edges, gear, smaller noise step
    h, vdd = M.M44.hdr("trnoise_sc2", "ss105")
    decks["trnoise_sc2"] = h + f"""Vdd vdd 0 {vdd}
Vin src0 0 1.45 trnoise(20u 2n 0 0)
Rsrc src0 src 500
Vphia phia 0 PULSE(0 {vdd} 0.05u 10n 10n 0.14u 0.5u)
Vphiab phia_b 0 PULSE({vdd} 0 0.05u 10n 10n 0.14u 0.5u)
Vphib phib 0 PULSE(0 {vdd} 0.25u 10n 10n 0.14u 0.5u)
Vphibb phib_b 0 PULSE({vdd} 0 0.25u 10n 10n 0.14u 0.5u)
Vphis phis 0 PULSE(0 {vdd} 0.42u 10n 10n 0.05u 0.5u)
Vphisb phis_b 0 PULSE({vdd} 0 0.42u 10n 10n 0.05u 0.5u)
Xs1n src phia sh1 0 nfet_03v3 w=4u l=0.5u m=1 par=1
Xs1p src phia_b sh1 vdd pfet_03v3 w=8u l=0.5u m=1 par=1
Xs2n src phib sh2 0 nfet_03v3 w=4u l=0.5u m=1 par=1
Xs2p src phib_b sh2 vdd pfet_03v3 w=8u l=0.5u m=1 par=1
Xshn sh1 phis sh2 0 nfet_03v3 w=4u l=0.5u m=1 par=1
Xshp sh1 phis_b sh2 vdd pfet_03v3 w=8u l=0.5u m=1 par=1
Cs1 sh1 0 4p
Cs2 sh2 0 4p
.ic v(sh1)=1.45 v(sh2)=1.45
.options method=gear
.tran 1n 125u 0 2n uic
.control
run
set filetype=ascii
write {M.M45}/pga/raw/trnoise_sc2.raw v(sh1) v(src)
.endc
.end
"""
    d, bad = M.run_decks("pga", decks)
    out = dict(bad=bad, sc={}, scrclpf={})
    for pre, store in (("sc4_tt105", "sc"), ("sc4_ttm40", "sc"),
                       ("scrclpf_ss105", "scrclpf"), ("scrclpf_ffm40", "scrclpf")):
        st = {lab: M.sc_stats(d, f"{pre}_tran_{lab}") for lab, _ in M.VINS}
        h_ = {lab: dict(mean_out_V=st[lab]["held_mean_V"]) for lab, _ in M.VINS}
        out[store][pre] = dict(stats=st, held_gain_off=M.gain_off(h_["dc0"], h_["dcp20"], h_["dcm20"]))
        print(pre, out[store][pre]["held_gain_off"], st["dcp20"]["held_pp_mV_max"], flush=True)
    # SC temp-table calibration residuals (tt -40/27/105 from sc + extra)
    sc = json.loads((M.M45 / "results_sc.json").read_text())["sc"]
    g = {c: sc[f"sc4_{c}"]["held_gain_off"]["gain_avg"] for c in ("ss105", "ssm40", "ff105", "ffm40", "tt27")}
    g["tt105"] = out["sc"]["sc4_tt105"]["held_gain_off"]["gain_avg"]
    g["ttm40"] = out["sc"]["sc4_ttm40"]["held_gain_off"]["gain_avg"]
    tt_t, tt_g = [-40, 27, 105], [g["ttm40"], g["tt27"], g["tt105"]]
    out["sc_gain_by_corner"] = g
    out["sc_cal_resid_1pt_tt27_pct"] = {c: round((g[c] / g["tt27"] - 1) * 100, 3) for c in g}
    out["sc_cal_resid_temp_table_pct"] = {
        c: round((g[c] / float(np.interp(CORN[c][2], tt_t, tt_g)) - 1) * 100, 3) for c in g}
    print("SC CAL", out["sc_cal_resid_1pt_tt27_pct"], out["sc_cal_resid_temp_table_pct"], flush=True)
    # trnoise stats
    try:
        dd = R.parse_raw(d / "raw" / "trnoise_sc2.raw"); t, v = dd["time"], dd["v(sh1)"]
        vals = []
        for k in range(10, 240):
            m = (t >= k * 0.5e-6 + 0.485e-6) & (t <= k * 0.5e-6 + 0.499e-6)
            if m.sum() > 3: vals.append(float(np.mean(v[m])))
        vals = np.array(vals)
        out["trnoise"] = dict(n=len(vals), held_mean_V=round(float(vals.mean()), 6),
                              held_std_uV=round(float(vals.std(ddof=1)) * 1e6, 2),
                              ktc_pred_std_uV=round(math.sqrt(kB * 378.15 / 4e-12 / 2) * 1e6, 2),
                              note="trnoise 20uV/2ns source + R500 + TG; 0.5us period; order validation only")
    except Exception as e:
        out["trnoise"] = dict(error=str(e))
    print("TRNOISE2", out["trnoise"], flush=True)
    M.save("results_extra.json", out)

if __name__ == "__main__":
    main()
