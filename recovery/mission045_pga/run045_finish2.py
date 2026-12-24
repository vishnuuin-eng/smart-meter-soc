"""Mission045 PGA finish2: noise-estimator correction (buffer noise NOT
shaped by 170k PGA pole; 044 method), SC sampler with series-R aperture
(Rser12.5k, tau~50ns) + LPF fc20k variants, aperture-noise arithmetic.
Saves results_finish2.json and re-merges results.json."""
import json, math
import numpy as np
import run045 as M
R, CORN, kB, FCHOP, T = M.R, M.CORN, M.kB, M.FCHOP, M.T
M45 = M.M45

def noise_corr(corners=("ss105", "ssm40", "ff105", "ffm40", "tt27")):
    f = np.unique(np.concatenate([np.linspace(1, 1000, 2000), np.logspace(3, 7.7, 30000)]))
    fb = np.linspace(10, 500, 491)
    def beta_res(fq):
        Zf = 16000 / (1 + 1j * 2 * math.pi * fq * 16000 * 47e-12); return 2000 / (2000 + Zf)
    out = {}
    for c in corners:
        Temp = CORN[c][2] + 273.15
        dn = R.parse_raw(M45 / f"pga/raw/pgafol_{c}_noise.raw"); fx = dn["frequency"].real
        psd = np.abs(dn["inoise_spectrum"]) ** 2
        da = R.parse_raw(M45 / f"pga/raw/pgafol_cl13_{c}_ac.raw"); fa = da["frequency"].real
        H = da["v(out)"] / da["v(inp)"]; A = H / (1 - H)
        Sch = np.zeros_like(f)
        for nn in range(1, 40, 2):
            w = 4 / (math.pi ** 2 * nn * nn)
            Sch += w * M.M44.ill(fx, psd, np.abs(f - nn * FCHOP)) + w * M.M44.ill(fx, psd, f + nn * FCHOP)
        Ac = np.interp(np.log(f), np.log(fa), A.real) + 1j * np.interp(np.log(f), np.log(fa), A.imag)
        S_ota = Sch * np.abs(Ac / (1 + beta_res(f) * Ac)) ** 2
        Hnorm2 = 1.0 / (1.0 + (f / (1 / (2 * math.pi * 16000 * 47e-12))) ** 2)
        S_res = (4 * kB * Temp * 2000 * 64 + 4 * kB * Temp * 16000) * Hnorm2
        dn2 = R.parse_raw(M45 / f"pga/raw/buffol_{c}_noise.raw"); fx2 = dn2["frequency"].real
        psd_b = np.abs(dn2["onoise_spectrum"]) ** 2; S_buf = np.zeros_like(f)
        for nn in range(1, 40, 2):
            w = 4 / (math.pi ** 2 * nn * nn)
            S_buf += w * M.M44.ill(fx2, psd_b, np.abs(f - nn * FCHOP)) + w * M.M44.ill(fx2, psd_b, f + nn * FCHOP)
        # NOTE: no 170k pole on S_buf (buffer is after Cmid pole; 044 method)
        def alias_sc(S, tau=None):
            Ss = np.zeros_like(fb)
            for k in range(160):
                for fk in ([fb] if k == 0 else [fb + k * FCHOP, np.abs(k * FCHOP - fb)]):
                    tr = np.cos(math.pi * fk / (2 * FCHOP)) ** 2
                    if tau: tr = tr / (1 + (2 * math.pi * fk * tau) ** 2)
                    Ss += M.M44.ill(f, S, np.maximum(fk, 1.0)) * tr
            return float(math.sqrt(np.trapz(Ss, fb)))
        row = {}
        for lab, fn in (("sc_ma_instant", lambda S: alias_sc(S)),
                        ("sc_ma_tau50ns", lambda S: alias_sc(S, 50e-9)),
                        ("sc_ma_tau100ns", lambda S: alias_sc(S, 100e-9)),
                        ("lpf50k_fs", lambda S: M.M44.alias_integral(S, f, 50e3)),
                        ("lpf20k_fs", lambda S: M.M44.alias_integral(S, f, 20e3)),
                        ("nolpf_fs", lambda S: M.M44.alias_integral(S, f, None))):
            ota, res, buf = [fn(S) / 8 * 1e6 for S in (S_ota, S_res, S_buf)]
            row[lab] = dict(ota_uV=round(ota, 4), resistor_uV=round(res, 4), buffer_uV=round(buf, 4))
        for lab in ("sc_ma_instant", "sc_ma_tau50ns", "sc_ma_tau100ns"):
            for cs in (4, 8):
                ktc = math.sqrt(kB * Temp / (cs * 1e-12) / 2 * 2 * 490 / FCHOP) / 8 * 1e6
                tot = math.sqrt(sum(row[lab][k] ** 2 for k in ("ota_uV", "resistor_uV", "buffer_uV")) + ktc ** 2)
                row[f"{lab}_cs{cs}p"] = dict(ktc_uV=round(ktc, 4), total_uV=round(tot, 4),
                    SNDR20_dB=round(20 * math.log10(0.02 / math.sqrt(2) / (tot * 1e-6)), 2))
        for lab in ("lpf50k_fs", "lpf20k_fs", "nolpf_fs"):
            tot = math.sqrt(sum(row[lab][k] ** 2 for k in ("ota_uV", "resistor_uV", "buffer_uV")))
            row[lab].update(total_uV=round(tot, 4),
                            SNDR20_dB=round(20 * math.log10(0.02 / math.sqrt(2) / (tot * 1e-6)), 2))
        out[c] = row
        print("NOISECORR", c, json.dumps({k: (v.get("total_uV"), v.get("SNDR20_dB"), v.get("buffer_uV"))
                                          for k, v in row.items()}), flush=True)
    return out

def decks2():
    decks = {}
    # SC sampler with series R in each sample branch (aperture tau=(12.5k+Ron)*4p~52ns)
    for c in ("ss105", "ffm40"):
        for lab, vin in M.VINS:
            n = f"scR_{c}_tran_{lab}"; t = M.sc_deck(n, c, vin)
            t = t.replace("Xs1n out phia sh1", "Xs1n s1in phia sh1").replace(
                          "Xs1p out phia_b sh1", "Xs1p s1in phia_b sh1").replace(
                          "Xs2n out phib sh2", "Xs2n s2in phib sh2").replace(
                          "Xs2p out phib_b sh2", "Xs2p s2in phib_b sh2")
            t = t.replace(".tran", "Rs1 out s1in 12.5k\nRs2 out s2in 12.5k\n.tran", 1)
            decks[n] = t
    # LPF fc~20k: R100k C79.6p
    for c in ("ss105", "ffm40"):
        for lab, vin in M.VINS:
            n = f"lpf20_{c}_tran_{lab}"; t = M.base_tran(n, c, vin)
            t = t.replace(".tran", "Rlpf out lpf 100k\nClpf lpf 0 79.6p\n.tran", 1)
            t = t.replace("v(mid)", "v(mid) v(lpf)")
            decks[n] = t
    return decks

def analyse2(d):
    out = {}
    for pre in ("scR_ss105", "scR_ffm40"):
        st = {}
        for lab, _ in M.VINS:
            dd = R.parse_raw(d / "raw" / f"{pre}_tran_{lab}.raw"); t, v = dd["time"], dd["v(sh1)"]
            vals, pp = [], []
            for k in range(12, 19):
                m = (t >= k * T + 2.40e-6) & (t <= k * T + 2.75e-6)
                vals.append(float(np.mean(v[m]))); pp.append(float(np.max(v[m]) - np.min(v[m])) * 1000)
            st[lab] = dict(held_mean_V=round(float(np.mean(vals)), 6),
                           held_pp_mV_max=round(max(pp), 4))
        h = {lab: dict(mean_out_V=st[lab]["held_mean_V"]) for lab, _ in M.VINS}
        out[pre] = dict(stats=st, held_gain_off=M.gain_off(h["dc0"], h["dcp20"], h["dcm20"]))
        print(pre, out[pre]["held_gain_off"], st["dcp20"]["held_pp_mV_max"], flush=True)
    for c in ("ss105", "ffm40"):
        st = {}
        for lab, _ in M.VINS:
            dd = R.parse_raw(d / "raw" / f"lpf20_{c}_tran_{lab}.raw"); t, v = dd["time"], dd["v(lpf)"]
            m = t >= 29.29687e-6
            st[lab] = dict(mean_V=round(float(np.mean(v[m])), 6),
                           ripple_pp_mV=round(float(np.max(v[m]) - np.min(v[m])) * 1000, 4))
        h = {lab: dict(mean_out_V=st[lab]["mean_V"]) for lab, _ in M.VINS}
        out[f"lpf20_{c}"] = dict(stats=st, gain_off=M.gain_off(h["dc0"], h["dcp20"], h["dcm20"]))
        print(f"lpf20_{c}", out[f"lpf20_{c}"]["gain_off"], st["dcp20"]["ripple_pp_mV"],
              st["dc0"]["ripple_pp_mV"], flush=True)
    return out

if __name__ == "__main__":
    res = {"noise_corr": noise_corr()}
    d, bad = M.run_decks("pga", decks2())
    res["bad"] = bad
    res.update(analyse2(d))
    (M45 / "results_finish2.json").write_text(json.dumps(res, indent=1, allow_nan=False))
    print("saved results_finish2.json bad=", bad, flush=True)
    comb = {}
    for fn in ("results_base.json", "results_sync.json", "results_sc.json", "results_diag.json",
               "results_noise.json", "results_mc.json", "results_extra.json", "results_finish.json"):
        comb[fn[8:-5]] = json.loads((M45 / fn).read_text())
    fin = json.loads((M45 / "results_finish.json").read_text())
    comb["noise"]["corners"]["ff105"] = fin["noise_ff105"]
    comb["extra"]["trnoise"] = {"superseded_by": "finish.trnoise (trn2_*)"}
    comb["finish2"] = res
    (M45 / "results.json").write_text(json.dumps(comb, indent=1, allow_nan=False))
    print("re-merged results.json")
