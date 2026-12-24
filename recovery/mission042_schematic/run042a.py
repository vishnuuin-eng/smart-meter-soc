"""Mission042-A schematic closure I_merge_GH (Mission041 pick).
Imports mission041 run041.py (which imports mission040 run040.py, monkeypatched
ota_sub/bias_and_trim for candidate params) but points R.M at mission042 dir;
040/041 dirs not modified. Same integrated deck/fixtures as 040/041.
Tasks: 1) trim MC PVT ff105/ffm40 + ss105/ssm40 seeds101-111, calibration
frozen as 040/041 nominal method: nominal LSB/span re-measured here (must
reproduce 041), code per seed selected from code0 D at family HOT corner
(ff105->ff codes with LSB_ff/target_ff=-span_ff/2; ss105->ss codes with
LSB_ss/target_ss=-span_ss/2), same code applied hot+cold of that family.
Gate |mean|+3sd<=500uV and max|D|<=500uV. Untrimmed retained.
2) ss settle-to-2.05V diagnosis: OP margins vs CM + slew 2.05 vs in-range 1.85.
3) SC-pin noise decomposition from rerun noise/AC decks (041 raw deleted;
041 results.json values cross-checked). Computed folding, NOT tran-noise,
kT/C excluded, fnoicor=1.
4) CMRR-DC vs CM local slopes ss/tt/ff.
No spec weakening. No zip/push (parent)."""
import pathlib, json, math, shutil, sys, statistics
import numpy as np

B = pathlib.Path.home() / "workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
M42 = B / "mission042_schematic"
sys.path.insert(0, str(B / "mission041_schematic"))
import run041 as M41
R = M41.R  # run040 module, monkeypatched by run041

# I_merge_GH params
p = dict(M41.BASE); p.update(M41.CANDS["I_merge_GH"])
R.PARAMS.clear(); R.PARAMS.update(p)
for sub in ("decks", "logs", "raw"):
    (M42 / sub).mkdir(parents=True, exist_ok=True)
R.M = M42
SEEDS = list(range(101, 112))
DECKS_RUN = []

def run(names, label):
    DECKS_RUN.extend(names)
    return R.run_all(names, label)

def op_margins(name):
    v = R.log_vals(name)
    marg = {d: round((abs(v[f"@m.xota.{d}.m0[vds]"]) - abs(v[f"@m.xota.{d}.m0[vgs]"] - v[f"@m.xota.{d}.m0[vth]"])) * 1000, 1)
            for d in R.DEVICES}
    return dict(idd_mA=round(-v["i(vdd)"]*1000, 4), vout=round(v["v(out)"], 4),
                vos_uV=round((v["v(inp)"]-v["v(out)"])*1e6, 1),
                margins_mV=marg, min_core_mV=min(marg.values()),
                min_dev=min(marg, key=marg.get), tail_margin_mV=marg["xmtail"],
                in_margin_mV=min(marg["xmp1"], marg["xmp2"]),
                nt_V=round(v["v(xota.nt)"], 4), g1_V=round(v["v(xota.g1)"], 4))

def phase_op():
    names = [R.op_deck(c) for c in ("tt27", "ss105", "ssm40", "ff105", "ffm40")]
    bad = run(names, "op canonical")
    return bad, {c: op_margins(f"op_{c}") for c in ("tt27", "ss105", "ssm40", "ff105", "ffm40")}

def phase_dnom():
    names = [R.d_deck(f"d_nom_code0_{c}", c, 0, gen_ic=R.gen_ic(c))
             for c in ("ff105", "ffm40", "ss105", "ssm40", "tt27")]
    names.append(R.d_deck("d_nom_codep8_ff105", "ff105", 8, gen_ic=R.gen_ic("ff105")))
    names.append(R.d_deck("d_nom_codem8_ss105", "ss105", -8, gen_ic=R.gen_ic("ss105")))
    bad = run(names, "dnom")
    dn = {n: R.D_of(n) for n in names}
    lsb_ff = (dn["d_nom_codep8_ff105"]["D_uv"] - dn["d_nom_code0_ff105"]["D_uv"]) / 8
    lsb_ss = (dn["d_nom_codem8_ss105"]["D_uv"] - dn["d_nom_code0_ss105"]["D_uv"]) / -8
    span_ff = dn["d_nom_code0_ffm40"]["D_uv"] - dn["d_nom_code0_ff105"]["D_uv"]
    span_ss = dn["d_nom_code0_ssm40"]["D_uv"] - dn["d_nom_code0_ss105"]["D_uv"]
    cal = dict(lsb_ff105_uv=round(lsb_ff, 2), lsb_ss105_uv=round(lsb_ss, 2),
               span_ff_uv=round(span_ff, 1), span_ss_uv=round(span_ss, 1),
               target_ff_uv=round(-span_ff/2, 1), target_ss_uv=round(-span_ss/2, 1),
               method="code=clip(round((target_fam-D_code0_hot_fam)/LSB_fam),-31,31), target=-span_nom_fam/2; ff fam calibrated ff105, ss fam calibrated ss105 (040/041 frozen)")
    codes = {"ff": max(-31, min(31, round((-span_ff/2 - dn["d_nom_code0_ff105"]["D_uv"])/lsb_ff))),
             "ss": max(-31, min(31, round((-span_ss/2 - dn["d_nom_code0_ss105"]["D_uv"])/lsb_ss)))}
    names2 = [R.d_deck(f"d_nom_trim_{c}", c, codes[c[:2]], gen_ic=R.gen_ic(c))
              for c in ("ff105", "ffm40", "ss105", "ssm40")]
    bad += run(names2, "dnom trim")
    return bad, dict(code0=dn, trim_cal=cal, nominal_codes=codes,
                     trim={n: R.D_of(n) for n in names2})

def phase_dmc_family(fam, hot, cold, lsb, target):
    names = [R.d_deck(f"d{fam}_code0_s{s}_{hot}", hot, 0, seed=s, gen_ic=R.gen_ic(hot)) for s in SEEDS]
    bad = run(names, f"dmc {fam} code0")
    d0 = {s: R.D_of(f"d{fam}_code0_s{s}_{hot}") for s in SEEDS}
    codes = {s: max(-31, min(31, round((target - d0[s]["D_uv"])/lsb))) for s in SEEDS}
    names2 = [R.d_deck(f"d{fam}_trim_s{s}_{c}", c, codes[s], seed=s, gen_ic=R.gen_ic(c))
              for s in SEEDS for c in (hot, cold)]
    bad += run(names2, f"dmc {fam} trim")
    dt = {(s, c): R.D_of(f"d{fam}_trim_s{s}_{c}") for s in SEEDS for c in (hot, cold)}
    st = {f"code0_{hot}": R.stats([d0[s]["D_uv"] for s in SEEDS]),
          f"trim_{hot}": R.stats([dt[s, hot]["D_uv"] for s in SEEDS]),
          f"trim_{cold}": R.stats([dt[s, cold]["D_uv"] for s in SEEDS])}
    per = [dict(seed=s, code=codes[s], code0_hot=d0[s]["D_uv"],
                trim_hot=dt[s, hot]["D_uv"], trim_cold=dt[s, cold]["D_uv"],
                span_uv=round(dt[s, cold]["D_uv"]-dt[s, hot]["D_uv"], 1),
                nd_max_hot=max(dt[s, hot]["nd1a_max_V"], dt[s, hot]["nd2a_max_V"]),
                nd_max_cold=max(dt[s, cold]["nd1a_max_V"], dt[s, cold]["nd2a_max_V"]),
                nd_min_hot=min(dt[s, hot]["nd1a_min_V"], dt[s, hot]["nd2a_min_V"]),
                nd_min_cold=min(dt[s, cold]["nd1a_min_V"], dt[s, cold]["nd2a_min_V"]))
           for s in SEEDS]
    return bad, dict(family=fam, hot=hot, cold=cold, lsb_uv=lsb, target_uv=target,
                     codes={str(k): v for k, v in codes.items()},
                     code_range=[min(codes.values()), max(codes.values())],
                     untrimmed_offset_sigma_uv=st[f"code0_{hot}"]["sd"],
                     stats=st, per_seed=per)

def phase_settle():
    # OP vs CM ss105 (+ssm40 at 2.05)
    names = []
    for corner, cms in (("ss105", (1.25, 1.65, 1.8, 1.95, 2.05, 2.1)), ("ssm40", (2.05,))):
        for cmv in cms:
            R.PARAMS["cm"] = cmv
            n = R.op_deck(corner)
            shutil.copy(M42/"decks"/f"{n}.spice", M42/"decks"/f"cmop_{corner}_{cmv}.spice")
            names.append(f"cmop_{corner}_{cmv}")
    R.PARAMS["cm"] = 1.65
    R.op_deck("ss105"); R.op_deck("ssm40")  # restore canonical deck text (not run)
    bad = run(names, "cmop")
    cmop = {}
    for corner, cms in (("ss105", (1.25, 1.65, 1.8, 1.95, 2.05, 2.1)), ("ssm40", (2.05,))):
        cmop[corner] = {str(cmv): op_margins(f"cmop_{corner}_{cmv}") for cmv in cms}
    # slew ss105 to 2.05 (canonical) and in-range to 1.85
    n = R.slew_deck("ss105")
    bad += run([n], "slew ss105 2.05")
    slew205 = M41.slew_parse("ss105", target=2.05, step=0.8)
    # plateau detail from raw
    d = R.parse_raw(M42/"raw"/"slew_ss105.raw"); t, v = d["time"], d["v(out)"]
    plateau = {f"err_{x}us_mV": round(float(np.interp(1.002e-6+x*1e-6, t, v)-2.05)*1000, 3)
               for x in (0.25, 0.5, 1.0, 1.5, 2.0, 2.8)}
    # in-range step deck: copy with 2.05->1.85
    txt = (M42/"decks"/"slew_ss105.spice").read_text().replace("2.05", "1.85").replace("raw/slew_ss105.raw", "raw/slew_ss105_185.raw")
    (M42/"decks"/"slew_ss105_185.spice").write_text(txt)
    bad += run(["slew_ss105_185"], "slew ss105 1.85")
    # slew_parse reads slew_{corner}.raw; parse manually for 185
    d2 = R.parse_raw(M42/"raw"/"slew_ss105_185.raw"); t2, v2 = d2["time"], d2["v(out)"]
    def settle(t, v, t0, target, tol, t1):
        m = (t >= t0) & (t < t1); bt = t[m][np.abs(v[m]-target) > tol]
        return round(float((bt.max()-t0)*1e9), 1) if len(bt) else 0.0
    slew185 = dict(settle_up_1pct_ns=settle(t2, v2, 1.002e-6, 1.85, 0.006, 1.002e-6+2.9e-6),
                   settle_up_01pct_ns=settle(t2, v2, 1.002e-6, 1.85, 0.0006, 1.002e-6+2.9e-6),
                   err_at_1us_mV=round(float(np.interp(2.002e-6, t2, v2)-1.85)*1000, 3),
                   err_at_2us_mV=round(float(np.interp(3.002e-6, t2, v2)-1.85)*1000, 3))
    return bad, dict(cm_op=cmop, slew_ss105_to_2p05=slew205, plateau_2p05=plateau,
                     slew_ss105_to_1p85=slew185,
                     static_vos_at_2p05_ss105_uV=cmop["ss105"]["2.05"]["vos_uV"])

def phase_noise():
    names = [R.ac_deck(c, "ac") for c in ("tt27", "ss105", "ff105")]
    names += [R.ac_deck(c, "noise") for c in ("tt27", "ss105", "ff105")]
    bad = run(names, "ac+noise")
    res = {}
    R.phase_noise(res)  # uses R.M raw
    fold = res["noise_fold_estimate"]
    # decomposition extras per corner from same PSD/A(f)
    FCHOP = 1/2.441406e-6; FS = 819200.0; BETA = 0.5
    def interp_ll(fx, y, f):
        return np.exp(np.interp(np.log(np.maximum(f, fx[0])), np.log(fx), np.log(np.maximum(y, 1e-30))))
    decomp = {}
    for c in ("ss105", "tt27", "ff105"):
        dn = R.parse_raw(M42/"raw"/f"noise_{c}.raw")
        fx = dn["frequency"].real; psd = np.abs(dn["inoise_spectrum"])**2
        da = R.parse_raw(M42/"raw"/f"ac_{c}.raw")
        fa = da["frequency"].real; H = da["v(out)"]/da["v(inp)"]; A = H/(1-H)
        f = np.unique(np.concatenate([np.linspace(1, 1000, 2000), np.logspace(3, math.log10(60e6), 20000)]))
        Sch = np.zeros_like(f)
        for n in range(1, 40, 2):
            w = 4/(math.pi**2*n*n)
            Sch += w*interp_ll(fx, psd, np.abs(f-n*FCHOP)) + w*interp_ll(fx, psd, f+n*FCHOP)
        Ar = np.interp(np.log(f), np.log(fa), A.real); Ai = np.interp(np.log(f), np.log(fa), A.imag)
        Ac = Ar+1j*Ai; Hc = Ac/(1+BETA*Ac); H2 = np.abs(Hc)**2; H0 = abs(Hc[0])
        # thermal-only: flat PSD = Sth ; flicker-only: Sch - thermal-chopped(=Sth, chop of flat = flat)
        Sth = (fold[c]["Sth_nVrtHz"]*1e-9)**2
        def sampled(S, aperture=False):
            Scont = S*H2; fb = np.linspace(10, 500, 491); Ss = np.zeros_like(fb)
            for k in range(80):
                fk = fb+k*FS; hap = np.abs(np.sinc(fk*534e-9))**2 if aperture else 1.0
                Ss += interp_ll(f, Scont, np.maximum(fk, 1.0))*hap
                if k > 0:
                    fk2 = np.abs(fb-k*FS); hap2 = np.abs(np.sinc(fk2*534e-9))**2 if aperture else 1.0
                    Ss += interp_ll(f, Scont, np.maximum(fk2, 1.0))*hap2
            return float(math.sqrt(np.trapz(Ss, fb))/H0*1e6)
        tot = fold[c]["chopped_sampled_instant_10_500_uV_OTAref"]
        cont = fold[c]["chopped_cont_10_500_uV_OTAref"]
        ap = fold[c]["chopped_sampled_aperture534ns_10_500_uV_OTAref"]
        th = sampled(np.full_like(f, Sth))
        fl = math.sqrt(max(tot**2-th**2, 0))
        decomp[c] = dict(
            sampled_instant_uV=tot, cont_10_500_uV=cont, aperture534ns_uV=ap,
            alias_excess_uV=round(math.sqrt(max(tot**2-cont**2, 0)), 4),
            alias_var_fraction=round(1-(cont/tot)**2, 4),
            thermal_only_sampled_uV=round(th, 4), flicker_residual_sampled_uV=round(fl, 4),
            thermal_var_fraction=round((th/tot)**2, 4),
            psd_fchop_nV=fold[c]["psd_fchop_nV"], Sth_nV=fold[c]["Sth_nVrtHz"],
            inband_sampled_PSD_nVrtHz=round(tot/math.sqrt(490)*1000, 1),
            scpin_sampled_uV=fold[c]["chopped_sampled_instant_10_500_uV_SCpinref"],
            req_OTAref_201mV_uV=round(0.201/math.sqrt(2)/10**(85/20)*1e6, 3),
            req_OTA_noise_for_SCpin_201mV_uV=round(0.201/math.sqrt(2)/10**(85/20)*1e6/4, 3),
            req_OTAref_20mV_uV=round(0.020/math.sqrt(2)/10**(85/20)*1e6, 3),
            req_OTA_noise_for_SCpin_20mV_uV=round(0.020/math.sqrt(2)/10**(85/20)*1e6/4, 3))
    return bad, dict(fold_estimate=fold, decomposition=decomp,
                     ac={c: R.ac_metrics(c) for c in ("tt27", "ss105", "ff105")})

def phase_cmrr():
    names = [R.cmrr_dc_deck(c) for c in ("ss105", "tt27", "ff105")]
    bad = run(names, "cmrrdc")
    out = {}
    for c in ("ss105", "tt27", "ff105"):
        dd = R.parse_raw(M42/"raw"/f"cmrrdc_{c}.raw")
        vin, vout = dd["v(inp)"], dd["v(out)"]; vos = vin-vout
        def loc(a, b):
            m = (vin >= a-1e-6) & (vin <= b+1e-6); sl = np.polyfit(vin[m], vos[m], 1)[0]
            return dict(slope_uV_per_V=round(float(sl)*1e6, 1),
                        cmrr_dB=round(-20*math.log10(abs(sl)), 1) if sl else None)
        out[c] = dict(full_1p2_2p1=loc(1.2, 2.1), local_1p2_1p5=loc(1.2, 1.5),
                      local_1p5_1p8=loc(1.5, 1.8), local_1p8_2p1=loc(1.8, 2.1),
                      vos_mV={f"{x:.2f}": round(float(np.interp(x, vin, vos))*1000, 3)
                              for x in (1.2, 1.35, 1.5, 1.65, 1.8, 1.95, 2.05, 2.1)})
    return bad, out

if __name__ == "__main__":
    res = dict(method=dict(candidate="I_merge_GH tail24/L1 diode3/L1 Ipb9u Itail~70u in8/L2 fold8/L6 ncasc6/L3 pmir6/L2 pcas8/L2 Wunit10 Inb11.5u",
                           params=p, cm_V=1.65, cl_pF=3, vdd=dict(tt=3.3, ss=3.0, ff=3.6),
                           seeds=SEEDS, ngspice="ngspice-42",
                           fixtures="ideal OTA bias currents+diode mirrors, Vref1.216 ideal, gen034c trim bias Rset-trim modelled (040/041 unchanged)"))
    bad_all = []
    bad, res["op"] = phase_op(); bad_all += bad
    bad, res["d_nominal"] = phase_dnom(); bad_all += bad
    print("DNOM", json.dumps(res["d_nominal"]["trim_cal"]), res["d_nominal"]["nominal_codes"],
          {k: v["D_uv"] for k, v in res["d_nominal"]["trim"].items()}, flush=True)
    cal = res["d_nominal"]["trim_cal"]
    bad, res["d_mc_ff"] = phase_dmc_family("ff", "ff105", "ffm40", cal["lsb_ff105_uv"], cal["target_ff_uv"]); bad_all += bad
    print("MC ff", json.dumps(res["d_mc_ff"]["stats"]), res["d_mc_ff"]["codes"], flush=True)
    bad, res["d_mc_ss"] = phase_dmc_family("ss", "ss105", "ssm40", cal["lsb_ss105_uv"], cal["target_ss_uv"]); bad_all += bad
    print("MC ss", json.dumps(res["d_mc_ss"]["stats"]), res["d_mc_ss"]["codes"], flush=True)
    bad, res["settle"] = phase_settle(); bad_all += bad
    print("SETTLE", json.dumps(res["settle"], indent=1), flush=True)
    bad, res["noise"] = phase_noise(); bad_all += bad
    print("NOISE decomp", json.dumps(res["noise"]["decomposition"], indent=1), flush=True)
    bad, res["cmrr_dc"] = phase_cmrr(); bad_all += bad
    print("CMRR", json.dumps(res["cmrr_dc"], indent=1), flush=True)
    res["deck_count"] = len(DECKS_RUN); res["decks"] = DECKS_RUN; res["bad"] = bad_all
    (M42/"results.json").write_text(json.dumps(res, indent=1))
    print(f"DONE decks={len(DECKS_RUN)} bad={bad_all}")
