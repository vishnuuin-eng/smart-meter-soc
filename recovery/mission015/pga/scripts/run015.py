#!/usr/bin/env python3
"""MISSION015 PGA workstream B: MOS bipolar packet DAC + sampled trim servo.
Design under test [P]:
 Ccomp=20fF (was 31fF ideal), vhi=vcm+Vdac, Vdac in [-150,+350]mV
 => Qnom in [-3.0,+7.0] fC/cycle, covering 014 required -1.271..+5.119 fC
 with >=1.73fC headroom each side for MOS injection offset + MC [U].
 10-bit voltage DAC: LSB 0.4888mV / 0.009776fC (quant resid <=0.50uV/us).
 Packet switches: full-rail TG nfet/pfet_03v3 w=0.6u l=0.5u (near-min,
 Ron tau << 2us phase; mid-rail => N/P channel charge + feedthrough
 partially cancel, off-state |Vgs|~1.65V suppresses leakage).
 Chop/reset switches remain IDEAL as 012-014 (MOS chop FAIL retained);
 only packet switches are MOS here, isolating packet-DAC evidence.
 Phases/timing/PGA verbatim 014 (phi_a 0.2-2.2us charge, phi_b 2.4-4.4us
 dump, once per 9.765625us chop cycle, 60us tran, vin=vcm).
Variants: dummy TG (w=0.6, both terminals ctop, opposite clock) and
 w=1.2 TG sensitivity; standalone hold-leakage + startup cells.
Bounded <=18 ngspice, ledger-guarded, all counted. No push/zip."""
import json, math, re, subprocess, time, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent.parent
REC = HERE.parents[1]
CAP = 18
LEDGER = HERE / "ledger.json"
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
BASE = (REC / "mission014/pga/decks/p2_ss125_pkt_tt.spice").read_text()
SUBCKTS = BASE[BASE.index(".subckt bias_x"):BASE.index("\nVdd vdd 0")] + "\n"
assert SUBCKTS.endswith(".ends ota_chop\n"), repr(SUBCKTS[-30:])
CORNERS = {"tt27": ("typical", 27, 3.3), "ss125": ("ss", 125, 3.0),
           "ffm40": ("ff", -40, 3.6), "ssm40": ("ss", -40, 3.0)}
T_CHOP = 9.765625
# 014 measured: uncomp drift uV/us, sensitivity S=(uV/us)/fC
DRIFT0 = {"tt27": 523.7, "ss125": 149.94, "ffm40": 451.17, "ssm40": -130.05}
SENS = {"tt27": 102.29716520039102, "ss125": 102.10752688172042,
        "ffm40": 102.34213098729228, "ssm40": 102.3284457478006}
QREQ = {k: DRIFT0[k] / SENS[k] for k in DRIFT0}   # fC
CCOMP_FF = 20.0

def ledger_load():
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else []

def run_ngspice(name, deck_text, kind):
    assert len(ledger_load()) < CAP, f"CAP {CAP} reached, refusing {name}"
    (HERE / "decks").mkdir(exist_ok=True); (HERE / "logs").mkdir(exist_ok=True)
    (HERE / "decks" / f"{name}.spice").write_text(deck_text)
    t0 = time.time()
    try:
        r = subprocess.run(["/home/hatch/workspace/tools/ngspice/bin/ngspice",
                            "-b", str(HERE / "decks" / f"{name}.spice")],
                           capture_output=True, text=True, timeout=900)
        rc, out = r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        rc, out = -99, (e.stdout or b"").decode(errors="ignore") + "\nTIMEOUT"
    wall = time.time() - t0
    led = ledger_load()
    led.append(dict(n=len(led) + 1, name=name, kind=kind, rc=rc,
                    wall_s=round(wall, 1)))
    LEDGER.write_text(json.dumps(led, indent=1))
    (HERE / "logs" / f"{name}.log").write_text(out[-8000:])
    print(f"[{len(led)}/{CAP}] {name} rc={rc} {wall:.1f}s", flush=True)
    return rc, out

def parse_raw(path):
    txt = Path(path).read_text(); head, vals = txt.split("Values:", 1)
    nv = int([l for l in head.splitlines()
              if l.startswith("No. Variables")][0].split(":")[1])
    names, inv = [], False
    for l in head.splitlines():
        if l.startswith("Variables:"): inv = True; continue
        if inv:
            p = l.split()
            if len(p) >= 2 and p[0].isdigit(): names.append(p[1])
    data = np.fromstring(vals.replace(",", " "), sep=" ")
    arr = data.reshape(-1, nv + 1)[:, 1:]
    return names, arr

def chop_pwl(vdd, tstop_us, T=T_CHOP):
    pts, ptsb, k = [], [], 0
    while k * T < tstop_us:
        t0 = k * T
        pts += [(t0, vdd), (t0 + T/2 - 0.02, vdd), (t0 + T/2, 0),
                (t0 + T - 0.04, 0), (t0 + T - 0.02, 0)]
        ptsb += [(t0, 0), (t0 + T/2 - 0.02, 0), (t0 + T/2, 0),
                 (t0 + T/2 + 0.02, vdd), (t0 + T - 0.04, vdd),
                 (t0 + T - 0.02, 0)]
        k += 1
    pwl = lambda p: "PWL(" + " ".join(f"{t:.4f}u {v}" for t, v in p) + ")"
    return f"Vchop chop 0 {pwl(pts)}\nVchopb chop_b 0 {pwl(ptsb)}\n"

def packet_mos(vdd, tstop_us, swing_V, w_um=0.6, dummy=False, T=T_CHOP):
    """MOS TG packet DAC. phia/phib + complements, 20ns edges, 200ns gaps."""
    pa, pb, k = [(0, 0)], [(0, 0)], 0
    while k * T < tstop_us:
        t0 = k * T
        pa += [(t0 + 0.2, 0), (t0 + 0.22, vdd), (t0 + 2.2, vdd), (t0 + 2.22, 0)]
        pb += [(t0 + 2.4, 0), (t0 + 2.42, vdd), (t0 + 4.4, vdd), (t0 + 4.42, 0)]
        k += 1
    comp = lambda p: [(t, vdd - v) for t, v in p]
    f = lambda p: "PWL(" + " ".join(f"{a:.4f}u {b}" for a, b in p) + ")"
    w = f"w={w_um}u l=0.5u m=1 par=1"
    s = (f"Vphia phia 0 {f(pa)}\nVphiab phiab 0 {f(comp(pa))}\n"
         f"Vphib phib 0 {f(pb)}\nVphibb phibb 0 {f(comp(pb))}\n"
         f"Vvhi vhi 0 {1.65 + swing_V:.6f}\n"
         f"Xpktan vhi phia ctop 0 nfet_03v3 {w}\n"
         f"Xpktap vhi phiab ctop vdd pfet_03v3 {w}\n"
         f"Xpktbn n1 phib ctop 0 nfet_03v3 {w}\n"
         f"Xpktbp n1 phibb ctop vdd pfet_03v3 {w}\n"
         f"Ccomp ctop vcm {CCOMP_FF:.0f}f\n")
    if dummy:  # dummy TGs, both terminals ctop, opposite clock to each phase
        s += (f"Xduman ctop phiab ctop 0 nfet_03v3 {w}\n"
              f"Xdumap ctop phia ctop vdd pfet_03v3 {w}\n"
              f"Xdumbn ctop phibb ctop 0 nfet_03v3 {w}\n"
              f"Xdumbp ctop phib ctop vdd pfet_03v3 {w}\n")
    return s

def pga_tran(name, corner_key, swing_V, w_um=0.6, dummy=False, tstop_us=60):
    corner, temp, vdd = CORNERS[corner_key]
    deck = (f"{name}\n.include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {corner}\n.options temp={temp}\n"
            + SUBCKTS +
            f"Vdd vdd 0 {vdd}\nIpb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
            "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x\n"
            "Vcm vcm 0 1.65\n" + chop_pwl(vdd, tstop_us) +
            "Vin vin 0 1.65\nVsv sv 0 1.65\n"
            "Cs vin n1 8p\nCf out n1 1p\nCsv sv n1 0.25p\nCl out 0 22p\n"
            "Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop\n"
            ".model swrst sw(vt=0.5 vh=0.05 ron=100 roff=1e12)\n"
            "Srst out n1 rst 0 swrst\n"
            f"Vrst rst 0 PWL(0 {vdd} 1.9u {vdd} 2u 0 {tstop_us}u 0)\n"
            + packet_mos(vdd, tstop_us, swing_V, w_um, dummy) +
            f".tran 2n {tstop_us}u 0 2n\n.control\nrun\n"
            "set filetype=ascii\n"
            f"write {HERE}/decks/{name}.raw v(out) v(n1) v(ctop)\n"
            ".endc\n.end\n")
    rc, out = run_ngspice(name, deck, "pga015_tran")
    qnom = CCOMP_FF * swing_V  # fC
    res = dict(name=name, corner=corner_key, temp_C=temp, vdd_V=vdd,
               swing_mV=round(swing_V * 1e3, 3), qnom_fC=round(qnom, 5),
               qreq_fC=round(QREQ[corner_key], 5), w_um=w_um, dummy=dummy, rc=rc)
    try:
        names, arr = parse_raw(HERE / "decks" / f"{name}.raw")
        t, vo, vn1, vct = (arr[:, i] for i in range(4))
        T = T_CHOP * 1e-6; ncyc = int(tstop_us / T_CHOP)
        cyc = [float(vo[(t >= k*T) & (t < (k+1)*T)].mean())
               for k in range(ncyc)]
        res["cycle_means_V"] = [round(x, 6) for x in cyc]
        drift = float(np.polyfit(np.arange(2, ncyc) * T_CHOP, cyc[2:], 1)[0] * 1e6)
        res["drift_uV_per_us"] = round(drift, 3)
        # effective delivered charge from 014 plant sensitivity
        res["qeff_fC"] = round((DRIFT0[corner_key] - drift) / SENS[corner_key], 5)
        res["qerr_fC_qeff_minus_qnom"] = round(res["qeff_fC"] - qnom, 5)
        seg = vo[(t >= (ncyc-2)*T + 1e-6) & (t < (ncyc-1)*T)]
        res["late_cycle_pp_mV"] = round(float((seg.max()-seg.min())*1e3), 3)
        res["late_offset_mV"] = round(float((seg.mean()-1.65)*1e3), 3)
        res["power_mW"] = None  # i(vdd) vector unavailable in batch req (write failed, 4 sims spent); OTA power from 014
        # ctop sampled values: end of charge (2.1us+kT), end of dump (4.3+kT),
        # end of float (9.6+kT), cycles 2..4
        samp = {}
        for lab, off in (("charge_end", 2.1), ("dump_end", 4.3), ("float_end", 9.6)):
            vals = [float(vct[np.argmin(abs(t - (k*T_CHOP+off)*1e-6))])
                    for k in (2, 3, 4)]
            samp[lab + "_V"] = [round(x, 6) for x in vals]
        res["ctop_samples"] = samp
    except Exception as e:
        res["parse_error"] = repr(e)
    p = HERE / "decks" / f"{name}.raw"
    if p.exists(): p.unlink()
    print(json.dumps(res), flush=True)
    return res

def cell(name, corner_key, mode):
    """Standalone packet cell: hold-leakage (ss125) / startup (tt, ctop ic=0).
    Dump into Cf=1p to vcm (n1 analogue, no OTA): delta V *1p = Q delivered."""
    corner, temp, vdd = CORNERS[corner_key]
    w = "w=0.6u l=0.5u m=1 par=1"
    if mode == "hold":   # charge 0-2us @+350mV, float 2-102us, dump 102.2-104.2
        pa = "PWL(0 3.0 2u 3.0 2.02u 0 110u 0)"; pab = "PWL(0 0 2u 0 2.02u 3.0 110u 3.0)"
        pb = "PWL(0 0 102.2u 0 102.22u 3.0 104.2u 3.0 104.22u 0 110u 0)"
        pbb = "PWL(0 3.0 102.2u 3.0 102.22u 0 104.2u 0 104.22u 3.0 110u 3.0)"
        swing, tstop, ic = 0.350, 110, ""
    else:                # startup: ctop ic=0, first charge/dump, then 2nd cycle
        pa = "PWL(0 0 0.2u 0 0.22u 3.3 2.2u 3.3 2.22u 0 9.97u 0 9.99u 3.3 11.97u 3.3 11.99u 0 20u 0)"
        pab = "PWL(0 3.3 0.2u 3.3 0.22u 0 2.2u 0 2.22u 3.3 9.97u 3.3 9.99u 0 11.97u 0 11.99u 3.3 20u 3.3)"
        pb = "PWL(0 0 2.4u 0 2.42u 3.3 4.4u 3.3 4.42u 0 12.17u 0 12.19u 3.3 14.17u 3.3 14.19u 0 20u 0)"
        pbb = "PWL(0 3.3 2.4u 3.3 2.42u 0 4.4u 0 4.42u 3.3 12.17u 3.3 12.19u 0 14.17u 0 14.19u 3.3 20u 3.3)"
        swing, tstop, ic = 0.256, 20, ".ic v(ctop)=0 v(n1)=1.65\n"
    deck = (f"{name}\n.include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {corner}\n.options temp={temp}\n"
            f"Vdd vdd 0 {vdd}\nVcm vcm 0 1.65\nVvhi vhi 0 {1.65+swing:.4f}\n"
            f"Vphia phia 0 {pa}\nVphiab phiab 0 {pab}\n"
            f"Vphib phib 0 {pb}\nVphibb phibb 0 {pbb}\n"
            f"Xpktan vhi phia ctop 0 nfet_03v3 {w}\n"
            f"Xpktap vhi phiab ctop vdd pfet_03v3 {w}\n"
            f"Xpktbn n1 phib ctop 0 nfet_03v3 {w}\n"
            f"Xpktbp n1 phibb ctop vdd pfet_03v3 {w}\n"
            "Ccomp ctop vcm 20f\nCf n1 vcm 1p\nRn1 n1 vcm 1e12\n" + ic +
            f".tran 2n {tstop}u 0 2n uic\n.control\nrun\nset filetype=ascii\n"
            f"write {HERE}/decks/{name}.raw v(ctop) v(n1)\n.endc\n.end\n")
    rc, out = run_ngspice(name, deck, "pga015_cell")
    res = dict(name=name, corner=corner_key, mode=mode, swing_mV=swing*1e3, rc=rc)
    try:
        names, arr = parse_raw(HERE / "decks" / f"{name}.raw")
        t, vct, vn1 = arr[:, 0], arr[:, 1], arr[:, 2]
        at = lambda us, a: float(a[np.argmin(abs(t - us*1e-6))])
        if mode == "hold":
            res["ctop_charge_end_V"] = round(at(1.9, vct), 6)
            res["ctop_float_12us_V"] = round(at(12, vct), 6)
            res["ctop_float_102us_V"] = round(at(102, vct), 6)
            res["float_decay_mV_100us"] = round((at(102, vct)-at(1.9, vct))*1e3, 4)
            res["n1_before_dump_V"] = round(at(102, vn1), 6)
            res["n1_after_dump_V"] = round(at(105, vn1), 6)
            res["q_delivered_fC"] = round((at(105, vn1)-at(102, vn1))*1e3, 4)  # 1pF: mV=fC
        else:
            res["ctop_t0_V"] = round(at(0, vct), 6)
            res["n1_after_1st_dump_V"] = round(at(5, vn1), 6)
            res["q_1st_fC"] = round((at(5, vn1)-1.65)*1e3, 4)
            res["n1_after_2nd_dump_V"] = round(at(15, vn1), 6)
            res["q_2nd_fC"] = round((at(15, vn1)-at(5, vn1))*1e3, 4)
    except Exception as e:
        res["parse_error"] = repr(e)
    p = HERE / "decks" / f"{name}.raw"
    if p.exists(): p.unlink()
    print(json.dumps(res), flush=True)
    return res

REQ_SWING = {k: QREQ[k] / CCOMP_FF for k in QREQ}
BATCHES = {
 # 1: required-code residual at 4 corners (injection+parasitic+leakage)
 "req": lambda: [pga_tran(f"s{i+1}_{c}_req", c, REQ_SWING[c])
                 for i, c in enumerate(("tt27", "ss125", "ffm40", "ssm40"))],
 # 2: zero code at 4 corners (injection-only Qeff, slope with batch1)
 "zero": lambda: [pga_tran("z1_tt27_zero", "tt27", 0.0),
                  pga_tran("z4_ssm40_zero", "ssm40", 0.0)],
 # 3: DAC extremes tt both, ss125 +350 (leakage/hot), ssm40 -150 (cold Ron)
 "ext": lambda: [pga_tran("e3_ss125_p350", "ss125", 0.350),
                 pga_tran("e4_ssm40_m150", "ssm40", -0.150)],
 # 4: dummy variant tt+ssm40 req, w=1.2 sensitivity tt req
 "var": lambda: [],  # dummy variant dropped: budget consumed by invalid decks r/q
 # 5: standalone hold-leakage ss125 + startup tt
 "cell": lambda: [cell("c1_ss125_hold100us", "ss125", "hold"),
                  cell("c2_tt_startup_ic0", "tt27", "startup")],
}

if __name__ == "__main__":
    batch = sys.argv[1]
    out = BATCHES[batch]()
    p = HERE / f"results_{batch}.json"
    p.write_text(json.dumps(out, indent=1))
    print(f"wrote {p} ledger {len(ledger_load())}/{CAP}")
