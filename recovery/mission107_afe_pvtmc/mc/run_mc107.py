#!/usr/bin/env python3
"""Mission107 child B: AFE system MC synthesis [E] from measured [M] block inputs.

Schematic-only GF180 smart meter, <=105C, no push. This is NOT a transistor-level
AFE MC: it samples distributions fitted to prior block-level measured results
(Missions 093/096/098/099/105/106) and propagates them through the Mission103/105/106
system formulas. Rerun: python3 run_mc107.py  (writes results107_mc.json + MC_REPORT.md)
"""
import json, math, os, random, statistics as st

HERE = os.path.dirname(os.path.abspath(__file__))
REC = os.path.normpath(os.path.join(HERE, "..", ".."))  # recovery/
N = 20000
SEED = 107001
VREF = 1.216            # V, BG trim target (099); +0.4mV candidate = sensitivity
VIN_RMS_UV = 20000 / math.sqrt(2)   # 20 mVpk sine, uVrms
OTHER_UV = 0.41342515673820707      # Mission105 budget other-noise, input-ref uV
GATES = dict(gain_pct=2.0, asym_pct=0.5, fold_uV=0.55, sndr_dB=85.0,
             bg_uV=38.9, energy_pct=0.5)  # energy 0.5% = proposed R-EN gate, provisional

def load(p):
    with open(os.path.join(REC, p)) as f: return json.load(f)

def stats(x):
    xs = sorted(x); n = len(xs)
    q = lambda p: xs[min(n - 1, max(0, int(p * n)))]
    return dict(n=n, mean=st.mean(xs), sd=st.pstdev(xs), min=xs[0], max=xs[-1],
                p1=q(.01), p5=q(.05), p50=q(.50), p95=q(.95), p99=q(.99))

def wilson(k, n, z=1.96):
    if n == 0: return [0, 0]
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [max(0.0, c - h), min(1.0, c + h)]

def yld(flags):
    k = sum(flags); return dict(pass_n=k, n=len(flags), yield_frac=k / len(flags),
                                wilson95=wilson(k, len(flags)))

# ---------- measured inputs [M] ----------
pga = load("mission096_pga/results/results096.json")
assert pga["meta"]["gate"] == {"fold_uV_max": 0.55, "asym_pct_max": 0.5,
                               "gain_err_pct_abs_max": 2.0, "sndr20_dB_min": 85.0}
fold_mc_ss105 = [v["fold_resid_uV"] for k, v in pga["noise"].items() if "_mc_" in k]
fold_nom = {c: pga["noise"][f"pganoise_realres_{c}_f1"]["fold_resid_uV"]
            for c in ("tt27", "ss105", "ssm40", "ffm40")}
trim = load("mission099_bg/results/trim_mc099.json")
sys106 = load("mission106_dynres/results/system106.json")
sys105 = load("mission105_x4bg/results/system105.json")
ldo_mc = load("mission098_ldo/results/results098_mc_op.json")["summary"]["candA_cmpb1_pull32_pd_l5"]
ldo_fin = load("mission098_ldo/results/results098_final.json")["op"]
comp = load("mission093_comp_noise/results/results093.json")["summary"]

def trim_err_stats(setname, temp):
    x = [r["err_mV"][temp] for r in trim[setname]["rows"]]
    return st.mean(x), st.pstdev(x), len(x), trim[setname]["summary"]["gate_pass"]

# scenario definitions: PGA corner, BG trim set/temp, BG noise corner (106),
# comparator summary keys, LDO corner-mean shift vs tt27 at iload=0.1m [M final OP]
ldo_vout_corner = {r["corner"]: r["vout_V"] for r in ldo_fin if r["iload"] == "0.1m"}
SCEN = {
    "tt27": dict(pga="tt27", trim=("glob_tt", "27"), bgnoise="tt27",
                 vos="mcdc_tt27_cmfb_half", kick="kick_tt27_vid5m"),
    "ss105": dict(pga="ss105", trim=("mis_ss", "105"), bgnoise="ss105",
                  vos="mcdc_ss105_cmfb_half", kick="kick_ss105_vid5m"),
}

def run_scenario(name, cfg, rng, bg_cores=4, bg_noise_cv=0.0, trim_shift_mV=0.0,
                 fold_bootstrap=False):
    mc = pga["mc"][cfg["pga"]]
    g_m, g_s = mc["gain_err_pct"]["mean"], mc["gain_err_pct"]["sd"]
    a_m, a_s = mc["asym_pct"]["mean"], mc["asym_pct"]["sd"]
    o_m, o_s = mc["offset_inref_uV"]["mean"], mc["offset_inref_uV"]["sd"]
    if cfg["pga"] == "ss105":
        f_m, f_s = st.mean(fold_mc_ss105), st.pstdev(fold_mc_ss105)
    else:  # only nominal fold measured; scale ss105 MC CV onto it [E assumption]
        cv = st.pstdev(fold_mc_ss105) / st.mean(fold_mc_ss105)
        f_m, f_s = fold_nom[cfg["pga"]], fold_nom[cfg["pga"]] * cv
    t_m, t_s, t_n, t_gate = trim_err_stats(*cfg["trim"])
    t_s_avg = t_s / math.sqrt(bg_cores)  # independent per-core trim averaging [E]
    b106 = sys106[cfg["bgnoise"]]
    core_uV, foldbound_uV = b106["x4_core_uV"], b106["fold_bound_x4_uV"]
    buf_lo, buf_hi = sys105["buffer_eff_uV"]["lo"], sys105["buffer_eff_uV"]["hi"]
    vos = comp[cfg["vos"]]["vos_mV"]; kick = comp[cfg["kick"]]["diff_peak_abs_mV"]
    ldo_m = ldo_mc["vout_valid"]["mean"] + (ldo_vout_corner[cfg["pga"]] - ldo_vout_corner["tt27"])
    ldo_s = ldo_mc["vout_valid"]["sigma"]
    latch_p = ldo_mc["latch_n"] / ldo_mc["n"]

    out = {k: [] for k in ("pga_gain_pct", "asym_pct", "fold_uV", "pga_offset_uV",
                           "bg_trim_err_mV", "bg_noise_uV", "sys_gain_pct",
                           "energy_err_pct", "energy_noise_pct_rms1s", "sndr20_dB",
                           "ldo_vout_V", "comp_vos_mV", "comp_kick_mV")}
    flags = {k: [] for k in ("gain", "asym", "fold", "sndr", "bg", "energy", "joint", "joint_ldo", "joint_excl_energy")}
    for _ in range(N):
        g = rng.gauss(g_m, g_s); g2 = rng.gauss(g_m, g_s)  # V and I channels, indep PGA
        asym = abs(rng.gauss(a_m, a_s))
        fold = rng.choice(fold_mc_ss105) if (fold_bootstrap and cfg["pga"] == "ss105") \
            else max(0.0, rng.gauss(f_m, f_s))
        off = rng.gauss(o_m, o_s)
        bg_err = rng.gauss(t_m + trim_shift_mV, t_s_avg)          # mV, x4-averaged
        core = core_uV * math.exp(rng.gauss(0, bg_noise_cv)) if bg_noise_cv else core_uV
        bg_noise = math.sqrt(core**2 + rng.uniform(buf_lo, buf_hi)**2
                             + rng.uniform(0, foldbound_uV)**2)   # uVrms at Vref
        sys_gain = g - 100.0 * (bg_err / 1000.0) / VREF           # ADC code ~ Vin/Vref
        bg_frac = (bg_err / 1000.0) / VREF
        energy = 100.0 * ((1 + g / 100) * (1 + g2 / 100) / (1 + bg_frac)**2 - 1)
        e_noise = 2 * 0.46 * bg_noise * 1e-6 / VREF * 100         # Mission105 formula
        in_noise = math.sqrt((bg_noise * (VIN_RMS_UV * 1e-6) / VREF)**2
                             + fold**2 + OTHER_UV**2)             # input-ref uV
        sndr = 20 * math.log10(VIN_RMS_UV / in_noise)
        ldo = rng.gauss(ldo_m, ldo_s); latch = rng.random() < latch_p
        vals = dict(pga_gain_pct=g, asym_pct=asym, fold_uV=fold, pga_offset_uV=off,
                    bg_trim_err_mV=bg_err, bg_noise_uV=bg_noise, sys_gain_pct=sys_gain,
                    energy_err_pct=energy, energy_noise_pct_rms1s=e_noise, sndr20_dB=sndr,
                    ldo_vout_V=ldo, comp_vos_mV=rng.gauss(vos["mean"], vos["sigma"]),
                    comp_kick_mV=max(0.0, rng.gauss(kick["mean"], kick["sigma"])))
        for k, v in vals.items(): out[k].append(v)
        f = dict(gain=abs(sys_gain) <= GATES["gain_pct"], asym=asym <= GATES["asym_pct"],
                 fold=fold <= GATES["fold_uV"], sndr=sndr >= GATES["sndr_dB"],
                 bg=bg_noise <= GATES["bg_uV"], energy=abs(energy) <= GATES["energy_pct"])
        f["joint"] = all(f.values()); f["joint_ldo"] = f["joint"] and not latch
        f["joint_excl_energy"] = all(v for k2, v in f.items() if k2 not in ("energy", "joint", "joint_ldo"))
        for k, v in f.items(): flags[k].append(v)
    return dict(
        inputs=dict(pga_mc_n=mc["n"], gain_mean_sd=[g_m, g_s], asym_mean_sd=[a_m, a_s],
                    offset_mean_sd_uV=[o_m, o_s], fold_mean_sd_uV=[f_m, f_s],
                    fold_mc_ss105_uV=fold_mc_ss105, fold_nominal_uV=fold_nom,
                    bg_trim_set_temp=list(cfg["trim"]), bg_trim_n=t_n,
                    bg_trim_mean_sd_mV_x1=[t_m, t_s], bg_trim_gate_pass=t_gate,
                    bg_cores=bg_cores, bg_noise_core_x4_uV=core_uV,
                    bg_buffer_uV=[buf_lo, buf_hi], bg_foldbound_uV=foldbound_uV,
                    bg_noise_cv_scenario=bg_noise_cv,
                    ldo_mean_sd_V=[ldo_m, ldo_s], ldo_latch_p=latch_p,
                    comp_vos_mean_sd_mV=[vos["mean"], vos["sigma"]],
                    comp_kick_mean_sd_mV=[kick["mean"], kick["sigma"]]),
        distributions={k: stats(v) for k, v in out.items()},
        yields={k: yld(v) for k, v in flags.items()},
        extra=dict(p_abs_pga_offset_gt200uV=sum(abs(x) > 200 for x in out["pga_offset_uV"]) / N,
                   p_abs_comp_vos_gt1mV=sum(abs(x) > 1 for x in out["comp_vos_mV"]) / N,
                   p_ldo_within_1pct_of_2p493088=sum(abs(x / 2.493088 - 1) <= 0.01
                                                      for x in out["ldo_vout_V"]) / N))

def main():
    rng = random.Random(SEED)
    res = dict(meta=dict(mission="107B AFE system MC synthesis", label="[E] synthesis from [M] inputs",
                         n_per_scenario=N, seed=SEED, gates=GATES, vref_V=VREF,
                         other_noise_uV=OTHER_UV, schematic_only=True, max_temp_C=105),
               scenarios={}, sensitivities={})
    for name, cfg in SCEN.items():
        res["scenarios"][name] = run_scenario(name, cfg, rng)
    # sensitivities (ss105 binding corner unless noted)
    res["sensitivities"]["ss105_fold_bootstrap"] = run_scenario(
        "ss105", SCEN["ss105"], rng, fold_bootstrap=True)["yields"]
    res["sensitivities"]["ss105_bg_x1_trim"] = run_scenario(
        "ss105", SCEN["ss105"], rng, bg_cores=1)["distributions"]["sys_gain_pct"]
    res["sensitivities"]["ss105_trim_plus0p4mV"] = run_scenario(
        "ss105", SCEN["ss105"], rng, trim_shift_mV=0.4)["distributions"]["sys_gain_pct"]
    for cv in (0.03, 0.05, 0.10):
        r = run_scenario("ss105", SCEN["ss105"], rng, bg_noise_cv=cv)
        res["sensitivities"][f"ss105_bg_noise_cv{cv}"] = dict(
            sndr_yield=r["yields"]["sndr"], bg_yield=r["yields"]["bg"],
            sndr_p1=r["distributions"]["sndr20_dB"]["p1"])
    # all-corner PGA gain/asym/offset envelope (Gaussian fit per corner, analytic-ish via MC)
    env = {}
    for c in ("tt27", "ss105", "ssm40", "ffm40"):
        mc = pga["mc"][c]
        g = [rng.gauss(mc["gain_err_pct"]["mean"], mc["gain_err_pct"]["sd"]) for _ in range(N)]
        a = [abs(rng.gauss(mc["asym_pct"]["mean"], mc["asym_pct"]["sd"])) for _ in range(N)]
        env[c] = dict(gain=stats(g), asym=stats(a),
                      gain_yield=yld([abs(x) <= 2 for x in g]),
                      asym_yield=yld([x <= 0.5 for x in a]),
                      offset_sd_uV=mc["offset_inref_uV"]["sd"], fold_nominal_uV=fold_nom[c])
    res["pga_corner_envelope"] = env
    # BG trim gate empirical (all sets, max|err|<=1.824mV over -40..105C)
    res["bg_trim_gate_empirical"] = {k: trim[k]["summary"]["gate_pass"] for k in trim}
    with open(os.path.join(HERE, "results107_mc.json"), "w") as f:
        json.dump(res, f, indent=1)
    write_report(res)
    for name, s in res["scenarios"].items():
        d, y = s["distributions"], s["yields"]
        print(name, "sysgain %.3f+-%.3f%%" % (d["sys_gain_pct"]["mean"], d["sys_gain_pct"]["sd"]),
              "SNDR p1 %.2f p50 %.2f" % (d["sndr20_dB"]["p1"], d["sndr20_dB"]["p50"]),
              "energy %.3f+-%.3f%%" % (d["energy_err_pct"]["mean"], d["energy_err_pct"]["sd"]),
              {k: round(v["yield_frac"], 4) for k, v in y.items()})

def fmt(s, nd=3):
    return f"{s['mean']:.{nd}f} ± {s['sd']:.{nd}f} (p1 {s['p1']:.{nd}f}, p50 {s['p50']:.{nd}f}, p99 {s['p99']:.{nd}f})"

def write_report(res):
    L = []
    L.append("# Mission107B — AFE system MC synthesis [E] from [M] block inputs\n")
    L.append("2026-12-27, GF180 smart meter, schematic only, ≤105 °C, NO push, production HOLD. "
             f"n={N}/scenario, seed {SEED}, rerun `python3 run_mc107.py` → `results107_mc.json`.\n")
    L.append("**This is not a transistor-level AFE MC.** It samples Gaussian fits to measured "
             "block distributions (096 PGA, 099 BG trim, 105/106 x4 BG noise, 098 LDO, 093 comparator) "
             "and propagates them through the Mission103/105/106 system formulas. "
             "All outputs are [E]; inputs [M] unless flagged.\n")
    L.append("## Gates\n|gain|≤2% (096), asym≤0.5%, fold≤0.55 µV, SNDR20≥85 dB incl BG, "
             "BG total≤38.9 µVrms, |energy err|≤0.5% (proposed R-EN gate, provisional, uncalibrated).\n")
    for name, s in res["scenarios"].items():
        d, y, i = s["distributions"], s["yields"], s["inputs"]
        L.append(f"## Scenario {name}\n")
        L.append(f"- System gain err %: {fmt(d['sys_gain_pct'])}; yield {y['gain']['yield_frac']*100:.2f}%")
        L.append(f"- PGA gain % {fmt(d['pga_gain_pct'])} (MC n={i['pga_mc_n']}/corner [M]); "
                 f"asym % {fmt(d['asym_pct'])} yield {y['asym']['yield_frac']*100:.2f}%; "
                 f"offset µV {fmt(d['pga_offset_uV'],1)}, P(|off|>200µV)={s['extra']['p_abs_pga_offset_gt200uV']*100:.1f}% (no gate)")
        L.append(f"- Fold µV {fmt(d['fold_uV'])}; yield ≤0.55: **{y['fold']['yield_frac']*100:.2f}%** "
                 f"(Wilson95 {[round(100*v,2) for v in y['fold']['wilson95']]}%)")
        L.append(f"- BG trim err (x4-avg) mV {fmt(d['bg_trim_err_mV'])} (x1 set {i['bg_trim_set_temp']}, "
                 f"n={i['bg_trim_n']}, gate {i['bg_trim_gate_pass']}); BG noise µV {fmt(d['bg_noise_uV'],2)} "
                 f"yield ≤38.9: {y['bg']['yield_frac']*100:.2f}%")
        L.append(f"- SNDR20 dB {fmt(d['sndr20_dB'],2)}; yield ≥85: {y['sndr']['yield_frac']*100:.2f}%")
        L.append(f"- Energy err % (static, uncal, 2 indep PGA ch + common BG) {fmt(d['energy_err_pct'])}; "
                 f"yield ≤0.5%: {y['energy']['yield_frac']*100:.2f}%; noise term "
                 f"{d['energy_noise_pct_rms1s']['mean']:.4f}% rms/1s [105 formula]")
        L.append(f"- LDO vout V {fmt(d['ldo_vout_V'],4)} (MC σ [M] tt27 + corner shift [E]); "
                 f"latch p={i['ldo_latch_p']:.3f} (2/80 [M], solver-sensitive)")
        L.append(f"- Comparator vos mV {fmt(d['comp_vos_mV'])} P(|vos|>1mV)={s['extra']['p_abs_comp_vos_gt1mV']*100:.1f}%; "
                 f"kick diff-peak mV {fmt(d['comp_kick_mV'])} (no gates; excluded from SNDR/energy, see assumptions)")
        L.append(f"- **Joint yield (gain+asym+fold+SNDR+BG+energy): {y['joint']['yield_frac']*100:.2f}%** "
                 f"(Wilson95 {[round(100*v,2) for v in y['joint']['wilson95']]}%); "
                 f"incl LDO latch: {y['joint_ldo']['yield_frac']*100:.2f}%; "
                 f"joint excl. uncal-energy (calibration assumed): {y['joint_excl_energy']['yield_frac']*100:.2f}%\n")
    L.append("## PGA corner envelope (Gaussian fit, n=8/corner [M])\n")
    L.append("| corner | gain % mean±sd | gain yield | asym p99 % | asym yield | offset sd µV | fold nom µV |")
    L.append("|---|---|---|---|---|---|---|")
    for c, e in res["pga_corner_envelope"].items():
        L.append(f"| {c} | {e['gain']['mean']:.3f}±{e['gain']['sd']:.3f} | {e['gain_yield']['yield_frac']*100:.2f}% "
                 f"| {e['asym']['p99']:.3f} | {e['asym_yield']['yield_frac']*100:.2f}% | {e['offset_sd_uV']:.0f} | {e['fold_nominal_uV']:.4f} |")
    s = res["sensitivities"]
    L.append("\n## Sensitivities / what the synthesis cannot prove\n")
    L.append(f"- Fold bootstrap (resample 8 measured ss105 values, max 0.5484 µV) gives fold yield "
             f"{s['ss105_fold_bootstrap']['fold']['yield_frac']*100:.1f}% — it hides the tail. Gaussian fit "
             f"(mean 0.519, sd 0.021 µV) is the headline; with n=8 the sd itself is ±~27% (1σ), so fold "
             f"yield is the dominant uncertainty, not a proven number.")
    L.append(f"- BG noise has **no measured MC distribution**: 106 core value is a single-corner point; "
             f"only buffer [6.13,8.82] µV and fold-bound [0,3.22/3.44] µV ranges are sampled (uniform). "
             f"BG-noise yield 100% therefore means '106 range passes', not silicon yield; ss105 SNDR yield <100% is driven by the sampled PGA fold tail, not BG spread. "
             f"If core noise had lognormal CV 3/5/10% [U scenario], ss105 SNDR yield = "
             + "/".join(f"{s[f'ss105_bg_noise_cv{cv}']['sndr_yield']['yield_frac']*100:.1f}%" for cv in (0.03,0.05,0.10))
             + f" (p1 {s['ss105_bg_noise_cv0.05']['sndr_p1']:.2f} dB at 5%). Margin to 38.9 µV gate is only "
             f"~2.5 µV (6%) at tt27 worst range end.")
    L.append(f"- BG x1 (no averaging) ss105 sys-gain sd {s['ss105_bg_x1_trim']['sd']:.3f}% vs x4 "
             f"{res['scenarios']['ss105']['distributions']['sys_gain_pct']['sd']:.3f}%: trim err is negligible "
             f"either way vs PGA centre/sd. +0.4 mV trim target shifts sys gain by "
             f"{s['ss105_trim_plus0p4mV']['mean']-res['scenarios']['ss105']['distributions']['sys_gain_pct']['mean']:+.3f} pp.")
    L.append(f"- BG trim gate empirical (max|err|≤1.824 mV, −40..105 °C): {res['bg_trim_gate_empirical']} — "
             f"ff 31/32 retained FAIL (seed721 −40 °C curvature); not folded into tt27/ss105 joint yield.")
    L.append("- Energy yield is uncalibrated and centre-dominated (PGA gain centre +0.28% tt27 / +0.59% ss105 "
             "per channel); 1-point calibration would remove most of it — calibration residual/drift is NOT "
             "modelled here and is owed. Asym/offset DC terms excluded from energy (AC product averages out "
             "over integer cycles; residual unproven).")
    L.append("\n## Assumptions / correlations ignored\n")
    L.append("1. Gaussian fits to small-n measured mean/sd (PGA n=8/corner; fold n=8 ss105 only, other corners "
             "nominal×ss105 CV [E]); tails beyond measured range are extrapolation.\n"
             "2. Independence: PGA gain/asym/offset/fold mutually and vs BG/LDO/comparator; V/I PGA channels "
             "independent, BG common. Shared process/global corner correlation across blocks ignored "
             "(scenarios are corner-conditioned, not a population mix).\n"
             "3. x4 BG: per-core independent trim averaging (sd/2) assumed — per-core trim interaction owed (105); "
             "BG noise cores independent (106 x4=x1/2).\n"
             "4. Comparator offset/kick and PGA offset excluded from SNDR/energy (DC/transient, loop-shaped or "
             "calibratable in principle) — AFE-level proof owed; if unshaped, comp vos/8 ≈ 73 µVrms input-ref "
             "would dominate. LDO vout has no system gate modelled (supply sensitivity of PGA/BG unmeasured); "
             "only latch probability enters joint+LDO yield.\n"
             "5. No layout/PEX, no ADC quantisation beyond other-noise 0.413 µV, no clock/charge-dump, "
             "fnoicor=1 as in 096/106, resistor Pelgrom scenario [U] inherited from 096.\n")
    L.append("## Verdict\nAFE NOT closed, 0 fully qualified. Synthesis says gain/asym have large margin, "
             "tt27 SNDR passes (per-corner fold 0.336 µV; 106 budget froze ss105 fold 0.5076 µV for both "
             "corners = 85.17-85.22 dB tt27), ss105 SNDR yield is fold-tail limited (93.7%), energy is "
             "calibration-centre limited (joint excl. uncal-energy = calibration-assumed figure), and the "
             "binding yield risks are (a) PGA fold "
             "tail at ss105, (b) unmeasured BG-noise MC spread vs 6% gate margin, (c) LDO latch 2.5% "
             "harness rate, (d) ff BG trim 31/32. Next: fold MC n↑ at ss105, BG noise vs mismatch MC, "
             "calibration-residual model, then transistor-level AFE PVT/MC.\n")
    with open(os.path.join(HERE, "MC_REPORT.md"), "w") as f:
        f.write("\n".join(L) + "\n")

if __name__ == "__main__":
    main()
