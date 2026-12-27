#!/usr/bin/env python3
"""Mission099 noise contributor decomposition (fnoicor=1 worst-case,
tt27, 47pF load). ngspice .noise exposes no per-device vectors here,
so decompose by controlled variants [M decks, E algebra]:
- pfet_flicker_off / nfet_flicker_off: override PDK noia params to
  ~0 after lib load (diagnostic only, not a design).
- chopgroup_x4: servo input pair + fold + ncasc multiplicity x4
  (devices chopping swaps: sin/sfd/snc) via bg099_noisevar params.
  Flicker PSD of group /4 => share = (PSD_base-PSD_x4)/(1-1/4).
- mirror_x4: core PMOS mirror+cascode branches m x4.
- no_dac_ptat: core alone (DAC/PTAT/Bcurv removed).
Share algebra valid where flicker dominates (1-100Hz); white/gm
changes noted. Schematic only, no push, production HOLD."""
import sys, json
sys.path.insert(0, 'scripts')
from common099 import *
import numpy as np

def make_variant():
    base = (M / "src/bg092_cand.spice").read_text()
    v = base.replace(".subckt bg092_cand", ".subckt bg099_noisevar")
    v = v.replace("+ seedw=0.5u seedl=8u",
                  "+ seedw=0.5u seedl=8u sinm=16 sfdm=8 sncm=4 mirm=4 sinl=4u sfdl=8u sncl=8u mirl=2u cascl=1u spcl=1u")
    subs = [("Xsin1 snd1 nt2 stt stt pfet_03v3 w=10u l=4u m=16 par=16",
             "Xsin1 snd1 nt2 stt stt pfet_03v3 w=10u l={sinl} m={sinm} par={sinm}"),
            ("Xsin2 snd2 nt1 stt stt pfet_03v3 w=10u l=4u m=16 par=16",
             "Xsin2 snd2 nt1 stt stt pfet_03v3 w=10u l={sinl} m={sinm} par={sinm}"),
            ("Xsfd1 snd1 nn vss vss nfet_03v3 w=5u l=8u m=8 par=8",
             "Xsfd1 snd1 nn vss vss nfet_03v3 w=5u l={sfdl} m={sfdm} par={sfdm}"),
            ("Xsfd2 snd2 nn vss vss nfet_03v3 w=5u l=8u m=8 par=8",
             "Xsfd2 snd2 nn vss vss nfet_03v3 w=5u l={sfdl} m={sfdm} par={sfdm}"),
            ("Xsnc1 sna nb snd1 snd1 nfet_03v3 w=7u l=8u m=4 par=4",
             "Xsnc1 sna nb snd1 snd1 nfet_03v3 w=7u l={sncl} m={sncm} par={sncm}"),
            ("Xsnc2 pgd nb snd2 snd2 nfet_03v3 w=7u l=8u m=4 par=4",
             "Xsnc2 pgd nb snd2 snd2 nfet_03v3 w=7u l={sncl} m={sncm} par={sncm}")]
    for a, b in subs:
        assert a in v, a
        v = v.replace(a, b)
    # mirror branches 1,2,3,6 (m=4 -> mirm); outputs 7/8/9 keep ratio? scale all by mirm/4
    for dev in ("Xmp1 x1", "Xmc1 nt1", "Xmp2 x2", "Xmc2 nt2", "Xmp3 x3",
                "Xmc3 vref", "Xmp6 x6", "Xmc6 nn"):
        old = [ln for ln in v.splitlines() if ln.startswith(dev)][0]
        new = old.replace("m=4 par=4", "m={mirm} par={mirm}")
        v = v.replace(old, new)
    # mirror/cascode L params on all PMOS mirror branches (incl outputs)
    import re as _re
    def _mir_sub(m):
        ln = m.group(0)
        if "pfet_03v3" in ln and ("l=2u" in ln or "l=1u" in ln):
            ln = ln.replace("l=2u", "l={mirl}").replace("l=1u", "l={cascl}")
        return ln
    lines = []
    for ln in v.splitlines():
        if ln.startswith(("Xmp1","Xmc1","Xmp2","Xmc2","Xmp3","Xmc3","Xmp6","Xmc6","Xmp7","Xmc7","Xmp8","Xmc8","Xmp9","Xmc9")):
            ln = _mir_sub(type("M",(),{"group":lambda self,i=0,ln=ln:ln})())
        if ln.startswith(("Xspc1","Xspc2")):
            ln = ln.replace("l=1u", "l={spcl}").replace("l=2u", "l={spcl}")
        lines.append(ln)
    v = "\n".join(lines) + "\n"
    v = v.replace(".ends bg092_cand", ".ends bg099_noisevar")
    v = "* Mission099 noise-decomposition variant of bg092_cand (diagnostic params).\n" + v
    (M / "src/bg099_noisevar.spice").write_text(v)

def job(spec):
    name, core_params, extra_hdr, dac_ptat = spec
    csv = M / f"raw/{name}.csv"
    inc = INC + f".include {M}/src/bg099_noisevar.spice\n"
    if dac_ptat:
        b = body(27, vdd_src="3.3 AC 1", core="bg099_noisevar",
                 core_params=core_params)
    else:
        b = (f"Vdd vdd 0 3.3 AC 1\nXbg vdd 0 vref ibp ibn icp1 icn2 bg099_noisevar{core_params}\n"
             + LOADS)
    d = (hdr(LIB["tt"], 27, fnoicor=1) + extra_hdr + inc + b + NODESET +
         f".control\nop\nprint v(vref) i(vdd)\nnoise v(vref) Vdd dec 25 0.1 1meg\n"
         f"setplot noise1\nwrdata {csv} onoise_spectrum\n.endc\n.end\n")
    out = run_deck(name, d, rawfile=csv)
    if not csv.exists():
        return name, dict(fail=out[-400:])
    a = np.loadtxt(csv); f, psd = a[:, 0], a[:, 1] ** 2
    def integ(f1, f2):
        m = (f >= f1) & (f <= f2)
        return float(np.sqrt(np.trapz(psd[m], f[m])) * 1e6)
    def at(f0):
        return float(np.sqrt(psd[int(np.argmin(np.abs(f - f0)))]) * 1e9)
    vals = parse_prints(out)
    return name, dict(vref_op=vals.get("v(vref)"),
        psd_nVrtHz={str(x): at(x) for x in (1, 10, 100, 1000, 100000)},
        integ_uVrms={"0.1-10": integ(0.1, 10), "0.1-500": integ(0.1, 500),
                     "10-500": integ(10, 500)})

if __name__ == "__main__":
    make_variant()
    specs = [
        ("ndec099_base", "", "", True),
        ("ndec099_pfetoff", "", ".param pfet_03v3_noia=1\n", True),
        ("ndec099_nfetoff", "", ".param nfet_03v3_noia=1\n", True),
        ("ndec099_chopx4", " sinm=64 sfdm=32 sncm=16", "", True),
        ("ndec099_mirx4", " mirm=16", "", True),
        ("ndec099_nodacptat", "", "", False),
        ("ndec099_sinl16", " sinl=16u", "", True),
        ("ndec099_sfdncl", " sfdl=32u sncl=32u", "", True),
        ("ndec099_mirl", " mirl=8u cascl=4u", "", True),
        ("ndec099_spcl4", " spcl=4u", "", True),
    ]
    # last spec needs fnoicor=0: handle by name hack in hdr? rerun separately below
    res = parallel(specs, job, workers=4)
    for n, x in res.items():
        print(n, "FAIL" if "fail" in x else
              f"vref{x['vref_op']:.4f} PSD1Hz{x['psd_nVrtHz']['1']:.0f} 100Hz{x['psd_nVrtHz']['100']:.0f} "
              f"int0.1-500={x['integ_uVrms']['0.1-500']:.1f}uV 0.1-10={x['integ_uVrms']['0.1-10']:.1f}uV",
              flush=True)
    # share algebra on integrated variance 0.1-500 and PSD@10Hz
    def var(n, band="0.1-500"):
        return res[n]["integ_uVrms"][band] ** 2
    base = var("ndec099_base")
    shares = dict(
        pfet_flicker_frac=(base - var("ndec099_pfetoff")) / base,
        nfet_flicker_frac=(base - var("ndec099_nfetoff")) / base,
        chopgroup_mx4_frac_est=(base - var("ndec099_chopx4")) / base / 0.75,
        sin_frac_est=(base - var("ndec099_sinl16")) / base / 0.75,
        sfdnc_frac_est=(base - var("ndec099_sfdncl")) / base / 0.75,
        mirror_frac_est=(base - var("ndec099_mirl")) / base / 0.75,
        spc_frac_est=(base - var("ndec099_spcl4")) / base / 0.75,
        dac_ptat_frac=(base - var("ndec099_nodacptat")) / base)
    print("shares 0.1-500Hz variance:", {k: round(v, 3) for k, v in shares.items()}, flush=True)
    json.dump(dict(res=res, shares=shares), open(M / "results/noise_decomp099.json", "w"), indent=1)
    print("NOISE_DECOMP099_DONE")
