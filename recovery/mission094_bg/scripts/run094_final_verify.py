#!/usr/bin/env python3
"""Mission094 final candidate verification: bg094_dac_wide
(standw10.5u outw6u, compensation rzlen33u=99k + cgplen160u=8pF)
+ bg092_cand + PTAT32, code128.
1) AC loop gain corners nominal + s312 (lb diagnostic, wide params):
   worst phase while |T|>1, winding, OP vref.
2) Tran startup MC subset gear coarse step0.5us (093 conditions):
   ff-40 r50 seeds301-316, ss-40 r50 301-308, ff-40 r1 301-308;
   raw nb peak over own final, vref pp late, settle, st episodes.
3) Trap fine step0.05us ff-40 r50 nominal/301/312 (oscillation check
   gear cannot mask). Schematic only, production HOLD, <=105C."""
import sys, json, math, re
sys.path.insert(0, 'scripts')
from common094 import *
import numpy as np

COMP = "rzlen=33u cgplen=160u"
WIDE = f"standw=10.5u outw=6u {COMP}"
INC = (f".include {M}/src/bg090_ptat_dac.spice\n.include {M}/src/bg092_cand.spice\n"
       f".include {M}/src/bg094_dac_wide.spice\n")
INC_LB = (f".include {M}/src/bg090_ptat_dac.spice\n.include {M}/src/bg092_cand.spice\n"
          f".include {M}/src/bg094_dac_lb.spice\n")

def ac_job(spec):
    name, corner, temp, seed = spec
    csv = M / f"raw/{name}.csv"
    cpins, cvs = dac_lines(128, "s", 8); tpins, tvs = dac_lines(32, "t", 6)
    gen = "Bcurv vdd vref I={-%.8g*%.8g*i(vsibp)}\n" % (C_RATIO, h_shape(temp))
    d = (hdr(LIB[corner], temp, mismatch=0 if seed is None else 1, seed=seed) + INC_LB +
         f"Vdd vdd 0 3.3\nXbg vdd 0 vref ibp ibn icp1 icn2 bg092_cand\n{TRAN_LOADS}"
         f"Xdac vdd 0 vref {cpins} gpa gpb bg094_dac_lb {WIDE}\n{cvs}"
         f"Xptat vdd 0 vref xbg.pg xbg.vbc {tpins} bg090_ptat\n{tvs}{gen}"
         "Vbreak gpa gpb DC 0 AC 1\n" + NODESET.replace("v(xdac.gp)=2.4", "v(gpa)=2.55 v(gpb)=2.55") +
         f".ac dec 30 10 30meg\n.control\nop\nprint v(vref) i(vdd)\nrun\nwrdata {csv} v(gpa) v(gpb)\n.endc\n.end\n")
    out = run_deck(name, d, rawfile=csv)
    if not csv.exists():
        return name, dict(fail="no_csv", log_tail=out[-400:])
    a = np.loadtxt(csv); f = a[:, 0]
    T = -(a[:, 1] + 1j * a[:, 2]) / (a[:, 4] + 1j * a[:, 5])
    mag = np.abs(T); ph = np.degrees(np.angle(T))
    mref = re.search(r"v\(vref\)\s*=\s*([-\d.e+]+)", out)
    return name, dict(kind="ac", corner=corner, temp=temp, seed=seed,
        vref_op=float(mref.group(1)) if mref else None,
        T_dc_dB=float(20 * math.log10(mag[0])),
        worst_phase_mag_gt_1=float(ph[mag > 1].min()),
        winding=float(np.sum(np.diff(np.unwrap(np.angle(1 + T)))) / (2 * math.pi)),
        min_abs_1plusT=float(np.abs(1 + T).min()))

def tran_job(spec):
    name, corner, temp, ramp, seed, method, step = spec
    csv = M / f"raw/{name}.csv"
    opts = (".options method=trap reltol=0.001 trtol=1 abstol=1e-12 vntol=1e-6\n"
            if method == "trap" else
            ".options method=gear reltol=0.003 trtol=2 abstol=1e-11 vntol=3e-6\n")
    d = (hdr(LIB[corner], temp, mismatch=0 if seed is None else 1, seed=seed) + opts + INC +
         body(temp, vdd_src=f"PWL(0 0 {ramp}u 3.3 {ramp+150}u 3.3)", loads=TRAN_LOADS,
              dac_sub="bg094_dac_wide", dac_params=WIDE) +
         f".ic v(vref)=0 v(xbg.pg)=0\n.tran {step}u {ramp+150}u 0 {step}u uic\n"
         f".control\nrun\nwrdata {csv} v(vref) v(xdac.gp) v(xdac.vr) v(xbg.nb) v(xbg.st) i(vdd)\n.endc\n.end\n")
    out = run_deck(name, d, rawfile=csv, timeout=1200)
    if not csv.exists():
        return name, dict(fail="no_csv", log_tail=out[-400:])
    a = np.loadtxt(csv); t = a[:, 0] * 1e6
    vref, gp, vr, nb, st, idd = [a[:, 1 + 2 * i] for i in range(6)]
    late = t > t[-1] - 50
    vf = float(np.median(vref[late])); nbf = float(np.median(nb[late]))
    over = np.where(np.abs(vref - vf) > 0.001)[0]
    above = st > 1.0
    episodes = int(np.sum(above[1:] & ~above[:-1]) + (1 if above[0] else 0))
    return name, dict(kind="tran", corner=corner, temp=temp, ramp_us=ramp, seed=seed,
        method=method, started=bool(vf > 1.1), vref_final=vf,
        vref_pp_mV=float((vref[late].max() - vref[late].min()) * 1e3),
        gp_pp_mV=float((gp[late].max() - gp[late].min()) * 1e3),
        nb_peak_over_mV=float((nb.max() - nbf) * 1e3),
        settle_1mV_us=float(t[over[-1]]) if len(over) else 0.0,
        st_episodes=episodes, st_final=float(np.median(st[late])),
        idd_final_uA=float(-np.median(idd[late]) * 1e6),
        idd_peak_uA=float(-idd.min() * 1e6))

AC_SPECS = [(f"fin094_ac_{c}{t}_{'nom' if s is None else 's'+str(s)}", c, t, s)
            for c, t, s in [("ff", -40, None), ("ff", -40, 312), ("ss", -40, None),
                            ("tt", 27, None), ("tt", 27, 312), ("ff", 105, None),
                            ("ss", 105, None), ("tt", -40, None)]]
TRAN_SPECS = ([(f"fin094_ff-40_r50_s{s}", "ff", -40, 50, s, "gear", 0.5) for s in range(301, 317)] +
              [(f"fin094_ss-40_r50_s{s}", "ss", -40, 50, s, "gear", 0.5) for s in range(301, 309)] +
              [(f"fin094_ff-40_r1_s{s}", "ff", -40, 1, s, "gear", 0.5) for s in range(301, 309)] +
              [(f"fin094_trap_ff-40_r50_{'nom' if s is None else 's'+str(s)}", "ff", -40, 50, s, "trap", 0.05)
               for s in (None, 301, 312)])

if __name__ == "__main__":
    ac = parallel(AC_SPECS, ac_job, workers=4)
    for name, *_ in AC_SPECS:
        r = ac[name]
        print(name, "FAIL" if "fail" in r else
              f"vref{r['vref_op']:.4f} Tdc{r['T_dc_dB']:.0f}dB worstph{r['worst_phase_mag_gt_1']:.0f} "
              f"wind{r['winding']:+.2f} min|1+T|{r['min_abs_1plusT']:.2f}", flush=True)
    tr = parallel(TRAN_SPECS, tran_job, workers=4)
    summary = {}
    for key, names in [("ff-40_r50_gear", [f"fin094_ff-40_r50_s{s}" for s in range(301, 317)]),
                       ("ss-40_r50_gear", [f"fin094_ss-40_r50_s{s}" for s in range(301, 309)]),
                       ("ff-40_r1_gear", [f"fin094_ff-40_r1_s{s}" for s in range(301, 309)])]:
        rows = [tr[n] for n in names if "fail" not in tr[n]]
        summary[key] = dict(n=len(rows), n_started=sum(r["started"] for r in rows),
            nb_peak_over_mV=sigma_ci([r["nb_peak_over_mV"] for r in rows]),
            n_nb_over_50=sum(r["nb_peak_over_mV"] > 50 for r in rows),
            vref_final_V=sigma_ci([r["vref_final"] for r in rows]),
            vref_pp_max_mV=max(r["vref_pp_mV"] for r in rows),
            settle_max_us=max(r["settle_1mV_us"] for r in rows),
            st_episodes_max=max(r["st_episodes"] for r in rows))
        s = summary[key]
        print(key, f"started{s['n_started']}/{s['n']} nb+mean{s['nb_peak_over_mV']['mean']:.1f} "
              f"max{s['nb_peak_over_mV']['max']:.1f} over50={s['n_nb_over_50']} "
              f"vrefSig{s['vref_final_V']['sigma']*1e3:.1f}mV ppMax{s['vref_pp_max_mV']:.3f}mV "
              f"settleMax{s['settle_max_us']:.0f}us", flush=True)
    for s in (None, 301, 312):
        n = f"fin094_trap_ff-40_r50_{'nom' if s is None else 's'+str(s)}"
        r = tr[n]
        print(n, "FAIL" if "fail" in r else
              f"vref{r['vref_final']:.4f} pp{r['vref_pp_mV']:.3f}mV nb+{r['nb_peak_over_mV']:.1f} "
              f"settle{r['settle_1mV_us']:.0f}us Idd{r['idd_final_uA']:.1f}", flush=True)
    json.dump(dict(comp=COMP, wide=WIDE, ac=ac, tran=tr, summary=summary),
              open(M / "results/final_verify094.json", "w"), indent=1)
    print("FINAL_VERIFY094_DONE")
