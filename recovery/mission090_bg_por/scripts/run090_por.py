#!/usr/bin/env python3
"""Mission090-B POR candidate (NOT POR42 execution - owner-reserved,
not executed). Candidate schematic simulation only:
 baseline: bg061_donly+const128+ptat32+Bcurv, ibn feeds nb_ext NMOS
   diode-stack load directly (replica of OTA nb bias load).
 candidate: + bias_valid gating + soft-start switch in ibn feed.
   - vref window 1.156..1.276V AND vdd>3.0V (behavioral comparator,
     crude-ref/FSM not transistorised - labelled [B] in REPORT)
   - dwell integrator: 1uA into 182pF, threshold 1.65V => ~300us
     uninterrupted in-window (digital counter equivalent [B]);
     resets (10x discharge) on any excursion. Dwell chosen from
     089 settle-vs-dwell gap (193-300us accuracy settle), NOT 20us.
   - soft-start: valid -> RC 200k/100p (tau=20us) -> NMOS switch
     (W100L1) ibn->nb_gated diode stack; nb_gated weak pulldown 1M;
     ibn node weak bleeder diode stack so cascode output does not
     float to vdd while gated.
 Ramps 1us and 200us to 3.3V; corners tt27/ss-40/ff-40/ss105.
 Metrics from CSV: vref peak/final, nb_raw(xbg.nb) peak-final,
 nb_ext/gated peak-final, t_inband, t_valid, vref err at t_valid,
 t_accuracy (last exit from final+-1.216mV). Raw <=50mV gate retained
 for ungated nodes; gated node is containment, not cure."""
import sys, json, math, pathlib, subprocess, concurrent.futures
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common090 import M, REC, NG, PDK, LIB, hdr, BGINC, h_shape, C_RATIO, dac_lines

def deck_tran(corner, temp, ramp_us, candidate, tstop_us):
    cpins, cvs = dac_lines(128, "s", 8)
    tpins, tvs = dac_lines(32, "t", 6)
    # Bcurv in tran: ibp PTAT shape at fixed temp = const factor
    gen = f"Bcurv vdd vref I={{-{C_RATIO:.8g}*{h_shape(temp):.8g}*i(vsibp)}}\n"
    loads = """Vsibp ibp ibpx 0
Vsicp icp1 icp1x 0
Vsicn icn2x icn2 0
Xldp1 ibpx ibpx vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldp2 icp1x icp1x vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn2 icn2x icn2x 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Rref vref 0 100meg
Cvref vref 0 47p
"""
    if not candidate:
        feed = """Vsibn nb_ext ibn 0
* nb_ext: NMOS diode stack load fed directly by ibn (12uA)
Xnb1 nb_ext nb_ext yb1 0 nfet_03v3 w=6u l=1u m=2 par=2
Xnb2 yb1 yb1 0 0 nfet_03v3 w=6u l=2u m=2 par=2
Vvalid valid 0 0
"""
    else:
        feed = """* ibn bleeder: weak diode stack keeps cascode output sane gated
Xbl1 ibn ibn ybl 0 nfet_03v3 w=1u l=1u m=1 par=1
Xbl2 ybl ybl 0 0 nfet_03v3 w=1u l=2u m=1 par=1
* soft-start switch ibn -> nb_gated, gate RC-ramped from valid
Xsw ibn gss nb_gated 0 nfet_03v3 w=100u l=1u m=1 par=1
Rss valid gss 200k
Css gss 0 100p
Xnb1 nb_gated nb_gated yb1 0 nfet_03v3 w=6u l=1u m=2 par=2
Xnb2 yb1 yb1 0 0 nfet_03v3 w=6u l=2u m=2 par=2
Rpd nb_gated 0 1meg
* window+dwell [behavioral comparator/counter equivalent]
Binwin inwin 0 V={ (v(vref)>1.156 && v(vref)<1.276 && v(vdd)>3.0) ? 3.3 : 0 }
Bdwell dwell 0 I={ v(inwin)>1.65 ? -1u : 10u }
Cdwell dwell 0 182p ic=0
Bdclamp dwell 0 I={ v(dwell)>3.3 ? (v(dwell)-3.3)*1m : (v(dwell)<0 ? v(dwell)*1m : 0) }
Bvalid valid 0 V={1.65*(1+tanh((v(dwell)-1.65)/0.05))}
"""
    nbnode = "nb_gated" if candidate else "nb_ext"
    return (hdr(LIB[corner], temp) + BGINC +
            f"Vdd vdd 0 PWL(0 0 {ramp_us}u 3.3 {tstop_us}u 3.3)\n"
            f"Xbg vdd 0 vref ibp ibn icp1 icn2 bg061_donly r2len=578u\n{loads}{feed}"
            f"Xdac vdd 0 vref {cpins} bg068_dac\n{cvs}"
            f"Xptat vdd 0 vref xbg.pg xbg.vbc {tpins} bg090_ptat\n{tvs}{gen}"
            f".ic v(vref)=0 v(xbg.pg)=0 v(dwell)=0\n"
            f".tran 0.2u {tstop_us}u 0 0.5u uic\n"
            f".control\nrun\nwrdata {{CSV}} v(vdd) v(vref) v(xbg.nb) v({nbnode}) v(valid) v(ibn)\n.endc\n.end\n")

def run_one(job):
    name, deck = job
    csv = M / f"raw/{name}.csv"
    deck = deck.replace("{CSV}", str(csv))
    (M / f"decks/{name}.spice").write_text(deck)
    try:
        r = subprocess.run([NG, "-b", str(M / f"decks/{name}.spice")],
                           capture_output=True, text=True, timeout=900)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        out = "TIMEOUT"
    (M / f"logs/{name}.log").write_text(out)
    return name, csv.exists()

def analyze(name, candidate):
    import numpy as np
    d = np.loadtxt(M / f"raw/{name}.csv")
    # wrdata: pairs (x,y) per vector
    t = d[:, 0] * 1e6  # us
    vdd, vref, nbraw, nbext, valid, ibn = d[:, 1], d[:, 3], d[:, 5], d[:, 7], d[:, 9], d[:, 11]
    fin = lambda x: float(np.median(x[t > t[-1] - 20]))
    vf, nrf, nef = fin(vref), fin(nbraw), fin(nbext)
    inband = (vref > 1.156) & (vref < 1.276) & (vdd > 3.0)
    t_in = float(t[np.argmax(inband)]) if inband.any() else None
    acc = np.abs(vref - vf) > 0.001216
    t_acc = float(t[acc][-1]) if acc.any() else 0.0
    tv = None; verr_valid = None; nb_after = None
    if candidate and (valid > 1.65).any():
        i = int(np.argmax(valid > 1.65)); tv = float(t[i])
        verr_valid = float((vref[i] - vf) * 1e3)
        nb_after = float((nbext[i:].max() - nef) * 1e3)
    return dict(vref_final=vf, vref_peak=float(vref.max()),
                vref_peak_over_final_mV=float((vref.max() - vf) * 1e3),
                nb_raw_final=nrf, nb_raw_peak_over_final_mV=float((nbraw.max() - nrf) * 1e3),
                nb_load_final=nef, nb_load_peak_over_final_mV=float((nbext.max() - nef) * 1e3),
                nb_load_peak_after_valid_mV=nb_after,
                t_inband_us=t_in, t_accuracy_settle_us=t_acc,
                t_valid_us=tv, vref_err_at_valid_mV=verr_valid,
                dwell_us=(tv - t_in) if (tv and t_in) else None)

if __name__ == "__main__":
    jobs = []
    for cand in (0, 1):
        for corner, temp in (("tt", 27), ("ss", -40), ("ff", -40)):
            for ramp in (1, 200):
                tstop = 700 if cand else 400
                name = f"por_{'cand' if cand else 'base'}_{corner}{temp}_r{ramp}"
                jobs.append((name, deck_tran(corner, temp, ramp, cand, tstop)))
    for ramp in (50, 100):
        jobs.append((f"por_base_ff-40_r{ramp}", deck_tran("ff", -40, ramp, 0, 400)))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        done = dict(ex.map(run_one, jobs))
    res = {}
    for name, ok in done.items():
        res[name] = analyze(name, "cand" in name) if ok else {"fail": "no_csv"}
        print(name, json.dumps(res[name], default=str))
    json.dump(res, open(M / "results/por090.json", "w"), indent=1)
    print("POR090_DONE", len(res))
