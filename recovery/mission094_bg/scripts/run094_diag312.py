#!/usr/bin/env python3
"""Mission094-A1: reproduce seed312 ff-40 r50 vref oscillation with internal
const-DAC/PTAT probes + ablations (no-DAC, no-PTAT, extra Cgp compensation).
Same deck conditions as mission093 tran MC: mismatch-only, gear
reltol0.003/trtol2, step 0.5us, ramp 50us +150us settle, TRAN_LOADS,
const code128 / PTAT code32, Bcurv [B]. Controls: nominal ff-40, s301.
Schematic only GF180 3.3V <=105C, no push/layout, production HOLD."""
import sys, json
sys.path.insert(0, 'scripts')
from common094 import *
import numpy as np

PROBES = ["v(vdd)", "v(vref)", "v(xbg.nt1)", "v(xbg.nt2)", "v(xbg.st)",
          "v(xbg.pg)", "v(xbg.nb)", "v(xdac.gp)", "v(xdac.vr)", "v(xdac.dl)",
          "v(xdac.na)", "v(xdac.gn)", "v(xdac.gpc)", "v(xdac.nbc)",
          "v(xdac.tail)", "v(xptat.gn)", "v(xptat.na)", "i(vdd)"]
# no-DAC / no-PTAT decks drop the corresponding probes
def probes_for(dac_on, ptat_on):
    return [p for p in PROBES if (dac_on or "xdac" not in p) and (ptat_on or "xptat" not in p)]

def job(spec):
    name, seed, dac_on, ptat_on, extra = spec
    corner, temp, ramp, settle = "ff", -40, 50, 150
    csv = M / f"raw/{name}.csv"
    pr = probes_for(dac_on, ptat_on)
    d = (hdr(LIB[corner], temp, mismatch=0 if seed is None else 1, seed=seed) +
         ".options method=gear reltol=0.003 trtol=2 abstol=1e-11 vntol=3e-6\n" + BGINC +
         body(temp, vdd_src=f"PWL(0 0 {ramp}u 3.3 {ramp+settle}u 3.3)",
              loads=TRAN_LOADS, dac_on=dac_on, ptat_on=ptat_on, extra=extra) +
         f".ic v(vref)=0 v(xbg.pg)=0\n.tran 0.5u {ramp+settle}u 0 0.5u uic\n"
         f".control\nrun\nwrdata {csv} {' '.join(pr)}\n.endc\n.end\n")
    out = run_deck(name, d, rawfile=csv)
    if not csv.exists():
        return name, dict(fail="no_csv", log_tail=out[-500:])
    a = np.loadtxt(csv); t = a[:, 0] * 1e6
    v = {p: a[:, 1 + 2 * i] for i, p in enumerate(pr)}
    late = t > t[-1] - 50
    stats = {p: dict(median=float(np.median(v[p][late])),
                     pp_mV=float((v[p][late].max() - v[p][late].min()) * 1e3))
             for p in pr}
    vf = stats["v(vref)"]["median"]; nbf = stats["v(xbg.nb)"]["median"]
    # oscillation period from vref zero crossings after 120us
    m = t > 120; x = v["v(vref)"][m] - vf; tt = t[m]
    zc = tt[np.where(np.diff(np.sign(x)) != 0)]
    period = float(np.median(np.diff(zc)) * 2) if len(zc) > 4 else None
    return name, dict(seed=seed, dac_on=dac_on, ptat_on=ptat_on, extra=extra.strip(),
        vref_final=vf, vref_pp_mV=stats["v(vref)"]["pp_mV"], period_us=period,
        nb_peak_over_mV=float((v["v(xbg.nb)"].max() - nbf) * 1e3),
        idd_final_uA=float(-stats["i(vdd)"]["median"] * 1e6),
        st_final=stats["v(xbg.st)"]["median"], probes=stats)

SPECS = [
    ("diag094_base_s312", 312, True, True, ""),
    ("diag094_base_s301", 301, True, True, ""),
    ("diag094_base_nom", None, True, True, ""),
    ("diag094_nodac_s312", 312, False, True, ""),
    ("diag094_noptat_s312", 312, True, False, ""),
    ("diag094_cgp2p_s312", 312, True, True, "Ccgpx xdac.gp vdd 2p\n"),
    ("diag094_cgp8p_s312", 312, True, True, "Ccgpx xdac.gp vdd 8p\n"),
    ("diag094_cvr2p_s312", 312, True, True, "Ccvx xdac.vr 0 2p\n"),
]

if __name__ == "__main__":
    res = parallel(SPECS, job, workers=4)
    for name, *_ in SPECS:
        r = res[name]
        if "fail" in r:
            print(name, "FAIL", r["log_tail"][-200:], flush=True); continue
        gp = r["probes"].get("v(xdac.gp)", {})
        vr = r["probes"].get("v(xdac.vr)", {})
        print(f"{name}: vref {r['vref_final']:.4f}V pp {r['vref_pp_mV']:.2f}mV "
              f"period {r['period_us']} nb+ {r['nb_peak_over_mV']:.1f}mV "
              f"Idd {r['idd_final_uA']:.1f}uA gp_med {gp.get('median', float('nan')):.3f} "
              f"gp_pp {gp.get('pp_mV', float('nan')):.1f}mV vr_med {vr.get('median', float('nan')):.3f} "
              f"vr_pp {vr.get('pp_mV', float('nan')):.2f}mV", flush=True)
    json.dump(res, open(M / "results/diag312_094.json", "w"), indent=1)
    print("DIAG094_DONE", len(res))
