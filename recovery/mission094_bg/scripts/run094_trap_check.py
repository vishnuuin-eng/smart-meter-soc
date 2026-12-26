#!/usr/bin/env python3
"""Mission094-A3: is nominal/s301 DAC servo oscillation masked by gear
damping? Trap + fine step (0.05us) tran ff-40 r50 base bg091_dac,
nominal/s301/s312, vs gear fine step nominal. Same loads/codes as 093."""
import sys, json
sys.path.insert(0, 'scripts')
from common094 import *
import numpy as np

def job(spec):
    name, seed, method, step = spec
    csv = M / f"raw/{name}.csv"
    opts = (".options method=trap reltol=0.001 trtol=1 abstol=1e-12 vntol=1e-6\n"
            if method == "trap" else
            ".options method=gear reltol=0.001 trtol=1 abstol=1e-12 vntol=1e-6\n")
    d = (hdr(LIB["ff"], -40, mismatch=0 if seed is None else 1, seed=seed) + opts + BGINC +
         body(-40, vdd_src="PWL(0 0 50u 3.3 200u 3.3)", loads=TRAN_LOADS) +
         f".ic v(vref)=0 v(xbg.pg)=0\n.tran {step}u 200u 0 {step}u uic\n"
         f".control\nrun\nwrdata {csv} v(vref) v(xdac.gp) v(xdac.vr) v(xbg.nb) i(vdd)\n.endc\n.end\n")
    out = run_deck(name, d, rawfile=csv, timeout=1200)
    if not csv.exists():
        return name, dict(fail="no_csv", log_tail=out[-500:])
    a = np.loadtxt(csv); t = a[:, 0] * 1e6
    vref, gp, vr, nb, idd = [a[:, 1 + 2 * i] for i in range(5)]
    late = t > 150
    return name, dict(seed=seed, method=method, step_us=step,
        vref_med=float(np.median(vref[late])),
        vref_pp_mV=float((vref[late].max() - vref[late].min()) * 1e3),
        gp_pp_mV=float((gp[late].max() - gp[late].min()) * 1e3),
        vr_min=float(vr[late].min()), vr_max=float(vr[late].max()),
        nb_peak_over_mV=float((nb.max() - np.median(nb[late])) * 1e3),
        idd_uA=float(-np.median(idd[late]) * 1e6))

SPECS = [("trap094_nom", None, "trap", 0.05), ("trap094_s301", 301, "trap", 0.05),
         ("trap094_s312", 312, "trap", 0.05), ("gear094fine_nom", None, "gear", 0.05),
         ("trap094_nom_tt27", None, "trap", 0.05)]
# last spec is ff-40 in job(); tt27 handled by name only in first run - drop it
SPECS = SPECS[:4]

if __name__ == "__main__":
    res = parallel(SPECS, job, workers=4)
    for name, *_ in SPECS:
        print(name, res[name], flush=True)
    json.dump(res, open(M / "results/trap_check094.json", "w"), indent=1)
    print("TRAP094_DONE")
