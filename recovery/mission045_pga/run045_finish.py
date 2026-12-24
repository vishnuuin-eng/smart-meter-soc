"""Mission045 PGA finish (restart): clean SC held recompute from raw,
RC-LPF completion, chop-edge dynamic variants, sine dynamic (4.096kHz
20mVpk, SC held DFT), ff105 noise corner, trnoise kT/C validation
(gear+loose tol fix; source PSD calibrated S0=2*sigma^2*tau),
MC temp-drift arithmetic, LPF resistor-noise arithmetic.
Saves results_finish.json; merges results.json (extra+finish, no NaN)."""
import json, math
import numpy as np
import run045 as M
R, CORN, kB, FCHOP, T = M.R, M.CORN, M.kB, M.FCHOP, M.T
M45 = M.M45

def sc_clean():
    """Held window 2.40-2.75us mod T (share ends 2.35, next sample-A 2.791),
    periods 12..18. Old window 2.40-3.30 crossed next sample-A and the
    k=19 window ran past tran end (held_std artifact)."""
    out = {}
    pres = [f"sc4_{c}" for c in ("ss105", "ssm40", "ff105", "ffm40", "tt27", "tt105", "ttm40")]
    pres += ["sc8_ss105", "sc4cl1_ss105", "sc4small_ffm40", "scrclpf_ss105", "scrclpf_ffm40"]
    for pre in pres:
        st = {}
        for lab, _ in M.VINS:
            dd = R.parse_raw(M45 / "pga/raw" / f"{pre}_tran_{lab}.raw")
            t, v = dd["time"], dd["v(sh1)"]
            vals, pp = [], []
            for k in range(12, 19):
                m = (t >= k * T + 2.40e-6) & (t <= k * T + 2.75e-6)
                vals.append(float(np.mean(v[m]))); pp.append(float(np.max(v[m]) - np.min(v[m])) * 1000)
            st[lab] = dict(held_mean_V=round(float(np.mean(vals)), 6),
                           held_period_std_uV=round(float(np.std(vals)) * 1e6, 3),
                           held_pp_mV_max=round(max(pp), 4),
                           held_vals_V=[round(x, 6) for x in vals])
        h = {lab: dict(mean_out_V=st[lab]["held_mean_V"]) for lab, _ in M.VINS}
        out[pre] = dict(stats=st, held_gain_off=M.gain_off(h["dc0"], h["dcp20"], h["dcm20"]))
        print("SCCLEAN", pre, out[pre]["held_gain_off"],
              "pp", st["dcp20"]["held_pp_mV_max"], st["dc0"]["held_pp_mV_max"], flush=True)
    # calibration residuals from clean sc4 gains
    g = {c: out[f"sc4_{c}"]["held_gain_off"]["gain_avg"]
         for c in ("ss105", "ssm40", "ff105", "ffm40", "tt27", "tt105", "ttm40")}
    tt_t, tt_g = [-40, 27, 105], [g["ttm40"], g["tt27"], g["tt105"]]
    out["_cal"] = dict(gain_by_corner=g,
        resid_1pt_tt27_pct={c: round((g[c] / g["tt27"] - 1) * 100, 3) for c in g},
        resid_temp_table_pct={c: round((g[c] / float(np.interp(CORN[c][2], tt_t, tt_g)) - 1) * 100, 3) for c in g})
    print("SCCLEAN CAL", out["_cal"], flush=True)
    return out

def ripple_fft():
    out = {}
    for name in ("base_ss105_tran_dc0", "base_ss105_tran_dcp20",
                 "base_ffm40_tran_dc0", "base_ffm40_tran_dcp20"):
        dd = R.parse_raw(M45 / "pga/raw" / f"{name}.raw"); t, v = dd["time"], dd["v(out)"]
        tu = 15 * T + np.linspace(0, T, 8192, endpoint=False)
        vu = np.interp(tu, t, v); vu = vu - vu.mean()
        F = np.fft.rfft(vu) / len(vu) * 2
        harm = {str(n): round(float(abs(F[n * 1])) * 1000, 3) for n in range(1, 11)}
        # predicted RC-LPF (fc=1/(2pi*100k*31.8p)) ripple pp approx via harmonic sum waveform
        fc = 1 / (2 * math.pi * 100e3 * 31.8e-12)
        fr = np.fft.rfftfreq(len(vu), T / len(vu))
        H = 1 / (1 + 1j * fr / fc)
        vl = np.fft.irfft(np.fft.rfft(vu) * H, len(vu))
        out[name] = dict(ripple_pp_mV=round(float(vu.max() - vu.min()) * 1000, 3),
                         harm_mVpk=harm, lpf_fc_Hz=round(fc, 1),
                         lpf_pred_pp_mV=round(float(vl.max() - vl.min()) * 1000, 4))
        print("FFT", name, out[name], flush=True)
    return out

def decks_new():
    decks = {}
    # RC LPF completion ss105/ffm40/tt27 x dc0/+20/-20
    for c in ("ss105", "ffm40", "tt27"):
        for lab, vin in M.VINS:
            n = f"rclpf_{c}_tran_{lab}"; t = M.base_tran(n, c, vin)
            t = t.replace(".tran", "Rlpf out lpf 100k\nClpf lpf 0 31.8p\n.tran", 1)
            t = t.replace("v(mid)", "v(mid) v(lpf)")
            decks[n] = t
    # chop edge-rate dynamic variants
    for var, edge in (("edge5", "5n"), ("edge100", "100n")):
        for c in ("ss105", "ffm40"):
            for lab, vin in M.VINS:
                n = f"diag_{var}_{c}_tran_{lab}"; t = M.base_tran(n, c, vin)
                t = t.replace("1.162703u 30n 30n", f"1.162703u {edge} {edge}")
                t = t.replace("1.194703u 30n 30n", f"1.194703u {edge} {edge}")
                decks[n] = t
    # sine dynamic with SC sampler: 20mVpk 4.096kHz = 100 chop periods/cycle
    for c in ("ss105", "ffm40"):
        n = f"sine_{c}_tran"
        t = M.sc_deck(n, c, "SIN(1.45 0.02 4096)")
        t = t.replace(".tran 1n 48.82812u", ".tran 2n 366.2109u")
        decks[n] = t
    # ff105 noise corner decks
    c = "ff105"
    decks[f"pgafol_{c}_noise"] = M.M44.pga_deck(f"pgafol_{c}_noise", c, "noise", "follower")
    decks[f"pgafol_cl13_{c}_ac"] = M.M44.pga_deck(f"pgafol_cl13_{c}_ac", c, "ac", "follower").replace(
        "Cl out 0 3p", "Cl out 0 13p")
    decks[f"buffol_{c}_noise"] = M.M44._buffol(f"buffol_{c}_noise", c)
    decks[f"pgaresbuf_cmid10_{c}_ac"] = M.M44._cmid(M.M44.pga_deck(f"pgaresbuf_cmid10_{c}_ac", c, "ac", "resbuf"))
    # trnoise validation: Rsrc2k dominant, source 200uV/1ns S0=8e-17 V2/Hz
    for name, cs, noise in (("trn2_cs4", "4p", " trnoise(200u 1n 0 0)"),
                            ("trn2_cs8", "8p", " trnoise(200u 1n 0 0)"),
                            ("trn2_ctrl", "4p", "")):
        h, vdd = M.M44.hdr(name, "ss105")
        decks[name] = h + f"""Vdd vdd 0 {vdd}
Vin src0 0 1.45{noise}
Rsrc src0 src 2000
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
Cs1 sh1 0 {cs}
Cs2 sh2 0 {cs}
.ic v(sh1)=1.45 v(sh2)=1.45
.options reltol=0.003 vntol=10u abstol=10p method=gear
.tran 1n 125u 0 2n uic
.control
run
set filetype=ascii
write {M45}/pga/raw/{name}.raw v(sh1) v(src)
.endc
.end
"""
    return decks

def analyse_new(d):
    out = {}
    # rclpf
    rc = {}
    for c in ("ss105", "ffm40", "tt27"):
        st = {}
        for lab, _ in M.VINS:
            dd = R.parse_raw(d / "raw" / f"rclpf_{c}_tran_{lab}.raw"); t, v = dd["time"], dd["v(lpf)"]
            m = t >= 29.29687e-6
            st[lab] = dict(mean_V=round(float(np.mean(v[m])), 6),
                           ripple_pp_mV=round(float(np.max(v[m]) - np.min(v[m])) * 1000, 4),
                           ripple_rms_uV=round(float(np.std(v[m])) * 1e6, 2))
        h = {lab: dict(mean_out_V=st[lab]["mean_V"]) for lab, _ in M.VINS}
        rc[c] = dict(stats=st, gain_off=M.gain_off(h["dc0"], h["dcp20"], h["dcm20"]))
        print("RCLPF", c, rc[c]["gain_off"], st["dcp20"]["ripple_pp_mV"], st["dc0"]["ripple_pp_mV"], flush=True)
    out["rclpf"] = rc
    # edge variants
    ev = {}
    for var in ("edge5", "edge100"):
        for c in ("ss105", "ffm40"):
            st = {lab: M.stats(d, f"diag_{var}_{c}_tran_{lab}") for lab, _ in M.VINS}
            ev[f"{var}_{c}"] = dict(stats=st, **M.gain_off(st["dc0"], st["dcp20"], st["dcm20"]))
            print("EDGE", var, c, ev[f"{var}_{c}"]["gain_avg"], ev[f"{var}_{c}"]["gain_err_pct"],
                  ev[f"{var}_{c}"]["offset_out_uV"], st["dcp20"]["ripple_pp_mV"], flush=True)
    out["edge"] = ev
    # sine
    sn = {}
    for c in ("ss105", "ffm40"):
        dd = R.parse_raw(d / "raw" / f"sine_{c}_tran.raw"); t = dd["time"]
        held = np.array([np.interp(k * T + 2.55e-6, t, dd["v(sh1)"]) for k in range(50, 150)])
        pmean = np.array([np.mean(dd["v(out)"][(t >= k * T) & (t < (k + 1) * T)]) for k in range(50, 150)])
        row = {}
        for lab, seq in (("held", held), ("period_mean", pmean)):
            F = np.fft.rfft(seq - seq.mean()) / len(seq) * 2
            fund = abs(F[1]); harm = np.abs(F[2:11])
            resid = seq - seq.mean() - np.fft.irfft(
                np.concatenate([[0], np.fft.rfft(seq - seq.mean())[1:11],
                                np.zeros(len(seq) // 2 - 10, dtype=complex)]), len(seq))
            row[lab] = dict(mean_V=round(float(seq.mean()), 6),
                            fund_mVpk=round(float(fund) * 1000, 3),
                            gain=round(float(fund) / 0.020, 4),
                            phase_deg=round(float(np.angle(F[1], deg=True)), 2),
                            harm_mVpk=[round(float(x) * 1000, 4) for x in harm],
                            thd_pct=round(float(np.sqrt(np.sum(harm**2)) / fund * 100), 4),
                            resid_rms_uV=round(float(np.std(resid)) * 1e6, 2))
        sn[c] = row
        print("SINE", c, json.dumps(row), flush=True)
    out["sine4096_20mVpk"] = sn
    # trnoise
    tr = {}
    S0 = 2 * (200e-6) ** 2 * 1e-9
    for name, cs_pF in (("trn2_cs4", 4), ("trn2_cs8", 8), ("trn2_ctrl", 4)):
        dd = R.parse_raw(d / "raw" / f"{name}.raw"); t, v = dd["time"], dd["v(sh1)"]
        vals = []
        for k in range(10, 240):
            m = (t >= k * 0.5e-6 + 0.485e-6) & (t <= k * 0.5e-6 + 0.499e-6)
            if m.sum() > 3: vals.append(float(np.mean(v[m])))
        vals = np.array(vals)
        # expected: per-cap var S0/(4*(Rsrc+Ron)*C), avg of 2 independent caps /2.
        # Ron unknown: bracket Ron=0..600 ohm.
        exp = {f"Ron{ron}": round(math.sqrt(S0 / (4 * (2000 + ron) * cs_pF * 1e-12) / 2) * 1e6, 2)
               for ron in (0, 300, 600)}
        lag1 = float(np.corrcoef(vals[:-1], vals[1:])[0, 1]) if vals.std() > 0 else 0.0
        tr[name] = dict(n=len(vals), held_mean_V=round(float(vals.mean()), 6),
                        held_std_uV=round(float(vals.std(ddof=1)) * 1e6, 2),
                        lag1=round(lag1, 3), expected_std_uV=exp,
                        ktc_ideal_std_uV=round(math.sqrt(kB * 378.15 / (cs_pF * 1e-12) / 2) * 1e6, 2))
        print("TRN2", name, tr[name], flush=True)
    tr["_note"] = ("source PSD S0=2*sigma^2*tau=8e-17 V2/Hz (calibrated on source-only deck, "
                   "S0~5e-18 for 50u/1n); expected bracket over TG Ron 0-600 ohm; "
                   "ctrl=no-noise numerical floor at same tolerances")
    out["trnoise"] = tr
    return out

def noise_ff105(d):
    """Same estimator as run045.phase_noise, ff105 corner only."""
    c = "ff105"; Temp = CORN[c][2] + 273.15
    f = np.unique(np.concatenate([np.linspace(1, 1000, 2000), np.logspace(3, 7.7, 30000)]))
    fb = np.linspace(10, 500, 491)
    def beta_res(fq):
        Zf = 16000 / (1 + 1j * 2 * math.pi * fq * 16000 * 47e-12); return 2000 / (2000 + Zf)
    dn = R.parse_raw(d / "raw" / f"pgafol_{c}_noise.raw"); fx = dn["frequency"].real
    psd = np.abs(dn["inoise_spectrum"]) ** 2
    da = R.parse_raw(d / "raw" / f"pgafol_cl13_{c}_ac.raw"); fa = da["frequency"].real
    H = da["v(out)"] / da["v(inp)"]; A = H / (1 - H)
    Sch = np.zeros_like(f)
    for nn in range(1, 40, 2):
        w = 4 / (math.pi ** 2 * nn * nn)
        Sch += w * M.M44.ill(fx, psd, np.abs(f - nn * FCHOP)) + w * M.M44.ill(fx, psd, f + nn * FCHOP)
    Ac = np.interp(np.log(f), np.log(fa), A.real) + 1j * np.interp(np.log(f), np.log(fa), A.imag)
    S_ota = Sch * np.abs(Ac / (1 + beta_res(f) * Ac)) ** 2
    Hnorm2 = 1.0 / (1.0 + (f / (1 / (2 * math.pi * 16000 * 47e-12))) ** 2)
    S_res = (4 * kB * Temp * 2000 * 64 + 4 * kB * Temp * 16000) * Hnorm2
    dn2 = R.parse_raw(d / "raw" / f"buffol_{c}_noise.raw"); fx2 = dn2["frequency"].real
    psd_b = np.abs(dn2["onoise_spectrum"]) ** 2; S_buf = np.zeros_like(f)
    for nn in range(1, 40, 2):
        w = 4 / (math.pi ** 2 * nn * nn)
        S_buf += w * M.M44.ill(fx2, psd_b, np.abs(f - nn * FCHOP)) + w * M.M44.ill(fx2, psd_b, f + nn * FCHOP)
    S_buf = S_buf / (1 + (f / 170e3) ** 2)
    def alias_sc(S):
        Ss = np.zeros_like(fb)
        for k in range(160):
            for fk in ([fb] if k == 0 else [fb + k * FCHOP, np.abs(k * FCHOP - fb)]):
                Ss += M.M44.ill(f, S, np.maximum(fk, 1.0)) * np.cos(math.pi * fk / (2 * FCHOP)) ** 2
        return float(math.sqrt(np.trapz(Ss, fb)))
    row = {}
    for lab, fn in (("sc_ma", alias_sc), ("lpf50k_fs", lambda S: M.M44.alias_integral(S, f, 50e3)),
                    ("nolpf_fs", lambda S: M.M44.alias_integral(S, f, None))):
        row[lab] = dict(ota_uV=round(fn(S_ota) / 8 * 1e6, 4), resistor_uV=round(fn(S_res) / 8 * 1e6, 4),
                        buffer_uV=round(fn(S_buf) / 8 * 1e6, 4))
    for cs_pF in (4, 8):
        ktc = math.sqrt(kB * Temp / (cs_pF * 1e-12) / 2 * 2 * 490 / FCHOP) / 8 * 1e6
        tot = math.sqrt(row["sc_ma"]["ota_uV"]**2 + row["sc_ma"]["resistor_uV"]**2 +
                        row["sc_ma"]["buffer_uV"]**2 + ktc**2)
        row[f"sc_ma_cs{cs_pF}p"] = dict(ktc_uV=round(ktc, 4), total_uV=round(tot, 4),
            SNDR20_dB=round(20 * math.log10(0.020 / math.sqrt(2) / (tot * 1e-6)), 2))
    for lab in ("lpf50k_fs", "nolpf_fs"):
        tot = math.sqrt(sum(row[lab][k] ** 2 for k in ("ota_uV", "resistor_uV", "buffer_uV")))
        row[lab]["total_uV"] = round(tot, 4)
        row[lab]["SNDR20_dB"] = round(20 * math.log10(0.020 / math.sqrt(2) / (tot * 1e-6)), 2)
    print("NOISE ff105", json.dumps(row), flush=True)
    return row

def arithmetic():
    out = {}
    # MC temp drift, same seeds
    mc = json.loads((M45 / "results_mc.json").read_text())["corners"]
    drift = {}
    for fam, hot, cold in (("ss", "ss105", "ssm40"), ("ff", "ff105", "ffm40")):
        oh = np.array([p["offset_out_uV"] for p in mc[hot]["per_seed"]])
        oc = np.array([p["offset_out_uV"] for p in mc[cold]["per_seed"]])
        gh = np.array([p["gain"] for p in mc[hot]["per_seed"]])
        gc = np.array([p["gain"] for p in mc[cold]["per_seed"]])
        drift[fam] = dict(offset_delta_hot_minus_cold_uV=dict(
                              mean=round(float((oh - oc).mean()), 1),
                              sigma=round(float((oh - oc).std(ddof=1)), 1),
                              max_abs=round(float(np.max(np.abs(oh - oc))), 1)),
                          offset_corr_hot_cold=round(float(np.corrcoef(oh, oc)[0, 1]), 3),
                          gain_delta=dict(mean=round(float((gh - gc).mean()), 4),
                                          sigma=round(float((gh - gc).std(ddof=1)), 4)))
    out["mc_drift"] = drift
    # LPF resistor noise: R100k/C31.8p, sampled Fs819.2k, in-band 10-500.
    # Alias PSD at fb: 4kTR * sum_k 1/(1+((fb+kFs)/fc)^2) (+images) ~ 4kTR*1.007
    lpf = {}
    for c, tempC in (("ss105", 105), ("tt27", 27), ("ffm40", -40)):
        Temp = tempC + 273.15; fc = 1 / (2 * math.pi * 100e3 * 31.8e-12)
        fb = np.linspace(10, 500, 491); Ss = np.zeros_like(fb)
        for k in range(80):
            for fk in ([fb] if k == 0 else [fb + k * 819200.0, np.abs(k * 819200.0 - fb)]):
                Ss += 4 * kB * Temp * 100e3 / (1 + (fk / fc) ** 2)
        rms_out = float(math.sqrt(np.trapz(Ss, fb)))
        lpf[c] = dict(rms_out_uV=round(rms_out * 1e6, 3), inref_uV=round(rms_out / 8 * 1e6, 4))
    out["lpf_resistor_noise"] = lpf
    # totals with LPF resistor noise added to noise-estimate lpf50k totals
    nz = json.loads((M45 / "results_noise.json").read_text())["corners"]
    tot = {}
    for c in nz:
        if c in lpf:
            t = math.sqrt(nz[c]["lpf50k_fs"]["total_uV"]**2 + lpf[c]["inref_uV"]**2)
            tot[c] = dict(total_with_lpfR_uV=round(t, 4),
                          SNDR20_dB=round(20 * math.log10(0.020 / math.sqrt(2) / (t * 1e-6)), 2))
    out["lpf_totals_with_Rnoise"] = tot
    print("ARITH", json.dumps(out), flush=True)
    return out

if __name__ == "__main__":
    res = {}
    res["sc_clean"] = sc_clean()
    res["ripple_fft"] = ripple_fft()
    d, bad = M.run_decks("pga", decks_new())
    res["bad"] = bad
    res.update(analyse_new(d))
    res["noise_ff105"] = noise_ff105(d)
    res["arithmetic"] = arithmetic()
    (M45 / "results_finish.json").write_text(json.dumps(res, indent=1, allow_nan=False))
    print("saved results_finish.json bad=", bad, flush=True)
    # merged results.json: base/sync/sc/diag/noise/mc/extra/finish; drop NaN trnoise
    comb = {}
    for fn in ("results_base.json", "results_sync.json", "results_sc.json", "results_diag.json",
               "results_noise.json", "results_mc.json", "results_extra.json", "results_finish.json"):
        comb[fn[8:-5]] = json.loads((M45 / fn).read_text())
    comb["noise"]["corners"]["ff105"] = res["noise_ff105"]
    (M45 / "results.json").write_text(json.dumps(comb, indent=1, allow_nan=False))
    print("saved results.json (merged, allow_nan=False ok)")
