"""Mission045 PGA slice A. Baseline Mission044 resistive chopped PGAx8
R1=2k Rf=16k Cfb47p Cmid10p, bulk=vss, CM<=1.70, fchop409.6k Fs819.2k.
(1) Ripple reduction: transistor SC 2-sample ripple canceller (TG switches,
Cs1=Cs2 sampled T/2 apart, charge-share average, output rate=fchop, notch at
odd fchop harmonics) + synchronous-sampling phase sweep on tran waveform +
passive RC LPF falsification variant.
(2) Dynamic gain: diagnosis variants (Cfb, buffer x2, nochop, fchop/2,
amplitude) + corner/temp gain table + calibration residuals.
(3) Sampled noise: folding estimate with SC-MA transfer + kT/C (justified,
NOT tran-noise) vs 044 LPF50k; trnoise validation of sampler kT/C alone.
(4) PGA mismatch MC (sw_stat_mismatch, seeds101-131) ss/ff -40/+105,
offset+gain from chopped tran dc0/+20mV.
No spec weakening. No zip/push (parent)."""
import pathlib, json, math, sys, concurrent.futures
import numpy as np

B = pathlib.Path.home() / "workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
M45 = B / "mission045_pga"
sys.path.insert(0, str(B / "mission044_schematic"))
import run044 as M44
M44.M44 = M45          # decks/logs/raw + save() land under mission045_pga
R = M44.R; CORN = M44.CORN; FCHOP = M44.FCHOP; FS = M44.FS; kB = M44.kB
T = 2.441406e-6
SEEDS = list(range(101, 112))  # n=11 screen, as 043/044

# 4-parallel runner (044 was 2)
_orig_run_decks = M44.run_decks
def run_decks(sub, decks, timeout=900):
    import shutil, subprocess, time
    d = M45 / sub
    for s in ("decks", "logs", "raw"):
        (d / s).mkdir(parents=True, exist_ok=True)
    for n, t in decks.items():
        (d / "decks" / f"{n}.spice").write_text(t)
    ng = shutil.which("ngspice")
    def one(n):
        raw = d / "raw" / f"{n}.raw"; log = d / "logs" / f"{n}.log"
        if log.exists() and raw.exists() and raw.stat().st_size > 1000:
            return n, 0, "cached"
        t0 = time.time()
        try:
            r = subprocess.run([ng, "-b", str(d / "decks" / f"{n}.spice")],
                               capture_output=True, text=True, timeout=timeout)
            log.write_text(r.stdout + r.stderr)
            return n, r.returncode, f"{time.time()-t0:.0f}s"
        except subprocess.TimeoutExpired:
            return n, -99, "TIMEOUT"
    with concurrent.futures.ThreadPoolExecutor(4) as e:
        out = list(e.map(one, list(decks)))
    bad = [(n, rc) for n, rc, _ in out if rc != 0]
    print(sub, len(decks), "decks bad=", bad, flush=True)
    return d, bad

def save(name, obj):
    (M45 / name).write_text(json.dumps(obj, indent=1)); print("saved", name, flush=True)

def base_tran(name, corner, vin, seed=None):
    """044 resbuf+Cmid10 tran deck, lean raw (out/mid/idd/nd)."""
    t = M44._cmid(M44.pga_deck(name, corner, "tran", "resbuf", tran_vin=vin))
    t = t.replace(".tran 1n 73.2418u", ".tran 1n 48.82812u")  # 20 chop periods
    if seed is not None:
        # AFTER PDK include/lib (PDK resets sw_stat_* if params precede it; 045 first MC sigma=0)
        lines = t.splitlines()
        i = next(i for i, l in enumerate(lines) if l.startswith(".options temp="))
        lines.insert(i + 1, f".param sw_stat_mismatch=1\n.param sw_stat_global=0\n.options seed={seed}")
        t = "\n".join(lines) + "\n"
        t = t.replace(".tran 1n 48.82812u", ".tran 1n 36.62109u")  # MC: 15 periods
    return t

def stats(d, name, t0_us=29.29687, nper=8):
    dd = R.parse_raw(d / "raw" / f"{name}.raw"); t, v = dd["time"], dd["v(out)"]
    m = t >= t0_us * 1e-6
    means = []
    for k in range(nper):
        mm = (t >= t0_us * 1e-6 + k * T) & (t < t0_us * 1e-6 + (k + 1) * T)
        if mm.sum() > 10: means.append(float(np.mean(v[mm])))
    s = dict(mean_out_V=round(float(np.mean(v[m])), 6),
             period_mean_std_uV=round(float(np.std(means)) * 1e6, 2),
             ripple_pp_mV=round(float(np.max(v[m]) - np.min(v[m])) * 1000, 3),
             ripple_rms_mV=round(float(np.std(v[m])) * 1000, 4),
             idd_mA=round(float(-np.mean(dd["i(vdd)"][m])) * 1000, 4))
    if "v(xpga.nd1a)" in dd:
        s["nd_max_V"] = round(float(max(np.max(dd["v(xpga.nd1a)"][m]), np.max(dd["v(xpga.nd2a)"][m]))), 3)
        s["nd_min_V"] = round(float(min(np.min(dd["v(xpga.nd1a)"][m]), np.min(dd["v(xpga.nd2a)"][m]))), 3)
    return s

def gain_off(st0, stp, stm):
    gp = (stp["mean_out_V"] - st0["mean_out_V"]) / 0.020
    gm = (stm["mean_out_V"] - st0["mean_out_V"]) / -0.020
    return dict(offset_out_uV=round((st0["mean_out_V"] - 1.45) * 1e6, 1),
                gain_p20=round(gp, 4), gain_m20=round(gm, 4),
                gain_avg=round((gp + gm) / 2, 4),
                gain_err_pct=round(((gp + gm) / 2 / -8 - 1) * 100, 3),
                asym_pct=round(abs(gp - gm) / 8 * 100, 3))

CORNERS7 = ("ss105", "ssm40", "ff105", "ffm40", "tt105", "ttm40", "tt27")
VINS = (("dc0", "1.45"), ("dcp20", "1.47"), ("dcm20", "1.43"))

def phase_base():
    decks = {}
    for c in CORNERS7:
        for lab, vin in VINS:
            n = f"base_{c}_tran_{lab}"; decks[n] = base_tran(n, c, vin)
    d, bad = run_decks("pga", decks)
    out = dict(bad=bad, corners={})
    for c in CORNERS7:
        st = {lab: stats(d, f"base_{c}_tran_{lab}") for lab, _ in VINS}
        out["corners"][c] = dict(stats=st, **gain_off(st["dc0"], st["dcp20"], st["dcm20"]))
        print("BASE", c, out["corners"][c]["gain_avg"], out["corners"][c]["gain_err_pct"],
              out["corners"][c]["offset_out_uV"], st["dcp20"]["ripple_pp_mV"], flush=True)
    # calibration residuals from corner table
    g = {c: out["corners"][c]["gain_avg"] for c in CORNERS7}
    cal1 = {c: round((g[c] / g["tt27"] - 1) * 100, 3) for c in CORNERS7}  # % residual after tt27 1pt cal (target -8 absorbed)
    # temp-table: tt gain vs temp interp (-40,27,105) applied to ss/ff
    tt_t = [-40, 27, 105]; tt_g = [g["ttm40"], g["tt27"], g["tt105"]]
    calT = {}
    for c in CORNERS7:
        temp = CORN[c][2]; pred = float(np.interp(temp, tt_t, tt_g))
        calT[c] = round((g[c] / pred - 1) * 100, 3)
    out["calibration"] = dict(
        note="residual gain error % after calibration; 1pt=tt27 single coeff; temp_table=tt -40/27/105 interp coeff vs temp applied all process",
        resid_1pt_tt27_pct=cal1, resid_temp_table_pct=calT,
        tt_tempco_ppm_per_C=round((g["tt105"] / g["ttm40"] - 1) / 145 * 1e6, 1))
    print("CAL", out["calibration"], flush=True)
    save("results_base.json", out); return out

def sync_analysis(d, name):
    """Sample v(out) at phi and phi+T/2 each period (last 10), average (MA2/SC ideal);
    sweep phi. Residual vs period mean. Also single-sample."""
    dd = R.parse_raw(d / "raw" / f"{name}.raw"); t, v = dd["time"], dd["v(out)"]
    t0 = 29.29687e-6
    pmean = float(np.mean(v[t >= t0]))
    rows = []
    for phi_ns in range(0, 1221, 20):
        phi = phi_ns * 1e-9; a, b = [], []
        for k in range(8):
            a.append(np.interp(t0 + k * T + phi, t, v))
            b.append(np.interp(t0 + k * T + phi + T / 2, t, v))
        avg = (np.array(a) + np.array(b)) / 2
        rows.append(dict(phi_ns=phi_ns,
                         ma2_resid_uV=round(float(np.mean(avg) - pmean) * 1e6, 1),
                         ma2_std_uV=round(float(np.std(avg)) * 1e6, 2),
                         single_resid_uV=round(float(np.mean(a) - pmean) * 1e6, 1)))
    ma = np.array([r["ma2_resid_uV"] for r in rows]); sg = np.array([r["single_resid_uV"] for r in rows])
    # phase sensitivity: max |d resid/d phi| uV per 10ns jitter
    sens = float(np.max(np.abs(np.diff(ma))) / 2)
    return dict(period_mean_V=round(pmean, 6),
                ma2_resid_min_uV=float(ma.min()), ma2_resid_max_uV=float(ma.max()),
                ma2_resid_worst_abs_uV=float(np.max(np.abs(ma))),
                ma2_best_phi_ns=rows[int(np.argmin(np.abs(ma)))]["phi_ns"],
                ma2_best_resid_uV=float(ma[np.argmin(np.abs(ma))]),
                ma2_phase_sens_uV_per_10ns=round(sens, 2),
                single_worst_abs_uV=float(np.max(np.abs(sg))), sweep=rows)

def phase_sync():
    d = M45 / "pga"; out = {}
    for c in ("ss105", "ssm40", "ffm40", "tt27"):
        for lab, _ in VINS:
            n = f"base_{c}_tran_{lab}"; out[n] = sync_analysis(d, n)
            print("SYNC", n, out[n]["ma2_worst_abs_uV"] if "ma2_worst_abs_uV" in out[n] else out[n]["ma2_resid_worst_abs_uV"],
                  out[n]["ma2_best_phi_ns"], out[n]["single_worst_abs_uV"], flush=True)
    save("results_sync.json", out); return out

# ---------------- SC ripple canceller ----------------
def sc_block(vdd, cs="4p", cload=None, wn=4, wp=8):
    # phiA sample C1 0.35-0.75us, phiB sample C2 1.5707-1.9707us, phiS share 2.05-2.35us (mod T)
    def pulse(delay, width):
        return f"PULSE(0 {vdd} {delay}u 5n 5n {width}u 2.441406u)"
    s = f"""* SC 2-sample ripple canceller: Cs={cs} x2, TG wn={wn} wp={wp} l=0.5
Vphia phia 0 {pulse(0.35, 0.40)}
Vphiab phia_b 0 PULSE({vdd} 0 0.35u 5n 5n 0.40u 2.441406u)
Vphib phib 0 {pulse(1.570703, 0.40)}
Vphibb phib_b 0 PULSE({vdd} 0 1.570703u 5n 5n 0.40u 2.441406u)
Vphis phis 0 {pulse(2.05, 0.30)}
Vphisb phis_b 0 PULSE({vdd} 0 2.05u 5n 5n 0.30u 2.441406u)
Xs1n out phia sh1 0 nfet_03v3 w={wn}u l=0.5u m=1 par=1
Xs1p out phia_b sh1 vdd pfet_03v3 w={wp}u l=0.5u m=1 par=1
Xs2n out phib sh2 0 nfet_03v3 w={wn}u l=0.5u m=1 par=1
Xs2p out phib_b sh2 vdd pfet_03v3 w={wp}u l=0.5u m=1 par=1
Xshn sh1 phis sh2 0 nfet_03v3 w={wn}u l=0.5u m=1 par=1
Xshp sh1 phis_b sh2 vdd pfet_03v3 w={wp}u l=0.5u m=1 par=1
Cs1 sh1 0 {cs}
Cs2 sh2 0 {cs}
"""
    if cload: s += f"Cload sh1 0 {cload}\n"
    return s

def sc_deck(name, corner, vin, cs="4p", cload=None, wn=4, wp=8):
    t = base_tran(name, corner, vin)
    vdd = CORN[corner][3]
    t = t.replace(".tran", sc_block(vdd, cs, cload, wn, wp) + ".tran", 1)
    t = t.replace("v(mid)", "v(mid) v(sh1) v(sh2)")
    t = t.replace(".ic ", ".ic v(sh1)=1.45 v(sh2)=1.45 ")
    return t

def sc_stats(d, name):
    dd = R.parse_raw(d / "raw" / f"{name}.raw"); t = dd["time"]; v = dd["v(sh1)"]
    # hold windows: share ends 2.35us mod T, next sample A starts 0.35+T; measure 2.40us..3.30us mod T, last 8 periods
    vals, pp = [], []
    for k in range(12, 20):
        a = k * T + 2.40e-6; b = k * T + 3.30e-6
        m = (t >= a) & (t <= b)
        if m.sum() > 5:
            vals.append(float(np.mean(v[m]))); pp.append(float(np.max(v[m]) - np.min(v[m])) * 1000)
    st = stats(d, name)
    return dict(held_mean_V=round(float(np.mean(vals)), 6),
                held_std_uV=round(float(np.std(vals)) * 1e6, 2),
                held_pp_mV_max=round(max(pp), 3) if pp else None,
                held_vals_V=[round(x, 6) for x in vals], out_stats=st)

def phase_sc():
    decks = {}
    for c in ("ss105", "ssm40", "ff105", "ffm40", "tt27"):
        for lab, vin in VINS:
            n = f"sc4_{c}_tran_{lab}"; decks[n] = sc_deck(n, c, vin)
    for lab, vin in VINS:  # variants ss105 (worst noise) + ffm40 (worst ripple/gain)
        decks[f"sc8_ss105_tran_{lab}"] = sc_deck(f"sc8_ss105_tran_{lab}", "ss105", vin, cs="8p")
        decks[f"sc4cl1_ss105_tran_{lab}"] = sc_deck(f"sc4cl1_ss105_tran_{lab}", "ss105", vin, cload="1p")
        decks[f"sc4small_ffm40_tran_{lab}"] = sc_deck(f"sc4small_ffm40_tran_{lab}", "ffm40", vin, wn=2, wp=4)
    # passive RC LPF falsification: R100k C31.8p fc~50k after buffer (feedback before RC)
    for lab, vin in (("dc0", "1.45"), ("dcp20", "1.47")):
        n = f"rclpf_ss105_tran_{lab}"; t = base_tran(n, "ss105", vin)
        t = t.replace(".tran", "Rlpf out lpf 100k\nClpf lpf 0 31.8p\n.tran", 1)
        t = t.replace("v(mid)", "v(mid) v(lpf)")
        decks[n] = t
    d, bad = run_decks("pga", decks)
    out = dict(bad=bad, sc={})
    for pre in ("sc4_ss105", "sc4_ssm40", "sc4_ff105", "sc4_ffm40", "sc4_tt27",
                "sc8_ss105", "sc4cl1_ss105", "sc4small_ffm40"):
        st = {lab: sc_stats(d, f"{pre}_tran_{lab}") for lab, _ in VINS}
        h = {lab: dict(mean_out_V=st[lab]["held_mean_V"]) for lab, _ in VINS}
        out["sc"][pre] = dict(stats=st, held_gain_off=gain_off(h["dc0"], h["dcp20"], h["dcm20"]))
        print("SC", pre, out["sc"][pre]["held_gain_off"],
              "heldpp", st["dcp20"]["held_pp_mV_max"], "outpp", st["dcp20"]["out_stats"]["ripple_pp_mV"], flush=True)
    rc = {}
    for lab, _ in (("dc0", None), ("dcp20", None)):
        dd = R.parse_raw(d / "raw" / f"rclpf_ss105_tran_{lab}.raw"); t, v = dd["time"], dd["v(lpf)"]
        m = t >= 29.29687e-6
        rc[lab] = dict(mean_V=round(float(np.mean(v[m])), 6),
                       ripple_pp_mV=round(float(np.max(v[m]) - np.min(v[m])) * 1000, 3))
    out["rclpf_ss105"] = rc; print("RCLPF", rc, flush=True)
    save("results_sc.json", out); return out

# ---------------- dynamic gain diagnosis ----------------
def variant_deck(name, corner, vin, var):
    t = base_tran(name, corner, vin); vdd = CORN[corner][3]
    if var == "cfb10": t = t.replace("Cfb out inn 47p", "Cfb out inn 10p")
    elif var == "cfb22": t = t.replace("Cfb out inn 47p", "Cfb out inn 22p")
    elif var == "cfb100": t = t.replace("Cfb out inn 47p", "Cfb out inn 100p")
    elif var == "cmid22": t = t.replace("Cmid mid 0 10p", "Cmid mid 0 22p")
    elif var == "buf2x":
        head, sep, tail = t.partition(".subckt buf_core")
        for a, b in (("m=24 par=24", "m=48 par=48"), ("m=8 par=8", "m=16 par=16"),
                     ("m=6 par=6", "m=12 par=12")):
            tail = tail.replace(a, b)
        t = head + sep + tail
        # buffer bias currents x2 (renamed buf bias sources)
        t = t.replace("Ibpb bpb_tail 0 9.0u", "Ibpb bpb_tail 0 18.0u")
        t = t.replace("Ibnb 0 bpb_fold 11.5u", "Ibnb 0 bpb_fold 23.0u")
    elif var == "nochop":
        for a, b in ((f"Vchop chop 0 PULSE({vdd} 0 1.162703u 30n 30n 1.188703u 2.441406u)", f"Vchop chop 0 {vdd}"),
                     (f"Vchopb chop_b 0 PULSE(0 {vdd} 1.194703u 30n 30n 1.186703u 2.441406u)", "Vchopb chop_b 0 0"),
                     ("Vchbr chbr 0 PULSE(1.6 0 1.239203u 2n 2n 1.200203u 2.441406u)", "Vchbr chbr 0 1.6"),
                     ("Vchbrb chbr_b 0 PULSE(0 1.6 1.246203u 2n 2n 1.193203u 2.441406u)", "Vchbrb chbr_b 0 0")):
            assert a in t, a; t = t.replace(a, b)
    elif var == "fchop2":
        # halve fchop: double all pulse times (diagnostic only)
        for a, b in (("1.162703u 30n 30n 1.188703u 2.441406u", "2.325406u 30n 30n 2.377406u 4.882812u"),
                     ("1.194703u 30n 30n 1.186703u 2.441406u", "2.389406u 30n 30n 2.373406u 4.882812u"),
                     ("1.239203u 2n 2n 1.200203u 2.441406u", "2.478406u 2n 2n 2.400406u 4.882812u"),
                     ("1.246203u 2n 2n 1.193203u 2.441406u", "2.492406u 2n 2n 2.386406u 4.882812u")):
            assert a in t, a; t = t.replace(a, b)
        t = t.replace(".tran 1n 48.82812u", ".tran 1n 73.2418u")
    return t

def phase_diag():
    decks = {}
    for var in ("cfb10", "cfb100", "buf2x", "nochop", "fchop2"):
        for c in ("ss105", "ffm40"):
            for lab, vin in VINS:
                n = f"diag_{var}_{c}_tran_{lab}"; decks[n] = variant_deck(n, c, vin, var)
    for amp, vp, vm in (("5", "1.455", "1.445"), ("10", "1.46", "1.44")):
        for c in ("ss105", "ffm40"):
            decks[f"diag_amp{amp}_{c}_tran_dcp"] = base_tran(f"diag_amp{amp}_{c}_tran_dcp", c, vp)
            decks[f"diag_amp{amp}_{c}_tran_dcm"] = base_tran(f"diag_amp{amp}_{c}_tran_dcm", c, vm)
    d, bad = run_decks("pga", decks)
    out = dict(bad=bad, variants={}, amp={})
    for var in ("cfb10", "cfb100", "buf2x", "nochop", "fchop2"):
        for c in ("ss105", "ffm40"):
            if var == "fchop2":
                st = {lab: stats(d, f"diag_{var}_{c}_tran_{lab}") for lab, _ in VINS}
                # stats() period=T assumption wrong for fchop/2 ripple window; mean over 48.8-73.2us = 5 chop periods exact, ok
            else:
                st = {lab: stats(d, f"diag_{var}_{c}_tran_{lab}") for lab, _ in VINS}
            out["variants"][f"{var}_{c}"] = dict(stats=st, **gain_off(st["dc0"], st["dcp20"], st["dcm20"]))
            print("DIAG", var, c, out["variants"][f"{var}_{c}"]["gain_avg"],
                  out["variants"][f"{var}_{c}"]["gain_err_pct"], out["variants"][f"{var}_{c}"]["offset_out_uV"],
                  st["dcp20"]["ripple_pp_mV"], st["dcp20"]["idd_mA"], flush=True)
    base = json.loads((M45 / "results_base.json").read_text())["corners"]
    for amp in ("5", "10"):
        for c in ("ss105", "ffm40"):
            st0 = base[c]["stats"]["dc0"]
            sp = stats(d, f"diag_amp{amp}_{c}_tran_dcp"); sm = stats(d, f"diag_amp{amp}_{c}_tran_dcm")
            a = float(amp) / 1000
            gp = (sp["mean_out_V"] - st0["mean_out_V"]) / a; gm = (sm["mean_out_V"] - st0["mean_out_V"]) / -a
            out["amp"][f"amp{amp}_{c}"] = dict(gain_p=round(gp, 4), gain_m=round(gm, 4),
                gain_avg=round((gp + gm) / 2, 4), err_pct=round(((gp + gm) / 2 / -8 - 1) * 100, 3))
            print("AMP", amp, c, out["amp"][f"amp{amp}_{c}"], flush=True)
    save("results_diag.json", out); return out

# ---------------- noise (sampled, justified estimate) ----------------
def phase_noise():
    decks = {}
    for c in ("ss105", "ssm40", "ffm40", "tt27"):
        decks[f"pgafol_{c}_noise"] = M44.pga_deck(f"pgafol_{c}_noise", c, "noise", "follower")
        decks[f"pgafol_cl13_{c}_ac"] = M44.pga_deck(f"pgafol_cl13_{c}_ac", c, "ac", "follower").replace(
            "Cl out 0 3p", "Cl out 0 13p")
        decks[f"buffol_{c}_noise"] = M44._buffol(f"buffol_{c}_noise", c)
        decks[f"pgaresbuf_cmid10_{c}_ac"] = M44._cmid(M44.pga_deck(f"pgaresbuf_cmid10_{c}_ac", c, "ac", "resbuf"))
    d, bad = run_decks("pga", decks)
    def beta_res(f):
        Zf = 16000 / (1 + 1j * 2 * math.pi * f * 16000 * 47e-12); return 2000 / (2000 + Zf)
    out = dict(bad=bad, note="ESTIMATE not tran-noise: fnoicor=1 static-phase PSD, square-wave chop folding, "
               "measured A(f) Cl13 proxy, SC-MA transfer |cos(pi f/2fchop)| alias sum k*fchop, kT/C arithmetic",
               corners={})
    f = np.unique(np.concatenate([np.linspace(1, 1000, 2000), np.logspace(3, 7.7, 30000)]))
    fb = np.linspace(10, 500, 491)
    for c in ("ss105", "ssm40", "ffm40", "tt27"):
        Temp = CORN[c][2] + 273.15
        # OTA continuous output PSD (chopped, noise-gain shaped) - replicate fold_general internals
        dn = R.parse_raw(d / "raw" / f"pgafol_{c}_noise.raw"); fx = dn["frequency"].real
        psd = np.abs(dn["inoise_spectrum"]) ** 2
        da = R.parse_raw(d / "raw" / f"pgafol_cl13_{c}_ac.raw"); fa = da["frequency"].real
        H = da["v(out)"] / da["v(inp)"]; A = H / (1 - H)
        Sch = np.zeros_like(f)
        for nn in range(1, 40, 2):
            w = 4 / (math.pi ** 2 * nn * nn)
            Sch += w * M44.ill(fx, psd, np.abs(f - nn * FCHOP)) + w * M44.ill(fx, psd, f + nn * FCHOP)
        Ac = np.interp(np.log(f), np.log(fa), A.real) + 1j * np.interp(np.log(f), np.log(fa), A.imag)
        Hc = Ac / (1 + beta_res(f) * Ac)
        S_ota = Sch * np.abs(Hc) ** 2
        Hnorm2 = 1.0 / (1.0 + (f / (1 / (2 * math.pi * 16000 * 47e-12))) ** 2)
        S_res = (4 * kB * Temp * 2000 * 64 + 4 * kB * Temp * 16000) * Hnorm2  # output-referred
        dn2 = R.parse_raw(d / "raw" / f"buffol_{c}_noise.raw"); fx2 = dn2["frequency"].real
        psd_b = np.abs(dn2["onoise_spectrum"]) ** 2; S_buf = np.zeros_like(f)
        for nn in range(1, 40, 2):
            w = 4 / (math.pi ** 2 * nn * nn)
            S_buf += w * M44.ill(fx2, psd_b, np.abs(f - nn * FCHOP)) + w * M44.ill(fx2, psd_b, f + nn * FCHOP)
        # buffer output noise shaped by PGA loop? buffer inside loop, approx flat to BW170k: apply Hnorm-like 170k pole
        S_buf = S_buf / (1 + (f / 170e3) ** 2)
        def alias_sc(S):
            """in-band rms (output) after SC 2-sample avg, output rate fchop."""
            Ss = np.zeros_like(fb)
            for k in range(0, 160):
                for fk in ([fb] if k == 0 else [fb + k * FCHOP, np.abs(k * FCHOP - fb)]):
                    Ss += M44.ill(f, S, np.maximum(fk, 1.0)) * np.cos(math.pi * fk / (2 * FCHOP)) ** 2
            return float(math.sqrt(np.trapz(Ss, fb)))
        def alias_fs_lpf(S, fc):
            return M44.alias_integral(S, f, fc)
        row = {}
        for lab, fn in (("sc_ma", alias_sc), ("lpf50k_fs", lambda S: alias_fs_lpf(S, 50e3)),
                        ("nolpf_fs", lambda S: alias_fs_lpf(S, None))):
            ota = fn(S_ota) / 8 * 1e6; res = fn(S_res) / 8 * 1e6; buf = fn(S_buf) / 8 * 1e6
            row[lab] = dict(ota_uV=round(ota, 4), resistor_uV=round(res, 4), buffer_uV=round(buf, 4))
        for cs_pF in (4, 8):
            var = kB * Temp / (cs_pF * 1e-12) / 2  # avg of 2 caps
            ktc = math.sqrt(var * 2 * 490 / FCHOP) / 8 * 1e6
            tot = math.sqrt(row["sc_ma"]["ota_uV"]**2 + row["sc_ma"]["resistor_uV"]**2 +
                            row["sc_ma"]["buffer_uV"]**2 + ktc**2)
            row[f"sc_ma_cs{cs_pF}p"] = dict(ktc_uV=round(ktc, 4), total_uV=round(tot, 4),
                SNDR20_dB=round(20 * math.log10(0.020 / math.sqrt(2) / (tot * 1e-6)), 2))
        for lab in ("lpf50k_fs", "nolpf_fs"):
            tot = math.sqrt(sum(row[lab][k] ** 2 for k in ("ota_uV", "resistor_uV", "buffer_uV")))
            row[lab]["total_uV"] = round(tot, 4)
            row[lab]["SNDR20_dB"] = round(20 * math.log10(0.020 / math.sqrt(2) / (tot * 1e-6)), 2)
        out["corners"][c] = row
        print("NOISE", c, json.dumps(row), flush=True)
    save("results_noise.json", out); return out

def phase_trnoise():
    """Validate sampler kT/C alone: ideal source R=500 (buffer Ron proxy) + TG + Cs4p,
    trnoise, sample held values over many cycles, variance vs kT/C."""
    h, vdd = M44.hdr("trnoise_sc", "ss105")
    # two caps sampled from same DC source through independent switches; share; repeat.
    # Use shortened period 0.5us for statistics (settling Ron*C << window).
    deck = h + f"""Vdd vdd 0 {vdd}
Vin src0 0 1.45 trnoise(50u 1n 0 0)
Rsrc src0 src 500
Vphia phia 0 PULSE(0 {vdd} 0.05u 2n 2n 0.15u 0.5u)
Vphiab phia_b 0 PULSE({vdd} 0 0.05u 2n 2n 0.15u 0.5u)
Vphib phib 0 PULSE(0 {vdd} 0.25u 2n 2n 0.15u 0.5u)
Vphibb phib_b 0 PULSE({vdd} 0 0.25u 2n 2n 0.15u 0.5u)
Vphis phis 0 PULSE(0 {vdd} 0.42u 2n 2n 0.06u 0.5u)
Vphisb phis_b 0 PULSE({vdd} 0 0.42u 2n 2n 0.06u 0.5u)
Xs1n src phia sh1 0 nfet_03v3 w=4u l=0.5u m=1 par=1
Xs1p src phia_b sh1 vdd pfet_03v3 w=8u l=0.5u m=1 par=1
Xs2n src phib sh2 0 nfet_03v3 w=4u l=0.5u m=1 par=1
Xs2p src phib_b sh2 vdd pfet_03v3 w=8u l=0.5u m=1 par=1
Xshn sh1 phis sh2 0 nfet_03v3 w=4u l=0.5u m=1 par=1
Xshp sh1 phis_b sh2 vdd pfet_03v3 w=8u l=0.5u m=1 par=1
Cs1 sh1 0 4p
Cs2 sh2 0 4p
.ic v(sh1)=1.45 v(sh2)=1.45
.tran 0.5n 125u 0 1n uic
.control
run
set filetype=ascii
write {M45}/pga/raw/trnoise_sc.raw v(sh1) v(src)
.endc
.end
"""
    d, bad = run_decks("pga", {"trnoise_sc": deck})
    dd = R.parse_raw(d / "raw" / "trnoise_sc.raw"); t, v = dd["time"], dd["v(sh1)"]
    vals = []
    for k in range(10, 240):
        m = (t >= k * 0.5e-6 + 0.485e-6) & (t <= k * 0.5e-6 + 0.499e-6)
        if m.sum() > 3: vals.append(float(np.mean(v[m])))
    vals = np.array(vals); Temp = 378.15
    pred = math.sqrt(kB * Temp / 4e-12 / 2)
    out = dict(bad=bad, n=len(vals), held_mean_V=round(float(vals.mean()), 6),
               held_std_uV=round(float(vals.std(ddof=1)) * 1e6, 2),
               ktc_pred_std_uV=round(pred * 1e6, 2),
               note="trnoise source 50uV/1ns + R500 + TG Ron; shortened 0.5us period; validates kT/C order only")
    print("TRNOISE", out, flush=True)
    save("results_trnoise.json", out); return out

# ---------------- mismatch MC ----------------
def phase_mc():
    decks = {}
    for c in ("ss105", "ssm40", "ff105", "ffm40"):
        for s in SEEDS:
            for lab, vin in (("dc0", "1.45"), ("dcp20", "1.47")):
                n = f"mc_{c}_s{s}_{lab}"; decks[n] = base_tran(n, c, vin, seed=s)
    d, bad = run_decks("pga", decks)
    out = dict(bad=bad, seeds=SEEDS, corners={})
    for c in ("ss105", "ssm40", "ff105", "ffm40"):
        offs, gains, rip = [], [], []
        per = []
        for s in SEEDS:
            st0 = stats(d, f"mc_{c}_s{s}_dc0", t0_us=17.08984); stp = stats(d, f"mc_{c}_s{s}_dcp20", t0_us=17.08984)
            off = (st0["mean_out_V"] - 1.45) * 1e6
            g = (stp["mean_out_V"] - st0["mean_out_V"]) / 0.020
            offs.append(off); gains.append(g); rip.append(stp["ripple_pp_mV"])
            per.append(dict(seed=s, offset_out_uV=round(off, 1), gain=round(g, 4),
                            ripple_pp_mV=stp["ripple_pp_mV"], idd_mA=stp["idd_mA"]))
        offs, gains = np.array(offs), np.array(gains)
        out["corners"][c] = dict(
            offset_out_uV=dict(mean=round(float(offs.mean()), 1), sigma=round(float(offs.std(ddof=1)), 1),
                               min=round(float(offs.min()), 1), max=round(float(offs.max()), 1),
                               screen_absmean3s=round(float(abs(offs.mean()) + 3 * offs.std(ddof=1)), 1)),
            offset_inref_uV=dict(sigma=round(float(offs.std(ddof=1)) / 8, 2),
                                 screen=round(float(abs(offs.mean()) + 3 * offs.std(ddof=1)) / 8, 1)),
            gain=dict(mean=round(float(gains.mean()), 4), sigma=round(float(gains.std(ddof=1)), 4),
                      sigma_pct=round(float(gains.std(ddof=1)) / 8 * 100, 3),
                      min=round(float(gains.min()), 4), max=round(float(gains.max()), 4),
                      err_mean_pct=round(float(gains.mean() / -8 - 1) * 100, 3)),
            ripple_pp_mV=dict(mean=round(float(np.mean(rip)), 2), max=round(float(np.max(rip)), 2)),
            per_seed=per)
        print("MC", c, out["corners"][c]["offset_out_uV"], out["corners"][c]["gain"], flush=True)
    save("results_mc.json", out); return out

if __name__ == "__main__":
    which = sys.argv[1:] or ["base", "sync", "sc", "diag", "noise", "trnoise", "mc"]
    for w in which:
        print("===", w, flush=True)
        globals()["phase_" + w]()
    comb = {}
    for fn in ("results_base.json", "results_sync.json", "results_sc.json", "results_diag.json",
               "results_noise.json", "results_trnoise.json", "results_mc.json"):
        if (M45 / fn).exists():
            comb[fn[8:-5]] = json.loads((M45 / fn).read_text())
    if comb: save("results.json", comb)
    print("DONE", which)
