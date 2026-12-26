#!/usr/bin/env python3
"""092-A startup tran: raw nb overshoot vs one-variable candidates.
Decks: bg092(params)+dac128+ptat32, PWL ramp to 3.3V, fine step.
Usage: run092_tran.py [screen|confirm|base_ramps]"""
import sys, json, pathlib
sys.path.insert(0, 'scripts')
from common092 import *
import numpy as np

VARIANTS = {
 "base": "", "clamp2": "clampw=2u", "clamp8": "clampw=8u", "clamp32": "clampw=32u",
 "seedl16": "seedl=16u", "seedl24": "seedl=24u",
 "rseed100k": "rseedpg=100k", "rseed1m": "rseedpg=1meg", "rseed10m": "rseedpg=10meg",
 "det40": "detw=40u", "det80": "detw=80u", "det80rd1": "detw=80u rdetlen=1u",
 "det20rd1": "rdetlen=1u", "cpg150": "cpglen=150u", "cpg500": "cpglen=500u",
 "cnb200": "cnblen=200u", "cnb1000": "cnblen=1000u",
 "seedr2000": "seedrlen=2000u", "seedr125": "seedrlen=125u",
 "supl30": "supl=30u", "cst125": "cstlen=125u", "mirw12": "mirw=12u",
 "diodw2": "diodw=2u", "diodw40": "diodw=40u",
 "clamp32rseed1m": "clampw=32u rseedpg=1meg",
 "rseed1mdet80": "rseedpg=1meg detw=80u",
 "clamp8det80": "clampw=8u detw=80u",
 "rseed1mcpg150": "rseedpg=1meg cpglen=150u",
 "rseed300k": "rseedpg=300k", "rseed3m": "rseedpg=3meg",
 "rseed2m": "rseedpg=2meg", "rseed4m": "rseedpg=4meg", "rseed5m": "rseedpg=5meg",
 "rseed3mcpg150": "rseedpg=3meg cpglen=150u",
 "rseed3mseedr125": "rseedpg=3meg seedrlen=125u",
 "rseed3mdet10": "rseedpg=3meg detw=10u",
 "rseed5mdet10": "rseedpg=5meg detw=10u",
 "rseed3mrdet30": "rseedpg=3meg rdetlen=30u",
 "rseed3mcnb200": "rseedpg=3meg cnblen=200u",
 "rseed4mseedr125": "rseedpg=4meg seedrlen=125u",
 "rseed5mseedr125": "rseedpg=5meg seedrlen=125u",
 "rseed3mseedr125cnb200": "rseedpg=3meg seedrlen=125u cnblen=200u",
 "rseed5mcnb200": "rseedpg=5meg cnblen=200u",
 "cand092": "rseedpg=3meg seedrlen=125u cnblen=200u",
 "cand092cnb100": "rseedpg=3meg seedrlen=125u cnblen=100u",
 "cand092cnb50": "rseedpg=3meg seedrlen=125u cnblen=50u",
}

def deck(corner, temp, ramp, params, extra=40, step=None):
    tstop = ramp + extra
    if step is None:
        step = 0.05 if ramp <= 1 else 0.25 if ramp <= 50 else 0.5 if ramp <= 200 else 1.0
    return (hdr(LIB[corner], temp) + BGINC +
            body(temp, params, f"PWL(0 0 {ramp}u 3.3 {tstop}u 3.3)", loads=TRAN_LOADS) +
            f".ic v(vref)=0 v(xbg.pg)=0\n.tran {step}u {tstop}u 0 {step}u uic\n"
            ".control\nrun\nwrdata {CSV} v(vdd) v(vref) v(xbg.nt1) v(xbg.nt2) v(xbg.st) "
            "v(xbg.stb) v(xbg.pg) v(xbg.nb) v(xbg.nn) v(xbg.vbc) v(xbg.seedm) i(vdd)\n.endc\n.end\n")

def job(spec):
    name, corner, temp, ramp, var = spec[:5]
    extra, step = (spec[5], spec[6]) if len(spec) > 6 else (40, None)
    csv = M / f"raw/{name}.csv"
    d = deck(corner, temp, ramp, VARIANTS[var], extra, step).replace("{CSV}", str(csv))
    out = run_deck(name, d)
    if not csv.exists():
        return name, dict(fail="no_csv", log_tail=out[-500:])
    a = np.loadtxt(csv); t = a[:, 0] * 1e6
    vdd, vref, nt1, nt2, st, stb, pg, nb, nn, vbc, seedm, idd = [a[:, i] for i in range(1, 24, 2)]
    fin = lambda x: float(np.median(x[t > t[-1] - min(20, extra/4)]))
    vf, nbf = fin(vref), fin(nb)
    opref = {}
    try:
        op = json.load(open(M/"results/op092.json"))[f"op092_base_{corner}{temp}_v3.3"]
        opref = dict(nb_op=op["nodes"]["nb"], vref_op=op["nodes"]["vref"], idd_op=op["idd_uA"])
        nbf_ref = opref["nb_op"]
    except Exception:
        nbf_ref = nbf
    ipk = int(np.argmax(nb))
    over = nb - nbf_ref > 0.050
    t_settle = float(t[np.where(over)[0][-1]]) if over.any() else 0.0
    return name, dict(variant=var, params=VARIANTS[var], corner=corner, temp=temp, ramp_us=ramp,
        vref_final=vf, vref_peak=float(vref.max()), vref_peak_over_mV=float((vref.max()-vf)*1e3), vref_peak_over_op_mV=(float((vref.max()-opref['vref_op'])*1e3) if opref else None),
        nb_final=nbf, nb_ref=nbf_ref, **opref, nb_peak_over_mV=float((nb.max()-nbf_ref)*1e3), t_nb_peak_us=float(t[ipk]),
        pg_at_nb_peak=float(pg[ipk]), st_at_nb_peak=float(st[ipk]), vref_at_nb_peak=float(vref[ipk]),
        pg_min=float(pg.min()), st_final=fin(st), nt1_final=fin(nt1),
        idd_final_uA=float(-fin(idd)*1e6), t_nb_over50_last_us=t_settle,
        started=bool(vf > 1.1))

def run(specs, outfile):
    res = parallel(specs, job, workers=3)
    old = {}
    if (M/f"results/{outfile}").exists():
        old = json.load(open(M/f"results/{outfile}"))
    old.update(res); json.dump(old, open(M/f"results/{outfile}", "w"), indent=1)
    for name, r in sorted(res.items()):
        if "fail" in r: print(name, "FAIL", r["log_tail"][-200:]); continue
        print(f"{name:38s} nb+={r['nb_peak_over_mV']:7.1f}mV@{r['t_nb_peak_us']:.2f}us pg@pk={r['pg_at_nb_peak']:.2f} "
              f"st@pk={r['st_at_nb_peak']:.2f} vref@pk={r['vref_at_nb_peak']:.2f} vrefFin={r['vref_final']:.4f} "
              f"vrefPk+={r['vref_peak_over_mV']:.1f} idd={r['idd_final_uA']:.1f} stFin={r['st_final']:.3f} over50till={r['t_nb_over50_last_us']:.1f}us")
    return res

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "screen"
    if mode == "screen":
        vars_ = sys.argv[2].split(",") if len(sys.argv) > 2 else list(VARIANTS)
        run([(f"tr092_{v}_ff-40_r1", "ff", -40, 1, v) for v in vars_], "tran092.json")
    elif mode == "base_ramps":
        specs = []
        for corner, temp in (("ff",-40),("tt",27),("ss",-40)):
            for ramp in (1, 50, 200, 1000):
                specs.append((f"tr092L_base_{corner}{temp}_r{ramp}", corner, temp, ramp, "base", 300, 0.1 if ramp<=1 else 0.25 if ramp<=50 else 0.5 if ramp<=200 else 1.0))
        run(specs, "tran092.json")
    elif mode == "confirm":
        vars_ = sys.argv[2].split(",")
        specs = []
        for v in vars_:
            for corner, temp in (("ff",-40),("tt",27),("ss",-40)):
                for ramp in (1, 50, 200, 1000):
                    specs.append((f"tr092L_{v}_{corner}{temp}_r{ramp}", corner, temp, ramp, v, 300, 0.1 if ramp<=1 else 0.25 if ramp<=50 else 0.5 if ramp<=200 else 1.0))
        run(specs, "tran092.json")
    elif mode == "confirm2":
        vars_ = sys.argv[2].split(",")
        specs = []
        for v in vars_:
            for corner, temp in (("ff",-40),("ss",-40),("tt",27)):
                for ramp in (1, 50):
                    specs.append((f"tr092L_{v}_{corner}{temp}_r{ramp}", corner, temp, ramp, v, 300, 0.1 if ramp<=1 else 0.25))
        run(specs, "tran092.json")
    elif mode == "confirm3":
        vars_ = sys.argv[2].split(",")
        specs = []
        for v in vars_:
            for corner, temp, ramp in (("ff",-40,200),("ff",-40,1000),("ff",-40,5000),("ss",-40,200),("ss",-40,1000),("tt",27,200),("tt",27,1000)):
                specs.append((f"tr092L_{v}_{corner}{temp}_r{ramp}", corner, temp, ramp, v, 300, 0.5 if ramp<=200 else 1.0 if ramp<=1000 else 2.0))
        run(specs, "tran092.json")
    print("TRAN092_DONE", mode)
