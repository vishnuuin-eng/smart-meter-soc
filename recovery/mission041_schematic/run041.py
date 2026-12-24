"""Mission041 Priority A schematic closure: root-cause retained FAILs of
Mission040 pick + 5 area-aware candidates, same integrated deck/method as
run040.py (imported, monkeypatched: candidate subdirs under mission041).
Decks: OP/AC/PSRR/CMRRac/CMRRdc/noise(fnoicor=1)/slew/cmrange-OP per candidate.
Noise folding = run040 phase_noise verbatim (COMPUTED estimate, instant +
aperture534ns, OTA-ref + SCpin x4). Extra: PGA beta=1/9 referral estimate
from same measured PSD/A(f), and Cnb/step-size slew diagnostics on base.
No spec weakening. No zip/push (parent)."""
import pathlib, json, math, re, shutil, sys, statistics
import numpy as np

B = pathlib.Path.home() / "workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
M41 = B / "mission041_schematic"
sys.path.insert(0, str(B / "mission040_schematic"))
import run040 as R

BASE = dict(tail_m=16, tail_l=1.0, in_m=8, in_l=2.0, fold_m=8, fold_l=6.0,
            ncasc_m=3, ncasc_l=4.0, pmir_m=4, pmir_l=2.0, pcas_m=16, pcas_l=3.0,
            diode_m=2, diode_l=1.0, ipb_u=9.0, ipb2_u=6.0, inb_u=10.5,
            cnb_p=10.0, cm=1.65)
CANDS = {
 "base040": {},
 "B_biasup": dict(ipb_u=12.0, inb_u=14.0),                      # Itail96 fold56 branch~8
 "C_in12_brup": dict(in_m=12, inb_u=12.0),                      # fold48 branch~13
 "D_tail28_in10": dict(tail_m=28, diode_m=4, ipb_u=72/7, in_m=10),  # Itail72 kept
 "E_cascmir": dict(ncasc_m=4, pcas_m=12, pcas_l=2.0, pmir_m=6),
 "F_combo": dict(tail_m=24, diode_m=3, in_m=10, inb_u=12.5,
                 ncasc_m=4, pcas_m=12, pcas_l=2.0, pmir_m=6),
 "G_cascmir2_tail20": dict(tail_m=20, ipb_u=7.2, ncasc_m=6, ncasc_l=3.0,
                 pcas_m=8, pcas_l=2.0, pmir_m=6),
 "H_combo_in8": dict(tail_m=24, diode_m=3, inb_u=11.5,
                 ncasc_m=4, pcas_m=12, pcas_l=2.0, pmir_m=6),
 "I_merge_GH": dict(tail_m=24, diode_m=3, inb_u=11.5, ncasc_m=6, ncasc_l=3.0,
                 pcas_m=8, pcas_l=2.0, pmir_m=6),
}
def area(p):
    core = (10*p["tail_l"]*p["tail_m"] + 2*10*p["in_l"]*p["in_m"] + 2*10*p["fold_l"]*p["fold_m"]
            + 2*10*p["ncasc_l"]*p["ncasc_m"] + 2*10*p["pmir_l"]*p["pmir_m"] + 2*10*p["pcas_l"]*p["pcas_m"])
    bias = 10*p["diode_l"]*p["diode_m"] + 20 + 120 + 20 + 80  # tail diode,bbias,fold diode,srcnb,dnb
    return core + bias

def ota_sub():
    P = R.PARAMS
    t = R.__dict__.get("_orig_ota_sub_text")
    s = f""".subckt ota_fcmid_chop inp inn out vdd vss pb_tail pb_fold nb_cascn chop chop_b chbr chbr_b nd1c nd2c
Xmtail nt pb_tail vdd vdd pfet_03v3 w=10u l={P["tail_l"]}u m={P["tail_m"]} par={P["tail_m"]}
Xmp1 nd1a g1 nt nt pfet_03v3 w=10u l={P["in_l"]}u m={P["in_m"]} par={P["in_m"]}
Xmp2 nd2a g2 nt nt pfet_03v3 w=10u l={P["in_l"]}u m={P["in_m"]} par={P["in_m"]}
Xmnf1 nd1b pb_fold vss vss nfet_03v3 w=10u l={P["fold_l"]}u m={P["fold_m"]} par={P["fold_m"]}
Xmnf2 nd2b pb_fold vss vss nfet_03v3 w=10u l={P["fold_l"]}u m={P["fold_m"]} par={P["fold_m"]}
Xmnc1 na nb_cascn nd1c nd1c nfet_03v3 w=10u l={P["ncasc_l"]}u m={P["ncasc_m"]} par={P["ncasc_m"]}
Xmnc2 out nb_cascn nd2c nd2c nfet_03v3 w=10u l={P["ncasc_l"]}u m={P["ncasc_m"]} par={P["ncasc_m"]}
Xmpref nb nb vdd vdd pfet_03v3 w=10u l={P["pmir_l"]}u m={P["pmir_m"]} par={P["pmir_m"]}
Xmpout no nb vdd vdd pfet_03v3 w=10u l={P["pmir_l"]}u m={P["pmir_m"]} par={P["pmir_m"]}
Xmpc1 na na nb nb pfet_03v3 w=10u l={P["pcas_l"]}u m={P["pcas_m"]} par={P["pcas_m"]}
Xmpc2 out na no no pfet_03v3 w=10u l={P["pcas_l"]}u m={P["pcas_m"]} par={P["pcas_m"]}
"""
    # chop switches/clamps verbatim from run040 ota_sub (lines after core)
    orig = _ORIG_OTA()
    s += orig[orig.index("* chop switches"): ]
    return s

_ORIG_OTA = R.ota_sub
_ORIG_BIAS = R.bias_and_trim
def bias_and_trim(corner, code, vdd_src=None, dis_src=None, bias_ramp=False):
    s = _ORIG_BIAS(corner, code, vdd_src=vdd_src, dis_src=dis_src, bias_ramp=bias_ramp)
    s = s.replace("Ipb2 pb_bias 0 6.0u", f"Ipb2 pb_bias 0 {R.PARAMS['ipb2_u']}u")
    s = s.replace("Cnb nb_cascn 0 10p", f"Cnb nb_cascn 0 {R.PARAMS['cnb_p']}p")
    return s
R.ota_sub = ota_sub
R.bias_and_trim = bias_and_trim

def setup(name, overrides):
    p = dict(BASE); p.update(overrides)
    R.PARAMS.clear(); R.PARAMS.update(p)
    d = M41 / name
    for sub in ("decks", "logs", "raw"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    R.M = d
    return p, d

def op_parse(corner):
    v = R.log_vals(f"op_{corner}")
    marg = {d: round((abs(v[f"@m.xota.{d}.m0[vds]"]) - abs(v[f"@m.xota.{d}.m0[vgs]"] - v[f"@m.xota.{d}.m0[vth]"])) * 1000, 1)
            for d in R.DEVICES}
    gm = {d: round(v[f"@m.xota.{d}.m0[gm]"] * 1e6, 1) for d in R.DEVICES}
    idd = {d: round(v[f"@m.xota.{d}.m0[id]"] * 1e6, 2) for d in R.DEVICES}
    return dict(idd_mA=round(-v["i(vdd)"] * 1000, 4), vout=round(v["v(out)"], 4),
                margins_mV=marg, min_core_mV=min(marg.values()), min_dev=min(marg, key=marg.get),
                tail_margin_mV=marg["xmtail"], gm_uS=gm, id_uA=idd,
                nb_cascn_V=round(v["v(nb_cascn)"], 4))

def slew_parse(corner, target=2.05, t0=1.002e-6, step=0.8):
    d = R.parse_raw(R.M / "raw" / f"slew_{corner}.raw")
    t, v = d["time"], d["v(out)"]
    def settle(t0, target, tol, t1):
        m = (t >= t0) & (t < t1)
        bad = t[m][np.abs(v[m] - target) > tol]
        return round(float((bad.max() - t0) * 1e9), 1) if len(bad) else 0.0
    # tail fit: err in 0.4..2.5us window after step, log-linear tau
    m = (t >= t0 + 0.4e-6) & (t < t0 + 2.5e-6)
    err = np.abs(v[m] - target)
    ok = err > 2e-5
    tau = None
    if ok.sum() > 10:
        sl = np.polyfit(t[m][ok], np.log(err[ok]), 1)[0]
        tau = round(float(-1 / sl * 1e6), 3) if sl < 0 else None
    return dict(settle_up_1pct_ns=settle(t0, target, 0.01 * step, t0 + 2.9e-6),
                settle_up_01pct_ns=settle(t0, target, 0.001 * step, t0 + 2.9e-6),
                settle_dn_1pct_ns=settle(4.002e-6, 1.25, 0.01 * step, 7e-6),
                overshoot_up_mV=round(float(np.max(v[(t > 1e-6) & (t < 4e-6)]) - target) * 1000, 2),
                err_at_0p5us_mV=round(float(np.interp(t0 + 0.5e-6, t, v) - target) * 1000, 3),
                err_at_1us_mV=round(float(np.interp(t0 + 1e-6, t, v) - target) * 1000, 3),
                err_at_2us_mV=round(float(np.interp(t0 + 2e-6, t, v) - target) * 1000, 3),
                tail_tau_us=tau,
                nd_max_V=round(float(max(np.max(d["v(xota.nd1a)"]), np.max(d["v(xota.nd2a)"]))), 3))

def pga_estimate(corner):
    """Same PSD/A(f), beta=1/9 (gain8 PGA) vs beta=0.5: chopped sampled-instant
    input-ref noise. COMPUTED estimate, labelled. Also required-PGA arithmetic."""
    FCHOP = 1 / 2.441406e-6; FS = 819200.0
    def interp_ll(fx, y, f):
        return np.exp(np.interp(np.log(np.maximum(f, fx[0])), np.log(fx), np.log(np.maximum(y, 1e-30))))
    dn = R.parse_raw(R.M / "raw" / f"noise_{corner}.raw")
    fx = dn["frequency"].real; psd = np.abs(dn["inoise_spectrum"]) ** 2
    da = R.parse_raw(R.M / "raw" / f"ac_{corner}.raw")
    fa = da["frequency"].real; H = da["v(out)"] / da["v(inp)"]; A = H / (1 - H)
    f = np.unique(np.concatenate([np.linspace(1, 1000, 2000), np.logspace(3, math.log10(60e6), 20000)]))
    Sch = np.zeros_like(f)
    for n in range(1, 40, 2):
        w = 4 / (math.pi ** 2 * n * n)
        Sch += w * interp_ll(fx, psd, np.abs(f - n * FCHOP)) + w * interp_ll(fx, psd, f + n * FCHOP)
    Ar = np.interp(np.log(f), np.log(fa), A.real); Ai = np.interp(np.log(f), np.log(fa), A.imag)
    Ac = Ar + 1j * Ai
    out = {}
    for beta, lab in ((0.5, "beta0p5_ADC"), (1/9, "beta1_9_PGA8")):
        Hc = Ac / (1 + beta * Ac); Scont = Sch * np.abs(Hc) ** 2; H0 = abs(Hc[0])
        fb = np.linspace(10, 500, 491); Ss = np.zeros_like(fb)
        for k in range(80):
            Ss += interp_ll(f, Scont, np.maximum(fb + k * FS, 1.0))
            if k > 0:
                Ss += interp_ll(f, Scont, np.maximum(np.abs(fb - k * FS), 1.0))
        out[lab + "_uV"] = round(float(math.sqrt(np.trapz(Ss, fb)) / H0 * 1e6), 4)
    return out

def run_candidate(name, overrides):
    p, d = setup(name, overrides)
    res = dict(params=p, area_um2=area(p))
    names = [R.op_deck(c) for c in ("tt27", "ss105", "ssm40", "ff105", "ffm40")]
    bad = R.run_all(names, name + " op")
    names2 = [R.ac_deck(c, "ac") for c in ("tt27", "ss105", "ffm40", "ff105")]
    names2 += [R.ac_deck(c, "psrr") for c in ("tt27", "ss105")]
    names2 += [R.ac_deck("ss105", "cmrr")]
    names2 += [R.cmrr_dc_deck(c) for c in ("tt27", "ss105")]
    names2 += [R.slew_deck(c) for c in ("tt27", "ss105", "ffm40")]
    names2 += [R.ac_deck(c, "noise") for c in ("tt27", "ss105", "ff105")]
    bad += R.run_all(names2, name + " ac/noise/slew")
    # cmrange OP ss105/ssm40 CM 1.8/1.95/2.1
    cmnames = []
    for corner in ("ss105", "ssm40"):
        for cmv in (1.8, 1.95, 2.1):
            R.PARAMS["cm"] = cmv
            n = R.op_deck(corner)
            shutil.copy(d / "decks" / f"{n}.spice", d / "decks" / f"cmrange_{corner}_{cmv}.spice")
            cmnames.append(f"cmrange_{corner}_{cmv}")
    R.PARAMS["cm"] = 1.65
    R.op_deck("ss105"); R.op_deck("ssm40")  # restore canonical deck text
    bad += R.run_all(cmnames, name + " cmrange")
    res["bad"] = bad
    res["op"] = {c: op_parse(c) for c in ("tt27", "ss105", "ssm40", "ff105")}
    res["ac"] = {c: R.ac_metrics(c) for c in ("tt27", "ss105", "ffm40", "ff105")}
    psrr = {}
    for c in ("tt27", "ss105"):
        dd = R.parse_raw(d / "raw" / f"psrr_{c}.raw")
        f = dd["frequency"].real; y = -20 * np.log10(np.abs(dd["v(out)"] / dd["v(vdd)"]))
        psrr[c] = {f"{fq}Hz": round(R.at_freq(f, y, fq), 1) for fq in (500, 409600)}
    res["psrr_cl_dB"] = psrr
    cmrr = {}
    for c in ("tt27", "ss105"):
        dd = R.parse_raw(d / "raw" / f"cmrrdc_{c}.raw")
        vin, vout = dd["v(inp)"], dd["v(out)"]; vos = vin - vout
        slope = np.polyfit(vin, vos, 1)[0]
        loc = np.polyfit(vin[(vin >= 1.5) & (vin <= 1.8)], vos[(vin >= 1.5) & (vin <= 1.8)], 1)[0]
        cmrr[c] = dict(dc_cmrr_dB=round(-20 * math.log10(abs(slope)), 1),
                       dc_local_1p5_1p8_dB=round(-20 * math.log10(abs(loc)), 1) if loc else None,
                       vos_mV={f"{x:.2f}": round(float(np.interp(x, vin, vos)) * 1000, 3) for x in (1.65, 1.8, 1.95, 2.1)})
    # CMRR AC ss105 @500Hz
    dd = R.parse_raw(d / "raw" / "cmrr_ss105.raw"); f = dd["frequency"].real
    aocm = np.abs(dd["v(out)"] / dd["v(vcm)"])
    da = R.parse_raw(d / "raw" / "ac_ss105.raw"); fa = da["frequency"].real
    H = da["v(out)"] / da["v(inp)"]; A = np.abs(H / (1 - H))
    cmrr["ss105"]["ac_500Hz_dB"] = round(R.at_freq(f, 20 * np.log10(A / aocm), 500), 1)
    res["cmrr"] = cmrr
    res["slew"] = {c: slew_parse(c) for c in ("tt27", "ss105", "ffm40")}
    cmr = {}
    for corner in ("ss105", "ssm40"):
        cmr[corner] = {}
        for cmv in (1.8, 1.95, 2.1):
            v = R.log_vals(f"cmrange_{corner}_{cmv}")
            marg = {dv: round((abs(v[f"@m.xota.{dv}.m0[vds]"]) - abs(v[f"@m.xota.{dv}.m0[vgs]"] - v[f"@m.xota.{dv}.m0[vth]"])) * 1000, 1) for dv in R.DEVICES}
            cmr[corner][str(cmv)] = dict(tail_margin_mV=marg["xmtail"], min_core_mV=min(marg.values()),
                                         min_dev=min(marg, key=marg.get), vout=round(v["v(out)"], 4))
    res["cm_range_ss"] = cmr
    nres = {}
    R.phase_noise(nres)
    res["noise"] = nres["noise_fold_estimate"]
    res["pga_est"] = {c: pga_estimate(c) for c in ("ss105", "tt27", "ff105")}
    print(name, "area", res["area_um2"], "IDDss", res["op"]["ss105"]["idd_mA"],
          "minmarg ss105/ssm40", res["op"]["ss105"]["min_core_mV"], res["op"]["ssm40"]["min_core_mV"],
          "ACss", res["ac"]["ss105"], "ACff105", res["ac"]["ff105"],
          "slewss01", res["slew"]["ss105"]["settle_up_01pct_ns"], "tau", res["slew"]["ss105"]["tail_tau_us"],
          "noise_ss", res["noise"]["ss105"]["chopped_sampled_instant_10_500_uV_OTAref"],
          "cmrrdc_ss", res["cmrr"]["ss105"]["dc_cmrr_dB"], "bad", bad, flush=True)
    return res

def diagnostics():
    """Base040: Cnb 1p/100p slew+PSRR ss105; step 1.25->1.85 ss105."""
    out = {}
    for lab, ov in (("diag_cnb1p", dict(cnb_p=1.0)), ("diag_cnb100p", dict(cnb_p=100.0)),
                    ("diag_cnb2p", dict(cnb_p=2.0))):
        p, d = setup(lab, ov)
        names = [R.op_deck("ss105")]
        R.run_all(names, lab + " op")
        names2 = [R.slew_deck("ss105"), R.ac_deck("ss105", "psrr"), R.ac_deck("ss105", "ac")]
        bad = R.run_all(names2, lab)
        dd = R.parse_raw(d / "raw" / "psrr_ss105.raw")
        f = dd["frequency"].real; y = -20 * np.log10(np.abs(dd["v(out)"] / dd["v(vdd)"]))
        out[lab] = dict(slew_ss105=slew_parse("ss105"), ac_ss105=R.ac_metrics("ss105"),
                        psrr_ss105={f"{fq}Hz": round(R.at_freq(f, y, fq), 1) for fq in (500, 409600)},
                        bad=bad)
        print(lab, out[lab], flush=True)
    # small step diagnostic on base sizes
    p, d = setup("diag_step185", {})
    R.run_all([R.op_deck("ss105")], "diag_step185 op")
    n = R.slew_deck("ss105")
    txt = (d / "decks" / f"{n}.spice").read_text().replace("2.05", "1.85")
    (d / "decks" / f"{n}.spice").write_text(txt)
    bad = R.run_all([n], "diag_step185")
    out["diag_step185"] = dict(slew_ss105=slew_parse("ss105", target=1.85, step=0.6), bad=bad)
    print("diag_step185", out["diag_step185"], flush=True)
    return out

if __name__ == "__main__":
    which = sys.argv[1:] or ["diag"] + list(CANDS)
    res = {}
    if (M41 / "results.json").exists():
        res = json.loads((M41 / "results.json").read_text())
    for w in which:
        if w == "diag":
            res["diagnostics"] = diagnostics()
        else:
            res[w] = run_candidate(w, CANDS[w])
        (M41 / "results.json").write_text(json.dumps(res, indent=1))
        print("saved", w, flush=True)
    print("DONE")
