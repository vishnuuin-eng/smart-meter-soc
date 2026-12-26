#!/usr/bin/env python3
"""Mission096 analysis (functions from 095) -> results/results095.json.
Gate (pre-registered, as 090/091/093): fold<=0.55uV (ss105 f1) AND
asym<=0.5% (all tran corners) AND |gain err|<=2% AND SNDR20>=85dB
[E RSS with 086 ADC side]. MC/THD/ratio reported, no yield claim n=3/corner."""
import json, math, pathlib, re
import numpy as np
M = pathlib.Path(__file__).parent.parent; REC = M.parent
CORN_VDD = {"ss105": 3.0, "ssm40": 3.0, "tt27": 3.3, "ffm40": 3.6}

def parse_raw(path):
    txt = path.read_text(errors="ignore")
    head, _, body = txt.partition("Values:")
    vars_ = []
    for ln in head.splitlines():
        p = ln.split()
        if len(p) >= 3 and p[0].isdigit(): vars_.append(p[1])
    a = np.fromstring(body, sep=" ").reshape(-1, len(vars_) + 1)[:, 1:]
    return {v: a[:, j] for j, v in enumerate(vars_)}

def crossings(t, v, thr, t0, t1):
    out = []
    for i in range(1, len(t)):
        if t[i] < t0 or t[i] > t1: continue
        if (v[i-1]-thr)*(v[i]-thr) < 0:
            frac = (thr-v[i-1])/(v[i]-v[i-1])
            out.append((float(t[i-1]+frac*(t[i]-t[i-1])),
                        'up' if v[i] > v[i-1] else 'dn'))
    return out

def tran_stats(name):
    dd = parse_raw(M / f"raw/{name}.raw"); t, vv = dd["time"], dd["v(out)"]
    Pchop = 2.44140625e-6; t0w = t.max() - 2*Pchop
    m = t >= t0w
    mean = float(np.mean(vv[m]))
    tu0 = np.linspace(t0w, t0w + 2*Pchop, 8192, endpoint=False)
    vu0 = np.interp(tu0, t, vv)
    per = 4096
    bc = np.convolve(np.concatenate([vu0, vu0]), np.ones(per)/per, mode="valid")[:len(vu0)]
    clocks = np.vstack([dd[k] for k in ("v(chn)", "v(chn_b)", "v(chp)", "v(chp_b)")])
    terms = np.vstack([dd[k] for k in ("v(inp)", "v(inn)", "v(xpga.g1)",
                                       "v(xpga.g2)", "v(xbuf.g1)", "v(xbuf.g2)")])
    hi = clocks[:, m].max(axis=0); lo = clocks[:, m].min(axis=0)
    oxide = float(max(np.max(hi-terms[:, m].min(axis=0)),
                      np.max(terms[:, m].max(axis=0)-lo)))
    # plateau: median of top/bottom decile in settled window
    def plateau(node):
        v = np.sort(dd[node][m]); k = max(1, len(v)//10)
        return round(float(np.median(v[-k:])), 3), round(float(np.median(v[:k])), 3)
    # clock edges rel cmdA fall (last full period)
    P = 2.441406e-6; vdd = float(np.median(dd["v(vdd)"][m]))
    dns = [tt for tt, d in crossings(t, dd["v(cmda)"], vdd/2, t0w, t.max())
           if d == 'dn']
    edges = {}
    if dns:
        tref = dns[0]
        for node, thr in (("cmdA", vdd/2), ("divA", vdd/2), ("cmdB", vdd/2),
                          ("divB", vdd/2), ("chbr", 0.8), ("chbr_b", 0.8),
                          ("chn", vdd/2), ("chp_b", vdd/2)):
            es = crossings(t, dd[f"v({node.lower()})"], thr, tref-200e-9, tref+P-200e-9)
            edges[node] = [(round((tt-tref)*1e9, 1), d) for tt, d in es]
    return dict(mean=mean, ripple_mV=float((vv[m].max()-vv[m].min())*1e3),
                ripple_rms_mV=float(np.std(vu0)*1e3),
                idd_mA=float(-np.mean(dd["i(vdd)"][m])*1e3),
                boxcar_resid_mVpp=round(float((bc.max()-bc.min())*1e3), 4),
                oxide_bound_settled_V=round(oxide, 3),
                clock_range_settled_V=[round(float(clocks[:, m].min()), 3),
                                       round(float(clocks[:, m].max()), 3)],
                plateau_chn_V=plateau("v(chn)"), plateau_chp_b_V=plateau("v(chp_b)"),
                edges_rel_cmdAfall_ns=edges)

def gain_metrics(st):
    gp = (st[20]["mean"]-st[0]["mean"])/.02; gm = (st[-20]["mean"]-st[0]["mean"])/-.02
    return dict(gain_avg=round((gp+gm)/2, 4), gain_p=round(gp, 4), gain_m=round(gm, 4),
                gain_err_pct=round(((gp+gm)/2/-8-1)*100, 3),
                asym_pct=round(abs(gp-gm)/8*100, 3),
                offset_inref_uV=round((st[0]["mean"]-1.45)*1e6/8, 1),
                ripple_pp_mV=round(st[20]["ripple_mV"], 2),
                ripple0_pp_mV=round(st[0]["ripple_mV"], 2),
                ripple_rms_mV=round(st[20]["ripple_rms_mV"], 3),
                boxcar_resid_mVpp=st[20]["boxcar_resid_mVpp"],
                idd_mA=round(st[0]["idd_mA"], 4),
                oxide_bound_settled_V=max(st[dv]["oxide_bound_settled_V"] for dv in st),
                clock_range_settled_V=[min(st[dv]["clock_range_settled_V"][0] for dv in st),
                                       max(st[dv]["clock_range_settled_V"][1] for dv in st)],
                plateau_chn_V=st[0]["plateau_chn_V"],
                plateau_chp_b_V=st[0]["plateau_chp_b_V"],
                edges_rel_cmdAfall_ns=st[0]["edges_rel_cmdAfall_ns"])

def dvtag(dv): return "dc0" if dv == 0 else (f"dcp{dv}" if dv > 0 else f"dcm{-dv}")
def group(prefix):
    if all((M / f"raw/{prefix}_{dvtag(dv)}.raw").exists() for dv in (-20, 0, 20)):
        return gain_metrics({dv: tran_stats(f"{prefix}_{dvtag(dv)}")
                             for dv in (-20, 0, 20)})
    return None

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
    vout = re.search(r'v\(out\)\s*=\s*([-+.0-9eE]+)', log)
    return dict(inref_unchopped_1_500_uV=round(psd_integ(f, ino, 1, 500), 3),
        psd_50Hz_nVrtHz=round(float(np.interp(50, f, np.sqrt(ino))) * 1e9, 2),
        psd_fc_nVrtHz=round(float(np.interp(409600, f, np.sqrt(ino))) * 1e9, 2),
        fold_resid_uV=round(fold_residual(f, ino), 4),
        ac_gain_50Hz=round(g50, 3),
        ac_bw_kHz=round(float(above.max())/1e3, 1) if len(above) else None,
        op_vout_V=round(float(vout.group(1)), 4) if vout else None,
        idd_uA=round(abs(float(idd.group(1)))*1e6, 1) if idd else None)

def thd_stats(name, fin=25600, amp_mV=20):
    """Period-mean demod, exactly 32 chop periods = 2 fin cycles, settled
    window, RECTANGULAR DFT (exact integer cycles). Hann (091 method,
    31-period) leaks fund into H2 at k1=2: on this raw Hann32 gives
    THD ~1.1% H2 -39dBc, an estimator artifact, retained in
    thd_hann32_artifact_pct; rect32 and raw-waveform LS fit agree.
    091-method value also reported for comparability."""
    dd = parse_raw(M / f"raw/{name}.raw"); t, vv = dd["time"], dd["v(out)"]
    Tchop = 2.44140625e-6; nper = 32; k1 = 2
    t_start = math.floor((t.max() - nper*Tchop) / Tchop) * Tchop
    seq = []
    for i in range(nper):
        a, b = t_start + i*Tchop, t_start + (i+1)*Tchop
        mm = (t >= a) & (t < b)
        seq.append(np.mean(vv[mm]))
    seq = np.array(seq); dc = float(seq.mean()); seqc = seq - dc
    def dft_thd(s, win):
        X = np.fft.rfft(s * win); fund = abs(X[k1])
        harms = {f"H{k}": round(float(20*math.log10(abs(X[k*k1])/fund)), 1)
                 for k in range(2, 8) if k*k1 < len(X)}
        thd = math.sqrt(sum((abs(X[k*k1])/fund)**2
                            for k in range(2, 8) if k*k1 < len(X)))
        return harms, thd, 2*fund/np.sum(win)
    harms, thd, fund_pk = dft_thd(seqc, np.ones(nper))
    _, thd_hann, _ = dft_thd(seqc, np.hanning(nper))
    # 091 exact method (31-period Hann) for comparability
    T = 1.0/fin; t1 = t.max() - 2*T
    edges = np.arange(math.ceil(t1/Tchop)*Tchop, t.max(), Tchop); s91 = []
    for a, b in zip(edges[:-1], edges[1:]):
        mm = (t >= a) & (t < b)
        if mm.sum() > 10: s91.append(np.mean(vv[mm]))
    s91 = np.array(s91); s91 = s91 - s91.mean()
    X = np.fft.rfft(s91 * np.hanning(len(s91))); fund91 = abs(X[2])
    thd91 = math.sqrt(sum((abs(X[k*2])/fund91)**2 for k in range(2, 6)))
    # raw-waveform LS fit fund..H7 (ripple orthogonal-ish cross-check)
    mm = t >= t_start; tt, vraw = t[mm], vv[mm]
    cols = [np.ones_like(tt)]
    for k in range(1, 8):
        cols += [np.sin(2*np.pi*k*fin*tt), np.cos(2*np.pi*k*fin*tt)]
    coef, *_ = np.linalg.lstsq(np.vstack(cols).T, vraw, rcond=None)
    amps = [math.hypot(coef[1+2*(k-1)], coef[2+2*(k-1)]) for k in range(1, 8)]
    thd_ls = math.sqrt(sum((a/amps[0])**2 for a in amps[1:6]))
    return dict(n_periods=nper, dc_V=round(dc, 4), harm_dBc=harms,
                thd_pct=round(float(thd*100), 4),
                thd_dB=round(float(20*math.log10(thd)), 1) if thd > 0 else None,
                fund_mVpk=round(float(fund_pk)*1e3, 2),
                fund_gain=round(float(fund_pk/(amp_mV/1000)), 4),
                thd_hann32_artifact_pct=round(float(thd_hann*100), 4),
                thd_091method_pct=round(float(thd91*100), 4),
                thd_rawLS_pct=round(float(thd_ls*100), 4),
                fund_rawLS_mVpk=round(float(amps[0])*1e3, 2),
                idd_mA=round(float(-np.mean(dd["i(vdd)"][mm])*1e3), 4),
                note="period-mean demod 32 chop periods=2 cycles 25.6kHz rect DFT [M+E]; Hann leakage artifact + 091-method + raw LS cross-checks retained; 50Hz THD NOT_RUN, 25.6k proxy [U]")


def stats_of(rows,key):
    v=np.array([r[key] for r in rows],float)
    return dict(mean=round(float(v.mean()),4),sd=round(float(v.std(ddof=1)),4) if len(v)>1 else None,
                min=round(float(v.min()),4),max=round(float(v.max()),4),n=len(v),
                p95=round(float(np.percentile(v,95)),4))
import glob, collections
metas={}
for f in glob.glob(str(M/"results/meta_*.json")):
    metas.update(json.load(open(f)))
# group tran decks by prefix (strip dvtag)
groups=collections.defaultdict(dict)
for name,meta in metas.items():
    if meta.get("kind") in ("noise_realres","noise_mc","thd"): continue
    dv=meta["dv"]; prefix=name[:-(len(dvtag(dv))+1)]
    groups[prefix][dv]=meta
out={"meta":dict(gate=dict(fold_uV_max=0.55,asym_pct_max=0.5,gain_err_pct_abs_max=2.0,sndr20_dB_min=85.0),
                 note="Mission096 PGA only; real ppolyf_u; MC resistor Pelgrom scenario [U] as 095")}
res={}
for prefix,dvs in sorted(groups.items()):
    if set(dvs)!={-20,0,20}: continue
    if not all((M/f"raw/{prefix}_{dvtag(dv)}.raw").exists() for dv in dvs): continue
    g=gain_metrics({dv:tran_stats(f"{prefix}_{dvtag(dv)}") for dv in (-20,0,20)})
    g={k:v for k,v in g.items() if k not in ("edges_rel_cmdAfall_ns",)}
    g["meta"]={k:dvs[0].get(k) for k in ("kind","corner","rf_scale","wsw","iref","seed","l_rf_um") if dvs[0].get(k) is not None}
    res[prefix]=g
out["groups"]=res
# summaries
def summ(rows):
    if not rows: return None
    ge=[r["gain_err_pct"] for r in rows]; asy=[r["asym_pct"] for r in rows]
    return dict(n=len(rows),gain_err_min=min(ge),gain_err_max=max(ge),
                gain_centre_pct=round((min(ge)+max(ge))/2,3),gain_spread_pp=round(max(ge)-min(ge),3),
                asym_max=max(asy),asym_mean=round(float(np.mean(asy)),3),
                ripple_max_mVpp=max(r["ripple_pp_mV"] for r in rows),
                offset_range_uV=[min(r["offset_inref_uV"] for r in rows),max(r["offset_inref_uV"] for r in rows)],
                idd_mA=[min(r["idd_mA"] for r in rows),max(r["idd_mA"] for r in rows)])
rec={}
for scale in sorted({r["meta"].get("rf_scale") for r in res.values() if r["meta"].get("kind")=="recentre"}):
    rec[str(scale)]=summ([r for r in res.values() if r["meta"].get("kind")=="recentre" and r["meta"].get("rf_scale")==scale])
out["recentre_summary"]=rec
asym={}
for key in sorted({(r["meta"].get("wsw"),r["meta"].get("iref")) for r in res.values() if r["meta"].get("kind")=="asym"}):
    rows=[r for r in res.values() if r["meta"].get("kind")=="asym" and (r["meta"].get("wsw"),r["meta"].get("iref"))==key]
    asym[f"w{key[0]}_i{key[1]}"]=dict(summary=summ(rows),
        per_corner={r["meta"]["corner"]:dict(gain_err_pct=r["gain_err_pct"],asym_pct=r["asym_pct"],ripple_pp_mV=r["ripple_pp_mV"]) for r in rows})
# include baseline w1.25/i12.5 from recentre at chosen scale if present
out["asym_summary"]=asym
mc={}
for corn in CORN_VDD:
    rows=[r for r in res.values() if r["meta"].get("kind")=="mc" and r["meta"].get("corner")==corn]
    if rows:
        mc[corn]=dict(n=len(rows),gain_err_pct=stats_of(rows,"gain_err_pct"),asym_pct=stats_of(rows,"asym_pct"),
                      offset_inref_uV=stats_of(rows,"offset_inref_uV"),ripple_pp_mV=stats_of(rows,"ripple_pp_mV"),
                      gain_fails=sum(abs(r["gain_err_pct"])>2 for r in rows),
                      asym_fails=sum(r["asym_pct"]>0.5 for r in rows),
                      per_seed=[dict(seed=r["meta"].get("seed"),gain_err_pct=r["gain_err_pct"],asym_pct=r["asym_pct"],offset_inref_uV=r["offset_inref_uV"]) for r in sorted(rows,key=lambda x:x["meta"].get("seed",0))])
out["mc"]=mc
allmc=[r for r in res.values() if r["meta"].get("kind")=="mc"]
if allmc: out["mc_all"]=dict(summary=summ(allmc),gain_fails=sum(abs(r["gain_err_pct"])>2 for r in allmc),asym_fails=sum(r["asym_pct"]>0.5 for r in allmc))
nom=[r for r in res.values() if r["meta"].get("kind")=="nominal_chosen"]
if nom: out["nominal_chosen"]=dict(summary=summ(nom),per_corner={r["meta"]["corner"]:r for r in nom})
noise={}
for name,meta in metas.items():
    if meta.get("kind") in ("noise_realres","noise_mc") and (M/f"raw/{name}.txt").exists():
        noise[name]=noise_stats(name)
out["noise"]=noise
thd={}
for name,meta in metas.items():
    if meta.get("kind")=="thd" and (M/f"raw/{name}.raw").exists():
        thd[name]=thd_stats(name,amp_mV=meta.get("amp_mVpk",20))
out["thd"]=thd
json.dump(out,open(M/"results/results096.json","w"),indent=1)
print(json.dumps({k:out[k] for k in ("recentre_summary","asym_summary","mc_all","nominal_chosen") if k in out},indent=1))
print("MC per corner",json.dumps({c:{k:v for k,v in d.items() if k!="per_seed"} for c,d in mc.items()},indent=1))
print("noise",json.dumps(noise,indent=1)); print("thd",json.dumps({k:{kk:vv for kk,vv in v.items() if kk!="note"} for k,v in thd.items()},indent=1))
