#!/usr/bin/env python3
"""Verify src/bg092_cand.spice as-is (ppoly 3M throttle device, not
ideal R): tran ff-40/ss-40/tt27 r1/r50/r200/r1000 + ff-40 r5000."""
import sys, json
sys.path.insert(0, 'scripts')
from common092 import *
import run092_tran as T

def job(spec):
    name, corner, temp, ramp = spec
    extra, step = 300, (0.1 if ramp <= 1 else 0.25 if ramp <= 50 else 0.5 if ramp <= 200 else 1.0 if ramp <= 1000 else 2.0)
    csv = M / f"raw/{name}.csv"
    d = (hdr(LIB[corner], temp) +
         f".include {REC}/mission090_bg_por/src/bg090_ptat_dac.spice\n"
         f".include {M}/src/bg092_cand.spice\n.include {M}/src/bg091_dac.spice\n" +
         body(temp, "", f"PWL(0 0 {ramp}u 3.3 {ramp+extra}u 3.3)", loads=TRAN_LOADS)
         .replace("bg092 ", "bg092_cand ") +
         f".ic v(vref)=0 v(xbg.pg)=0\n.tran {step}u {ramp+extra}u 0 {step}u uic\n"
         ".control\nrun\nwrdata {CSV} v(vdd) v(vref) v(xbg.nt1) v(xbg.nt2) v(xbg.st) "
         "v(xbg.stb) v(xbg.pg) v(xbg.nb) v(xbg.nn) v(xbg.vbc) v(xbg.seedm) i(vdd)\n.endc\n.end\n")
    # reuse analysis by monkeypatching variant params
    T.VARIANTS["cand092src"] = ""
    orig = T.deck
    T.deck = lambda c, t, r, p, extra=40, step=None: d
    try:
        return T.job((name, corner, temp, ramp, "cand092src", extra, step))
    finally:
        T.deck = orig

if __name__ == "__main__":
    specs = []
    for corner, temp in (("ff",-40),("ss",-40),("tt",27)):
        for ramp in (1, 50, 200, 1000):
            specs.append((f"tr092L_cand092src_{corner}{temp}_r{ramp}", corner, temp, ramp))
    specs.append(("tr092L_cand092src_ff-40_r5000", "ff", -40, 5000))
    res = parallel(specs, job, workers=3)
    old = json.load(open(M/"results/tran092.json")) if (M/"results/tran092.json").exists() else {}
    old.update(res); json.dump(old, open(M/"results/tran092.json", "w"), indent=1)
    for n, r in sorted(res.items()):
        print(n, "nb+=%.1fmV vrefFin=%.4f vrefPkOverOP=%s idd=%.1f stFin=%.3f started=%s" %
              (r["nb_peak_over_mV"], r["vref_final"],
               ("%.1f" % r["vref_peak_over_op_mV"]) if r.get("vref_peak_over_op_mV") is not None else "?",
               r["idd_final_uA"], r["st_final"], r["started"]))
    print("CAND_SRC_DONE", len(res))
