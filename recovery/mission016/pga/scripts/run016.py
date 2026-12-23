#!/usr/bin/env python3
"""MISSION016 PGA workstream B: ss125 fnoicor=1 flicker lever screen.
Bounded <=18 ngspice decks, all counted in ledger.json (invalid too).
Method = mission014/015 verbatim: static OTA (chop switches -> 100 ohm),
stationary AC/noise, inoise PSD sampled at fchop,
pga_nd = psd(fchop)*sqrt(500 + ENBW/(8*fchop_kHz))  [014: hypot(chop,alias)],
total = hypot(pga_nd, ADC 3.25/8=0.40625, packet kT/C 0.11847) [015],
SNDR20 vs 20mVpk sine; cap pga_nd<=0.673335 uV for 85 dB [015].
Stationary PSD != cyclostationary chopped noise: CHOPPED_NOISE_BLOCKED.
Variants by exact-string substitution on mission012 subckts (as 014):
 input pair Xmp1/Xmp2 pfet w=10u l=1.8u m=13 (WL=234um2 ea);
 fold Xmnf1/2 nfet w=10u l=7.9u m=11; cascode Xmnc1/2 m=4 l=4u;
 p-cascode Xmpc1/2 m=12 l=4u; bias Ipb/Inb=12u.
Tran: ideal chop (014), vin=vcm, no packet, drift from cycle means;
Q_req/cycle [E] = drift/(102.2 * fchop/102.4k) fC (S=102.1-102.3
(uV/us)/fC at 102.4k packet once/cycle [014/015]). No push/zip."""
import json, math, re, subprocess, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent.parent
REC = HERE.parents[1]
CAP = 18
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
ADC_ND, PKT_ND, PGA_CAP = 0.40625, 0.11847, 0.673335

def variant(sub, mp_m=13, mp_l="1.8u", mnf_m=11, mnf_l="7.9u",
            mnc_m=4, mpc_m=12, mtail_m=8):
    """Exact substitutions; assert each fires the expected count."""
    def sub2(pat, rep, s, n=2):
        s2, k = re.subn(pat, rep, s)
        assert k == n, (pat, k)
        return s2
    if (mp_m, mp_l) != (13, "1.8u"):
        sub = sub2(r"(Xmp[12] nd[12]a g[12] nt nt pfet_03v3 w=10u l=)1\.8u( m=)13( par=)13",
                   rf"\g<1>{mp_l}\g<2>{mp_m}\g<3>{mp_m}", sub)
    if (mnf_m, mnf_l) != (11, "7.9u"):
        sub = sub2(r"(Xmnf[12] nd[12]b pb_fold vss vss nfet_03v3 w=10u l=)7\.9u( m=)11( par=)11",
                   rf"\g<1>{mnf_l}\g<2>{mnf_m}\g<3>{mnf_m}", sub)
    if mtail_m != 8:
        sub = sub2(r"(Xmtail nt pb_tail vdd vdd pfet_03v3 w=10u l=2u m=)8( par=)8",
                   rf"\g<1>{mtail_m}\g<2>{mtail_m}", sub, n=1)
    if mnc_m != 4:
        sub = sub2(r"(Xmnc[12] (?:na|out) nb_cascn nd[12]c nd[12]c nfet_03v3 w=10u l=4u m=)4( par=)4",
                   rf"\g<1>{mnc_m}\g<2>{mnc_m}", sub)
    if mpc_m != 12:
        sub = sub2(r"(Xmpc[12] (?:na na nb nb|out na no no) pfet_03v3 w=10u l=4u m=)12( par=)12",
                   rf"\g<1>{mpc_m}\g<2>{mpc_m}", sub)
    return sub

def ledger_load():
    return json.loads(LEDGER.read_text()) if LEDGER.exists() else []

def run_ngspice(name, deck_text, kind):
    assert len(ledger_load()) < CAP, f"CAP {CAP} reached, refusing {name}"
    assert "\nVdd vdd 0" in deck_text or "\nVdd vdd 0 " in deck_text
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

def sndr_from_psd(psd_V, enbw_Hz, fchop_Hz):
    factor = math.sqrt(500 + enbw_Hz / (8 * fchop_Hz / 1000.0))
    pga = psd_V * factor * 1e6
    total = math.hypot(pga, ADC_ND, PKT_ND)
    return dict(fchop_kHz=fchop_Hz/1000, psd_nV=round(psd_V*1e9, 3),
                factor=round(factor, 3), pga_nd_uV=round(pga, 4),
                vs_cap_pct=round((pga/PGA_CAP-1)*100, 2),
                total_nd_uV=round(total, 4),
                sndr20_dB=round(20*math.log10(20/math.sqrt(2)*1000/total), 3))

def pga_acnoise(name, corner_key, fnoicor1=True, bias_uA=12, **var):
    corner, temp, vdd = CORNERS[corner_key]
    deck = (f"{name}\n.include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {corner}\n.options temp={temp}\n"
            + (".param fnoicor=1\n" if fnoicor1 else "")
            + variant(STATIC, **var) +
            f"\nVdd vdd 0 {vdd}\nIpb pb_tail 0 {bias_uA}u\nInb 0 pb_fold {bias_uA}u\n"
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
    rc, out = run_ngspice(name, deck, "pga016_noise")
    res = dict(name=name, corner=corner_key, temp_C=temp, vdd_V=vdd, rc=rc,
               fnoicor=1 if fnoicor1 else 0, bias_uA=bias_uA, variant=var)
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
                       for q in (50, 500, 102400, 204800)}
        g50 = at(50)
        idx = np.where((f > 50) & (gain < g50/math.sqrt(2)))[0]
        res["bw_3db_Hz"] = round(float(f[idx[0]])) if len(idx) else None
        enbw = float(np.trapz(gain**2, f)/g50**2)
        res["gain_enbw_Hz"] = round(enbw)
        names, arr = parse_raw(HERE / "decks" / f"{name}_noise.raw")
        res["noise_vars"] = names
        f = np.real(arr[:, names.index("frequency")])
        ino = np.real(arr[:, names.index("inoise_spectrum")])
        psd = lambda fq: float(np.interp(np.log10(fq), np.log10(f), ino))
        res["inoise_nV_rtHz"] = {str(q): round(psd(q)*1e9, 2)
                                 for q in (50, 500, 5000, 51200, 102400,
                                           153600, 204800, 409600)}
        sel = (f >= 40) & (f <= 500)
        res["stationary_inoise_uV_40_500Hz"] = round(
            float(np.sqrt(np.trapz(ino[sel]**2, f[sel])))*1e6, 4)
        res["est"] = [sndr_from_psd(psd(fc), enbw, fc)
                      for fc in (102400, 204800)]
        # per-device contributors if ngspice saved them (onoise.* vars):
        contrib = {}
        for nm in names:
            if nm.startswith("onoise.") or nm.startswith("onoise_"):
                if nm in ("onoise_spectrum", "onoise_total"):
                    continue
                v = np.real(arr[:, names.index(nm)])
                contrib[nm] = float(np.interp(np.log10(102400),
                                              np.log10(f), v))
        if contrib:
            tot = sum(contrib.values())
            res["contrib_102k_frac"] = {
                k: round(v/tot, 4) for k, v in
                sorted(contrib.items(), key=lambda kv: -kv[1])[:15]}
            res["contrib_sum_vs_onoise2"] = round(
                tot / float(np.interp(np.log10(102400), np.log10(f),
                        np.real(arr[:, names.index("onoise_spectrum")])**2)), 4)
        # decimated PSD curve for audit / fchop interpolation
        keep = [i for i in range(len(f)) if i % 4 == 0]
        res["psd_curve"] = [[round(float(f[i]), 2),
                             round(float(ino[i])*1e9, 3)] for i in keep]
    except Exception as e:
        res["parse_error"] = repr(e)
    for suf in ("_ac.raw", "_noise.raw"):
        p = HERE / "decks" / f"{name}{suf}"
        if p.exists(): p.unlink()
    return res

def chop_pwl(vdd, tstop_us, T):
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

def pga_tran(name, corner_key, bias_uA=12, fchop_kHz=102.4, tstop_us=60, **var):
    corner, temp, vdd = CORNERS[corner_key]
    T = 1000.0 / fchop_kHz  # us
    deck = (f"{name}\n.include {PDK}/design.ngspice\n"
            f".lib {PDK}/sm141064.ngspice {corner}\n.options temp={temp}\n"
            + variant(CHOP_SUB, **var) +
            f"\nVdd vdd 0 {vdd}\nIpb pb_tail 0 {bias_uA}u\nInb 0 pb_fold {bias_uA}u\n"
            "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x\n"
            "Vcm vcm 0 1.65\n" + chop_pwl(vdd, tstop_us, T) +
            "Vin vin 0 1.65\nVsv sv 0 1.65\n"
            "Cs vin n1 8p\nCf out n1 1p\nCsv sv n1 0.25p\nCl out 0 22p\n"
            "Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop\n"
            ".model swrst sw(vt=0.5 vh=0.05 ron=100 roff=1e12)\n"
            "Srst out n1 rst 0 swrst\n"
            f"Vrst rst 0 PWL(0 {vdd} 1.9u {vdd} 2u 0 {tstop_us}u 0)\n"
            f".tran 2n {tstop_us}u 0 2n\n.control\nrun\n"
            "set filetype=ascii\n"
            f"write {HERE}/decks/{name}.raw v(out) v(n1) v(vin) i(vdd) "
            "v(sv) v(xota.g1) v(xota.g2)\n.endc\n.end\n")
    rc, out = run_ngspice(name, deck, "pga016_tran")
    res = dict(name=name, corner=corner_key, temp_C=temp, vdd_V=vdd, rc=rc,
               bias_uA=bias_uA, fchop_kHz=fchop_kHz, variant=var)
    try:
        names, arr = parse_raw(HERE / "decks" / f"{name}.raw")
        t, vo, vn1, ivdd = arr[:, 0], arr[:, 1], arr[:, 2], arr[:, 4]
        g1, g2 = arr[:, 6], arr[:, 7]
        Tu = T * 1e-6; ncyc = int(tstop_us / T)
        cyc = [float(vo[(t >= k*Tu) & (t < (k+1)*Tu)].mean())
               for k in range(ncyc)]
        res["cycle_means_V"] = [round(x, 6) for x in cyc]
        x = np.arange(2, ncyc) * T
        drift = float(np.polyfit(x, cyc[2:], 1)[0] * 1e6)
        res["drift_uV_per_us"] = round(drift, 2)
        h = max(2, ncyc // 2)
        res["drift_late_uV_per_us"] = round(float(np.polyfit(
            np.arange(h, ncyc) * T, cyc[h:], 1)[0] * 1e6), 2)
        res["Q_req_fC_per_cycle_E"] = round(
            drift / (102.2 * fchop_kHz / 102.4), 3)
        m = (t >= 10e-6) & (t <= (tstop_us - 1) * 1e-6)
        seg = vo[(t >= (ncyc-2)*Tu + 0.5e-6) & (t < (ncyc-1)*Tu)]
        res["late_cycle_pp_mV"] = round(float((seg.max()-seg.min())*1e3), 3)
        res["late_offset_mV"] = round(float((seg.mean()-1.65)*1e3), 3)
        res["g_mean_minus_vcm_mV"] = round(
            float(((g1[m].mean()+g2[m].mean())/2-1.65)*1e3), 3)
        res["idd_mean_uA"] = round(float(-ivdd[m].mean()*1e6), 2)
        res["power_mW"] = round(float(-ivdd[m].mean()*vdd*1e3), 4)
    except Exception as e:
        res["parse_error"] = repr(e)
    p = HERE / "decks" / f"{name}.raw"
    if p.exists(): p.unlink()
    return res

BATCHES = {
 "b1": lambda: [pga_acnoise("n0_ss125_base_f1", "ss125")],
 "b2": lambda: [
    pga_acnoise("n1_ss125_wlx2_f1", "ss125", mp_m=26),
    pga_acnoise("n2_ss125_wlx4_f1", "ss125", mp_m=52),
    pga_acnoise("n3_ss125_bias18_f1", "ss125", bias_uA=18),
    pga_acnoise("n4_ss125_bias24_f1", "ss125", bias_uA=24),
    pga_acnoise("n5_ss125_foldx2_f1", "ss125", mnf_m=22),
    pga_acnoise("n6_ss125_cascx2_f1", "ss125", mnc_m=8, mpc_m=24),
 ],
 "b3": lambda: [
    # fold WLx2 current-preserving-ish: L 7.9->15.8, m same (W/L halves)
    pga_acnoise("n7_ss125_foldLx2_f1", "ss125", mnf_l="15.8u"),
    # first-stage bias x2 only: tail m8->16 + fold m11->22 (DC-balanced)
    pga_acnoise("n8_ss125_fs biasx2_f1".replace(" ", ""), "ss125",
                mtail_m=16, mnf_m=22),
    pga_acnoise("n9_tt27_wlx2_f1", "tt27", mp_m=26),
    pga_acnoise("n10_tt27_base_f1", "tt27"),
 ],
 "b5": lambda: [
    # fold WLx4 with W/L preserved: m11->22, L 7.9->15.8 (current preserved)
    pga_acnoise("n11_ss125_foldWLx4_f1", "ss125", mnf_m=22, mnf_l="15.8u"),
 ],
 "b4": lambda: [
    pga_tran("t1_ss125_wlx2_fc102", "ss125", mp_m=26),
    pga_tran("t2_ss125_wlx2_fc204", "ss125", mp_m=26, fchop_kHz=204.8),
    pga_tran("t3_tt27_wlx2_fc204", "tt27", mp_m=26, fchop_kHz=204.8),
    pga_tran("t4_ss125_base_fc204", "ss125", fchop_kHz=204.8),
    pga_tran("t5_ss125_wlx4_fc102", "ss125", mp_m=52),
    pga_tran("t6_tt27_wlx2_fc102", "tt27", mp_m=26),
 ],
}
if __name__ == "__main__":
    batch = sys.argv[1]
    results = BATCHES[batch]()
    (HERE / f"results_{batch}.json").write_text(json.dumps(results, indent=1))
    for r in results:
        print(json.dumps({k: v for k, v in r.items()
                          if k not in ("psd_curve", "noise_vars",
                                       "cycle_means_V")}, indent=1))
    print("ledger", len(ledger_load()), "/", CAP)
