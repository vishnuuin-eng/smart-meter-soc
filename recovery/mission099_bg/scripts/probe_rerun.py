#!/usr/bin/env python3
"""Mission099 probe rerun from extracted ZIP alone (needs GF180 PDK +
ngspice-42 at ~/workspace/pdk, ~/workspace/tools as in common099).
Checks: anchor OP tt27 centre, detector base trip, vref noise f1."""
import sys
sys.path.insert(0, 'scripts')
from common099 import *
import numpy as np

# 1 anchor OP
d = (hdr(LIB["tt"], 27) + INC + body(27) + NODESET +
     ".control\nop\nprint v(vref) i(vdd)\n.endc\n.end\n")
vals = parse_prints(run_deck("probe099_anchor", d))
print(f"probe anchor vref={vals['v(vref)']:.4f} (expect 1.2075) "
      f"Idd={-vals['i(vdd)']*1e6:.1f}uA (expect ~120.9)")
assert abs(vals['v(vref)'] - 1.2075) < 0.002
# 2 detector base trip (standalone, no Xhys)
csv = M / "raw/probe099_det.csv"; (M / "raw").mkdir(exist_ok=True)
det = ("Vdd vdd 0 3.3\nVref vref 0 PWL(0 0 2m 1.3 2.2m 1.3 4.2m 0)\n"
       "Xsup st vss vdd vdd pfet_03v3 w=0.5u l=20u m=1 par=1\n"
       "Xsdet st vref ddet vss nfet_03v3 w=20u l=1u m=1 par=1\n"
       "XRddet ddet vss vss ppolyf_u_3k r_length=10u r_width=1u\n"
       "Xinvp stb st vdd vdd pfet_03v3 w=2u l=1u m=1 par=1\n"
       "Xinvn stb st vss vss nfet_03v3 w=1u l=1u m=1 par=1\n"
       "XCst st vss cap_mim_2f0_m3m4_noshield c_length=25u c_width=5u\nVss vss 0 0\n")
d = (hdr(LIB["tt"], 27) + INC + det +
     f".tran 2u 4.2m 0 2u\n.control\nrun\nwrdata {csv} v(vref) v(st)\n.endc\n.end\n")
run_deck("probe099_det", d, rawfile=csv)
a = np.loadtxt(csv); vref, st = a[:, 1], a[:, 3]
up = a[:, 0] < 2.1e-3
i = np.where(up[:-1] & (st[:-1] >= 1.0) & (st[1:] < 1.0))[0][0]
print(f"probe det trip_up={vref[i]:.3f}V (expect ~0.708)")
assert abs(vref[i] - 0.708) < 0.02
# 3 noise f1 integrated 0.1-500Hz
csv = M / "raw/probe099_noise.csv"
d = (hdr(LIB["tt"], 27, fnoicor=1) + INC + body(27, vdd_src="3.3 AC 1") + NODESET +
     f".control\nop\nnoise v(vref) Vdd dec 25 0.1 1meg\nsetplot noise1\n"
     f"wrdata {csv} onoise_spectrum\n.endc\n.end\n")
run_deck("probe099_noise", d, rawfile=csv)
a = np.loadtxt(csv); f, psd = a[:, 0], a[:, 1] ** 2
m = (f >= 0.1) & (f <= 500)
integ = float(np.sqrt(np.trapz(psd[m], f[m])) * 1e6)
print(f"probe noise f1 int0.1-500={integ:.1f}uVrms (expect ~245)")
assert abs(integ - 245) < 25
print("PROBE099_PASS")
