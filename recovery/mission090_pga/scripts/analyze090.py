#!/usr/bin/env python3
"""Mission090 analysis: parse raw decks -> results/results090.json.
[M] measured from ngspice raw; [E] arithmetic on measured; [U] idealised."""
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
    if "v(lpf)" in dd:
        lv = dd["v(lpf)"][m]
        st.update(lpf_mean_V=round(float(np.mean(lv)), 5),
                  lpf_ripple_mVpp=round(float((lv.max()-lv.min())*1e3), 4),
                  lpf_ripple_rms_mV=round(float(np.std(lv)*1e3), 4))
    # boxcar demod [E on M waveform]: 1-chop-period moving average, last 2 periods
    tu = np.linspace(19.53125e-6, 24.4140625e-6, 8192, endpoint=False)
    vu = np.interp(tu, t, vv)
    per = 4096  # samples per chop period in tu grid
    kern = np.ones(per) / per
    bc = np.convolve(np.concatenate([vu, vu]), kern, mode="valid")[:len(vu)]
    # window-length error scenarios [E]: averaging window 0.99/1.01 chop period
    bc_err = {}
    for frac in (0.99, 1.01, 0.95):
        k2 = int(round(per*frac)); kern2 = np.ones(k2)/k2
        b2 = np.convolve(np.concatenate([vu, vu]), kern2, mode="valid")[:len(vu)]
        bc_err[f"win{frac}"] = round(float((b2.max()-b2.min())*1e3), 4)
    st.update(boxcar_resid_mVpp=round(float((bc.max()-bc.min())*1e3), 4),
              boxcar_winerr_mVpp=bc_err,
              boxcar_mean_V=round(float(np.mean(bc)), 5),
              endphase_samp_mV=[round(s*1e3, 3) for s in samp],
              endphase_spread_mV=round((max(samp)-min(samp))*1e3, 3))
    return st

def gain_metrics(st):
    gp = (st[20]["mean"]-st[0]["mean"])/.02; gm = (st[-20]["mean"]-st[0]["mean"])/-.02
    return dict(gain_avg=round((gp+gm)/2, 4),
        gain_err_pct=round(((gp+gm)/2/-8-1)*100, 3),
        asym_pct=round(abs(gp-gm)/8*100, 3),
        offset_inref_uV=round((st[0]["mean"]-1.45)*1e6/8, 1),
        ripple_pp_mV=round(st[20]["ripple_mV"], 2),
        ripple_rms_mV=round(st[20]["ripple_rms_mV"], 3),
        ripple0_pp_mV=round(st[0]["ripple_mV"], 2),
        boxcar_resid_mVpp_dvp20=st[20]["boxcar_resid_mVpp"],
        boxcar_winerr_mVpp_dvp20=st[20].get("boxcar_winerr_mVpp"),
        boxcar_resid_mVpp_dv0=st[0]["boxcar_resid_mVpp"],
        endphase_spread_mV_dvp20=st[20]["endphase_spread_mV"],
        idd_mA=round(st[0]["idd_mA"], 4),
        settle_dev_uV_inref_max=max(st[dv]["settle_dev_uV_inref"] for dv in st),
        oxide_bound_all_V=max(st[dv]["oxide_bound_all_V"] for dv in st),
        oxide_bound_settled_V=max(st[dv]["oxide_bound_settled_V"] for dv in st),
        clock_range_settled_V=[min(st[dv]["clock_range_settled_V"][0] for dv in st),
                               max(st[dv]["clock_range_settled_V"][1] for dv in st)])

def dvtag(dv): return "dc0" if dv == 0 else (f"dcp{dv}" if dv > 0 else f"dcm{-dv}")
out = {"meta": dict(baseline="089 boost09_w10", rf_recentred_ohm=16470,
                    rf_change_pct=2.938,
                    gate=dict(fold_uV_max=0.55, asym_pct_max=0.5,
                              gain_err_pct_abs_max=2.0, sndr20_dB_min=85.0))}

# recentre
if (M / "raw/pganoise_rec_ss105_f1.txt").exists():
    out["noise_rec_ss105_f1"] = noise_stats("pganoise_rec_ss105_f1")
rec = {}
for corner in ("ss105", "ssm40", "tt27", "ffm40"):
    if all((M / f"raw/pga_rec_{corner}_{dvtag(dv)}.raw").exists() for dv in (-20, 0, 20)):
        st = {dv: tran_stats(f"pga_rec_{corner}_{dvtag(dv)}") for dv in (-20, 0, 20)}
        rec[corner] = gain_metrics(st)
out["recentre_tran"] = rec
if rec and "noise_rec_ss105_f1" in out:
    adc086 = json.load(open(REC/"mission086_analog/results/results086_adc.json"))["sndr500_behavioural"]
    adc20 = 0.020/math.sqrt(2)/10**(adc086["amp20mV_g8_select_ktc2_inW4_fold_ref30"]["median"]/20)*1e6
    fold = out["noise_rec_ss105_f1"]["fold_resid_uV"]
    tot = math.sqrt(fold**2 + adc20**2)
    sndr = round(20*math.log10(0.020/math.sqrt(2)*1e6/tot), 2)
    out["gate_recentre"] = dict(
        fold_uV=fold, fold_pass=bool(fold <= 0.55),
        asym_max_pct=max(v["asym_pct"] for v in rec.values()),
        asym_pass=bool(max(v["asym_pct"] for v in rec.values()) <= 0.5),
        gain_err_max_pct=max(abs(v["gain_err_pct"]) for v in rec.values()),
        gain_pass=bool(max(abs(v["gain_err_pct"]) for v in rec.values()) <= 2.0),
        sndr20_dB_E=sndr, sndr_pass=bool(sndr >= 85.0),
        adc_side_uV=round(adc20, 4))
    out["gate_recentre"]["ALL_PASS"] = bool(all(
        out["gate_recentre"][k] for k in ("fold_pass", "asym_pass", "gain_pass", "sndr_pass")))

for tag, corners in (("rec269", ("ss105","ssm40","ffm40")),
                     ("w125", ("ss105","ssm40","tt27","ffm40"))):
    vd = {}
    for corner in corners:
        if all((M / f"raw/pga_{tag}_{corner}_{dvtag(dv)}.raw").exists() for dv in (-20,0,20)):
            st = {dv: tran_stats(f"pga_{tag}_{corner}_{dvtag(dv)}") for dv in (-20,0,20)}
            vd[corner] = gain_metrics(st)
    out[f"variant_{tag}_tran"] = vd
if (M / "raw/pganoise_w125_ss105_f1.txt").exists():
    out["noise_w125_ss105_f1"] = noise_stats("pganoise_w125_ss105_f1")

# cfb variants + passive LPF
cfb = {}
for tag in ("cfb220", "cfb470"):
    for corner in ("ss105", "ffm40"):
        if all((M / f"raw/pga_{tag}_{corner}_{dvtag(dv)}.raw").exists() for dv in (-20, 0, 20)):
            st = {dv: tran_stats(f"pga_{tag}_{corner}_{dvtag(dv)}") for dv in (-20, 0, 20)}
            cfb[f"{tag}_{corner}"] = gain_metrics(st)
out["cfb_tran"] = cfb
if (M / "raw/pganoise_cfb220_ss105_f1.txt").exists():
    out["noise_cfb220_ss105_f1"] = noise_stats("pganoise_cfb220_ss105_f1")
lpf = {}
for corner in ("ss105", "ffm40"):
    n = f"pga_lpfrc_{corner}_dcp20"
    if (M / f"raw/{n}.raw").exists():
        lpf[corner] = tran_stats(n)
out["passive_rc_lpf_tran"] = {k: {x: v[x] for x in v if x != "mean"} for k, v in lpf.items()}

# THD
def thd_chop(name, amp, fin):
    dd = parse_raw(M / f"raw/{name}.raw"); t, vv = dd["time"], dd["v(out)"]
    Tchop = 2.44140625e-6; T = 1.0/fin
    # period-mean sequence over last 2 sine cycles
    t1 = t.max() - 2*T
    edges = np.arange(math.ceil(t1/Tchop)*Tchop, t.max(), Tchop)
    seq = []
    for a, b in zip(edges[:-1], edges[1:]):
        m = (t >= a) & (t < b)
        if m.sum() > 10: seq.append(np.mean(vv[m]))
    seq = np.array(seq); seq = seq - seq.mean()
    n = len(seq)
    X = np.fft.rfft(seq * np.hanning(n))
    # fundamental bin: cycles in seq = n*Tchop/T
    k1 = int(round(n * Tchop / T))
    fund = abs(X[k1])
    harms = {f"H{k}": round(float(20*math.log10(abs(X[k*k1])/fund)), 1)
             for k in range(2, 6) if k*k1 < len(X)}
    thd = math.sqrt(sum((abs(X[k*k1])/fund)**2 for k in range(2, 6) if k*k1 < len(X)))
    return dict(n_periods=int(n), fund_bin=k1, harm_dBc=harms,
                thd_pct=round(float(thd*100), 4),
                thd_dB=round(float(20*math.log10(thd)), 1) if thd > 0 else None,
                fund_mVpk_est=round(float(2*fund/np.sum(np.hanning(n)))*1e3, 2),
                note="period-mean demod, Hann FFT, last 2 cycles [M waveform, E demod]")
def thd_static(name, amp, fin):
    dd = parse_raw(M / f"raw/{name}.raw"); t, vv = dd["time"], dd["v(out)"]
    T = 1.0/fin; t1 = t.max() - 4*T
    tu = np.linspace(t1, t.max(), 8192, endpoint=False)
    vu = np.interp(tu, t, vv); vu = vu - vu.mean()
    X = np.fft.rfft(vu); k1 = 4
    fund = abs(X[k1])
    harms = {f"H{k}": round(float(20*math.log10(abs(X[k*k1])/fund)), 1) for k in range(2, 8)}
    thd = math.sqrt(sum((abs(X[k*k1])/fund)**2 for k in range(2, 8)))
    return dict(harm_dBc=harms, thd_pct=round(float(thd*100), 5),
                thd_dB=round(float(20*math.log10(thd)), 1) if thd > 0 else None,
                fund_mVpk=round(float(2*fund/len(vu))*1e3, 2))
thd = {}
for name, amp, fin, fn in [
        ("thd_chop_tt27_a20m", .02, 25600, thd_chop),
        ("thd_chop_ss105_a20m", .02, 25600, thd_chop),
        ("thd_chop_tt27_a100m", .1, 25600, thd_chop),
        ("thd_static_tt27_a20m", .02, 500, thd_static),
        ("thd_static_tt27_a100m", .1, 500, thd_static)]:
    if (M / f"raw/{name}.raw").exists():
        thd[name] = dict(amp_Vpk=amp, fin_Hz=fin, **fn(name, amp, fin))
out["thd"] = thd

# MC
mc = {}
for corner, nseed in (("tt27", 6), ("ss105", 4)):
    rows = []
    for seed in range(1, nseed+1):
        if all((M / f"raw/pga_mc_{corner}_s{seed}_{dvtag(dv)}.raw").exists()
               for dv in (-20, 0, 20)):
            st = {dv: tran_stats(f"pga_mc_{corner}_s{seed}_{dvtag(dv)}")
                  for dv in (-20, 0, 20)}
            g = gain_metrics(st); g["seed"] = seed; rows.append(g)
    if rows:
        def stats(key):
            v = np.array([r[key] for r in rows], float)
            return dict(mean=round(float(v.mean()), 4), sd=round(float(v.std(ddof=1)), 4)
                        if len(v) > 1 else None,
                        min=round(float(v.min()), 4), max=round(float(v.max()), 4))
        mc[corner] = dict(n=len(rows), per_seed=rows,
            gain_err_pct=stats("gain_err_pct"), asym_pct=stats("asym_pct"),
            offset_inref_uV=stats("offset_inref_uV"),
            ripple_pp_mV=stats("ripple_pp_mV"),
            note="transistor mismatch only (sw_stat_mismatch=1, global=0); "
                 "Rf/R1/Cfb ideal - resistor ratio mismatch NOT included [U]")
out["mc_mismatch"] = mc

# bootstrap driver
def drv_stats(name, startup=False):
    dd = parse_raw(M / f"raw/{name}.raw"); t = dd["time"]
    m = t >= (20e-6 if startup else 19.53125e-6)
    res = {}
    for node in ("v(chn)", "v(chn_b)", "v(chp)", "v(chp_b)"):
        v = dd[node][m]
        res[node] = dict(min_V=round(float(v.min()), 3), max_V=round(float(v.max()), 3),
                         mean_V=round(float(v.mean()), 3))
    # plateau levels: sample mid-phase A (t=20.5u) and mid-phase B (21.7u) approx
    # find plateau as median of top/bottom decile in settled window
    for node in ("v(chn)", "v(chp)"):
        v = np.sort(dd[node][m]); k = max(1, len(v)//10)
        res[node]["plateau_hi_V"] = round(float(np.median(v[-k:])), 3)
        res[node]["plateau_lo_V"] = round(float(np.median(v[:k])), 3)
    res["idd_mA_settled"] = round(float(-np.mean(dd["i(vdd)"][m])*1e3), 4)
    # oxide all-terminal for driver devices: node sets per device
    # drv_n A: pre(vdd,cmda,t,t) link(gn=chn,cmda_b,t,t) pd(chn,cmda_b,0,0) bcl(b,cmda_b,0,0)
    # drv_p A: pu(chp_b,cmda,vdd,vdd) link(chp_b,cmda,u,u) upd(u,cmda_b,0,u) cpre(vdd,cmda,c,vdd)
    def node(nm):
        return dd[nm] if nm in dd else np.zeros_like(t)
    vdd_n = node("v(vdd)")
    devs = {
        "drvnA_pre": (vdd_n, node("v(cmda)"), node("v(xdrvna.t)"), node("v(xdrvna.t)")),
        "drvnA_link": (node("v(chn)"), node("v(cmda)"), node("v(xdrvna.t)"), node("v(xdrvna.t)")),
        "drvnA_pd": (node("v(chn)"), node("v(cmda)"), np.zeros_like(t), np.zeros_like(t)),
        "drvnA_bcl": (node("v(xdrvna.b)"), node("v(cmda)"), np.zeros_like(t), np.zeros_like(t)),
        "drvpA_pu": (node("v(chp_b)"), node("v(cmda)"), vdd_n, vdd_n),
        "drvpA_link": (node("v(chp_b)"), node("v(cmda)"), node("v(xdrvpa.u)"), node("v(xdrvpa.u)")),
        "drvpA_upd": (node("v(xdrvpa.u)"), node("v(cmda)"), np.zeros_like(t), node("v(xdrvpa.u)")),
        "drvpA_cpre": (vdd_n, node("v(cmda)"), node("v(xdrvpa.c)"), vdd_n),
    }
    # note cmd_b = inverse of cmd approx; use vdd-cmd for gate of link/pd/bcl/upd
    cmdb = node("v(cmda_b)") if "v(cmda_b)" in dd else vdd_n - node("v(cmda)")
    devs["drvnA_link"] = (node("v(chn)"), cmdb,
                          node("v(xdrvna.t)"), node("v(xdrvna.t)"))
    devs["drvnA_pd"] = (node("v(chn)"), cmdb,
                        np.zeros_like(t), np.zeros_like(t))
    devs["drvnA_bcl"] = (node("v(xdrvna.b)"), cmdb,
                         np.zeros_like(t), np.zeros_like(t))
    devs["drvpA_upd"] = (node("v(xdrvpa.u)"), cmdb,
                         np.zeros_like(t), node("v(xdrvpa.u)"))
    ox = {}
    for dn, (d, g, s, b) in devs.items():
        ox[dn] = dict(
            max_abs_Vgs_V=round(float(np.max(np.abs(g - s))), 3),
            max_abs_Vgd_V=round(float(np.max(np.abs(g - d))), 3),
            max_abs_Vgb_V=round(float(np.max(np.abs(g - b))), 3),
            max_abs_Vds_V=round(float(np.max(np.abs(d - s))), 3),
            max_abs_Vgs_settled_V=round(float(np.max(np.abs((g - s)[m]))), 3),
            max_abs_Vgd_settled_V=round(float(np.max(np.abs((g - d)[m]))), 3))
    res["driver_oxide_alltime"] = ox
    res["driver_oxide_max_all_V"] = max(
        max(v[k] for k in v if "settled" not in k) for v in ox.values())
    # TG oxide: gate chn/chp_b vs src/drn (standalone: src node; startup src=1.45)
    src = node("v(src)") if "v(src)" in dd else np.full_like(t, 1.45)
    res["tg_oxide_max_all_V"] = round(float(max(
        np.max(np.abs(dd["v(chn)"] - src)), np.max(np.abs(dd["v(chp_b)"] - src)))), 3)
    res["tg_oxide_max_settled_V"] = round(float(max(
        np.max(np.abs((dd["v(chn)"] - src)[m])),
        np.max(np.abs((dd["v(chp_b)"] - src)[m])))), 3)
    return res

drv = {}
for corner in ("ss105", "tt27", "ffm40"):
    n = f"drv_sa_{corner}"
    if (M / f"raw/{n}.raw").exists(): drv[n] = drv_stats(n)
for corner in ("tt27", "ffm40"):
    n = f"drv_startup_{corner}"
    if (M / f"raw/{n}.raw").exists(): drv[n] = drv_stats(n, startup=True)
out["bootstrap_standalone"] = drv

# driver Ron staircase: current during phase A plateau per Vcm step (4 TGs parallel)
ron = {}
for corner in ("ss105", "tt27"):
    n = f"drv_ron_{corner}"
    if not (M / f"raw/{n}.raw").exists(): continue
    dd = parse_raw(M / f"raw/{n}.raw"); t = dd["time"]
    rows = []
    for i, vcm in enumerate(np.arange(0.5, 2.51, 0.25)):
        # last chop period of the 4-period step, phase A plateau window
        t0 = (i*4 + 3) * 2.44140625e-6
        m = (t >= t0 + 0.3e-6) & (t <= t0 + 1.0e-6)
        cur = float(np.mean(np.abs(dd["i(vdrn)"][m])))
        rows.append(dict(vcm_V=round(float(vcm), 2),
                         ron_4tg_ohm=round(0.01/cur, 1) if cur > 0 else None,
                         ron_per_tg_ohm=round(0.04/cur, 1) if cur > 0 else None,
                         chn_V=round(float(np.mean(dd["v(chn)"][m])), 3),
                         chp_b_V=round(float(np.mean(dd["v(chp_b)"][m])), 3)))
    r = [x["ron_per_tg_ohm"] for x in rows if x["ron_per_tg_ohm"]]
    ron[corner] = dict(per_vcm=rows, ron_max_min_ratio=round(max(r)/min(r), 3) if r else None)
out["bootstrap_ron"] = ron

# integrated driver PGA
pdrv = {}
for corner in ("ss105", "tt27", "ffm40"):
    if all((M / f"raw/pga_drv_{corner}_{dvtag(dv)}.raw").exists() for dv in (-20, 0, 20)):
        st = {dv: tran_stats(f"pga_drv_{corner}_{dvtag(dv)}") for dv in (-20, 0, 20)}
        pdrv[corner] = gain_metrics(st)
out["pga_with_driver_tran"] = pdrv

json.dump(out, open(M / "results/results090.json", "w"), indent=1)
print(json.dumps(out, indent=1)[:12000])
