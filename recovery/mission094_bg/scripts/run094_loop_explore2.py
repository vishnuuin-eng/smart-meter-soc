#!/usr/bin/env python3
"""Mission094-A5: compensation exploration round2: lead Rz series with
XCgp, smaller A1 input, vr cap, mild bias reduction, combos.
ff-40 nominal + s312. OP vref must stay ~1.21V (rb>=2880 collapsed OP
in round1, rejected). Metrics: first-crossing PM/UGF + worst phase
while |T|>1 + winding of 1+T (conditional-stability check)."""
import sys, json, math
sys.path.insert(0, 'scripts')
from common094 import *
from run094_loop_explore import job
import numpy as np

VARIANTS = [
    ("rz17", "rzlen=17u"), ("rz33", "rzlen=33u"), ("rz67", "rzlen=67u"),
    ("rz33_cg80", "rzlen=33u cgplen=80u"), ("rz67_cg80", "rzlen=67u cgplen=80u"),
    ("rz33_cg160", "rzlen=33u cgplen=160u"), ("rz100_cg80", "rzlen=100u cgplen=80u"),
    ("rz150_cg160", "rzlen=150u cgplen=160u"), ("rz33_cg320", "rzlen=33u cgplen=320u"),
    ("lead_combo", "rzlen=33u cgplen=80u ainw=2.5u"),
    ("lead_combo2", "rzlen=67u cgplen=160u ainw=2.5u"),
    ("lead_combo3", "rzlen=33u cgplen=160u ainw=2.5u"),
]
SPECS = [(f"lx2_ff-40_{'nom' if s is None else 's'+str(s)}_{v}", "ff", -40, s, p)
         for s in (None, 312) for v, p in VARIANTS]

def extra_metrics(name):
    a = np.loadtxt(M / f"raw/{name}.csv"); f = a[:, 0]
    T = -(a[:, 1] + 1j * a[:, 2]) / (a[:, 4] + 1j * a[:, 5])
    mag = np.abs(T); ph = np.degrees(np.angle(T))
    wind = float(np.sum(np.diff(np.unwrap(np.angle(1 + T)))) / (2 * math.pi))
    worst = float(ph[mag > 1].min()) if (mag > 1).any() else None
    ncross = int(np.sum((mag[:-1] - 1) * (mag[1:] - 1) < 0))
    return dict(winding=wind, worst_phase_mag_gt_1=worst, n_crossings=ncross)

if __name__ == "__main__":
    res = parallel(SPECS, job, workers=4)
    for name in res:
        if "fail" not in res[name]:
            res[name].update(extra_metrics(name))
    for v, p in VARIANTS:
        row = []
        for s in (None, 312):
            r = res[f"lx2_ff-40_{'nom' if s is None else 's'+str(s)}_{v}"]
            if "fail" in r:
                row.append("FAIL")
            else:
                pm = f"{r['pm_deg']:.0f}" if r['pm_deg'] is not None else "None"
                ugf = f"{r['ugf_Hz']/1e3:.0f}k" if r['ugf_Hz'] else "None"
                row.append(f"vref{r['vref_op']:.3f} PM{pm} UGF{ugf} "
                           f"worst{r['worst_phase_mag_gt_1']:.0f} wind{r['winding']:+.2f} nc{r['n_crossings']}")
        print(f"{v:16s} nom[{row[0]}] s312[{row[1]}]", flush=True)
    json.dump(res, open(M / "results/loop_explore2_094.json", "w"), indent=1)
    print("LOOP_EXPLORE2_094_DONE", len(res))
