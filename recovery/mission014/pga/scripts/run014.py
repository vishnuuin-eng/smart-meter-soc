#!/usr/bin/env python3
"""MISSION014 PGA drift/flicker continuation. Bounded <=12 ngspice, all counted.
(1) Packet-comp robustness: uncompensated + fixed tt packet (31fF, vhi=vcm+165mV,
    Q=5.115fC/cyc, mission013 b2) at ss125/ff-40/ss-40; tt packet +-20% via
    vhi swing 132/198mV (DAC-like voltage scaling, Ccomp fixed).
    tt uncomp/comp reused from mission013 d1/b2 (not re-run).
(2) Flicker: stationary AC/noise (mission012 method verbatim) fnoicor=1 at
    ss125/ss-40/ff-40 + fnoicor=0 at ss-40. tt f0/f1 and ss125 f0 reused
    from mission012. Stationary PSD != chopped noise: CHOPPED_NOISE_BLOCKED.
Base subckts: mission012 pga_cf1_tt_rst_step.spice (Cs8p/Cf1p/Csv0.25p).
Ideal chop/reset/packet switches (MOS chop FAIL 012 retained). No push."""
import json, math, re, subprocess, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent.parent
REC = HERE.parents[1]
CAP = 12
LEDGER = HERE / "ledger.json"
PDK = "/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
BASE = (REC / "mission012/analog/decks/pga_cf1_tt_rst_step.spice").read_text()
SUBCKTS = BASE[BASE.index(".subckt bias_x"):BASE.index("\nVdd vdd 0")]
CHOP_SUB = SUBCKTS[:SUBCKTS.index(".subckt ota_static")]
STATIC = re.sub(r"Swi1 inp g1 chop 0 swchop\nSwi2 inn g1 chop_b 0 swchop\n"
                r"Swi3 inn g2 chop 0 swchop\nSwi4 inp g2 chop_b 0 swchop\n",
                "Rwi1 inp g1 100\nRwi3 inn g2 100\n", CHOP_SUB)
STATIC = re.sub(r"Swa1 nd1a nd1c chop 0 swchop\nSwa2 nd1a nd2c chop_b 0 swchop\n"
                r"Swa3 nd2a nd2c chop 0 swchop\nSwa4 nd2a nd1c chop_b 0 swchop\n"
                r"Swb1 nd1b nd1c chop 0 swchop\nSwb2 nd1b nd2c chop_b 0 swchop\n"
                r"Swb3 nd2b nd2c chop 0 swchop\nSwb4 nd2b nd1c chop_b 0 swchop\n",
                "Rwa1 nd1a nd1c 100\nRwa3 nd2a nd2c 100\n"
                "Rwb1 nd1b nd1c 100\nRwb3 nd2b nd2c 100\n", STATIC)
assert "swchop\nS" not in STATIC.replace(".model swchop sw", "")
CORNERS = {"tt27": ("typical", 27, 3.3), "ss125": ("ss", 125, 3.0),
           "ffm40": ("ff", -40, 3.6), "ssm40": ("ss", -40, 3.0)}
T_CHOP = 9.765625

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
    if "complex" in head.split("Flags:")[1].splitlines()[0]:
        raw = data.reshape(-1, 1 + 2 * nv)[:, 1:]
        arr = raw[:, 0::2] + 1j * raw[:, 1::2]
    else:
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

def packet_pwl(vdd, tstop_us, swing_V=0.165, T=T_CHOP):
    """013 b2 verbatim timing: Ccomp31f charged vhi=vcm+swing (phi_a
    0.2-2.2us), discharged into n1 (phi_b 2.4-4.4us), once/chop cycle."""
    pa, pb, k = [(0, 0)], [(0, 0)], 0
    while k * T < tstop_us:
        t0 = k * T
        pa += [(t0 + 0.2, 0), (t0 + 0.22, vdd), (t0 + 2.2, vdd), (t0 + 2.22, 0)]
        pb += [(t0 + 2.4, 0), (t0 + 2.42, vdd), (t0 + 4.4, vdd), (t0 + 4.42, 0)]
        k += 1
    f = lambda p: "PWL(" + " ".join(f"{a:.4f}u {b}" for a, b in p) + ")"
    return (f"Vphia phia 0 {f(pa)}\nVphib phib 0 {f(pb)}\n"
            f"Vvhi vhi 0 {1.65 + swing_V:.4f}\n"
            ".model swpkt sw(vt=0.5 vh=0.05 ron=100 roff=1e12)\n"
            "Spkta vhi ctop phia 0 swpkt\nSpktb n1 ctop phib 0 swpkt\n"
            "Ccomp ctop vcm 31f\n")

def pga_tran(name, corner_key, packet_swing_V=None, tstop_us=60):
    corner, temp, vdd = CORNERS[corner_key]
    deck = (f"{name}\n.include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {corner}\n.options temp={temp}\n"
            + CHOP_SUB +
            f"Vdd vdd 0 {vdd}\nIpb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
            "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x\n"
            "Vcm vcm 0 1.65\n" + chop_pwl(vdd, tstop_us) +
            "Vin vin 0 1.65\nVsv sv 0 1.65\n"
            "Cs vin n1 8p\nCf out n1 1p\nCsv sv n1 0.25p\nCl out 0 22p\n"
            "Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop\n"
            ".model swrst sw(vt=0.5 vh=0.05 ron=100 roff=1e12)\n"
            "Srst out n1 rst 0 swrst\n"
            f"Vrst rst 0 PWL(0 {vdd} 1.9u {vdd} 2u 0 {tstop_us}u 0)\n")
    if packet_swing_V is not None:
        deck += packet_pwl(vdd, tstop_us, packet_swing_V)
    deck += (f".tran 2n {tstop_us}u 0 2n\n.control\nrun\n"
             "set filetype=ascii\n"
             f"write {HERE}/decks/{name}.raw v(out) v(n1) v(vin) i(vdd) "
             "v(sv) v(xota.g1) v(xota.g2)\n.endc\n.end\n")
    rc, out = run_ngspice(name, deck, "pga014_tran")
    res = dict(name=name, corner=corner_key, temp_C=temp, vdd_V=vdd,
               packet_swing_mV=(None if packet_swing_V is None
                                else round(packet_swing_V * 1e3, 1)),
               packet_Q_fC=(None if packet_swing_V is None
                            else round(31 * packet_swing_V, 3)),
               rc=rc)
    try:
        names, arr = parse_raw(HERE / "decks" / f"{name}.raw")
        t, vo, vn1, ivdd = arr[:, 0], arr[:, 1], arr[:, 2], arr[:, 4]
        g1, g2 = arr[:, 6], arr[:, 7]
        T = T_CHOP * 1e-6; ncyc = int(tstop_us / T_CHOP)
        cyc = [float(vo[(t >= k*T) & (t < (k+1)*T)].mean())
               for k in range(ncyc)]
        res["cycle_means_V"] = [round(x, 6) for x in cyc]
        x = np.arange(2, ncyc) * T_CHOP
        res["drift_uV_per_us_cyc2end"] = round(
            float(np.polyfit(x, cyc[2:], 1)[0] * 1e6), 2)
        h = max(2, ncyc // 2)
        res["drift_uV_per_us_late"] = round(float(np.polyfit(
            np.arange(h, ncyc) * T_CHOP, cyc[h:], 1)[0] * 1e6), 2)
        res["drift_mV_per_cycle"] = round(
            float(np.median(np.diff(cyc[2:]))) * 1e3, 4)
        m = (t >= 10e-6) & (t <= (tstop_us - 1) * 1e-6)
        seg = vo[(t >= (ncyc-2)*T + 1e-6) & (t < (ncyc-1)*T)]
        res["late_cycle_pp_mV"] = round(float((seg.max()-seg.min())*1e3), 3)
        res["late_cycle_mean_V"] = round(float(seg.mean()), 6)
        res["late_offset_mV"] = round(float((seg.mean()-1.65)*1e3), 3)
        res["n1_mean_V"] = round(float(vn1[m].mean()), 6)
        res["g_mean_minus_vcm_mV"] = round(
            float(((g1[m].mean()+g2[m].mean())/2-1.65)*1e3), 3)
        res["idd_mean_uA"] = round(float(-ivdd[m].mean()*1e6), 2)
        res["power_mW"] = round(float(-ivdd[m].mean()*vdd*1e3), 4)
    except Exception as e:
        res["parse_error"] = repr(e)
    p = HERE / "decks" / f"{name}.raw"
    if p.exists(): p.unlink()
    return res

def pga_acnoise(name, corner_key, fnoicor1=False):
    """012 pga_acnoise verbatim method + PSD^2=a+b/f flicker fit."""
    corner, temp, vdd = CORNERS[corner_key]
    deck = (f"{name}\n.include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {corner}\n.options temp={temp}\n"
            + (".param fnoicor=1\n" if fnoicor1 else "") + STATIC +
            f"Vdd vdd 0 {vdd}\nIpb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
            "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x\n"
            "Vcm vcm 0 1.65\n"
            f"Vchop chop 0 {vdd}\nVchopb chop_b 0 0\n"
            "Vin vin 0 1.65 ac 1\nVsv sv 0 1.65\n"
            "Cs vin n1 8p\nCf out n1 1p\nCsv sv n1 0.25p\nCl out 0 22p\n"
            "Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop\n"
            "Rf out n1 1e13\n.control\nop\n"
            "print i(vdd) v(out) v(n1) v(nb_cascn)\n"
            "ac dec 20 0.1 20meg\nset filetype=ascii\n"
            f"write {HERE}/decks/{name}_ac.raw v(out) v(n1)\n"
            "noise v(out) Vin dec 20 0.1 20meg\nsetplot noise1\n"
            f"write {HERE}/decks/{name}_noise.raw all\n.endc\n.end\n")
    rc, out = run_ngspice(name, deck, "pga014_noise")
    res = dict(name=name, corner=corner_key, temp_C=temp, vdd_V=vdd, rc=rc,
               fnoicor=1 if fnoicor1 else 0)
    mm = re.findall(r"(i\(vdd\)|v\(out\)|v\(n1\)|v\(nb_cascn\))\s*=\s*([-0-9.e+]+)", out)
    res["op"] = {k: float(v) for k, v in mm}
    if "i(vdd)" in res["op"]:
        res["idd_op_uA"] = round(-res["op"]["i(vdd)"]*1e6, 2)
        res["power_op_mW"] = round(-res["op"]["i(vdd)"]*vdd*1e3, 4)
    try:
        names, arr = parse_raw(HERE / "decks" / f"{name}_ac.raw")
        f = np.real(arr[:, 0]); gain = np.abs(arr[:, 1])
        at = lambda fq: float(np.interp(np.log10(fq), np.log10(f), gain))
        res["gain"] = {str(q): round(at(q), 4)
                       for q in (1, 10, 50, 500, 5000, 102400)}
        g50 = at(50)
        idx = np.where((f > 50) & (gain < g50/math.sqrt(2)))[0]
        res["bw_3db_Hz"] = round(float(f[idx[0]])) if len(idx) else None
        enbw = float(np.trapz(gain**2, f)/g50**2)
        res["gain_enbw_Hz"] = round(enbw)
        names, arr = parse_raw(HERE / "decks" / f"{name}_noise.raw")
        f = np.real(arr[:, names.index("frequency")])
        ino = np.real(arr[:, names.index("inoise_spectrum")])
        psd = lambda fq: float(np.interp(np.log10(fq), np.log10(f), ino))
        res["inoise_nV_rtHz"] = {str(q): round(psd(q)*1e9, 2)
                                 for q in (1, 10, 50, 500, 5000, 102400)}
        sel = (f >= 40) & (f <= 500)
        res["stationary_inoise_uV_40_500Hz"] = round(
            float(np.sqrt(np.trapz(ino[sel]**2, f[sel])))*1e6, 4)
        chop_est = psd(102400)*math.sqrt(500)*1e6
        alias = math.sqrt(psd(102400)**2*enbw/819.2)*1e6
        res["chopped_est_uV"] = round(chop_est, 4)
        res["alias_est_uV"] = round(alias, 4)
        res["pga_nd_est_uV"] = round(math.hypot(chop_est, alias), 4)
        res["total_nd_est_uV"] = round(math.hypot(res["pga_nd_est_uV"],
                                                  3.25/g50), 4)
        res["sndr20_est_dB"] = round(
            20*math.log10(20/math.sqrt(2)*1000/res["total_nd_est_uV"]), 2)
        # flicker fit: ino^2 = a + b/f over 1Hz..10kHz (log-spaced pts)
        s = (f >= 1) & (f <= 1e4)
        A = np.column_stack([np.ones(s.sum()), 1.0/f[s]])
        coef, *_ = np.linalg.lstsq(A, ino[s]**2, rcond=None)
        a, b = float(coef[0]), float(coef[1])
        res["psd_fit_white_nV_rtHz"] = round(math.sqrt(a)*1e9, 2) if a > 0 else None
        res["psd_fit_flicker_b_V2"] = b
        res["psd_fit_corner_Hz"] = round(b/a, 1) if a > 0 else None
        pred = np.sqrt(np.maximum(A @ coef, 0))
        res["psd_fit_max_rel_err_pct"] = round(
            float(np.max(np.abs(pred-ino[s])/ino[s])*100), 2)
    except Exception as e:
        res["parse_error"] = repr(e)
    for suf in ("_ac.raw", "_noise.raw"):
        p = HERE / "decks" / f"{name}{suf}"
        if p.exists(): p.unlink()
    return res

BATCHES = {
 "tran1": lambda: [pga_tran("p1_ss125_uncomp", "ss125")],
 "tran2": lambda: [
    pga_tran("p2_ss125_pkt_tt", "ss125", 0.165),
    pga_tran("p3_ffm40_uncomp", "ffm40"),
    pga_tran("p4_ffm40_pkt_tt", "ffm40", 0.165),
    pga_tran("p5_ssm40_uncomp", "ssm40"),
    pga_tran("p6_ssm40_pkt_tt", "ssm40", 0.165),
    pga_tran("p7_tt_pkt_m20pct", "tt27", 0.132),
    pga_tran("p8_tt_pkt_p20pct", "tt27", 0.198),
 ],
 "noise": lambda: [
    pga_acnoise("n1_ss125_fnoicor1", "ss125", fnoicor1=True),
    pga_acnoise("n2_ssm40_fnoicor0", "ssm40"),
    pga_acnoise("n3_ssm40_fnoicor1", "ssm40", fnoicor1=True),
    pga_acnoise("n4_ffm40_fnoicor1", "ffm40", fnoicor1=True),
 ],
}

if __name__ == "__main__":
    batch = sys.argv[1]
    results = BATCHES[batch]()
    (HERE / f"results_{batch}.json").write_text(json.dumps(results, indent=1))
    print(json.dumps(results, indent=1))
    print("ledger", len(ledger_load()), "/", CAP)
