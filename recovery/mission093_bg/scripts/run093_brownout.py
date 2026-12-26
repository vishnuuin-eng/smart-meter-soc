#!/usr/bin/env python3
"""Mission093 brownout comparator (src/brownout093.spice) diagnostic.
Standalone: vref ideal 1.216V, vdd PWL 0->3.6->0 (360us each way),
corners + mismatch MC tt27 n=32 seeds301-332, trip_up/trip_down/hyst.
Integrated: bg092_cand + brownout093, dips 3.3->2.7/2.95/1.8V and
startup assertion timing vs vref settle. POR42 NOT executed."""
import sys, json
sys.path.insert(0, 'scripts')
from common093 import *
import numpy as np

INC_BO = f".include {M}/src/brownout093.spice\n"

def crossings(t, vdd, bo):
    """vdd at bo crossing vdd/2, rising and falling (interpolated)."""
    d = bo - vdd / 2
    up = dn = None
    for i in range(1, len(t)):
        if d[i - 1] < 0 <= d[i] and up is None:
            f = -d[i - 1] / (d[i] - d[i - 1]); up = float(vdd[i - 1] + f * (vdd[i] - vdd[i - 1]))
        if d[i - 1] > 0 >= d[i] and up is not None and dn is None and t[i] > 360:
            f = -d[i - 1] / (d[i] - d[i - 1]); dn = float(vdd[i - 1] + f * (vdd[i] - vdd[i - 1]))
    return up, dn

def job_sa(spec):
    name, corner, temp, seed = spec
    csv = M / f"raw/{name}.csv"
    d = (hdr(LIB[corner], temp, mismatch=0 if seed is None else 1, seed=seed) + INC_BO +
         "Vdd vdd 0 PWL(0 0 360u 3.6 400u 3.6 760u 0 800u 0)\n"
         "Vref vref 0 1.216\nXbo vdd 0 vref bo brownout093\n"
         f".ic v(bo)=0\n.tran 1u 800u 0 1u uic\n.control\nrun\nwrdata {csv} "
         "v(vdd) v(bo) v(xbo.vdiv) v(xbo.db) i(vdd)\n.endc\n.end\n")
    out = run_deck(name, d, rawfile=csv)
    if not csv.exists(): return name, dict(fail="no_csv", log_tail=out[-400:])
    a = np.loadtxt(csv); t = a[:, 0] * 1e6
    vdd, bo, vdiv, db, idd = [a[:, i] for i in range(1, 10, 2)]
    up, dn = crossings(t, vdd, bo)
    i33 = float(-np.interp(330, t, idd) * 1e6)
    return name, dict(corner=corner, temp=temp, seed=seed, trip_up=up, trip_down=dn,
        hyst_mV=(up - dn) * 1e3 if up and dn else None, idd_at_3p3_uA=i33,
        bo_at_3p3=float(np.interp(330, t, bo)), bo_final=float(bo[-1]))

def job_int(spec):
    name, corner, temp, kind, dip = spec
    csv = M / f"raw/{name}.csv"
    if kind == "dip":
        src = f"PWL(0 0 50u 3.3 150u 3.3 160u {dip} 260u {dip} 270u 3.3 420u 3.3)"
        tstop, step = 420, 1.0
    else:  # startup ramp = dip field
        src = f"PWL(0 0 {dip}u 3.3 {dip+200}u 3.3)"
        tstop, step = dip + 200, 1.0
    extra = "Xbo vdd 0 vref bo brownout093\n"
    d = (hdr(LIB[corner], temp) + ".options reltol=0.003 trtol=2 abstol=1e-11 vntol=3e-6\n" + BGINC + INC_BO +
         body(temp, vdd_src=src, loads=TRAN_LOADS, extra=extra) +
         f".ic v(vref)=0 v(xbg.pg)=0 v(bo)=0\n.tran {step}u {tstop}u 0 {step}u uic\n"
         f".control\nrun\nwrdata {csv} v(vdd) v(vref) v(bo) v(xbg.nb) v(xbg.st) i(vdd)\n.endc\n.end\n")
    out = run_deck(name, d, rawfile=csv)
    if not csv.exists(): return name, dict(fail="no_csv", log_tail=out[-400:])
    a = np.loadtxt(csv); t = a[:, 0] * 1e6
    vdd, vref, bo, nb, st, idd = [a[:, i] for i in range(1, 12, 2)]
    fin = lambda x: float(np.median(x[t > t[-1] - 20]))
    vf = fin(vref)
    valid = bo > vdd / 2
    res = dict(corner=corner, temp=temp, kind=kind, dip=dip, vref_final=vf,
               idd_final_uA=float(-fin(idd) * 1e6), bo_final=fin(bo))
    if kind == "dip":
        during = (t > 170) & (t < 250)
        res.update(bo_min_dip=float(bo[during].min()), valid_frac_dip=float(valid[during].mean()),
                   vref_dip=float(np.median(vref[during])), nb_dip=float(np.median(nb[during])),
                   st_max_dip=float(st[during].max()),
                   t_revalid_us=float(t[np.where(valid & (t > 270))[0][0]]) if (valid & (t > 270)).any() else None)
    else:
        idx = np.where(valid)[0]
        over1 = np.where(np.abs(vref - vf) > 0.001)[0]
        res.update(t_bo_assert_us=float(t[idx[0]]) if len(idx) else None,
                   vdd_at_assert=float(vdd[idx[0]]) if len(idx) else None,
                   vref_at_assert=float(vref[idx[0]]) if len(idx) else None,
                   verr_at_assert_mV=float((vref[idx[0]] - vf) * 1e3) if len(idx) else None,
                   settle_1mV_us=float(t[over1[-1]]) if len(over1) else 0.0)
    return name, res

if __name__ == "__main__":
    specs = [(f"bo093_sa_{c}{t}", c, t, None)
             for c, t in (("tt", 27), ("ss", -40), ("ff", -40), ("ss", 105), ("ff", 105))]
    specs += [(f"bo093_sa_tt27_s{s}", "tt", 27, s) for s in range(301, 333)]
    res = parallel(specs, job_sa, workers=4)
    for c, t in (("tt", 27), ("ss", -40), ("ff", -40), ("ss", 105), ("ff", 105)):
        r = res[f"bo093_sa_{c}{t}"]
        print(f"sa {c}{t} trip_up {r['trip_up']:.3f} trip_dn {r['trip_down']:.3f} "
              f"hyst {r['hyst_mV']:.0f}mV idd@3.3 {r['idd_at_3p3_uA']:.2f}uA", flush=True)
    mc = [res[f"bo093_sa_tt27_s{s}"] for s in range(301, 333)]
    summary = dict(
        trip_up_V=sigma_ci([r["trip_up"] for r in mc]),
        trip_down_V=sigma_ci([r["trip_down"] for r in mc]),
        hyst_mV=sigma_ci([r["hyst_mV"] for r in mc]),
        idd_at_3p3_uA=sigma_ci([r["idd_at_3p3_uA"] for r in mc]))
    for k, v in summary.items():
        print("mc tt27", k, "mean %.4f sig %.4f CI[%.4f,%.4f] min %.4f max %.4f" %
              (v["mean"], v["sigma"], v["sigma_ci95"][0], v["sigma_ci95"][1], v["min"], v["max"]), flush=True)
    specs2 = [(f"bo093_dip{dip}_tt27", "tt", 27, "dip", dip) for dip in (2.7, 2.95, 1.8)]
    specs2 += [("bo093_dip2.7_ff-40", "ff", -40, "dip", 2.7),
               ("bo093_dip2.7_ss-40", "ss", -40, "dip", 2.7),
               ("bo093_start_r50_tt27", "tt", 27, "start", 50),
               ("bo093_start_r1000_tt27", "tt", 27, "start", 1000)]
    res2 = parallel(specs2, job_int, workers=4)
    for n, r in sorted(res2.items()):
        print(n, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()}, flush=True)
    json.dump(dict(standalone=res, mc_summary=summary, integrated=res2),
              open(M / "results/brownout093.json", "w"), indent=1)
    print("BROWNOUT093_DONE")
