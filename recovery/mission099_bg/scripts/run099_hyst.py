#!/usr/bin/env python3
"""Mission099 Task2: startup-detector + POR hysteresis.
A) Detector standalone (sup/det/Rddet/inverter/XRfb replicated from
   bg099_hys with same devices): vref forced PWL 0->1.3->0 slow,
   trip_up = vref where st falls through 1.0V (seed release),
   trip_dn = vref where st rises through 1.0V (seed re-trigger).
   hysrlen sweep: 0=no device (base), 3000u, 1000u, 300u, 100u.
   XRfb resistor attempt rejected (see make099_variants).
   Corners tt27/ss-40/ff-40/ss105/ff105.
B) POR091 comparator standalone: nt1 fixed at corner value (anchor),
   vref PWL 0.4->1.3->0.4, por_out trip up/dn referred to vref-nt1.
C) Integrated tran (chosen rfblen vs base): corners x ramps
   1/50/1000/5000us nominal + ss-40/ff-40 mismatch seeds 801-808 r50
   (fresh; 093 chatter seeds were 301-316 ss). Metrics: started,
   nb+ <=50mV gate, st episodes (chatter = >1), vref final/pp,
   release vref, settle. Also brownout dip re-trigger check:
   3.3->1.0V dip 200us ->3.3 tt27/ss-40 (seed must re-arm if vref
   collapses, must not latch off). POR42 NOT executed."""
import sys, json
sys.path.insert(0, 'scripts')
from common099 import *
from run099_anchor import tran_job
import numpy as np

DET = """Vdd vdd 0 3.3
Vref vref 0 PWL(0 0 2m 1.3 2.2m 1.3 4.2m 0)
Xsup st vss vdd vdd pfet_03v3 w=0.5u l=20u m=1 par=1
Xsdet st vref ddet vss nfet_03v3 w=20u l=1u m=1 par=1
XRddet ddet vss vss ppolyf_u_3k r_length=10u r_width=1u
{hysline}
Xinvp stb st vdd vdd pfet_03v3 w=2u l=1u m=1 par=1
Xinvn stb st vss vss nfet_03v3 w=1u l=1u m=1 par=1
XCst st vss cap_mim_2f0_m3m4_noshield c_length=25u c_width=5u
Vss vss 0 0
"""
# note: subckt port vss is global node named vss; tie explicitly above

def det_job(spec):
    corner, temp, rfb = spec
    name = f"hyst099_det_{corner}{temp}_rfb{rfb}"
    csv = M / f"raw/{name}.csv"
    hysline = "" if rfb == 0 else (f"Xhys st stb hysn vss nfet_03v3 w=0.5u l=40u m=1 par=1\n"
                   f"XRhys hysn vss vss ppolyf_u_3k r_length={rfb}u r_width=1u")
    d = (hdr(LIB[corner], temp) + INC + DET.format(hysline=hysline) +
         f".tran 2u 4.2m 0 2u\n.control\nrun\nwrdata {csv} v(vref) v(st) v(ddet)\n.endc\n.end\n")
    run_deck(name, d, rawfile=csv)
    a = np.loadtxt(csv); t = a[:, 0]
    vref, st, ddet = a[:, 1], a[:, 3], a[:, 5]
    up = t < 2.1e-3
    def cross(mask_t, sig, thr, falling):
        idx = np.where(mask_t)[0]
        for i in idx[:-1]:
            if falling and sig[i] >= thr > sig[i + 1] or \
               not falling and sig[i] <= thr < sig[i + 1]:
                f = (thr - sig[i]) / (sig[i + 1] - sig[i])
                return float(vref[i] + f * (vref[i + 1] - vref[i]))
        return None
    trip_up = cross(up, st, 1.0, True)
    trip_dn = cross(~up, st, 1.0, False)
    return name, dict(corner=corner, temp=temp, rfblen_u=rfb,
                      trip_up_V=trip_up, trip_dn_V=trip_dn,
                      hyst_mV=(trip_up - trip_dn) * 1e3 if trip_up and trip_dn else None,
                      st_final=float(st[-1]))

def por_job(spec):
    corner, temp, nt1 = spec
    name = f"hyst099_por_{corner}{temp}"
    csv = M / f"raw/{name}.csv"
    d = (hdr(LIB[corner], temp) + INC +
         f"Vdd vdd 0 3.3\nVnt1 nt1 0 {nt1}\n"
         "Vref vref 0 PWL(0 0.4 2m 1.3 2.2m 1.3 4.2m 0.4)\n"
         "Xpor vdd 0 vref nt1 por_out por091_cmp\n"
         f".tran 2u 4.2m 0 2u\n.control\nrun\nwrdata {csv} v(vref) v(por_out)\n.endc\n.end\n")
    run_deck(name, d, rawfile=csv)
    a = np.loadtxt(csv); t = a[:, 0]; vref, por = a[:, 1], a[:, 3]
    up = t < 2.1e-3
    def cross(mask_t, rising):
        idx = np.where(mask_t)[0]
        for i in idx[:-1]:
            if rising and por[i] <= 1.65 < por[i + 1] or \
               not rising and por[i] >= 1.65 > por[i + 1]:
                f = (1.65 - por[i]) / (por[i + 1] - por[i])
                return float(vref[i] + f * (vref[i + 1] - vref[i]))
        return None
    tu, td = cross(up, True), cross(~up, False)
    return name, dict(corner=corner, temp=temp, nt1=nt1, trip_up_V=tu, trip_dn_V=td,
                      delta_up_V=tu - nt1 if tu else None,
                      delta_dn_V=td - nt1 if td else None,
                      hyst_mV=(tu - td) * 1e3 if tu and td else None)

def dip_job(spec):
    corner, temp, core, params = spec
    name = f"hyst099_dip_{corner}{temp}_{core}{params.replace(' ','_').replace('=','')}"
    csv = M / f"raw/{name}.csv"
    # ramp 50us, settle to 400us, dip to 1.0V 400-600us, recover, end 1100us
    vdd = "PWL(0 0 50u 3.3 400u 3.3 410u 1.0 600u 1.0 610u 3.3 1100u 3.3)"
    d = (hdr(LIB[corner], temp) +
         ".options method=gear reltol=0.003 trtol=2 abstol=1e-11 vntol=3e-6\n" + INC +
         body(temp, vdd_src=vdd, loads=TRAN_LOADS, core=core, core_params=params) +
         f".ic v(vref)=0 v(xbg.pg)=0\n.tran 0.5u 1100u 0 0.5u uic\n"
         f".control\nrun\nwrdata {csv} v(vref) v(xbg.nb) v(xbg.st) i(vdd)\n.endc\n.end\n")
    run_deck(name, d, rawfile=csv, timeout=1200)
    a = np.loadtxt(csv); t = a[:, 0] * 1e6
    vref, nb, st = a[:, 1], a[:, 3], a[:, 5]
    late = t > 1000; dip = (t > 500) & (t < 600)
    above = st > 1.0
    return name, dict(corner=corner, temp=temp, core=core, params=params,
        vref_final=float(np.median(vref[late])),
        vref_dip_min=float(vref[dip].min()),
        st_max_dip=float(st[dip].max()),
        st_episodes=int(np.sum(above[1:] & ~above[:-1]) + (1 if above[0] else 0)),
        recovered=bool(np.median(vref[late]) > 1.1))

if __name__ == "__main__":
    import os
    chosen = os.environ.get("RFB_CHOSEN", "1000")
    det = parallel([(c, t, rfb) for c, t in (("tt", 27), ("ss", -40), ("ff", -40),
                                             ("ss", 105), ("ff", 105))
                    for rfb in (0, 3000, 1000, 300, 100)], det_job, workers=4)
    for rfb in (0, 3000, 1000, 300, 100):
        row = " ".join(f"{c}{t}:up{det[f'hyst099_det_{c}{t}_rfb{rfb}']['trip_up_V']:.3f}/"
                       f"dn{det[f'hyst099_det_{c}{t}_rfb{rfb}']['trip_dn_V']:.3f}/"
                       f"h{det[f'hyst099_det_{c}{t}_rfb{rfb}']['hyst_mV']:.0f}mV"
                       for c, t in (("tt", 27), ("ss", -40), ("ff", -40), ("ss", 105), ("ff", 105)))
        print(f"det rfb{rfb}u {row}", flush=True)
    anc = json.load(open(M / "results/anchor099.json"))["op"]
    por_specs = [(c, t, anc[f"anc099_nom_{c}{t}"]["nt1"])
                 for c, t in (("tt", 27), ("ff", -40), ("ss", 105), ("ff", 105))]
    por = parallel(por_specs, por_job, workers=4)
    for n, x in por.items():
        print(n, f"nt1{x['nt1']:.3f} delta_up{x['delta_up_V']:.3f} delta_dn{x['delta_dn_V']:.3f} "
                 f"hyst{x['hyst_mV']:.0f}mV", flush=True)
    # integrated tran: base vs chosen
    specs = []
    for core, params, tag in (("bg092_cand", "", "base"),
                              ("bg099_hys", f" hysrlen={chosen}u", f"rfb{chosen}")):
        for c, t in (("ff", -40), ("ss", -40), ("tt", 27), ("ss", 105)):
            for ramp in (1, 50, 1000, 5000):
                specs.append((f"hyst099_tran_{tag}_{c}{t}_r{ramp}", c, t, ramp, None, core, params))
        for c, t in (("ss", -40), ("ff", -40)):
            for s in range(801, 809):
                specs.append((f"hyst099_tran_{tag}_{c}{t}_r50_s{s}", c, t, 50, s, core, params))
    tr = parallel(specs, tran_job, workers=4)
    for tag in ("base", f"rfb{chosen}"):
        rows = [x for n, x in tr.items() if f"_{tag}_" in n and "fail" not in x]
        print(tag, f"n{len(rows)} started{sum(x['started'] for x in rows)} "
                   f"nb+max{max(x['nb_peak_over_mV'] for x in rows):.1f}mV "
                   f"over50={sum(x['nb_peak_over_mV']>50 for x in rows)} "
                   f"stEpMax{max(x['st_episodes'] for x in rows)} "
                   f"chatter={sum(x['st_episodes']>1 for x in rows)} "
                   f"ppMax{max(x['vref_pp_mV'] for x in rows):.3f}mV "
                   f"settleMax{max(x['settle_1mV_us'] for x in rows):.0f}us", flush=True)
        for n, x in sorted(tr.items()):
            if f"_{tag}_" in n and ("fail" in x or x["st_episodes"] > 1 or not x["started"]):
                print(" ", n, x if "fail" in x else
                      f"stEp{x['st_episodes']} nb+{x['nb_peak_over_mV']:.1f} vref{x['vref_final']:.4f}", flush=True)
    dip = parallel([(c, t, core, params) for c, t in (("tt", 27), ("ss", -40))
                    for core, params in (("bg092_cand", ""), ("bg099_hys", f" hysrlen={chosen}u"))],
                   dip_job, workers=4)
    for n, x in dip.items():
        print(n, f"vrefFin{x['vref_final']:.4f} dipMin{x['vref_dip_min']:.3f} "
                 f"stDipMax{x['st_max_dip']:.2f} stEp{x['st_episodes']} rec{x['recovered']}", flush=True)
    json.dump(dict(det=det, por=por, tran=tr, dip=dip, chosen_hysrlen_u=int(chosen)),
              open(M / "results/hyst099.json", "w"), indent=1)
    print("HYST099_DONE")
