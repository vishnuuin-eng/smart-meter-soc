#!/usr/bin/env python3
"""Mission091 analysis -> results/results091.json. [M]/[E]/[U] as 090."""
import json, math, pathlib, re
import numpy as np
M = pathlib.Path(__file__).parent.parent; REC = M.parent

def parse_raw(path):
    lines = path.read_text(errors="ignore").splitlines(); vars_ = []; i = 0
    while i < len(lines):
        if lines[i].startswith("Variables:"):
            i += 1
            while i < len(lines) and not lines[i].startswith("Values:"):
                p = lines[i].split()
                if len(p) >= 2: vars_.append(p[1])
                i += 1
            break
        i += 1
    vals = []; row = []
    for ln in lines[i+1:]:
        p = ln.split()
        if not p: continue
        try: nums = [float(x) for x in p]
        except Exception: continue
        row = nums[1:] if len(row) == 0 and len(nums) >= 2 else row + nums
        if len(row) >= len(vars_): vals.append(row[:len(vars_)]); row = []
    a = np.array(vals); return {v: a[:, j] for j, v in enumerate(vars_)}

def psd_integ(f, psd, f1, f2):
    m = (f >= f1) & (f <= f2); return float(np.sqrt(np.trapz(psd[m], f[m])) * 1e6)
def fold_residual(f, psd, fc=409600.0, f1=1, f2=500):
    fb = np.linspace(f1, f2, 200); sb = np.zeros_like(fb)
    for k in (1, 3, 5, 7):
        w = 8 / (math.pi**2 * k**2)
        sb += w * (np.interp(k*fc+fb, f, psd) + np.interp(k*fc-fb, f, psd)) / 2
    return float(np.sqrt(np.trapz(sb, fb)) * 1e6)

def noise_stats(name):
    a = np.loadtxt(M / f"raw/{name}.txt"); f = a[:, 0]; ino = a[:, 5]**2
    ac = np.loadtxt(M / f"raw/{name}_ac.txt"); fa, vm = ac[:, 0], ac[:, 4]
    g50 = float(np.interp(50, fa, vm)); above = fa[vm > g50 / math.sqrt(2)]
    log = (M / f"logs/{name}.log").read_text()
    idd = re.search(r'i\(vdd\)\s*=\s*([-+.0-9eE]+)', log)
    return dict(inref_unchopped_uV=round(psd_integ(f, ino, 1, 500), 3),
        psd_fc_nVrtHz=round(float(np.interp(409600, f, np.sqrt(ino))) * 1e9, 2),
        fold_resid_uV=round(fold_residual(f, ino), 4),
        ac_gain_50Hz=round(g50, 3),
        ac_bw_kHz=round(float(above.max())/1e3, 1) if len(above) else None,
        idd_uA=round(abs(float(idd.group(1)))*1e6, 1) if idd else None)

def crossings(t, v, thr, t0=19.53125e-6):
    m = t >= t0; tt, vv = t[m]*1e6, v[m]; out = []
    for i in range(1, len(tt)):
        if (vv[i-1]-thr)*(vv[i]-thr) < 0:
            frac = (thr-vv[i-1])/(vv[i]-vv[i-1])
            out.append((round(float(tt[i-1]+frac*(tt[i]-tt[i-1])), 4),
                        'up' if vv[i] > vv[i-1] else 'dn'))
    return out

def tran_stats(name):
    dd = parse_raw(M / f"raw/{name}.raw"); t, vv = dd["time"], dd["v(out)"]
    m = t >= 19.53125e-6
    bounds = [1.162703e-6 + k*1.220703e-6 for k in range(16, 20)]
    samp = [float(np.interp(b-50e-9, t, vv)) for b in bounds]
    mean = float(np.mean(vv[m]))
    terms = np.vstack([dd[k] for k in
        ("v(inp)", "v(inn)", "v(xpga.g1)", "v(xpga.g2)", "v(xbuf.g1)", "v(xbuf.g2)")])
    ckeys = [k for k in ("v(chn)", "v(chn_b)", "v(chp)", "v(chp_b)") if k in dd]
    clocks = np.vstack([dd[k] for k in ckeys])
    def oxide(mask):
        hi = clocks[:, mask].max(axis=0); lo = clocks[:, mask].min(axis=0)
        tmin = terms[:, mask].min(axis=0); tmax = terms[:, mask].max(axis=0)
        return float(max(np.max(hi - tmin), np.max(tmax - lo)))
    tu0 = np.linspace(19.53125e-6, 24.4140625e-6, 8192, endpoint=False)
    vu0 = np.interp(tu0, t, vv)
    st = dict(mean=mean, ripple_mV=float((vv[m].max()-vv[m].min())*1e3),
        ripple_rms_mV=float(np.std(vu0)*1e3),
        idd_mA=float(-np.mean(dd["i(vdd)"][m])*1e3),
        settle_dev_uV_inref=round(max(abs(s-mean) for s in samp)/8*1e6, 1),
        oxide_bound_all_V=round(oxide(np.ones_like(t, bool)), 3),
        oxide_bound_settled_V=round(oxide(m), 3),
        clock_range_V=[round(float(clocks.min()), 3), round(float(clocks.max()), 3)],
        clock_range_settled_V=[round(float(clocks[:, m].min()), 3),
                               round(float(clocks[:, m].max()), 3)])
    # plateau + droop: settled window, phase A centre samples
    # phase A on: chn high; sample chn/chp_b at 0.2/0.6/1.0us into A phases
    def at(node, tq): return float(np.interp(tq, t, dd[node]))
    # A-phase start (chn rise) approx 19.53125+... use fixed grid: A centres
    # ideal A on [k*2.441406, +1.162703]; sample k=8,9
    pl = {}
    for node in ("v(chn)", "v(chp_b)", "v(chn_b)", "v(chp)"):
        vals = []
        for k in (8, 9):
            base = k*2.441406e-6
            vals.append([at(node, base+dt) for dt in (0.2e-6, 0.6e-6, 1.05e-6)])
        pl[node] = [[round(x, 3) for x in row] for row in vals]
    st["plateau_samples_V"] = pl
    st["edges_us"] = {n: crossings(t, dd[n], thr) for n, thr in
                      (("v(chn)", 2.0), ("v(chn_b)", 2.0), ("v(chp)", 1.3),
                       ("v(chp_b)", 1.3), ("v(chbr)", 0.8)) if n in dd}
    # driver oxide (integrated): A/B drv_n + drv_p device terminal sets
    if "v(xdrvna.t)" in dd:
        z = np.zeros_like(t); vdd_n = dd["v(vdd)"]
        devs = {}
        for ph, cmd, cmdb, chn, chp in (
                ("A", "v(cmda)", "v(cmda_b)", "v(chn)", "v(chp_b)"),
                ("B", "v(cmdb)", "v(cmdb_b)", "v(chn_b)", "v(chp)")):
            tn, bn = dd[f"v(xdrvn{ph.lower()}.t)"], dd[f"v(xdrvn{ph.lower()}.b)"]
            up, cp = dd[f"v(xdrvp{ph.lower()}.u)"], dd[f"v(xdrvp{ph.lower()}.c)"]
            devs[f"drvn{ph}_preB"] = (dd[cmd], tn)      # gate cmd, src t (bound)
            devs[f"drvn{ph}_link"] = (dd[cmdb], tn)
            devs[f"drvn{ph}_pd"] = (dd[cmdb], dd[chn])
            devs[f"drvn{ph}_bcl"] = (dd[cmdb], bn)
            devs[f"drvp{ph}_pu"] = (dd[cmd], dd[chp])
            devs[f"drvp{ph}_link"] = (dd[cmd], up)
            devs[f"drvp{ph}_upd"] = (dd[cmdb], up)
            devs[f"drvp{ph}_cpreB"] = (dd[cmd], cp)
        st["driver_oxide_max_all_V"] = round(max(
            float(np.max(np.abs(g-s))) for g, s in devs.values()), 3)
        st["driver_oxide_max_settled_V"] = round(max(
            float(np.max(np.abs((g-s)[m]))) for g, s in devs.values()), 3)
        st["driver_oxide_per_dev_V"] = {k: round(float(np.max(np.abs(g-s))), 3)
                                        for k, (g, s) in devs.items()}
    # boxcar demod [E on M]
    tu = tu0; vu = vu0; per = 4096
    bc = np.convolve(np.concatenate([vu, vu]), np.ones(per)/per, mode="valid")[:len(vu)]
    st.update(boxcar_resid_mVpp=round(float((bc.max()-bc.min())*1e3), 4),
              endphase_spread_mV=round((max(samp)-min(samp))*1e3, 3))
    return st

def gain_metrics(st):
    gp = (st[20]["mean"]-st[0]["mean"])/.02; gm = (st[-20]["mean"]-st[0]["mean"])/-.02
    d = dict(gain_avg=round((gp+gm)/2, 4),
        gain_err_pct=round(((gp+gm)/2/-8-1)*100, 3),
        asym_pct=round(abs(gp-gm)/8*100, 3),
        offset_inref_uV=round((st[0]["mean"]-1.45)*1e6/8, 1),
        ripple_pp_mV=round(st[20]["ripple_mV"], 2),
        ripple_rms_mV=round(st[20]["ripple_rms_mV"], 3),
        ripple0_pp_mV=round(st[0]["ripple_mV"], 2),
        boxcar_resid_mVpp_dvp20=st[20]["boxcar_resid_mVpp"],
        boxcar_resid_mVpp_dv0=st[0]["boxcar_resid_mVpp"],
        endphase_spread_mV_dvp20=st[20]["endphase_spread_mV"],
        idd_mA=round(st[0]["idd_mA"], 4),
        settle_dev_uV_inref_max=max(st[dv]["settle_dev_uV_inref"] for dv in st),
        oxide_bound_all_V=max(st[dv]["oxide_bound_all_V"] for dv in st),
        oxide_bound_settled_V=max(st[dv]["oxide_bound_settled_V"] for dv in st),
        clock_range_settled_V=[min(st[dv]["clock_range_settled_V"][0] for dv in st),
                               max(st[dv]["clock_range_settled_V"][1] for dv in st)],
        plateau_samples_V_dvp20=st[20].get("plateau_samples_V"),
        edges_us_dvp20=st[20].get("edges_us"))
    if "driver_oxide_max_all_V" in st[0]:
        d["driver_oxide_max_all_V"] = max(st[dv]["driver_oxide_max_all_V"] for dv in st)
        d["driver_oxide_max_settled_V"] = max(
            st[dv]["driver_oxide_max_settled_V"] for dv in st)
    return d

def dvtag(dv): return "dc0" if dv == 0 else (f"dcp{dv}" if dv > 0 else f"dcm{-dv}")
def group(prefix, corner):
    if all((M / f"raw/{prefix}_{corner}_{dvtag(dv)}.raw").exists() for dv in (-20, 0, 20)):
        st = {dv: tran_stats(f"{prefix}_{corner}_{dvtag(dv)}") for dv in (-20, 0, 20)}
        return gain_metrics(st)
    return None

out = {"meta": dict(candidate="w1.25 Rf16510 real bootstrap driver integrated",
                    gate=dict(fold_uV_max=0.55, asym_pct_max=0.5,
                              gain_err_pct_abs_max=2.0, sndr20_dB_min=85.0))}
# variants tt27
for var in ("base", "diag", "v1", "v1m10", "v1p15", "v1p5", "v1p8", "v1p11", "v2", "v2m10", "v3", "v3b"):
    g = group(f"pga_{var}", "tt27")
    if g: out[f"variant_{var}_tt27"] = g
# v2 + base corners
for var in ("v1p8", "v1p11", "v1p8d", "vweak", "vnonov", "v2", "base"):
    cc = {}
    for corner in ("ss105", "ssm40", "tt27", "ffm40"):
        g = group(f"pga_{var}", corner)
        if g: cc[corner] = g
    if cc: out[f"{var}_corners"] = cc
# noise + gate
if (M / "raw/pganoise_v2lift_ss105_f1.txt").exists():
    out["noise_v2lift_ss105_f1"] = noise_stats("pganoise_v2lift_ss105_f1")
if "vnonov_corners" in out and len(out["vnonov_corners"]) == 4:
    cc = out["vnonov_corners"]
    gate = dict(asym_max_pct=max(v["asym_pct"] for v in cc.values()),
                asym_pass=bool(max(v["asym_pct"] for v in cc.values()) <= 0.5),
                gain_err_max_pct=max(abs(v["gain_err_pct"]) for v in cc.values()),
                gain_pass=bool(max(abs(v["gain_err_pct"]) for v in cc.values()) <= 2.0))
    if "noise_v2lift_ss105_f1" in out:
        adc086 = json.load(open(REC/"mission086_analog/results/results086_adc.json"))["sndr500_behavioural"]
        adc20 = 0.020/math.sqrt(2)/10**(adc086["amp20mV_g8_select_ktc2_inW4_fold_ref30"]["median"]/20)*1e6
        fold = out["noise_v2lift_ss105_f1"]["fold_resid_uV"]
        tot = math.sqrt(fold**2 + adc20**2)
        gate.update(fold_uV=fold, fold_pass=bool(fold <= 0.55),
                    sndr20_dB_E=round(20*math.log10(0.020/math.sqrt(2)*1e6/tot), 2),
                    adc_side_uV=round(adc20, 4))
        gate["sndr_pass"] = bool(gate["sndr20_dB_E"] >= 85.0)
        gate["ALL_PASS"] = bool(all(gate[k] for k in
                                    ("fold_pass", "asym_pass", "gain_pass", "sndr_pass")))
    out["gate_candidate_integrated"] = gate

# THD
def thd_chop(name, fin=25600):
    dd = parse_raw(M / f"raw/{name}.raw"); t, vv = dd["time"], dd["v(out)"]
    Tchop = 2.44140625e-6; T = 1.0/fin; t1 = t.max() - 2*T
    edges = np.arange(math.ceil(t1/Tchop)*Tchop, t.max(), Tchop); seq = []
    for a, b in zip(edges[:-1], edges[1:]):
        mm = (t >= a) & (t < b)
        if mm.sum() > 10: seq.append(np.mean(vv[mm]))
    seq = np.array(seq); seq = seq - seq.mean(); n = len(seq)
    X = np.fft.rfft(seq * np.hanning(n)); k1 = int(round(n * Tchop / T))
    fund = abs(X[k1])
    harms = {f"H{k}": round(float(20*math.log10(abs(X[k*k1])/fund)), 1)
             for k in range(2, 6) if k*k1 < len(X)}
    thd = math.sqrt(sum((abs(X[k*k1])/fund)**2 for k in range(2, 6) if k*k1 < len(X)))
    return dict(n_periods=int(n), harm_dBc=harms, thd_pct=round(float(thd*100), 4),
                thd_dB=round(float(20*math.log10(thd)), 1) if thd > 0 else None,
                fund_mVpk_est=round(float(2*fund/np.sum(np.hanning(n)))*1e3, 2),
                note="period-mean demod, Hann FFT, last 2 cycles, driver integrated [M+E]")
thd = {}
for corner in ("tt27", "ss105"):
    n = f"thd_chop_{corner}_a20m"
    if (M / f"raw/{n}.raw").exists(): thd[n] = thd_chop(n)
out["thd_driver_integrated"] = thd

# MC
mc = {}
for corner, nseed in (("tt27", 8), ("ss105", 6)):
    rows = []
    for seed in range(1, nseed+1):
        g = group(f"pga_mc_{corner}_s{seed}", "") if False else None
        names = {dv: f"pga_mc_{corner}_s{seed}_{dvtag(dv)}" for dv in (-20, 0, 20)}
        if all((M / f"raw/{n}.raw").exists() for n in names.values()):
            st = {dv: tran_stats(names[dv]) for dv in names}
            gg = gain_metrics(st); gg["seed"] = seed
            for k in ("plateau_samples_V_dvp20", "edges_us_dvp20"): gg.pop(k, None)
            rows.append(gg)
    if rows:
        def stats(key):
            v = np.array([r[key] for r in rows], float)
            return dict(mean=round(float(v.mean()), 4),
                        sd=round(float(v.std(ddof=1)), 4) if len(v) > 1 else None,
                        min=round(float(v.min()), 4), max=round(float(v.max()), 4))
        mc[corner] = dict(n=len(rows), per_seed=rows,
            gain_err_pct=stats("gain_err_pct"), asym_pct=stats("asym_pct"),
            offset_inref_uV=stats("offset_inref_uV"),
            ripple_pp_mV=stats("ripple_pp_mV"),
            note="transistor mismatch only (sw_stat_mismatch=1, global=0, seeds 2001+), "
                 "driver integrated; Rf/R1/Cfb ideal [U], fold MC NOT_RUN")
out["mc_mismatch_driver"] = mc

# standalone / startup / ron (adapted 090)
def drv_stats(name, startup=False):
    dd = parse_raw(M / f"raw/{name}.raw"); t = dd["time"]
    m = t >= (20e-6 if startup else 19.53125e-6); res = {}
    for node in ("v(chn)", "v(chn_b)", "v(chp)", "v(chp_b)"):
        v = dd[node][m]
        res[node] = dict(min_V=round(float(v.min()), 3), max_V=round(float(v.max()), 3),
                         mean_V=round(float(v.mean()), 3))
    for node in ("v(chn)", "v(chp)"):
        v = np.sort(dd[node][m]); k = max(1, len(v)//10)
        res[node]["plateau_hi_V"] = round(float(np.median(v[-k:])), 3)
        res[node]["plateau_lo_V"] = round(float(np.median(v[:k])), 3)
    res["idd_uA_settled"] = round(float(-np.mean(dd["i(vdd)"][m])*1e6), 3)
    def node(nm): return dd[nm] if nm in dd else np.zeros_like(t)
    vdd_n = node("v(vdd)"); cmdb = node("v(cmda_b)")
    devs = {
        "drvnA_preB": (node("v(cmda)"), node("v(xdrvna.t)")),
        "drvnA_link": (cmdb, node("v(xdrvna.t)")),
        "drvnA_pd": (cmdb, node("v(chn)")),
        "drvnA_bcl": (cmdb, node("v(xdrvna.b)")),
        "drvpA_pu": (node("v(cmda)"), node("v(chp_b)")),
        "drvpA_link": (node("v(cmda)"), node("v(xdrvpa.u)")),
        "drvpA_upd": (cmdb, node("v(xdrvpa.u)")),
        "drvpA_cpreB": (node("v(cmda)"), node("v(xdrvpa.c)")),
        "drvnA_pgcl": (cmdb, node("v(xdrvna.pg)")),
        "drvpA_pg2cl": (node("v(cmda)"), node("v(xdrvpa.pg2)")),
    }
    ox = {dn: dict(max_abs_Vg_terminal_V=round(float(np.max(np.abs(g-s))), 3),
                   settled_V=round(float(np.max(np.abs((g-s)[m]))), 3))
          for dn, (g, s) in devs.items()}
    res["driver_oxide_gate_terminal"] = ox
    res["driver_oxide_max_all_V"] = max(v["max_abs_Vg_terminal_V"] for v in ox.values())
    src = node("v(src)") if "v(src)" in dd else np.full_like(t, 1.45)
    res["tg_oxide_max_all_V"] = round(float(max(
        np.max(np.abs(dd["v(chn)"]-src)), np.max(np.abs(dd["v(chp_b)"]-src)))), 3)
    res["tg_oxide_max_settled_V"] = round(float(max(
        np.max(np.abs((dd["v(chn)"]-src)[m])),
        np.max(np.abs((dd["v(chp_b)"]-src)[m])))), 3)
    res["clock_absmax_V"] = round(float(max(np.max(np.abs(dd[n])) for n in
        ("v(chn)", "v(chn_b)", "v(chp)", "v(chp_b)"))), 3)
    return res

drv = {}
for corner in ("ss105", "ssm40", "tt27", "ffm40"):
    n = f"drv_sa_{corner}"
    if (M / f"raw/{n}.raw").exists(): drv[n] = drv_stats(n)
for corner in ("tt27", "ffm40", "ss105"):
    n = f"drv_startup_{corner}"
    if (M / f"raw/{n}.raw").exists(): drv[n] = drv_stats(n, startup=True)
out["bootstrap_standalone_cand"] = drv

ron = {}
for corner in ("ss105", "tt27"):
    n = f"drv_ron_{corner}"
    if not (M / f"raw/{n}.raw").exists(): continue
    dd = parse_raw(M / f"raw/{n}.raw"); t = dd["time"]; rows = []
    for i, vcm in enumerate(np.arange(0.5, 2.51, 0.25)):
        t0 = (i*4 + 3) * 2.44140625e-6
        mm = (t >= t0 + 0.3e-6) & (t <= t0 + 1.0e-6)
        cur = float(np.mean(np.abs(dd["i(vdrn)"][mm])))
        rows.append(dict(vcm_V=round(float(vcm), 2),
                         ron_per_tg_ohm=round(0.04/cur, 1) if cur > 0 else None,
                         chn_V=round(float(np.mean(dd["v(chn)"][mm])), 3),
                         chp_b_V=round(float(np.mean(dd["v(chp_b)"][mm])), 3)))
    r = [x["ron_per_tg_ohm"] for x in rows if x["ron_per_tg_ohm"]]
    ron[corner] = dict(per_vcm=rows,
                       ron_max_min_ratio=round(max(r)/min(r), 3) if r else None)
out["bootstrap_ron_cand"] = ron

json.dump(out, open(M / "results/results091.json", "w"), indent=1)
for k, v in out.items():
    if k == "mc_mismatch_driver":
        print(k, {c: {kk: vv for kk, vv in d.items() if kk != "per_seed"}
                  for c, d in v.items()})
    elif isinstance(v, dict):
        print(k, json.dumps(v)[:1600])
