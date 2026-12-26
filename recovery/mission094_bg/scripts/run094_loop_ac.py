#!/usr/bin/env python3
"""Mission094-A2: const-DAC servo loop gain / phase margin by series
voltage injection at gp (bg094_dac_lb diagnostic split gpa/gpb,
Vbreak gpa gpb DC0 AC1, T=-v(gpa)/v(gpb)). TRAN_LOADS + DC vdd so
mismatch draws match the s312 tran deck device list. cgplen sweep
40u=2pF base / 80u=4pF / 120u=6pF. Schematic only, production HOLD."""
import sys, json, cmath, math
sys.path.insert(0, 'scripts')
from common094 import *
import numpy as np

def job(spec):
    name, corner, temp, seed, cgplen = spec
    csv = M / f"raw/{name}.csv"
    cpins, cvs = dac_lines(128, "s", 8); tpins, tvs = dac_lines(32, "t", 6)
    gen = "Bcurv vdd vref I={-%.8g*%.8g*i(vsibp)}\n" % (C_RATIO, h_shape(temp))
    inc = (f".include {M}/src/bg090_ptat_dac.spice\n.include {M}/src/bg092_cand.spice\n"
           f".include {M}/src/bg094_dac_lb.spice\n")
    d = (hdr(LIB[corner], temp, mismatch=0 if seed is None else 1, seed=seed) + inc +
         f"Vdd vdd 0 3.3\nXbg vdd 0 vref ibp ibn icp1 icn2 bg092_cand\n{TRAN_LOADS}"
         f"Xdac vdd 0 vref {cpins} gpa gpb bg094_dac_lb standw=4.5u cgplen={cgplen}\n{cvs}"
         f"Xptat vdd 0 vref xbg.pg xbg.vbc {tpins} bg090_ptat\n{tvs}{gen}"
         "Vbreak gpa gpb DC 0 AC 1\n" + NODESET +
         f".ac dec 30 10 30meg\n.control\nrun\nwrdata {csv} v(gpa) v(gpb) v(vref) v(xdac.vr)\n"
         "print v(vref) v(gpa) v(xdac.vr) i(vdd)\n.endc\n.end\n")
    out = run_deck(name, d, rawfile=csv)
    if not csv.exists():
        return name, dict(fail="no_csv", log_tail=out[-800:])
    a = np.loadtxt(csv)
    # wrdata AC format: freq, then (real,imag) pairs per vector -> check width
    if a.shape[1] != 12:
        return name, dict(fail=f"csv_width_{a.shape[1]}", head=a[:2].tolist())
    f = a[:, 0]
    gpa = a[:, 1] + 1j * a[:, 2]; gpb = a[:, 4] + 1j * a[:, 5]  # wrdata: (f,re,im) per vector
    T = -gpa / gpb
    mag = np.abs(T); ph = np.degrees(np.unwrap(np.angle(T)))
    # unity-gain crossing (first downward)
    pm = ugf = None
    for i in range(len(f) - 1):
        if mag[i] >= 1 > mag[i + 1]:
            frac = (math.log10(mag[i])) / (math.log10(mag[i]) - math.log10(mag[i + 1]))
            ugf = float(10 ** (math.log10(f[i]) + frac * (math.log10(f[i + 1]) - math.log10(f[i]))))
            ph_u = ph[i] + frac * (ph[i + 1] - ph[i])
            pm = float(180 + ph_u); break
    # gain margin at phase=-180
    gm = None
    for i in range(len(f) - 1):
        if ph[i] > -180 >= ph[i + 1]:
            frac = (ph[i] + 180) / (ph[i] - ph[i + 1])
            gm = float(-20 * math.log10(mag[i] * (mag[i + 1] / mag[i]) ** frac)); break
    import re
    mref = re.search(r"v\(vref\)\s*=\s*([-\d.e+]+)", out)
    return name, dict(corner=corner, temp=temp, seed=seed, cgplen=cgplen,
        vref_op=float(mref.group(1)) if mref else None,
        T_dc_dB=float(20 * math.log10(mag[0])), ugf_Hz=ugf, pm_deg=pm, gm_dB=gm,
        mag_at_460k_dB=float(20 * math.log10(mag[np.argmin(abs(f - 460e3))])),
        phase_at_460k_deg=float(ph[np.argmin(abs(f - 460e3))]))

SPECS = []
for cg in ("40u", "80u", "120u"):
    SPECS.append((f"ac094_ff-40_s312_cg{cg}", "ff", -40, 312, cg))
for corner, temp, seed in [("ff", -40, 301), ("ff", -40, None), ("tt", 27, None),
                           ("tt", 27, 312), ("ss", -40, None), ("ff", 105, None),
                           ("ss", 105, None)]:
    for cg in ("40u", "80u"):
        SPECS.append((f"ac094_{corner}{temp}_s{seed}_cg{cg}", corner, temp, seed, cg))

if __name__ == "__main__":
    res = parallel(SPECS, job, workers=4)
    for name, *_ in SPECS:
        r = res[name]
        if "fail" in r:
            print(name, "FAIL", r.get("log_tail", r)[-300:] if isinstance(r.get("log_tail"), str) else r, flush=True); continue
        print(f"{name}: vrefOP {r['vref_op']:.4f} Tdc {r['T_dc_dB']:.1f}dB "
              f"UGF {r['ugf_Hz']/1e3:.0f}kHz PM {r['pm_deg']:.1f}deg GM {r['gm_dB']} "
              f"|T|@460k {r['mag_at_460k_dB']:.1f}dB ph {r['phase_at_460k_deg']:.0f}", flush=True)
    json.dump(res, open(M / "results/loop_ac094.json", "w"), indent=1)
    print("LOOP_AC094_DONE", len(res))
