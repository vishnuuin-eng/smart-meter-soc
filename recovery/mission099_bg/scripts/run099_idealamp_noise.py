#!/usr/bin/env python3
"""Mission099 outside-amp noise: core variant with servo amp replaced
by ideal behavioral VCVS [B diagnostic] pg = 2.367 - A*(v(nt1)-v(nt2))
(sign/gain checked by OP vref + nt1-nt2 ~0). Remaining noise =
mirrors/PNP/resistors/DAC/PTAT/detector (outside chopper). Amp share
= total - outside (variance). A=200/1000 (20k killed: OP non-convergence) sensitivity.
fnoicor=1/0 tt27. Schematic only, no push, production HOLD."""
import sys, json
sys.path.insert(0, 'scripts')
from common099 import *
import numpy as np

def make_variant():
    base = (M / "src/bg092_cand.spice").read_text()
    lines = []
    skip = ("Xstail", "Xsin1", "Xsin2", "Xsfd1", "Xsfd2", "Xsnc1",
            "Xsnc2", "Xoutd", "Xspref", "Xspout", "Xspc1", "Xspc2")
    for ln in base.splitlines():
        if ln.startswith(skip):
            continue
        lines.append(ln)
    v = "\n".join(lines) + "\n"
    v = v.replace(".subckt bg092_cand", ".subckt bg099_idealamp")
    v = v.replace("+ seedw=0.5u seedl=8u", "+ seedw=0.5u seedl=8u ampgain=1000")
    v = v.replace(".ends bg092_cand",
                  "* ideal servo [B]: pg rises when nt2>nt1 (mirror current down)\n"
                  "Bpg pg vss V={2.367-0.5*tanh(ampgain*(v(nt1)-v(nt2))/0.5)}\n"
                  ".ends bg099_idealamp")
    v = "* Mission099 ideal-amp diagnostic variant of bg092_cand [B].\n" + v
    (M / "src/bg099_idealamp.spice").write_text(v)

def job(spec):
    name, fnoicor, gain = spec
    csv = M / f"raw/{name}.csv"
    inc = INC + f".include {M}/src/bg099_idealamp.spice\n"
    d = (hdr(LIB["tt"], 27, fnoicor=fnoicor) + inc +
         body(27, vdd_src="3.3 AC 1", core="bg099_idealamp",
              core_params=f" ampgain={gain}") + NODESET +
         f".control\nop\nprint v(vref) i(vdd) v(xbg.pg) v(xbg.nt1) v(xbg.nt2)\n"
         f"noise v(vref) Vdd dec 25 0.1 1meg\nsetplot noise1\n"
         f"wrdata {csv} onoise_spectrum\n.endc\n.end\n")
    out = run_deck(name, d, rawfile=csv, timeout=240)
    if not csv.exists():
        return name, dict(fail=out[-400:])
    a = np.loadtxt(csv); f, psd = a[:, 0], a[:, 1] ** 2
    def integ(f1, f2):
        m = (f >= f1) & (f <= f2)
        return float(np.sqrt(np.trapz(psd[m], f[m])) * 1e6)
    def at(f0):
        return float(np.sqrt(psd[int(np.argmin(np.abs(f - f0)))]) * 1e9)
    vals = parse_prints(out)
    return name, dict(fnoicor=fnoicor, gain=gain, vref_op=vals.get("v(vref)"),
        pg=vals.get("v(xbg.pg)"), dnt_uV=(vals.get("v(xbg.nt1)", 0) - vals.get("v(xbg.nt2)", 0)) * 1e6,
        psd_nVrtHz={str(x): at(x) for x in (1, 10, 100, 1000, 100000)},
        integ_uVrms={"0.1-10": integ(0.1, 10), "0.1-500": integ(0.1, 500),
                     "10-500": integ(10, 500)})

if __name__ == "__main__":
    make_variant()
    res = parallel([("idealamp099v3_f1_g1k", 1, 1000), ("idealamp099v3_f1_g200", 1, 200),
                    ("idealamp099v3_f0_g1k", 0, 1000)], job, workers=3)
    for n, x in res.items():
        print(n, "FAIL" if "fail" in x else
              f"vref{x['vref_op']:.4f} pg{x['pg']:.3f} dnt{x['dnt_uV']:.1f}uV PSD1Hz{x['psd_nVrtHz']['1']:.0f} "
              f"int0.1-500={x['integ_uVrms']['0.1-500']:.1f}uV 0.1-10={x['integ_uVrms']['0.1-10']:.1f}uV",
              flush=True)
    json.dump(res, open(M / "results/idealamp_noise099.json", "w"), indent=1)
    print("IDEALAMP099_DONE")
