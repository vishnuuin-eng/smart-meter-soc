#!/usr/bin/env python3
"""Mission092-B BGR const -10mV recentre audit. Bounded OP decks only,
GF180 3.3V, <=105C, no push. Audit core = bg091 + 0V sense sources.
Variants: A current W9 DAC; B DAC W12 undo (ref); C DAC W8.5 further;
E R2 578->567u + W12; F R1 57->58u + W12; G R2 578->589u + W9
(+10mV direction); H R1+R2 both +1.9% + W9 (ratio preserved);
I seed2 off diagnostic; voff servo-offset injection; code extremes."""
import subprocess, re, json, math, pathlib, concurrent.futures, statistics
M = pathlib.Path(__file__).resolve().parent.parent
REC = M.parent
NG = str(pathlib.Path.home() / "workspace/tools/ngspice42/usr/bin/ngspice")
PDK = str(pathlib.Path.home() / "workspace/pdk/gf180mcuD/libs.tech/ngspice")
LIB = {"tt": "typical", "ss": "ss", "ff": "ff"}
T0 = 300.15; C_RATIO = 0.059648330550785854
VT = lambda t: 8.617333262e-5 * (t + 273.15)  # k/q * T [E]

def hdr(lib, temp, mismatch=0, seed=None):
    return (f"m092\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch={mismatch}\n"
            f".param sw_stat_global=0\n.param fnoicor=0\n"
            f".lib {PDK}/sm141064.ngspice {lib}\n.lib {PDK}/sm141064.ngspice bjt_{lib}\n"
            f".lib {PDK}/sm141064.ngspice res_{lib}\n.lib {PDK}/sm141064.ngspice mimcap_{lib}\n"
            f".options temp={temp} itl1=500 reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12\n"
            + (f".options seed={seed}\n" if seed is not None else ""))

LOADS = """Vsibp ibp ibpx 0
Vsicp icp1 icp1x 0
Vsibn ibnx ibn 0
Vsicn icn2x icn2 0
Xldp1 ibpx ibpx vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldp2 icp1x icp1x vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn1 ibnx ibnx 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Xldn2 icn2x icn2x 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Rref vref 0 100meg
Cvref vref 0 47p
"""
INC = (f".include {REC}/mission090_bg_por/src/bg090_ptat_dac.spice\n"
       f".include {M}/src/bg092_audit.spice\n"
       f".include {M}/src/bg092_dac_audit.spice\n")
NODES = ["vref"] + [f"xbg.{n}" for n in
    "nt1 nt2 e2 e3 pg vbc nb nn st stb x1 x2 x3 snd1 snd2 sna pgd sno snb stt clm seedm".split()] + \
    [f"xdac.{n}" for n in "vr gp gpc gn nbc".split()]
CURS = ["vdd", "vsibp", "vs_ptat", "vs_curv"] + \
    [f"xbg.vs_{n}" for n in ("b1 b2 b3 b6 b7 b8 b9 q1c q1b q1e q2c q2b q2e q3c q3b q3e "
    "r1 r2 seed2 stail sin1 sin2 sfd1 sfd2 snc1 snc2 spc1 spc2 outd clamp seedd sup det "
    "seedA seedB seedC").split()] + [f"xdac.vs_{n}" for n in "pref stand sink".split()]
KEYS = [f"v({n})" for n in NODES] + [(f"i({c})" if "." not in c else f"v.{c.lower()}#branch") for c in CURS]
def I(d,c): return d[f"i({c})" if "." not in c else f"v.{c.lower()}#branch"]

def dac_lines(code, prefix, nbits):
    pins = " ".join(f"{prefix}{i} {prefix}b{i}" for i in range(nbits))
    vs = "".join(f"V{prefix}{i} {prefix}{i} 0 {3.3*((code>>i)&1)}\n"
                 f"V{prefix}b{i} {prefix}b{i} 0 {3.3*(1-((code>>i)&1))}\n" for i in range(nbits))
    return pins, vs

def deck(corner, temp, corep="", dacp="", const=128, ptat=32, mismatch=0, seed=None):
    cpins, cvs = dac_lines(const, "s", 8)
    tpins, tvs = dac_lines(ptat, "t", 6)
    T = temp + 273.15; h = math.log(T / T0) - 1 + T0 / T
    prints = ""
    for i in range(0, len(KEYS), 8):
        prints += "print " + " ".join(KEYS[i:i+8]) + "\n"
    return (hdr(LIB[corner], temp, mismatch, seed) + INC +
            f"Vdd vdd 0 3.3\nXbg vdd 0 vref ibp ibn icp1 icn2 bg092_audit{corep}\n{LOADS}"
            f"Xdac vdd 0 vref {cpins} bg092_dac_audit{dacp}\n{cvs}"
            f"Xptat vdd 0 vrefpt xbg.pg xbg.vbc {tpins} bg090_ptat\n{tvs}"
            f"Vs_ptat vrefpt vref 0\nBcurv vdd vrefcu I={{-{C_RATIO:.8g}*{h:.8g}*i(vsibp)}}\n"
            f"Vs_curv vrefcu vref 0\n"
            f".nodeset v(vref)=1.216 v(xbg.nt1)=0.71 v(xbg.nt2)=0.71 v(xbg.pg)=2.36 "
            f"v(xdac.vr)=1.216 v(xdac.gp)=2.4 v(xdac.na)=0.67 v(xdac.nb)=0.67 v(xdac.gn)=0.67 "
            f"v(xdac.gnb)=0.67 v(xdac.nbc)=1.53 v(xdac.gpc)=1.70 v(xdac.tail)=0.35 v(xdac.dl)=2.5 "
            f"v(xptat.na)=0.67 v(xptat.nb)=0.67 v(xptat.gn)=0.67 v(xptat.gnb)=0.67 v(xptat.nbc)=1.53\n"
            f".control\nop\n{prints}.endc\n.end\n")

VAR = {  # name: (core params, dac params)
 "A_cur_W9": ("", ""),
 "B_dacW12_undo": ("", " standw=6u"),
 "C_dacW8p5": ("", " standw=4.25u"),
 "E_R2dn_W12": (" r2len=567u", " standw=6u"),
 "F_R1up_W12": (" r1len=58u", " standw=6u"),
 "G_R2up_W9": (" r2len=589u", ""),
 "H_Rprop_W9": (" r1len=58.08u r2len=589u", ""),
 "I_seed2off": (" seed2len=20000u", ""),
}
def jobs_phase1():
    J = []
    for c in ("tt", "ss", "ff"):
        for t in (-40, 27, 85, 105):
            J.append((f"A_cur_W9_{c}_{t}", c, t, "A_cur_W9", 128, 32))
    for v in ("B_dacW12_undo", "C_dacW8p5", "E_R2dn_W12", "F_R1up_W12", "G_R2up_W9", "H_Rprop_W9", "I_seed2off"):
        for c in ("tt", "ss", "ff"):
            for t in (27, 85):
                J.append((f"{v}_{c}_{t}", c, t, v, 128, 32))
    for v in ("C_dacW8p5", "E_R2dn_W12", "F_R1up_W12"):  # box temps for key candidates
        for c in ("tt", "ss", "ff"):
            for t in (-40, 105):
                J.append((f"{v}_{c}_{t}", c, t, v, 128, 32))
    # servo offset injection (voff adds to sin2 gate = nt1 side)
    for c, vo in (("tt", -0.005), ("tt", -0.001), ("tt", 0.001), ("tt", 0.005), ("ss", 0.005), ("ff", 0.005)):
        J.append((f"voff{vo:+.3f}_{c}_27", c, 27, f"VOFF{vo}", 128, 32))
    # code extremes / sensitivities, current config
    for c in ("tt", "ss", "ff"):
        for code in (0, 255):
            J.append((f"A_cur_W9_{c}_27_c{code}", c, 27, "A_cur_W9", code, 32))
    for c in ("tt", "ss", "ff"):
        for pc in (0, 63):
            for t in (27, 85):
                J.append((f"A_cur_W9_{c}_{t}_p{pc}", c, t, "A_cur_W9", 128, pc))
    for seed in range(101, 107):  # mismatch internal probes tt27, current config
        J.append((f"A_mis_tt_27_s{seed}", "tt", 27, "A_cur_W9", 128, 32, 1, seed))
    return J

def run_one(job):
    name, c, t, v, const, ptat = job[:6]
    mismatch, seed = (job[6], job[7]) if len(job) > 6 else (0, None)
    if v.startswith("VOFF"):
        corep, dacp = f" voff={float(v[4:])}", ""
    else:
        corep, dacp = VAR[v]
    (M / f"decks/{name}.spice").write_text(deck(c, t, corep, dacp, const, ptat, mismatch, seed))
    logf = M / f"logs/{name}.log"
    if logf.exists() and "v(vref) =" in logf.read_text():
        out = logf.read_text()
    else:
        try:
            r = subprocess.run([NG, "-b", str(M / f"decks/{name}.spice")],
                               capture_output=True, text=True, timeout=600)
            out = r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            out = "TIMEOUT"
        logf.write_text(out)
    d = {}
    for k in KEYS:
        mm = re.search(re.escape(k) + r'\s*=\s*([-+.0-9eE]+)', out)
        d[k] = float(mm.group(1)) if mm else None
    d["converged"] = d["v(vref)"] is not None
    return name, d

def run_jobs(J):
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        return dict(ex.map(run_one, J))

def derive(d, temp):
    g = lambda k: d[k]
    u = 1e6
    o = {}
    o["vref_V"] = g("v(vref)"); o["offset_mV"] = (g("v(vref)") - 1.216) * 1e3
    o["idd_uA"] = -g("i(vdd)") * u
    o["nt1_mV"] = g("v(xbg.nt1)") * 1e3; o["nt2_mV"] = g("v(xbg.nt2)") * 1e3
    o["servo_nt1_minus_nt2_uV"] = (g("v(xbg.nt1)") - g("v(xbg.nt2)")) * 1e6
    o["pg_V"] = g("v(xbg.pg)"); o["vsg_mirror_V"] = 3.3 - g("v(xbg.pg)")
    o["vbc_V"] = g("v(xbg.vbc)"); o["nb_V"] = g("v(xbg.nb)"); o["nn_V"] = g("v(xbg.nn)")
    o["st_V"] = g("v(xbg.st)")
    for q, n in (("q1", 1), ("q2", 8), ("q3", 1)):
        ic, ib, ie = I(d,f"xbg.vs_{q}c"), I(d,f"xbg.vs_{q}b"), I(d,f"xbg.vs_{q}e")
        o[f"{q}_Ic_uA"] = ic * u; o[f"{q}_Ib_nA"] = ib * 1e9; o[f"{q}_Ie_uA"] = ie * u
        o[f"{q}_Ic_per_dev_uA"] = ic * u / n; o[f"{q}_beta"] = ic / ib if ib else None
        o[f"{q}_kcl_ie_minus_ic_ib_nA"] = (ie - ic - ib) * 1e9
    o["Veb1_V"] = g("v(xbg.nt1)"); o["Veb2_V"] = g("v(xbg.e2)"); o["Veb3_V"] = g("v(xbg.e3)")
    o["dVeb_mV"] = (g("v(xbg.nt1)") - g("v(xbg.e2)")) * 1e3
    vt = VT(temp)
    o["Vt_mV"] = vt * 1e3; o["Vt_ln8_mV"] = vt * math.log(8) * 1e3
    icr = I(d,"xbg.vs_q1c") / (I(d,"xbg.vs_q2c") / 8)
    ier = I(d,"xbg.vs_q1e") / (I(d,"xbg.vs_q2e") / 8)
    o["Ic_ratio_q1_q2per"] = icr; o["Ie_ratio_q1_q2per"] = ier
    o["Vt_ln_Ic_ratio_mV"] = vt * math.log(icr) * 1e3
    o["Vt_ln_Ie_ratio_mV"] = vt * math.log(ier) * 1e3
    o["dVeb_resid_vs_VtlnIc_uV"] = (g("v(xbg.nt1)") - g("v(xbg.e2)") - vt * math.log(icr)) * 1e6
    for r, drop in (("r1", g("v(xbg.nt2)") - g("v(xbg.e2)")), ("r2", g("v(vref)") - g("v(xbg.e3)"))):
        i = I(d,f"xbg.vs_{r}")
        o[f"{r}_I_uA"] = i * u; o[f"{r}_drop_mV"] = drop * 1e3
        o[f"{r}_eff_kohm"] = drop / i / 1e3 if i else None
    o["R2_R1_ratio"] = o["r2_eff_kohm"] / o["r1_eff_kohm"]
    for b in "b1 b2 b3 b6 b7 b8 b9".split():
        o[f"branch_{b}_uA"] = I(d,f"xbg.vs_{b}") * u
    o["seed2_nA"] = I(d,"xbg.vs_seed2") * 1e9
    o["dac_stand_nA"] = I(d,"xdac.vs_stand") * 1e9
    o["dac_sink_nA"] = I(d,"xdac.vs_sink") * 1e9
    o["dac_net_nA"] = o["dac_stand_nA"] - o["dac_sink_nA"]
    o["dac_pref_nA"] = I(d,"xdac.vs_pref") * 1e9
    o["ptat_net_nA"] = g("i(vs_ptat)") * 1e9
    o["curv_nA"] = g("i(vs_curv)") * 1e9
    o["seedA_nA"] = I(d,"xbg.vs_seedA") * 1e9
    o["seedB_nA"] = I(d,"xbg.vs_seedB") * 1e9
    o["seedC_nA"] = I(d,"xbg.vs_seedC") * 1e9
    o["clamp_nA"] = I(d,"xbg.vs_clamp") * 1e9
    o["seedd_nA"] = I(d,"xbg.vs_seedd") * 1e9
    o["det_nA"] = I(d,"xbg.vs_det") * 1e9
    o["sup_nA"] = I(d,"xbg.vs_sup") * 1e9
    # KCL residuals (nA): nt1, nt2, vref (Rref load vref/100meg included)
    o["kcl_nt1_nA"] = (I(d,"xbg.vs_b1") + I(d,"xbg.vs_seed2") + I(d,"xbg.vs_seedA")
                       - I(d,"xbg.vs_q1e")) * 1e9
    o["kcl_nt2_nA"] = (I(d,"xbg.vs_b2") + I(d,"xbg.vs_seedB") - I(d,"xbg.vs_r1")) * 1e9
    o["kcl_vref_nA"] = (I(d,"xbg.vs_b3") + o["dac_net_nA"] * 1e-9 + g("i(vs_ptat)")
                        + g("i(vs_curv)") + I(d,"xbg.vs_seedC") - I(d,"xbg.vs_r2")
                        - I(d,"xbg.vs_seed2") - g("v(vref)") / 100e6) * 1e9
    # servo operating point
    for s in "stail sin1 sin2 sfd1 sfd2 snc1 snc2 spc1 spc2 outd".split():
        o[f"servo_{s}_uA"] = I(d,f"xbg.vs_{s}") * u
    for n in "stt snd1 snd2 sna pgd sno snb x1 x2 x3 clm seedm".split():
        o[f"v_{n}_V"] = g(f"v(xbg.{n})")
    o["mirror_Vsd_b1_V"] = 3.3 - g("v(xbg.x1)")
    o["casc_Vsd_b1_V"] = g("v(xbg.x1)") - g("v(xbg.nt1)")
    o["mirror_Vsd_b3_V"] = 3.3 - g("v(xbg.x3)")
    o["casc_Vsd_b3_V"] = g("v(xbg.x3)") - g("v(vref)")
    o["pg_kcl_nA"] = (I(d,"xbg.vs_spc2") + I(d,"xbg.vs_clamp")
                      - I(d,"xbg.vs_outd") - I(d,"xbg.vs_seedd")) * 1e9
    # first-order vref attribution [E on M]: vref = Veb3 + Ie3*R2eff
    R2 = o["r2_eff_kohm"] * 1e3
    o["ideal_Veb3_plus_R2R1_Vtln8_V"] = o["Veb3_V"] + o["R2_R1_ratio"] * vt * math.log(8)
    o["resid_vs_ideal_mV"] = (o["vref_V"] - o["ideal_Veb3_plus_R2R1_Vtln8_V"]) * 1e3
    o["attr_dVeb_excess_mV"] = o["R2_R1_ratio"] * (o["dVeb_mV"] - o["Vt_ln8_mV"])
    o["attr_Ie3_minus_Ie2_mV"] = R2 * (I(d,"xbg.vs_q3e") - I(d,"xbg.vs_q2e")) * 1e3
    comp = {"b3_minus_b2": I(d,"xbg.vs_b3") - I(d,"xbg.vs_b2"),
            "dac_net": o["dac_net_nA"] * 1e-9, "ptat_net": g("i(vs_ptat)"),
            "curv": g("i(vs_curv)"), "minus_seed2": -I(d,"xbg.vs_seed2"),
            "seedC_minus_Rrefload": I(d,"xbg.vs_seedC") - g("v(vref)") / 100e6}
    o["attr_Ie3_components_mV"] = {k: R2 * v * 1e3 for k, v in comp.items()}
    o["attr_check_mV"] = o["attr_dVeb_excess_mV"] + o["attr_Ie3_minus_Ie2_mV"]
    o["attr_dVeb_from_Ic_ratio_mV"] = o["R2_R1_ratio"] * (o["Vt_ln_Ic_ratio_mV"] - o["Vt_ln8_mV"])
    o["attr_dVeb_resid_EarlyRB_mV"] = o["R2_R1_ratio"] * o["dVeb_resid_vs_VtlnIc_uV"] / 1e3
    o["beta_mismatch_dVeb_uV"] = vt * math.log(icr / ier) * 1e6
    o["Ib2_through_R1_counterfactual_mV"] = I(d,"xbg.vs_q2b") * o["r1_eff_kohm"] * 1e6
    o["Ib3_through_R2_counterfactual_mV"] = I(d,"xbg.vs_q3b") * o["r2_eff_kohm"] * 1e6
    o["Ie_over_Ic_q1"] = g("v(vref)") * 0 + o["q1_Ie_uA"] / o["q1_Ic_uA"]
    return o

def main():
    J = jobs_phase1()
    print(f"phase1 decks {len(J)}", flush=True)
    raw = run_jobs(J)
    bad = [k for k, v in raw.items() if not v["converged"]]
    print("nonconverged", bad, flush=True)
    der = {}
    for name, c, t, v, const, ptat in [j[:6] for j in J]:
        if raw[name]["converged"]:
            der[name] = derive(raw[name], t)
    # variant/corner summaries
    def get(v, c, t): return der.get(f"{v}_{c}_{t}")
    summ = {}
    for v in VAR:
        summ[v] = {}
        for c in ("tt", "ss", "ff"):
            d27, d85 = get(v, c, 27), get(v, c, 85)
            if not d27: continue
            s = {"offset27_mV": d27["offset_mV"], "idd27_uA": d27["idd_uA"],
                 "pg27_V": d27["pg_V"], "servo_off27_uV": d27["servo_nt1_minus_nt2_uV"]}
            if d85:
                s["slope27_85_uVK"] = (d85["vref_V"] - d27["vref_V"]) / 58 * 1e6
                s["dVeb3_slope_uVK"] = (d85["Veb3_V"] - d27["Veb3_V"]) / 58 * 1e6
                s["dIe3R2_slope_uVK"] = ((d85["vref_V"] - d85["Veb3_V"])
                                         - (d27["vref_V"] - d27["Veb3_V"])) / 58 * 1e6
            temps = [get(v, c, t) for t in (-40, 27, 85, 105)]
            if all(temps):
                vs = [x["vref_V"] for x in temps]
                s["vref_by_temp"] = {str(t): x["vref_V"] for t, x in zip((-40, 27, 85, 105), temps)}
                s["box_ppmK_nominal_midcode"] = (max(vs) - min(vs)) / 1.216 / 145 * 1e6
                s["maxerr_mV_nominal_midcode"] = max(abs(x - 1.216) for x in vs) * 1e3
            summ[v][c] = s
    # LSBs
    lsb = {}
    for c in ("tt", "ss", "ff"):
        v0 = der[f"A_cur_W9_{c}_27_c0"]["vref_V"]; v255 = der[f"A_cur_W9_{c}_27_c255"]["vref_V"]
        vm = der[f"A_cur_W9_{c}_27"]["vref_V"]
        lsb[c] = {"const_LSB_mV_per_code": (v0 - v255) / 255 * 1e3,
                  "code0_corr_mV": (v0 - vm) * 1e3, "code255_corr_mV": (v255 - vm) * 1e3}
    for c in ("tt", "ss", "ff"):
        sl = {}
        for pc in (0, 32, 63):
            a = der[f"A_cur_W9_{c}_27"] if pc == 32 else der[f"A_cur_W9_{c}_27_p{pc}"]
            b = der[f"A_cur_W9_{c}_85"] if pc == 32 else der[f"A_cur_W9_{c}_85_p{pc}"]
            sl[pc] = (b["vref_V"] - a["vref_V"]) / 58 * 1e6
        lsb[c]["ptat_slope_by_code_uVK"] = {str(k): v for k, v in sl.items()}
        lsb[c]["ptat_LSB_uVK_per_code"] = (sl[0] - sl[63]) / 63  # slope falls as code rises
        lsb[c]["ptat_const_LSB_mV_per_code_27"] = (
            der[f"A_cur_W9_{c}_27_p0"]["vref_V"] - der[f"A_cur_W9_{c}_27_p63"]["vref_V"]) / 63 * 1e3
    # required nominal codes per variant/corner [E on M]
    req = {}
    for v in VAR:
        req[v] = {}
        for c in ("tt", "ss", "ff"):
            if c not in summ[v]: continue
            s = summ[v][c]
            plsb = lsb.get(c, {}).get("ptat_LSB_uVK_per_code", lsb["tt"]["ptat_LSB_uVK_per_code"])
            preq = 32 + s.get("slope27_85_uVK", 0) / plsb
            # joint: ptat code change also shifts vref27 by -dcode*ptat_const_LSB
            req[v][c] = {
                "const_code_req_nominal": 128 + (s["offset27_mV"]
                    - (preq - 32) * lsb[c]["ptat_const_LSB_mV_per_code_27"])
                    / lsb[c]["const_LSB_mV_per_code"],
                "ptat_code_req_nominal": preq}
    # phase 2: retrim verification for R variants tt/ss, predicted codes, 4 temps
    J2 = []
    for v in ("E_R2dn_W12", "F_R1up_W12"):
        for c in ("tt", "ss"):
            cc = round(req[v][c]["const_code_req_nominal"])
            pc = round(req[v][c]["ptat_code_req_nominal"])
            for t in (-40, 27, 85, 105):
                J2.append((f"{v}_{c}_{t}_trimC{cc}P{pc}", c, t, v, cc, pc))
    print(f"phase2 decks {len(J2)}", flush=True)
    raw2 = run_jobs(J2); raw.update(raw2)
    for name, c, t, v, const, ptat in J2:
        if raw[name]["converged"]: der[name] = derive(raw[name], t)
    retrim = {}
    for v in ("E_R2dn_W12", "F_R1up_W12"):
        retrim[v] = {}
        for c in ("tt", "ss"):
            cc = round(req[v][c]["const_code_req_nominal"]); pc = round(req[v][c]["ptat_code_req_nominal"])
            vs = [der[f"{v}_{c}_{t}_trimC{cc}P{pc}"]["vref_V"] for t in (-40, 27, 85, 105)]
            retrim[v][c] = {"const_code": cc, "ptat_code": pc,
                "err_mV_by_temp": {str(t): (x - 1.216) * 1e3 for t, x in zip((-40, 27, 85, 105), vs)},
                "maxerr_mV": max(abs(x - 1.216) for x in vs) * 1e3,
                "box_ppmK": (max(vs) - min(vs)) / 1.216 / 145 * 1e6,
                "idd27_uA": der[f"{v}_{c}_27_trimC{cc}P{pc}"]["idd_uA"]}
    # voff gain
    voff = {}
    base = der["A_cur_W9_tt_27"]["vref_V"]
    for vo in (-0.005, -0.001, 0.001, 0.005):
        voff[f"tt_{vo:+.3f}"] = {"dvref_mV": (der[f"voff{vo:+.3f}_tt_27"]["vref_V"] - base) * 1e3,
            "gain_mV_per_mV": (der[f"voff{vo:+.3f}_tt_27"]["vref_V"] - base) / vo,
            "nt1_nt2_uV": der[f"voff{vo:+.3f}_tt_27"]["servo_nt1_minus_nt2_uV"]}
    for c in ("ss", "ff"):
        voff[f"{c}_+0.005"] = {"dvref_mV": (der[f"voff+0.005_{c}_27"]["vref_V"]
                                            - der[f"A_cur_W9_{c}_27"]["vref_V"]) * 1e3}
    # saturation / optimum shift scan [E]
    mc = json.load(open(REC / "mission091_bg_por/results/mc091.json"))
    def phi_tail(z): return 0.5 * math.erfc(z / math.sqrt(2))
    scan = {}
    bases = {
        "nominal_corner_sigma9.5_089": {c: (summ["A_cur_W9"][c]["offset27_mV"], 9.5) for c in ("tt", "ss", "ff")},
        "nominal_corner_sigma11.44_063via089": {c: (summ["A_cur_W9"][c]["offset27_mV"], 11.44) for c in ("tt", "ss", "ff")},
        "mc091_n6_mean_sigma": {c: (mc[f"mis_{c}"]["untrim_err27_mean_mV"],
                                    mc[f"mis_{c}"]["untrim_err27_sigma_mV"]) for c in ("tt", "ss", "ff")},
    }
    for bname, bc in bases.items():
        rows = []
        for shift10 in range(-60, 41, 5):
            shift = shift10 / 10
            tails = {}
            for c, (mu, sg) in bc.items():
                hi = -lsb[c]["code255_corr_mV"] + 1.824   # offset above this saturates code255
                lo = -(lsb[c]["code0_corr_mV"] + 1.824)   # offset below this saturates code0
                tails[c] = (phi_tail((hi - mu - shift) / sg) + phi_tail((mu + shift - lo) / sg)) * 100
            rows.append({"shift_mV": shift, "tail_pct_by_corner": tails,
                         "max_tail_pct": max(tails.values())})
        best = min(rows, key=lambda r: r["max_tail_pct"])
        at0 = [r for r in rows if r["shift_mV"] == 0][0]
        scan[bname] = {"at_current_shift0": at0, "optimum": best,
                       "rows_-3_to_+2": [r for r in rows if -3 <= r["shift_mV"] <= 2]}
    # MC code shift prediction per variant [E on M sample]
    mcshift = {}
    for v in VAR:
        mcshift[v] = {}
        for c in ("tt", "ss", "ff"):
            dc = req[v][c]["const_code_req_nominal"] - req["A_cur_W9"][c]["const_code_req_nominal"]
            dp = req[v][c]["ptat_code_req_nominal"] - req["A_cur_W9"][c]["ptat_code_req_nominal"]
            codes = [s["const"] + dc for s in mc[f"mis_{c}"]["per_seed"]]
            pcodes = [s["ptat"] + dp for s in mc[f"mis_{c}"]["per_seed"]]
            mcshift[v][c] = {"d_const_code": dc, "d_ptat_code": dp,
                "const_code_mean_pred": statistics.mean(codes),
                "const_code_range_pred": [min(codes), max(codes)],
                "ptat_code_mean_pred": statistics.mean(pcodes),
                "ptat_code_range_pred": [min(pcodes), max(pcodes)],
                "n_sample_const_sat": sum(1 for x in codes if x < 0 or x > 255),
                "n_sample_ptat_sat": sum(1 for x in pcodes if x < 0 or x > 63)}
    mis = {}
    rows = [der[f"A_mis_tt_27_s{seed}"] for seed in range(101, 107)]
    def corr(xs, ys):
        mx, my = statistics.mean(xs), statistics.mean(ys)
        return (sum((x-mx)*(y-my) for x, y in zip(xs, ys))
                / math.sqrt(sum((x-mx)**2 for x in xs) * sum((y-my)**2 for y in ys)))
    offs = [r["offset_mV"] for r in rows]; serv = [r["servo_nt1_minus_nt2_uV"] / 1e3 for r in rows]
    mis = {"n": 6, "offset_mV": offs, "servo_nt1_nt2_mV": serv,
           "offset_mean_mV": statistics.mean(offs), "offset_sigma_mV": statistics.stdev(offs),
           "servo_sigma_mV": statistics.stdev(serv),
           "corr_offset_servo": corr(offs, serv),
           "pred_offset_from_servo_mV": [-9.68 * x for x in serv],
           "beta_q1": [r["q1_beta"] for r in rows], "beta_q2": [r["q2_beta"] for r in rows],
           "branch_b1_uA": [r["branch_b1_uA"] for r in rows],
           "branch_b2_uA": [r["branch_b2_uA"] for r in rows],
           "branch_b3_uA": [r["branch_b3_uA"] for r in rows],
           "dac_net_nA": [r["dac_net_nA"] for r in rows],
           "ptat_net_nA": [r["ptat_net_nA"] for r in rows],
           "seed2_nA": [r["seed2_nA"] for r in rows]}
    out = {"meta": {"decks_phase1": len(J), "decks_phase2": len(J2),
                    "nonconverged": bad, "target_V": 1.216,
                    "labels": "M measured deck, E arithmetic on M, U unqualified"},
           "derived": der, "variant_summary": summ, "lsb": lsb, "required_codes": req,
           "retrim_R_variants": retrim, "voff_injection": voff,
           "saturation_scan": scan, "mc_code_shift_pred": mcshift, "mismatch_probes_tt27": mis}
    json.dump(out, open(M / "results/audit092.json", "w"), indent=1)
    # console digest
    for v in VAR:
        for c in ("tt", "ss", "ff"):
            if c in summ[v]:
                s = summ[v][c]
                print(v, c, f"off27={s['offset27_mV']:+.2f}mV slope={s.get('slope27_85_uVK', float('nan')):+.2f}uV/K "
                      f"idd={s['idd27_uA']:.2f}uA reqC={req[v][c]['const_code_req_nominal']:.1f} "
                      f"reqP={req[v][c]['ptat_code_req_nominal']:.1f} box={s.get('box_ppmK_nominal_midcode', float('nan')):.2f}")
    print("LSB", json.dumps(lsb, indent=1))
    print("RETRIM", json.dumps(retrim, indent=1))
    print("VOFF", json.dumps(voff, indent=1))
    for k, v in scan.items():
        print("SCAN", k, "cur max%", v["at_current_shift0"]["max_tail_pct"],
              v["at_current_shift0"]["tail_pct_by_corner"],
              "opt shift", v["optimum"]["shift_mV"], "max%", v["optimum"]["max_tail_pct"])
    print("MIS", json.dumps(mis, indent=1))
    print("AUDIT092_DONE")

if __name__ == "__main__":
    main()
