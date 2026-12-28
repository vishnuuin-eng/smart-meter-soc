#!/usr/bin/env python3
"""Mission111 analysis: trim MC summary + fold111 tran/noise. ZIP-alone
arithmetic on results/*.json + raw fold decks (raw excluded from ZIP;
results/fold111.json is the preserved record)."""
import json, math, pathlib
import numpy as np
M = pathlib.Path(__file__).parent.parent
# reuse Mission096 analysis functions (copied in analyze096.py if present,
# else inline minimal fold/noise from raw txt)
def psd_integ(f, psd, f1, f2):
    m = (f >= f1) & (f <= f2); return float(np.sqrt(np.trapz(psd[m], f[m]))*1e6)
def fold_residual(f, psd, fc=409600.0, f1=1, f2=500):
    fb = np.linspace(f1, f2, 200); sb = np.zeros_like(fb)
    for k in (1, 3, 5, 7):
        w = 8/(math.pi**2*k**2)
        sb += w*(np.interp(k*fc+fb, f, psd)+np.interp(k*fc-fb, f, psd))/2
    return float(np.sqrt(np.trapz(sb, fb))*1e6)
def noise_fold(name):
    a = np.loadtxt(M/f"raw/{name}.txt"); f, ino = a[:, 0], a[:, 5]**2
    return dict(fold_uV=round(fold_residual(f, ino), 4),
                inref_1_500_uV=round(psd_integ(f, ino, 1, 500), 3))
def parse_raw(path):
    txt = path.read_text(errors="ignore"); head, _, body = txt.partition("Values:")
    vars_ = [ln.split()[1] for ln in head.splitlines()
             if len(ln.split()) >= 3 and ln.split()[0].isdigit()]
    a = np.fromstring(body, sep=" ").reshape(-1, len(vars_)+1)[:, 1:]
    return {v: a[:, j] for j, v in enumerate(vars_)}
def tran_mean_ripple(name):
    dd = parse_raw(M/f"raw/{name}.raw"); t, vv = dd["time"], dd["v(out)"]
    P = 2.44140625e-6; m = t >= t.max()-2*P
    return float(np.mean(vv[m])), float((vv[m].max()-vv[m].min())*1e3), float(-np.mean(dd["i(vdd)"][m])*1e3)
def dvtag(dv): return "dc0" if dv == 0 else (f"dcp{dv}" if dv > 0 else f"dcm{-dv}")

out = {}
# trim MC
trim = json.load(open(M/"results/trim_mc111.json"))
tot = sum(len(v["rows"]) for v in trim.values())
pas = sum(r["gate_pass"] for v in trim.values() for r in v["rows"])
out["trim"] = dict(total=f"{pas}/{tot}",
    per_set={k: v["summary"]["gate_pass"] for k, v in trim.items()},
    fails=[dict(set=k, seed=r["seed"], err_mV=r["err_mV"], box=r["box_ppmK"])
           for k, v in trim.items() for r in v["rows"] if not r["gate_pass"]],
    # arithmetic target-shift scenario [E]: static target -0.43mV for
    # dynamic mean shift +0.43mV [M109], err distribution shifts -0.43
    target_shift_minus0p43mV_pass_E=f"{sum(all(abs(e-0.43)<=1.824 for e in r['err_mV'].values()) and r['box_ppmK']<=25 for v in trim.values() for r in v['rows'])}/{tot}")
# fold
meta = json.load(open(M/"results/meta_fold111.json"))
fold = {}
for name, mt in sorted(meta.items()):
    if mt["kind"] == "fold111_noise" and (M/f"raw/{name}.txt").exists():
        fold[name] = dict(**noise_fold(name), wsw=mt["wsw"], iref=mt["iref"])
mc = {}
for name, mt in sorted(meta.items()):
    if mt["kind"] == "fold111_noise_mc" and (M/f"raw/{name}.txt").exists():
        key = f"w{mt['wsw']}_i{mt['iref']}"
        mc.setdefault(key, []).append(noise_fold(name)["fold_uV"])
for k, v in mc.items():
    a = np.array(v)
    mc[k] = dict(n=len(v), mean=round(float(a.mean()), 4), sd=round(float(a.std(ddof=1)), 4),
                 min=round(float(a.min()), 4), max=round(float(a.max()), 4),
                 n_pass_0p55=int(np.sum(a <= 0.55)),
                 yield_gauss_E=round(float(0.5*(1+math.erf((0.55-a.mean())/(a.std(ddof=1)*math.sqrt(2))))), 4),
                 vals=[round(float(x), 4) for x in v])
tran = {}
for wsw, iref in ((1.25,15.0),(1.5,15.0),(1.5,18.0),(1.75,18.0),(1.5,21.0)):
    tag = f"w{str(wsw).replace('.','p')}i{str(iref).replace('.','p')}"
    for corner in ("ssm40", "ss105"):
        st = {}
        ok = True
        for dv in (-20, 0, 20):
            n = f"fold111_{tag}_{corner}_{dvtag(dv)}"
            if not (M/f"raw/{n}.raw").exists(): ok = False; break
            st[dv] = tran_mean_ripple(n)
        if not ok: continue
        gp = (st[20][0]-st[0][0])/.02; gm = (st[-20][0]-st[0][0])/-.02
        tran[f"{tag}_{corner}"] = dict(
            gain_err_pct=round(((gp+gm)/2/-8-1)*100, 3),
            asym_pct=round(abs(gp-gm)/8*100, 3),
            ripple_pp_mV=round(st[20][1], 2), idd_mA=round(st[0][2], 4),
            offset_inref_uV=round((st[0][0]-1.45)*1e6/8, 1))
out["fold_nominal"] = fold; out["fold_mc"] = mc; out["fold_tran"] = tran
json.dump(out, open(M/"results/fold111.json", "w"), indent=1)
print(json.dumps(out, indent=1))
