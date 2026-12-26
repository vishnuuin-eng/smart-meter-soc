#!/usr/bin/env python3
"""Mission094-C transistor decks [M]: (1) Int2 SC step/settling vs Cf2 scaling
k (Cs2=Cd2=0.25p fixed, Cf2=1/k pF, a2=b2=0.25k), ota_fc_v3+bias_gen (086
template family, NOT FC-mid milestone OTA [U]); (2) comparator
cmfb_half+b1p (093 candidate) decision sequence at single-ended Vid steps
(Int2 out vs Vcm) incl. large overdrive -> small Vid recovery, fs=819.2k.
Schematic only, no push, production HOLD, gates <=105C."""
import subprocess, json, math, os, pathlib
from concurrent.futures import ThreadPoolExecutor
import numpy as np
BASE = pathlib.Path(os.path.expanduser(
    "~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"))
OUT = BASE / "mission094_int2"; ADC = BASE.parent / "adc"
NG = os.path.expanduser("~/workspace/tools/ngspice42/usr/bin/ngspice")
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
CORN = {"tt27": ("typical", 27, 3.3), "ss105": ("ss", 105, 3.0), "ffm40": ("ff", -40, 3.6)}
T = 1.220703125  # us

def hdr(corn):
    lib, temp, vdd = CORN[corn]
    return (f"m094 {corn}\n.include {PDK}/design.ngspice\n.param fnoicor=0\n"
            f".param sw_stat_mismatch=0\n.param sw_stat_global=0\n"
            f".lib {PDK}/sm141064.ngspice {lib}\n.lib {PDK}/sm141064.ngspice res_{lib}\n"
            f".options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6\n")

def run(name, deck):
    (OUT/f"decks/{name}.spice").write_text(deck)
    log = OUT/f"logs/{name}.log"
    if log.exists():
        return 0
    r = subprocess.run([NG, "-b", str(OUT/f"decks/{name}.spice")],
                       capture_output=True, text=True, timeout=900)
    log.write_text(r.stdout + r.stderr)
    return r.returncode

def csv(name):
    rows = []
    p = OUT/f"raw/{name}.csv"
    if not p.exists():
        return rows
    for line in open(p):
        q = line.split()
        if len(q) >= 2:
            try: rows.append([float(x) for x in q])
            except ValueError: pass
    return rows  # wrdata: t v1 t v2 ... -> cols 0,1,3,5,...

def col(rows, j):
    return np.array([r[2*j+1] for r in rows]), np.array([r[0] for r in rows])

# ---------- 1. Int2 SC integrator step ----------
def int2_deck(name, corn, cf_pF, vx1, vdac, cl_pF=1.0, tg=False):
    lib, temp, vdd = CORN[corn]
    d = hdr(corn)
    d += f".include {ADC}/bias_gen.spice\n.include {ADC}/ota_fc_v3.spice\n"
    d += ".model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)\n"
    d += f"Vdd vdd 0 {vdd}\nVcm vcm 0 1.65\nVx1 vx1 0 {vx1}\nVdac vdac 0 {vdac}\n"
    d += "Ipb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
    d += "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_gen\n"
    d += "Xota vcm n2 out vdd 0 pb_tail pb_fold nb_cascn ota_fc_v3\n"
    d += f"Vphi1 phi1 0 PULSE(0 {vdd} 0.05u 5n 5n 0.5u {T}u)\n"
    d += f"Vphi2 phi2 0 PULSE(0 {vdd} 0.65u 5n 5n 0.5u {T}u)\n"
    d += f"Vrst rst 0 PULSE(0 {vdd} 0 5n 5n 0.04u 20u)\n"
    d += f"Cs2 ns2 nb2 0.25p\nCd2 nd2 nb2 0.25p\nCf2 out n2 {cf_pF}p\nCl2 out 0 {cl_pF}p\n"
    sw = [("S1", "ns2", "vx1", "phi1"), ("S2", "ns2", "vcm", "phi2"),
          ("S3", "nb2", "vcm", "phi1"), ("S4", "nb2", "n2", "phi2"),
          ("S5", "nd2", "vdac", "phi1"), ("S6", "nd2", "vcm", "phi2")]
    if tg:
        d += f"Vphi1b phi1b 0 PULSE({vdd} 0 0.05u 5n 5n 0.5u {T}u)\n"
        d += f"Vphi2b phi2b 0 PULSE({vdd} 0 0.65u 5n 5n 0.5u {T}u)\n"
        for s, a, b, ph in sw:
            d += (f"X{s}n {a} {ph} {b} 0 nfet_03v3 w=2u l=0.5u m=1 par=1\n"
                  f"X{s}p {a} {ph}b {b} vdd pfet_03v3 w=2u l=0.5u m=1 par=1\n")
    else:
        for s, a, b, ph in sw:
            d += f"{s} {a} {b} {ph} 0 swmod\n"
    d += "Srst out n2 rst 0 swmod\n"
    d += ".ic v(out)=1.65 v(n2)=1.65 v(ns2)=1.65 v(nd2)=1.65 v(nb2)=1.65\n"
    d += f".tran 1n {6*T:.4f}u\n.control\nrun\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{name}.csv v(out) v(n2) i(vdd)\n.endc\n.end\n"
    return d

def int2_one(item):
    name, corn, cf, vx1, vdac, cl, tg = item
    rc = run(name, int2_deck(name, corn, cf, vx1, vdac, cl, tg))
    rows = csv(name)
    if not rows:
        return dict(deck=name, rc=rc, error="no rows")
    vo, t = col(rows, 0); idd, _ = col(rows, 2)
    at = lambda tus: float(np.interp(tus*1e-6, t, vo))
    # end of phi2 each cycle k: 0.65+0.5+kT-10ns ; decision phi2+425ns
    ends = [at(1.14 + k*T) for k in range(5)]
    steps = [(ends[k+1]-ends[k])*1e3 for k in range(4)]
    dec = [at(0.65+0.425 + k*T) for k in range(5)]
    resid = [(dec[k]-ends[k])*1e3 for k in range(5)]  # decision-time vs settled
    expect = 0.25/cf * ((vx1-1.65) + (vdac-1.65)) * 1e3  # summing network
    return dict(deck=name, rc=rc, corner=corn, cf_pF=cf, k=1/cf, a2=0.25/cf,
                vx1_V=vx1, vdac_V=vdac, cl_pF=cl, tg=tg,
                expect_step_mV=round(expect, 2),
                steps_mV=[round(s, 3) for s in steps],
                step_median_mV=round(float(np.median(steps[1:])), 3),
                step_err_pct=round((float(np.median(steps[1:]))/expect-1)*100, 3) if expect else None,
                decision_resid_mV=[round(r, 3) for r in resid],
                out_ends_V=[round(e, 4) for e in ends],
                idd_uA=round(float(-np.mean(idd[t > 2e-6]))*1e6, 1))

items = []
for corn in CORN:
    for cf in (1, 2, 4, 8):
        items.append((f"int2_{corn}_cf{cf}_typ", corn, cf, 2.05, 1.25, 1.0, False))
        items.append((f"int2_{corn}_cf{cf}_worst", corn, cf, 2.33, 1.25, 1.0, False))
for corn in ("tt27", "ss105"):
    for cf in (1, 4):
        items.append((f"int2_{corn}_cf{cf}_typ_cl0p2", corn, cf, 2.05, 1.25, 0.2, False))
        items.append((f"int2_{corn}_cf{cf}_typ_tg2", corn, cf, 2.05, 1.25, 1.0, True))
for corn in CORN:
    for cf in (1, 4):
        items.append((f"int2_{corn}_cf{cf}_sum800", corn, cf, 2.05, 2.05, 1.0, False))
        items.append((f"int2_{corn}_cf{cf}_sum-800", corn, cf, 1.25, 1.25, 1.0, False))
with ThreadPoolExecutor(max_workers=6) as ex:
    int2 = list(ex.map(int2_one, items))
for r in int2: print(r, flush=True)

# ---------- 2. comparator decision sequence ----------
SEQ = {
 "large_alt": [250, -250, 250, -250, 200, -200],
 "realistic_k1": [180, -120, 60, -30, 8, -3, 1.5, -0.8],
 "realistic_k0p25": [45, -30, 15, -7.5, 2, -0.75, 0.375, -0.2],
 "overdrive_recover": [300, -300, 2, -2, 1, -1, 0.5, -0.5],
 "small": [5, -5, 2, -2, 1, -1],
}
def comp_deck(name, corn, seq_mV, vdd_ov=None):
    lib, temp, vdd = CORN[corn]
    if vdd_ov: vdd = vdd_ov
    d = hdr(corn)
    d += f".include {BASE}/mission093_comp_noise/src/blocks093.spice\n"
    d += f"Vdd vdd 0 {vdd}\nVinn inn 0 1.65\nCinp inp 0 2p\nCinn inn 0 2p\n"
    pts = ["0", f"{1.65+seq_mV[0]/1e3:.6f}"]
    for i, v in enumerate(seq_mV):
        if i == 0: continue
        pts += [f"{i*T:.4f}u", f"{1.65+seq_mV[i-1]/1e3:.6f}",
                f"{i*T+0.02:.4f}u", f"{1.65+v/1e3:.6f}"]
    pts += [f"{len(seq_mV)*T:.4f}u", f"{1.65+seq_mV[-1]/1e3:.6f}"]
    d += "Vinp inp 0 PWL(" + " ".join(pts) + ")\n"
    # latch clock late in cycle: clk2 rise at +0.90u, width 0.25u
    d += f"Vclk2 clk2 0 PULSE(0 {vdd} 0.90u 2n 2n 0.25u {T}u)\n"
    d += f"Vclk1 clk1n 0 PULSE({vdd} 0 0.90u 2n 2n 0.25u {T}u)\n"
    d += "Vpb1 pb_t1 0 2.15\nVpb2 pb_t2 0 0.95\nVrefcm vrefcm 0 1.65\n"
    d += ("Xpre inp inn cp cn vdd 0 vrefcm vo vgaux nb preamp091 "
          "rbias=600k maintm=6 auxm=2 qm=1 ccomp=15p\n")
    d += "Cbp cp 0 1p\nCbn cn 0 1p\n"
    d += "Xcmp cp cn outp outb clk1n clk2 pb_t1 pb_t2 vdd 0 va vb comp091\n"
    d += "Clp outp 0 20f\nClb outb 0 20f\n"
    d += f".ic v(outp)={vdd} v(outb)={vdd} v(cp)=1.65 v(cn)=1.65\n"
    d += f".tran 1n {len(seq_mV)*T:.4f}u\n.control\nrun\nset filetype=ascii\n"
    d += f"wrdata {OUT}/raw/{name}.csv v(inp) v(cp) v(cn) v(outp) v(outb) i(vdd)\n.endc\n.end\n"
    return d

def comp_one(item):
    name, corn, sname = item[:3]; vdd_ov = item[3] if len(item) > 3 else None
    seq = SEQ[sname]
    rc = run(name, comp_deck(name, corn, seq, vdd_ov))
    rows = csv(name)
    if not rows:
        return dict(deck=name, rc=rc, error="no rows")
    vin, t = col(rows, 0); cp, _ = col(rows, 1); cn, _ = col(rows, 2)
    op, _ = col(rows, 3); ob, _ = col(rows, 4); idd, _ = col(rows, 5)
    at = lambda a, tus: float(np.interp(tus*1e-6, t, a))
    cyc = []
    for i, v in enumerate(seq):
        tclk = i*T + 0.90
        od_end = at(op, i*T+1.14) - at(ob, i*T+1.14)  # before clk fall/precharge
        delay = None
        m = (t >= tclk*1e-6) & (t <= (i*T+1.20)*1e-6)
        idx = np.where(m & (np.abs(op-ob) > 1.0))[0]
        if len(idx): delay = round(float((t[idx[0]]-tclk*1e-6)*1e9), 1)
        # kick: inp deviation from target after clk, excluding first 2ns
        m2 = (t >= (tclk+0.002)*1e-6) & (t <= (i*T+1.20)*1e-6)
        kick = float(np.max(np.abs(vin[m2]-(1.65+v/1e3))))*1e3 if m2.any() else None
        cyc.append(dict(vid_mV=v, correct=bool((od_end > 0) == (v > 0)),
                        od_end_V=round(od_end, 3), delay_ns=delay,
                        preamp_cm_at_clk_V=round((at(cp, tclk-0.01)+at(cn, tclk-0.01))/2, 4),
                        preamp_diff_at_clk_mV=round((at(cp, tclk-0.01)-at(cn, tclk-0.01))*1e3, 1),
                        kick_peak_mV=round(kick, 3) if kick is not None else None))
    return dict(deck=name, rc=rc, corner=corn, seq=sname, vdd_ov=vdd_ov, cycles=cyc,
                n_correct=sum(c["correct"] for c in cyc), n=len(cyc),
                idd_uA=round(float(-np.mean(idd[t > T*1e-6]))*1e6, 1))

items2 = [(f"comp_{corn}_{s}", corn, s) for corn in CORN for s in SEQ]
items2 += [(f"comp_ss105v33_{s}", "ss105", s, 3.3)
           for s in ("realistic_k1", "realistic_k0p25", "small", "overdrive_recover")]
with ThreadPoolExecutor(max_workers=6) as ex:
    comp = list(ex.map(comp_one, items2))
for r in comp: print(r, flush=True)

json.dump(dict(int2=int2, comp=comp), open(OUT/"results/tran094.json", "w"), indent=1)
print("DONE_TRAN094", len(int2), len(comp))
