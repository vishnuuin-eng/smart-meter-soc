#!/usr/bin/env python3
"""Mission094-A4: const-DAC servo compensation exploration by AC loop
gain (series injection at gp, bg094_dac_lb). Variants: XCgp size, A1
bias (rbiaslen), A1 input W (ainw), split-gp R to segment gates
(rgpdlen), Miller cap gp-vr (cmillen), combos. ff-40 nominal + s312
(worst PM corner/seed). TRAN_LOADS, DC vdd, code128/32. PM target
>=55deg with UGF not so low that startup/trim settling breaks
(checked in tran subset later). Schematic only, production HOLD."""
import sys, json, math, re
sys.path.insert(0, 'scripts')
from common094 import *
import numpy as np

def job(spec):
    name, corner, temp, seed, params = spec
    csv = M / f"raw/{name}.csv"
    cpins, cvs = dac_lines(128, "s", 8); tpins, tvs = dac_lines(32, "t", 6)
    gen = "Bcurv vdd vref I={-%.8g*%.8g*i(vsibp)}\n" % (C_RATIO, h_shape(temp))
    inc = (f".include {M}/src/bg090_ptat_dac.spice\n.include {M}/src/bg092_cand.spice\n"
           f".include {M}/src/bg094_dac_lb.spice\n")
    d = (hdr(LIB[corner], temp, mismatch=0 if seed is None else 1, seed=seed) + inc +
         f"Vdd vdd 0 3.3\nXbg vdd 0 vref ibp ibn icp1 icn2 bg092_cand\n{TRAN_LOADS}"
         f"Xdac vdd 0 vref {cpins} gpa gpb bg094_dac_lb standw=4.5u {params}\n{cvs}"
         f"Xptat vdd 0 vref xbg.pg xbg.vbc {tpins} bg090_ptat\n{tvs}{gen}"
         "Vbreak gpa gpb DC 0 AC 1\n" + NODESET.replace("v(xdac.gp)=2.4", "v(gpa)=2.55 v(gpb)=2.55") +
         f".ac dec 30 10 30meg\n.control\nop\nprint v(vref) i(vdd)\nrun\nwrdata {csv} v(gpa) v(gpb)\n.endc\n.end\n")
    out = run_deck(name, d, rawfile=csv)
    if not csv.exists():
        return name, dict(fail="no_csv", log_tail=out[-500:])
    a = np.loadtxt(csv); f = a[:, 0]
    gpa = a[:, 1] + 1j * a[:, 2]; gpb = a[:, 4] + 1j * a[:, 5]
    T = -gpa / gpb; mag = np.abs(T); ph = np.degrees(np.unwrap(np.angle(T)))
    pm = ugf = None
    for i in range(len(f) - 1):
        if mag[i] >= 1 > mag[i + 1]:
            frac = math.log10(mag[i]) / (math.log10(mag[i]) - math.log10(mag[i + 1]))
            ugf = float(10 ** (math.log10(f[i]) + frac * (math.log10(f[i + 1]) - math.log10(f[i]))))
            pm = float(180 + ph[i] + frac * (ph[i + 1] - ph[i])); break
    gm = None
    for i in range(len(f) - 1):
        if ph[i] > -180 >= ph[i + 1]:
            frac = (ph[i] + 180) / (ph[i] - ph[i + 1])
            gm = float(-20 * math.log10(mag[i] * (mag[i + 1] / mag[i]) ** frac)); break
    mref = re.search(r"v\(vref\)\s*=\s*([-\d.e+]+)", out)
    return name, dict(corner=corner, temp=temp, seed=seed, params=params,
        vref_op=float(mref.group(1)) if mref else None,
        T_dc_dB=float(20 * math.log10(mag[0])), ugf_Hz=ugf, pm_deg=pm, gm_dB=gm)

VARIANTS = [
    ("base", ""), ("cg80", "cgplen=80u"), ("cg160", "cgplen=160u"),
    ("cg320", "cgplen=320u"), ("rb2880", "rbiaslen=2880u"),
    ("rb5760", "rbiaslen=5760u"), ("ain2p5", "ainw=2.5u"),
    ("rgpd33", "rgpdlen=33u"), ("rgpd100", "rgpdlen=100u"),
    ("cmil20", "cmillen=20u"), ("cmil40", "cmillen=40u"),
    ("rgpd33_cg80", "rgpdlen=33u cgplen=80u"),
    ("rgpd33_rb2880", "rgpdlen=33u rbiaslen=2880u"),
    ("cmil40_rgpd33", "cmillen=40u rgpdlen=33u"),
    ("combo1", "rgpdlen=33u rbiaslen=2880u cgplen=80u"),
    ("combo2", "rgpdlen=33u rbiaslen=5760u cgplen=80u cmillen=20u"),
]
SPECS = [(f"lx094_ff-40_{'nom' if s is None else 's'+str(s)}_{v}", "ff", -40, s, p)
         for s in (None, 312) for v, p in VARIANTS]

if __name__ == "__main__":
    res = parallel(SPECS, job, workers=4)
    for v, p in VARIANTS:
        row = []
        for s in (None, 312):
            r = res[f"lx094_ff-40_{'nom' if s is None else 's'+str(s)}_{v}"]
            row.append("FAIL" if "fail" in r else
                       f"PM{r['pm_deg']:.0f} UGF{r['ugf_Hz']/1e3:.0f}k GM{r['gm_dB'] if r['gm_dB'] is None else round(r['gm_dB'],1)}")
        print(f"{v:16s} nom[{row[0]}] s312[{row[1]}]", flush=True)
    json.dump(res, open(M / "results/loop_explore094.json", "w"), indent=1)
    print("LOOP_EXPLORE094_DONE", len(res))
