#!/usr/bin/env python3
"""Mission093 masked brownout variant check (brownout093m, st-gated
pulldown). Integrated: start r50/r1000 tt27 (early-assert fix?),
dip2.7 tt27 + dip2.7 ff-40 (retry of unmasked TIMEOUT deck).
Reports all bo valid episodes, not just first assert."""
import sys, json
sys.path.insert(0, 'scripts')
from common093 import *
import numpy as np
INC = f".include {M}/src/brownout093m.spice\n"

def job(spec):
    name, corner, temp, kind, dip = spec
    csv = M / f"raw/{name}.csv"
    if kind == "dip":
        src = f"PWL(0 0 50u 3.3 150u 3.3 160u {dip} 260u {dip} 270u 3.3 420u 3.3)"
        tstop = 420
    else:
        src = f"PWL(0 0 {dip}u 3.3 {dip+200}u 3.3)"; tstop = dip + 200
    extra = "Xbo vdd 0 vref xbg.st bo brownout093m\n"
    d = (hdr(LIB[corner], temp) + ".options method=gear reltol=0.003 trtol=2 abstol=1e-11 vntol=3e-6\n"
         + BGINC + INC + body(temp, vdd_src=src, loads=TRAN_LOADS, extra=extra) +
         f".ic v(vref)=0 v(xbg.pg)=0 v(bo)=0\n.tran 1u {tstop}u 0 1u uic\n"
         f".control\nrun\nwrdata {csv} v(vdd) v(vref) v(bo) v(xbg.nb) v(xbg.st) i(vdd)\n.endc\n.end\n")
    out = run_deck(name, d, rawfile=csv)
    if not csv.exists(): return name, dict(fail="no_csv", log_tail=out[-400:])
    a = np.loadtxt(csv); t = a[:, 0] * 1e6
    vdd, vref, bo, nb, st, idd = [a[:, i] for i in range(1, 12, 2)]
    valid = bo > vdd / 2
    edges = []
    for i in np.where(valid[1:] != valid[:-1])[0]:
        edges.append(dict(t_us=float(t[i]), vdd=float(vdd[i]), vref=float(vref[i]),
                          bo=float(bo[i]), st=float(st[i]), to_valid=bool(valid[i + 1])))
    fin = lambda x: float(np.median(x[t > t[-1] - 20]))
    res = dict(corner=corner, temp=temp, kind=kind, dip=dip, edges=edges,
               vref_final=fin(vref), bo_final=fin(bo), idd_final_uA=float(-fin(idd) * 1e6))
    if kind == "dip":
        during = (t > 170) & (t < 250)
        res.update(valid_frac_dip=float(valid[during].mean()),
                   vref_dip=float(np.median(vref[during])))
    return name, res

if __name__ == "__main__":
    specs = [("bom093_start_r50_tt27", "tt", 27, "start", 50),
             ("bom093_start_r1000_tt27", "tt", 27, "start", 1000),
             ("bom093_dip2.7_tt27", "tt", 27, "dip", 2.7),
             ("bom093_dip2.7_ff-40", "ff", -40, "dip", 2.7)]
    res = parallel(specs, job, workers=4)
    for n, r in sorted(res.items()):
        print(n, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k != "edges"}, flush=True)
        for e in r.get("edges", []):
            print("   edge t=%.1f vdd=%.3f vref=%.3f bo=%.3f st=%.3f to_valid=%s" %
                  (e["t_us"], e["vdd"], e["vref"], e["bo"], e["st"], e["to_valid"]), flush=True)
    json.dump(res, open(M / "results/brownout_mask093.json", "w"), indent=1)
    print("BROWNOUT_MASK093_DONE")
