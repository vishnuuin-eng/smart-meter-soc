#!/usr/bin/env python3
"""Mission099 servo-amp standalone noise: amp devices copied verbatim
from bg092_cand (stail/sin/sfd/snc/outd/spref/spout/spc), bias
voltages from anchor OP (pg2.367, nb1.606, nt0.709; nn0.80 est,
checked via device currents ~5uA/side). Input-referred noise
inoise_spectrum (diff input nt2-nt1) -> vref-referred via
Vos->vref gain R2/R1~10.1 [E, Mission092] vs total vref PSD from
run099_noise.py. Chopped estimate [E folding]: amp flicker below
fchop=100kHz removed, replaced by folded amp PSD near fchop
(white+flicker there, odd-harmonic weights 8/(pi^2 k^2) on PSD
averaged +-f, as Mission093); outside-amp PSD unchanged.
fnoicor=1 and 0. Schematic only, no push, production HOLD."""
import sys, json
sys.path.insert(0, 'scripts')
from common099 import *
import numpy as np

AMP = """Vdd vdd 0 3.3
Vtail pg_bias 0 2.367
Vnn nn 0 0.80
Vnb nb 0 1.606
Vnt2 nt2 0 DC 0.709 AC 1
Vnt1 nt1 0 0.709
Xstail stt pg_bias vdd vdd pfet_03v3 w=7u l=2u m=4 par=4
Xsin1 snd1 nt2 stt stt pfet_03v3 w=10u l=4u m=16 par=16
Xsin2 snd2 nt1 stt stt pfet_03v3 w=10u l=4u m=16 par=16
Xsfd1 snd1 nn 0 0 nfet_03v3 w=5u l=8u m=8 par=8
Xsfd2 snd2 nn 0 0 nfet_03v3 w=5u l=8u m=8 par=8
Xsnc1 sna nb snd1 snd1 nfet_03v3 w=7u l=8u m=4 par=4
Xsnc2 pgd nb snd2 snd2 nfet_03v3 w=7u l=8u m=4 par=4
Xoutd pg pg pgd pgd nfet_03v3 w=10u l=1u m=1 par=1
Xspref snb snb vdd vdd pfet_03v3 w=10u l=2u m=4 par=4
Xspout sno snb vdd vdd pfet_03v3 w=10u l=2u m=4 par=4
Xspc1 sna sna snb snb pfet_03v3 w=10u l=2u m=16 par=16
Xspc2 pg sna sno sno pfet_03v3 w=10u l=2u m=16 par=16
Cpg pg vdd 5p
"""

def job(fnoicor):
    name = f"ampnoise099_f{fnoicor}"
    csv = M / f"raw/{name}.csv"
    d = (hdr(LIB["tt"], 27, fnoicor=fnoicor) + INC + AMP +
         ".nodeset v(pg)=2.367 v(sna)=1.7 v(sno)=1.7 v(snb)=2.3 v(stt)=1.9\n"
         f".control\nop\nprint v(pg) v(sna) v(sno) @m.xsin1.m0[id] @m.xsfd1.m0[id] @m.xspc2.m0[id]\n"
         f"noise v(pg) Vnt2 dec 25 0.1 1meg\nsetplot noise1\n"
         f"wrdata {csv} frequency onoise_spectrum inoise_spectrum\n.endc\n.end\n")
    out = run_deck(name, d, rawfile=csv)
    a = np.loadtxt(csv)
    f, ino = a[:, 0], a[:, 5]  # cols: f f onoise f inoise? wrdata x y pairs: 0:f 1:f 2:onoise 3:f 4:inoise... verify below
    # wrdata with explicit frequency: each vector preceded by x => 6 cols
    print(name, "cols", a.shape, "head", a[0], flush=True)
    ino = a[:, 5] if a.shape[1] >= 6 else a[:, 3]
    def integ(f1, f2, scale=1.0):
        m = (f >= f1) & (f <= f2)
        return float(np.sqrt(np.trapz((ino[m] * scale) ** 2, f[m])) * 1e6)
    def at(f0):
        return float(np.interp(f0, f, ino) * 1e9)
    vals = parse_prints(out)
    return name, dict(fnoicor=fnoicor, op=vals,
        inoise_nVrtHz={str(x): at(x) for x in (1, 10, 100, 1000, 100000)},
        integ_in_uVrms={"0.1-10": integ(0.1, 10), "0.1-500": integ(0.1, 500)},
        integ_vrefref_uVrms={"0.1-10": integ(0.1, 10, 10.1), "0.1-500": integ(0.1, 500, 10.1)})

if __name__ == "__main__":
    res = dict(job(f) for f in (1, 0))
    for n, x in res.items():
        print(n, x["op"], "inoise1Hz", round(x["inoise_nVrtHz"]["1"]),
              "100Hz", round(x["inoise_nVrtHz"]["100"]),
              "100k", round(x["inoise_nVrtHz"]["100000"], 1),
              "vrefref int0.1-500 uV", round(x["integ_vrefref_uVrms"]["0.1-500"], 1), flush=True)
    json.dump(res, open(M / "results/amp_noise099.json", "w"), indent=1)
    print("AMP_NOISE099_DONE")
