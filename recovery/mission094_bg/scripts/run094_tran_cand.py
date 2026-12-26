#!/usr/bin/env python3
"""Mission094-A6: tran test of lead-compensation candidates, ff-40 r50,
trap fine step 0.05us (gear coarse masked base oscillation), seeds
nominal/301/312. Candidates: rz17 (51k, XCgp2pF), rz33_cg80 (99k,4pF),
lead_combo3 (99k,8pF,ainW5). Base trap results in trap_check094.json."""
import sys, json
sys.path.insert(0, 'scripts')
from common094 import *
import numpy as np

INC = (f".include {M}/src/bg090_ptat_dac.spice\n.include {M}/src/bg092_cand.spice\n"
       f".include {M}/src/bg094_dac.spice\n")
VARIANTS = [("rz33_cg160", "rzlen=33u cgplen=160u"),
            ("rz67_cg160", "rzlen=67u cgplen=160u"),
            ("rz33_cg160_ain5", "rzlen=33u cgplen=160u ainw=5u"),
            ("rz33_cg80_ain2p5", "rzlen=33u cgplen=80u ainw=2.5u")]

def job(spec):
    name, variant, params, seed = spec
    csv = M / f"raw/{name}.csv"
    d = (hdr(LIB["ff"], -40, mismatch=0 if seed is None else 1, seed=seed) +
         ".options method=trap reltol=0.001 trtol=1 abstol=1e-12 vntol=1e-6\n" + INC +
         body(-40, vdd_src="PWL(0 0 50u 3.3 200u 3.3)", loads=TRAN_LOADS,
              dac_sub="bg094_dac", dac_params=f"standw=4.5u {params}") +
         f".ic v(vref)=0 v(xbg.pg)=0\n.tran 0.05u 200u 0 0.05u uic\n"
         f".control\nrun\nwrdata {csv} v(vref) v(xdac.gp) v(xdac.vr) v(xbg.nb) v(xbg.st) i(vdd)\n.endc\n.end\n")
    out = run_deck(name, d, rawfile=csv, timeout=1200)
    if not csv.exists():
        return name, dict(fail="no_csv", log_tail=out[-500:])
    a = np.loadtxt(csv); t = a[:, 0] * 1e6
    vref, gp, vr, nb, st, idd = [a[:, 1 + 2 * i] for i in range(6)]
    late = t > 150
    vf = float(np.median(vref[late]))
    over = np.where(np.abs(vref - vf) > 0.001)[0]
    return name, dict(variant=variant, params=params, seed=seed, vref_med=vf,
        vref_pp_mV=float((vref[late].max() - vref[late].min()) * 1e3),
        gp_pp_mV=float((gp[late].max() - gp[late].min()) * 1e3),
        vr_min=float(vr[late].min()), vr_max=float(vr[late].max()),
        nb_peak_over_mV=float((nb.max() - np.median(nb[late])) * 1e3),
        settle_1mV_us=float(t[over[-1]]) if len(over) else 0.0,
        st_final=float(np.median(st[late])),
        idd_uA=float(-np.median(idd[late]) * 1e6))

SPECS = [(f"tc094_{v}_{'nom' if s is None else 's'+str(s)}", v, p, s)
         for v, p in VARIANTS for s in (312, None)]

if __name__ == "__main__":
    res = parallel(SPECS, job, workers=4)
    for name, *_ in SPECS:
        r = res[name]
        print(name, "FAIL" if "fail" in r else
              f"vref{r['vref_med']:.4f} pp{r['vref_pp_mV']:.3f}mV gp_pp{r['gp_pp_mV']:.1f} "
              f"vr[{r['vr_min']:.2f},{r['vr_max']:.2f}] nb+{r['nb_peak_over_mV']:.1f} "
              f"settle{r['settle_1mV_us']:.0f}us Idd{r['idd_uA']:.1f}", flush=True)
    json.dump(res, open(M / "results/tran_cand2_094.json", "w"), indent=1)
    print("TRAN_CAND094_DONE", len(res))
