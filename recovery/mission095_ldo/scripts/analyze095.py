#!/usr/bin/env python3
"""Mission095-B LDO analysis: aggregate results095_*.json into
results/summary095.json + console tables for REPORT.md. [E] arithmetic
on [M] deck results; provisional gates stated in REPORT.md."""
import json, math, os, statistics as st
OUT = os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/"
                         "project/meter/recovery/mission095_ldo")
def load(n):
    p = f"{OUT}/results/results095_{n}.json"
    return json.load(open(p)) if os.path.exists(p) else {}
def stats(vals):
    v = [x for x in vals if x is not None and math.isfinite(x)]
    if not v: return {"n": 0}
    sd = st.stdev(v) if len(v) > 1 else 0.0
    return {"n": len(v), "mean": st.mean(v), "sigma": sd, "min": min(v),
            "max": max(v), "median": st.median(v)}
S = {}

mc = load("mc_dc")
if mc:
    S["mc_dc"] = mc.get("summary", {})
    for g, s in S["mc_dc"].items():
        v, i = s["vout_V"], s["idd_uA"]
        print(f"MC-DC {g:28s} {s['corner']} il={s['iload']:6s} n={v['n']} "
              f"vout mean={v['mean']*1e3:.2f}mV sig={v['sigma']*1e3:.3f}mV "
              f"min={v['min']*1e3:.1f} max={v['max']*1e3:.1f} "
              f"3sig={3*v['sigma']*1e3:.2f}mV idd={i['mean']:.0f}+/-{i['sigma']:.0f}uA")

ma = load("mc_ac")
if ma:
    S["mc_ac"] = ma.get("summary", {})
    for g, s in S["mc_ac"].items():
        print(f"MC-AC {g:28s} {s['corner']} il={s['iload']:6s} "
              f"PSRRmin min/med={s['psrr_min_dB']['min']:.1f}/{s['psrr_min_dB']['median']:.1f}dB "
              f"peak max/med={s['cl_peak_dB_rel']['max']:.2f}/{s['cl_peak_dB_rel']['median']:.2f}dB "
              f"PM min={s['pm_deg_inj'].get('min')} nPMnone={s['n_pm_none']} "
              f"vout sig={s['vout_V']['sigma']*1e3:.2f}mV")

nz = load("noise")
if nz:
    S["noise"] = nz["noise"]
    for r in nz["noise"]:
        print(f"NOISE {r['corner']} il={r['iload']:6s} {r['variant']} fnoi={r['fnoicor']} "
              f"0.1-10={r.get('onoise_0.1_10_uVrms',0):.1f} 10-100k={r.get('onoise_10_100000.0_uVrms',0):.1f} "
              f"0.1-100k={r.get('onoise_0.1_100000.0_uVrms',0):.1f} 100k-1M={r.get('onoise_100000.0_1000000.0_uVrms',0):.1f} "
              f"0.1-10M={r.get('onoise_0.1_10000000.0_uVrms',0):.1f}uVrms "
              f"PSD100/1k/10k/100k={r.get('psd_100Hz_nVrtHz',0):.0f}/{r.get('psd_1000Hz_nVrtHz',0):.0f}/"
              f"{r.get('psd_10000Hz_nVrtHz',0):.0f}/{r.get('psd_100000Hz_nVrtHz',0):.0f}nV/rtHz")

sc = load("screen")
if sc:
    ops = {(r["deck"].split("_il")[0], r["iload"]): r for r in sc["screen_op"]}
    print("\nSCREEN variant: short_mA peak_mA start10u_peak_mA t90 vout5m idd0.1m_uA vns5m")
    for r in sc["screen_short"]:
        n = r["variant"]
        stt = next((x for x in sc["screen_startup"] if x["deck"] == f"scr_start_{n}_r10u"), {})
        op5 = ops.get((f"scr_op_{n}", "5m"), {}); op01 = ops.get((f"scr_op_{n}", "0.1m"), {})
        op8 = ops.get((f"scr_op_{n}", "8m"), {})
        print(f"  {n:38s} short={r.get('idd_short_mA',0):6.2f} peak={r.get('idd_peak_mA',0):7.1f} "
              f"startpk={stt.get('idd_peak_mA',0):6.1f} t90={stt.get('t90_us',0):6.1f}us "
              f"vout5={op5.get('vout_V',0):.4f} vout8={op8.get('vout_V',0):.4f} "
              f"idd01={op01.get('idd_uA',0):.0f}uA vns5={op5.get('vns_V',0):.3f} vgc5={op5.get('vgc_V',0):.3f}")
    for r in sc.get("ss_startup", []):
        print(f"  SS {r['deck']} peak={r.get('idd_peak_mA'):.1f}mA t90={r.get('t90_us'):.1f}us "
              f"settle10={r.get('settle10mV_us'):.1f}us params={r.get('params')}")

q = load("qual")
if q:
    lim = [r for r in q["ac"] if r["variant"] == "lim" and r["iload"] in ("0", "0.05m", "0.5m", "5m")]
    S["qual_lim_ac"] = {"psrr_min_worst": min(r["psrr_min_dB"] for r in lim),
                        "peak_max": max(r["cl_peak_dB_rel"] for r in lim),
                        "pm_min_light": min([r["pm_deg_inj"] for r in lim
                                             if r["pm_deg_inj"] is not None] or [None]),
                        "vout_range": [min(r["vout_V"] for r in lim), max(r["vout_V"] for r in lim)]}
    print("\nQUAL lim AC", S["qual_lim_ac"])
    for r in q["ac"]:
        if r["iload"] in ("8m", "10m", "12m", "15m"):
            print(f"  loadceil {r['corner']} il={r['iload']} {r['variant']} vout={r['vout_V']:.4f} "
                  f"idd={r['idd_uA']/1e3:.2f}mA psrrmin={r['psrr_min_dB']:.1f}")
    for r in q["dropout"]:
        print(f"  dropout {r['corner']} il={r['iload']} {r['variant']} "
              f"vdd@50mVdroop={r['vdd_at_50mV_droop_V']} vout@3.0={r['vout_at_3p0_V']:.4f}")
    for r in q["step"]:
        print(f"  step {r['corner']} {r['variant']} {r['il0']}->{r['il1']} dip={r['dip_mV']:.1f} "
              f"ov={r['overshoot_mV']:.1f}mV settle1mV={r['settle1mV_us']:.1f}us iddpk={r['idd_peak_mA']:.1f}mA")

tr = load("tran")
if tr:
    print("\nSTARTUP (variant corner il ramp: peak_mA t90 settle10 ov_mV charge_uC)")
    for r in tr["startup"]:
        print(f"  {r['variant']} {r['corner']} il={r['iload']} r={r['ramp_us']}u "
              f"pk={r['idd_peak_mA']:.1f} t90={r.get('t90_us')} settle10={r.get('settle10mV_us')} "
              f"ov={r.get('overshoot_mV'):.2f} Q={r.get('charge_uC'):.2f}")
    print("PREBIAS")
    for r in tr["prebias"]:
        print(f"  {r['variant']} {r['corner']} pre={r['prebias_V']} pk={r['idd_peak_mA']:.1f} "
              f"min={r['idd_min_mA']:.2f}mA vpeak={r['vout_peak_V']:.3f} settle10={r.get('settle10mV_us')} "
              f"vfinal={r.get('vout_final_V'):.4f}")
    print("SHORT")
    for r in tr["short"]:
        print(f"  {r['variant']} {r['corner']} Rsh={r['rshort_ohm']} idd_short={r['idd_short_mA']:.2f}mA "
              f"peak={r['idd_peak_mA']:.1f} t>20mA={r.get('t_idd_gt20mA_us')}us "
              f"Q20-40u={r.get('excess_charge_20_40u_uC'):.3f}uC vshort={r['vout_short_V']:.3f} "
              f"Ppass~{r.get('p_pass_short_mW_E'):.0f}mW rec10={r['recover10mV_us_after_release']:.1f}us "
              f"ovrec={r['overshoot_rec_mV']:.2f}mV")
    S["short_mc"] = tr.get("short_mc_summary", {})
    for c, s in S["short_mc"].items():
        print(f"  shortMC {c} lim n={s['idd_short_mA']['n']} idd_short mean={s['idd_short_mA']['mean']:.2f} "
              f"sig={s['idd_short_mA']['sigma']:.2f} min={s['idd_short_mA']['min']:.2f} "
              f"max={s['idd_short_mA']['max']:.2f}mA peakmax={s['idd_peak_mA']['max']:.1f}")
    print("BROWNOUT")
    for r in tr["brownout"]:
        print(f"  {r['variant']} il={r['iload']} dip={r['vdip_V']}V/{r['tdip_us']}u "
              f"vmin={r['vout_min_V']:.3f} vpeak={r['vout_peak_V']:.3f} pk={r['idd_peak_mA']:.1f}mA "
              f"min={r['idd_min_mA']:.2f} rec10={r['recover10mV_us']:.1f}us")

json.dump(S, open(f"{OUT}/results/summary095.json", "w"), indent=1)
print("\nWROTE results/summary095.json")
