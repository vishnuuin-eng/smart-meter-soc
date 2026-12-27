#!/usr/bin/env python3
"""Mission099 Task3: flicker keep/drop chopping decision.
Small-signal .noise at vref (47pF deck load unless stated), fnoicor=0
(as-extracted) and fnoicor=1 (PDK worst-case flicker, ~11-12.5x PSD
coeff for 03v3 devices; NOT a fix to pick 0). Cases: unchopped
bg092_cand tt27/ss105, chopped-core static phase A (bg099_chop
chopw=1u, clk=3.3/clkb=0) tt27, 220pF load variants.
Bands: 0.1-10Hz (drift-like), 0.1-500Hz (metrology band), 10-500,
500-100k. Provisional budget [E]: multiplicative reference error for
85dB SNDR: dvref_rms <= 1.216*10^(-85/20) = 68uVrms in band.
Chopped low-f noise cannot be measured by LTI .noise (LPTV); bounded
[E] from per-device noise shares if ngspice exposes them, else from
fnoicor0/1 flicker increment: chopping removes at most the servo-amp
flicker share, adds folded white at fchop=100kHz + ripple/injection
(Mission092 measured; port verified by tran here, seeds901-904).
Schematic only, <=105C, no push, production HOLD."""
import sys, json
sys.path.insert(0, 'scripts')
from common099 import *
import numpy as np

def noise_job(spec):
    name, corner, temp, fnoicor, core, core_params, extra_pins, cvref = spec
    csv = M / f"raw/{name}.csv"
    d = (hdr(LIB[corner], temp, fnoicor=fnoicor) + INC +
         body(temp, vdd_src="3.3 AC 1", core=core, core_params=core_params,
              core_extra_pins=extra_pins, cvref=cvref) + NODESET +
         f".control\nop\nprint v(vref) i(vdd)\nnoise v(vref) Vdd dec 25 0.1 1meg\nsetplot noise1\ndisplay\n"
         f"wrdata {csv} onoise_spectrum\n.endc\n.end\n")
    out = run_deck(name, d, rawfile=csv)
    if not csv.exists():
        return name, dict(fail="no_csv", tail=out[-500:])
    a = np.loadtxt(csv); f, psd = a[:, 0], a[:, 1] ** 2  # wrdata: f, onoise(V/rtHz) pairs? checked below
    # ngspice wrdata writes x y x y... onoise_spectrum is V/sqrt(Hz) density
    def integ(f1, f2):
        m = (f >= f1) & (f <= f2)
        return float(np.sqrt(np.trapz(psd[m], f[m])) * 1e6)  # uVrms
    def at(f0):
        i = int(np.argmin(np.abs(f - f0)))
        return float(np.sqrt(psd[i]) * 1e9)  # nV/rtHz
    vals = parse_prints(out)
    return name, dict(corner=corner, temp=temp, fnoicor=fnoicor, core=core,
        cvref=cvref, vref_op=vals.get("v(vref)"),
        idd_uA=-vals["i(vdd)"] * 1e6 if "i(vdd)" in vals else None,
        psd_nVrtHz={str(x): at(x) for x in (1, 10, 100, 1000, 10000, 100000)},
        integ_uVrms={"0.1-10": integ(0.1, 10), "0.1-500": integ(0.1, 500),
                     "10-500": integ(10, 500), "500-100k": integ(500, 100000),
                     "0.1-100k": integ(0.1, 100000)},
        display_tail=out[out.find("onoise_spectrum")-200:out.find("onoise_spectrum")+400]
        if "onoise_spectrum" in out else out[-400:])

def chop_tran_job(spec):
    """Paired chop on/off tran tt27, bg099_chop chopw=1u, Cvref 220p,
    100kHz clock, avg/ripple 250-350us (after startup settle)."""
    seed, mode = spec
    name = f"noise099_chop_{mode}_s{seed}"
    csv = M / f"raw/{name}.csv"
    if mode == "on":
        clk = ("Vclk clk 0 PULSE(0 3.3 200u 1n 1n 5u 10u)\n"
               "Vclkb clkb 0 PULSE(3.3 0 200u 1n 1n 5u 10u)\n")
    else:
        clk = "Vclk clk 0 3.3\nVclkb clkb 0 0\n"
    d = (hdr(LIB["tt"], 27, mismatch=1, seed=seed) +
         ".options method=gear reltol=0.003 trtol=2 abstol=1e-11 vntol=3e-6\n" + INC +
         body(27, vdd_src="PWL(0 0 50u 3.3 400u 3.3)", loads=TRAN_LOADS,
              core="bg099_chop", core_params=" chopw=1u",
              core_extra_pins=" clk clkb", cvref="220p", extra=clk) +
         f".ic v(vref)=0 v(xbg.pg)=0\n.tran 0.1u 400u 0 0.1u uic\n"
         f".control\nrun\nwrdata {csv} v(vref) v(xbg.nb) v(xbg.st) i(vdd)\n.endc\n.end\n")
    run_deck(name, d, rawfile=csv, timeout=1200)
    a = np.loadtxt(csv); t = a[:, 0] * 1e6
    vref, nb, st = a[:, 1], a[:, 3], a[:, 5]
    late = (t > 250) & (t < 350)
    return name, dict(seed=seed, mode=mode, vref_avg=float(np.mean(vref[late])),
                      ripple_mVpp=float((vref[late].max() - vref[late].min()) * 1e3),
                      nb_peak_over_mV=float((nb.max() - np.median(nb[late])) * 1e3),
                      st_episodes=int(np.sum((st > 1)[1:] & ~(st > 1)[:-1]) + (1 if st[0] > 1 else 0)))

if __name__ == "__main__":
    specs = [
        ("noise099_unchop_tt27_f0", "tt", 27, 0, "bg092_cand", "", "", None),
        ("noise099_unchop_tt27_f1", "tt", 27, 1, "bg092_cand", "", "", None),
        ("noise099_unchop_ss105_f1", "ss", 105, 1, "bg092_cand", "", "", None),
        ("noise099_unchop_tt27_f1_c220", "tt", 27, 1, "bg092_cand", "", "", "220p"),
        ("noise099_chopA_tt27_f1", "tt", 27, 1, "bg099_chop", " chopw=1u",
         " clk clkb", None),
        ("noise099_chopA_tt27_f1_c220", "tt", 27, 1, "bg099_chop", " chopw=1u",
         " clk clkb", "220p"),
    ]
    # chop static phase needs clk DC sources
    res = {}
    for spec in specs:
        if "chopA" in spec[0]:
            name, corner, temp, fnoicor, core, cp, pins, cv = spec
            # monkeypatch: add clk sources via extra in body -> use custom deck
            csv = M / f"raw/{name}.csv"
            d = (hdr(LIB[corner], temp, fnoicor=fnoicor) + INC +
                 body(temp, vdd_src="3.3 AC 1", core=core, core_params=cp, core_extra_pins=pins,
                      cvref=cv, extra="Vclk clk 0 3.3\nVclkb clkb 0 0\n") + NODESET +
                 f".control\nop\nprint v(vref) i(vdd)\n"
                 f"noise v(vref) Vdd dec 25 0.1 1meg\nsetplot noise1\ndisplay\nwrdata {csv} onoise_spectrum\n.endc\n.end\n")
            out = run_deck(name, d, rawfile=csv)
            a = np.loadtxt(csv); f, psd = a[:, 0], a[:, 1] ** 2
            def integ(f1, f2, f=f, psd=psd):
                m = (f >= f1) & (f <= f2)
                return float(np.sqrt(np.trapz(psd[m], f[m])) * 1e6)
            def at(f0, f=f, psd=psd):
                return float(np.sqrt(psd[int(np.argmin(np.abs(f - f0)))]) * 1e9)
            vals = parse_prints(out)
            res[name] = dict(corner=corner, temp=temp, fnoicor=fnoicor, core=core,
                cvref=cv, vref_op=vals.get("v(vref)"),
                psd_nVrtHz={str(x): at(x) for x in (1, 10, 100, 1000, 10000, 100000)},
                integ_uVrms={"0.1-10": integ(0.1, 10), "0.1-500": integ(0.1, 500),
                             "10-500": integ(10, 500), "500-100k": integ(500, 100000),
                             "0.1-100k": integ(0.1, 100000)})
        else:
            n, x = noise_job(spec); res[n] = x
        x = res[spec[0]]
        print(spec[0], "FAIL" if "fail" in x else
              f"vref{x['vref_op']:.4f} PSD1Hz{x['psd_nVrtHz']['1']:.0f} 100Hz{x['psd_nVrtHz']['100']:.0f} "
              f"100k{x['psd_nVrtHz']['100000']:.1f}nV/rtHz int0.1-500={x['integ_uVrms']['0.1-500']:.2f}uV "
              f"0.1-10={x['integ_uVrms']['0.1-10']:.2f}uV 500-100k={x['integ_uVrms']['500-100k']:.2f}uV",
              flush=True)
    tr = parallel([(s, m) for s in range(901, 905) for m in ("on", "off")],
                  chop_tran_job, workers=4)
    for s in range(901, 905):
        on, off = tr[f"noise099_chop_on_s{s}"], tr[f"noise099_chop_off_s{s}"]
        print(f"chop s{s} on avg{on['vref_avg']:.6f} ripple{on['ripple_mVpp']:.3f}mVpp "
              f"off avg{off['vref_avg']:.6f} ripple{off['ripple_mVpp']:.3f} "
              f"on-off{(on['vref_avg']-off['vref_avg'])*1e3:+.3f}mV nb+{on['nb_peak_over_mV']:.1f}",
              flush=True)
    json.dump(dict(noise=res, chop_tran=tr, budget_uVrms_85dB=1.216 * 10 ** (-85 / 20) * 1e6),
              open(M / "results/noise099.json", "w"), indent=1)
    print("NOISE099_DONE")
