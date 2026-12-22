#!/usr/bin/env python3
"""MISSION005 P1: exact W40/L1.5 wide-swing cascode 1:4 GF180 qualification.

Exact cell (mission004 WS_L1p5_W40): unit bottom+cascode W=40um (4x10um), L=1.5um,
ref=1 unit, out=4 units (16x10um), Vb generator diode W=10um (1x10) L=1.5um @Igen.
Bottom gates = ref top node; cascode gates = Vb. nfet_03v3, par=m (model mismatch
area par_weff=par*(w-par_w), so par=m is required for correct mismatch sigma).
Targets (not relaxed): Iref=100uA, Iout=400uA @Vout=1.65V, |err|<=2%, Rout>=500kohm
(+-250mV secant about 1.65V, cross-checked +-25/+-50mV), Vov(bottom,cascode)<=300mV.
Compliance reported explicitly (no numeric compliance target was given):
comp98/comp99/comp_err2 (interp), compSat_est=Vmid,out+Vov,cas, comp_Rout500
(lowest Vout with sustained local Rout>=500k), saturation margins Vds-Vdsat.

Matrix (bounded, hard cap 150 ngspice invocations, early stop on nominal
reproduction failure / repeated parse failure / identical MC samples):
 PVT full factorial 27 = corner{typical,ss,ff} x VDD{3.0,3.3,3.6} x T{-40,27,125}
 Igen sensitivity 6 = {50,75,100,125}u tt + 75u @ ss/125C, ff/-40C
 compliance fine sweep 5 = tt27, ss-40, ss125, ff-40, ff125 (VDD3.3)
 startup transient 10 (ramp/load/corner/resistor-fed variants)
 mismatch MC 50 tt/3.3/27 + 30 ss/3.0/125 (sw_stat_mismatch=1, global off, par=m)
Total planned 128 decks.
"""
import subprocess, re, json, os, math, statistics as st, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
NG = os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")
PDK = os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice")
M004 = os.path.join(os.path.dirname(ROOT), "mission004", "cascode_elec", "results.json")
CAP = 150
B = {"cap": CAP, "invocations": 0, "op_points": 0, "tran_decks": 0, "log": [], "early_stop": None}

def run(name, deck, n_op=0, tran=False):
    assert B["invocations"] < CAP, "BUDGET CAP 150"
    with open(f"{ROOT}/decks/{name}.spice", "w") as f: f.write(deck)
    p = subprocess.run([NG, "-b", f"{ROOT}/decks/{name}.spice"],
                       capture_output=True, text=True, timeout=180, cwd=ROOT)
    B["invocations"] += 1; B["op_points"] += n_op; B["tran_decks"] += 1 if tran else 0
    B["log"].append({"name": name, "op_points": n_op, "tran": tran, "rc": p.returncode})
    with open(f"{ROOT}/logs/{name}.log", "w") as f: f.write(p.stdout + p.stderr)
    return p.stdout + p.stderr

def dev(name, d, g, s, wf, m):
    return f"X{name} {d} {g} {s} 0 nfet_03v3 w={wf:g}u l=1.5u m={m} par={m}"

def circuit():
    # exact W40: unit 4x10, out 16x10, gen 1x10
    return [dev("gen", "vb", "vb", 0, 10, 1),
            dev("cref", "top", "vb", "midr", 10, 4),
            dev("bref", "midr", "top", 0, 10, 4),
            dev("cout", "out", "vb", "mido", 10, 16),
            dev("bout", "mido", "top", 0, 10, 16)]

PRINT = ("v(vb) v(top) v(midr) v(mido) i(vout) i(vdd) "
         "@m.xbref.m0[vth] @m.xbref.m0[vdsat] @m.xbout.m0[vth] @m.xbout.m0[vdsat] "
         "@m.xbout.m0[gm] @m.xbout.m0[gds] @m.xbout.m0[id] "
         "@m.xcout.m0[vth] @m.xcout.m0[vdsat] @m.xcout.m0[gm] @m.xcout.m0[gds] @m.xcout.m0[id]")

def op_deck(corner="typical", temp=27, vdd=3.3, vouts=(1.65,), igen=100e-6, mismatch=False):
    s = ["mission005_ws_w40_l1p5", f".include {PDK}/design.ngspice",
         ".options numdgt=10 abstol=1e-13"]
    if mismatch: s.append(".param sw_stat_mismatch=1")  # global stays 0 (design.ngspice)
    s += [f".lib {PDK}/sm141064.ngspice {corner}", f".options temp={temp}",
          f"Vdd vdd 0 {vdd}", "Iref vdd top 0.0001", f"Igen vdd vb {igen:g}"]
    s += circuit()
    s += [f"Vout out 0 {vouts[0]}", ".control"]
    for v in vouts:
        s += [f"alter Vout = {v}", "op", f"echo PT {v}", f"print {PRINT}"]
    return "\n".join(s + [".endc", ".end"]) + "\n"

def parse(out):
    pts, cur = {}, None
    for line in out.splitlines():
        m = re.match(r"PT ([\d.eE+-]+)", line.strip())
        if m: cur = float(m.group(1)); pts[cur] = {}; continue
        m = re.match(r"([\w@.\[\]()]+) = ([-\d.eE+]+)", line.strip())
        if m and cur is not None: pts[cur][m.group(1)] = float(m.group(2))
    return pts

def interp_cross(vs, Is, thr):
    if Is[0] >= thr: return vs[0]  # at/below sweep start: upper bound
    for k in range(len(vs) - 1):
        if Is[k] < thr <= Is[k + 1]:
            return vs[k] + (thr - Is[k]) / (Is[k + 1] - Is[k]) * (vs[k + 1] - vs[k])
    return None

def metrics(pts):
    q = pts[1.65]; i = -q["i(vout)"]
    vov_b = (q["v(top)"] - q["@m.xbref.m0[vth]"]) * 1e3
    vov_c = ((q["v(vb)"] - q["v(mido)"]) - q["@m.xcout.m0[vth]"]) * 1e3
    d = dict(iout_uA=i * 1e6, err_pct=(i / 400e-6 - 1) * 100,
             vb_V=q["v(vb)"], vtop_V=q["v(top)"], vmid_ref_V=q["v(midr)"], vmid_out_V=q["v(mido)"],
             vov_bottom_mV=vov_b, vov_cas_mV=vov_c, vov_max_mV=max(vov_b, vov_c),
             vth_bottom_V=q["@m.xbref.m0[vth]"], vth_cas_V=q["@m.xcout.m0[vth]"],
             vdsat_bottom_mV=q["@m.xbout.m0[vdsat]"] * 1e3,
             vdsat_cas_mV=q["@m.xcout.m0[vdsat]"] * 1e3,
             sat_margin_bottom_mV=(q["v(mido)"] - q["@m.xbout.m0[vdsat]"]) * 1e3,
             sat_margin_cas_mV=((1.65 - q["v(mido)"]) - q["@m.xcout.m0[vdsat]"]) * 1e3,
             gm_id_bottom=q["@m.xbout.m0[gm]"] / q["@m.xbout.m0[id]"],
             rout_pred_kohm=q["@m.xcout.m0[gm]"] / (q["@m.xcout.m0[gds]"] * q["@m.xbout.m0[gds]"]) / 1e3)
    for dv in (0.025, 0.05, 0.25):
        a, b = round(1.65 - dv, 4), round(1.65 + dv, 4)
        if a in pts and b in pts:
            di = (-pts[b]["i(vout)"]) - (-pts[a]["i(vout)"])
            d[f"Rout_{int(dv*1000)}mV_kohm"] = 2 * dv / di / 1e3 if di > 0 else None
    d["Rout_kohm"] = d.get("Rout_250mV_kohm")
    vs = sorted(pts); Is = [-pts[v]["i(vout)"] for v in vs]
    d["compliance_98pct_V"] = interp_cross(vs, Is, 0.98 * i)
    d["compliance_99pct_V"] = interp_cross(vs, Is, 0.99 * i)
    d["compliance_err2pct_V"] = interp_cross(vs, Is, 392e-6)
    d["compliance_sat_est_V"] = q["v(mido)"] + vov_c / 1e3
    d["sweep_uA"] = {str(v): -pts[v]["i(vout)"] * 1e6 for v in vs}
    d["pass"] = bool(abs(d["err_pct"]) <= 2 and (d["Rout_kohm"] or 0) >= 500
                     and d["vov_max_mV"] <= 300)
    d["fail_reasons"] = [r for r, bad in
                         [("err>2%", abs(d["err_pct"]) > 2),
                          ("Rout<500k", (d["Rout_kohm"] or 0) < 500),
                          ("Vov>300mV", d["vov_max_mV"] > 300)] if bad]
    return d

PVT_V = [0.1, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.6, 0.8, 1.0, 1.2, 1.4,
         1.6, 1.625, 1.65, 1.675, 1.7, 1.9, 2.0, 2.5]
res = {"mission": "MISSION005 P1 exact W40/L1.5 wide-swing cascode 1:4 GF180 qualification",
       "cell": dict(topo="wide-swing cascode NMOS sink 1:4", L_um=1.5, Wunit_um=40,
                    unit_fingers="4x10", Wcas_unit_um=40, cas_fingers="4x10",
                    Wgen_um=10, gen_fingers="1x10", ref_units=1, out_units=4,
                    out_fingers="16x10", gate_area_um2=615, extra_branch_uA=100,
                    device="nfet_03v3 m=par (par=m for mismatch area scaling)"),
       "targets": dict(iref_uA=100, iout_uA=400, vout_V=1.65, err_pct_max=2,
                       Rout_kohm_min=500, vov_mV_max=300,
                       compliance="explicit report, no numeric target given"),
       "pvt": {}, "igen_sens": {}, "compliance_fine": {}, "startup": {}, "mismatch": {}}

def save():
    res["budget"] = B
    with open(f"{ROOT}/results.json", "w") as f: json.dump(res, f, indent=1)

# ---------- PVT full factorial, nominal first with reproduction early-stop ----------
conds = [(c, v, t) for c in ("typical", "ss", "ff") for v in (3.0, 3.3, 3.6)
         for t in (-40, 27, 125)]
conds.sort(key=lambda x: 0 if x == ("typical", 3.3, 27) else 1)
parse_fails = 0
for corner, vdd, temp in conds:
    key = f"{corner}_V{vdd}_T{temp}"
    pts = parse(run(f"pvt_{key}", op_deck(corner, temp, vdd, PVT_V), len(PVT_V)))
    if 1.65 not in pts or len(pts) < len(PVT_V):
        parse_fails += 1; res["pvt"][key] = {"parse_fail": True, "npts": len(pts)}
        print("PARSE FAIL", key, len(pts))
        if parse_fails >= 3:
            B["early_stop"] = "3 PVT parse failures"; save(); sys.exit(2)
        continue
    m = metrics(pts); m.update(corner=corner, vdd=vdd, temp_C=temp)
    res["pvt"][key] = m
    print(f"PVT {key}: err={m['err_pct']:+.3f}% Rout={m['Rout_kohm']:.0f}k "
          f"(25mV {m.get('Rout_25mV_kohm') or -1:.0f}k) Vov={m['vov_bottom_mV']:.0f}/{m['vov_cas_mV']:.0f}mV "
          f"Vb={m['vb_V']:.3f} comp98={m['compliance_98pct_V']:.3f} compSat={m['compliance_sat_est_V']:.3f} "
          f"satMargB={m['sat_margin_bottom_mV']:.0f}mV pass={m['pass']}")
    if key == "typical_V3.3_T27":
        # mission004 exact-W40 tt: err +0.196%, Rout 1068k, comp98 0.363
        if abs(m["err_pct"] - 0.196) > 0.05 or abs(m["Rout_kohm"] / 1068 - 1) > 0.05:
            B["early_stop"] = f"nominal reproduction mismatch err={m['err_pct']} Rout={m['Rout_kohm']}"
            save(); print("EARLY STOP", B["early_stop"]); sys.exit(3)
        res["nominal_reproduction_vs_mission004"] = dict(
            m004_err_pct=0.196, m004_Rout_kohm=1068, m004_comp98_V=0.363,
            err_pct=m["err_pct"], Rout_kohm=m["Rout_kohm"], comp98_V=m["compliance_98pct_V"])
save()

# ---------- Igen sensitivity ----------
for ig, corner, temp in [(50, "typical", 27), (75, "typical", 27), (100, "typical", 27),
                          (125, "typical", 27), (75, "ss", 125), (75, "ff", -40)]:
    key = f"Igen{ig}u_{corner}_T{temp}"
    pts = parse(run(f"igen_{key}", op_deck(corner, temp, 3.3, PVT_V, igen=ig * 1e-6), len(PVT_V)))
    m = metrics(pts); m.update(igen_uA=ig, corner=corner, temp_C=temp)
    res["igen_sens"][key] = m
    print(f"IGEN {key}: Vb={m['vb_V']:.3f} err={m['err_pct']:+.3f}% Rout={m['Rout_kohm']:.0f}k "
          f"Vov={m['vov_bottom_mV']:.0f}/{m['vov_cas_mV']:.0f} comp98={m['compliance_98pct_V']:.3f} pass={m['pass']} {m['fail_reasons']}")
save()

# ---------- Compliance fine sweep ----------
FINE_V = [round(0.05 + 0.025 * k, 4) for k in range(39)] + [1.1, 1.2, 1.4, 1.65, 1.9, 2.5, 3.3]
for corner, temp in [("typical", 27), ("ss", -40), ("ss", 125), ("ff", -40), ("ff", 125)]:
    key = f"{corner}_T{temp}"
    pts = parse(run(f"comp_{key}", op_deck(corner, temp, 3.3, FINE_V), len(FINE_V)))
    m = metrics(pts); vs = sorted(pts); Is = [-pts[v]["i(vout)"] for v in vs]
    local = {}
    for k in range(1, len(vs) - 1):
        di = Is[k + 1] - Is[k - 1]
        local[vs[k]] = (vs[k + 1] - vs[k - 1]) / di / 1e3 if di > 0 else None
    # sustained Rout>=500k up to 1.65V
    comp_r = None
    for v in sorted(local):
        if v > 1.65: break
        if all((local[u] or 0) >= 500 for u in local if v <= u <= 1.65):
            comp_r = v; break
    m.update(corner=corner, temp_C=temp, compliance_Rout500_sustained_V=comp_r,
             local_Rout_kohm={str(v): local[v] for v in sorted(local)},
             Rout_at_V={str(v): local.get(v) for v in (0.3, 0.4, 0.5, 0.65, 0.8, 1.0, 1.2)},
             sat_margin_bottom_at_V={str(v): (pts[v]["v(mido)"] - pts[v]["@m.xbout.m0[vdsat]"]) * 1e3
                                     for v in vs if v in (0.3, 0.4, 0.5, 0.65, 1.0, 1.65)},
             err_at_2p5_pct=(-pts[2.5]["i(vout)"] / 400e-6 - 1) * 100,
             err_at_3p3_pct=(-pts[3.3]["i(vout)"] / 400e-6 - 1) * 100)
    res["compliance_fine"][key] = m
    print(f"COMP {key}: comp98={m['compliance_98pct_V']:.3f} comp99={m['compliance_99pct_V']:.3f} "
          f"compErr2={m['compliance_err2pct_V']:.3f} compSat={m['compliance_sat_est_V']:.3f} "
          f"compRout500={comp_r} Rout@0.4/0.5/0.65="
          f"{(local.get(0.4) or -1):.0f}/{(local.get(0.5) or -1):.0f}/{(local.get(0.65) or -1):.0f}k")
save()

# ---------- Startup transient ----------
# Rref/Rgen sized from mission004 nominal node voltages (vtop, vb at tt)
try:
    m004 = json.load(open(M004))["candidates"]["WS_L1p5_W40"]
    RREF = (3.3 - m004["vgs_bottom_V"]) / 100e-6   # vgs_bottom = v(top) for WS
    RGEN = (3.3 - m004["vb_or_top_V"]) / 100e-6
except Exception:
    RREF, RGEN = 24027.0, 21636.0
res["startup_Rref_ohm"] = RREF; res["startup_Rgen_ohm"] = RGEN

def tran_deck(corner, temp, vdd, tr, cload_pF, resistor_fed=False):
    tstop = tr + max(20e-6, 2 * tr)
    tstep = min(tr / 100, 1e-6) if tr >= 1e-6 else tr / 100
    rload = (vdd - 1.65) / 400e-6
    s = ["mission005_startup", f".include {PDK}/design.ngspice",
         ".options numdgt=10 abstol=1e-13",
         f".lib {PDK}/sm141064.ngspice {corner}", f".options temp={temp}",
         f"Vdd vdd 0 PWL(0 0 {tr:g} {vdd} {tstop:g} {vdd})"]
    if resistor_fed:
        s += [f"Rref vdd top {RREF:.1f}", f"Rgen vdd vb {RGEN:.1f}"]
    else:
        s += [f"Iref vdd top PWL(0 0 {tr:g} 0.0001 {tstop:g} 0.0001)",
              f"Igen vdd vb PWL(0 0 {tr:g} 0.0001 {tstop:g} 0.0001)"]
    # cout drain via 0V sense source; circuit() has cout drain = out -> rename
    circ = [c.replace("Xcout out ", "Xcout outd ") for c in circuit()]
    s += circ
    s += [f"Vsense out outd 0", f"Rload vdd out {rload:.1f}",
          f"Cload out 0 {cload_pF:g}p",
          ".control", f"tran {tstep:g} {tstop:g}",
          "wrdata TRANFILE time v(vdd) v(vb) v(top) v(midr) v(mido) v(out) i(vsense)",
          ".endc", ".end"]
    return "\n".join(s) + "\n", tstop

START = [("ramp0p1u_tt_C1p", "typical", 27, 3.3, 0.1e-6, 1, False),
         ("ramp1u_tt_C1p", "typical", 27, 3.3, 1e-6, 1, False),
         ("ramp10u_tt_C1p", "typical", 27, 3.3, 10e-6, 1, False),
         ("ramp100u_tt_C1p", "typical", 27, 3.3, 100e-6, 1, False),
         ("ramp1u_tt_C10p", "typical", 27, 3.3, 1e-6, 10, False),
         ("ramp1u_ss_T-40_C1p", "ss", -40, 3.3, 1e-6, 1, False),
         ("ramp1u_ff_T125_C1p", "ff", 125, 3.3, 1e-6, 1, False),
         ("ramp10u_ss_T125_V3p0_C1p", "ss", 125, 3.0, 10e-6, 1, False),
         ("Rfed_ramp1u_tt_C1p", "typical", 27, 3.3, 1e-6, 1, True),
         ("Rfed_ramp10u_ss_T125_V3p0_C1p", "ss", 125, 3.0, 10e-6, 1, True)]
for name, corner, temp, vdd, tr, cl, rfed in START:
    deck, tstop = tran_deck(corner, temp, vdd, tr, cl, rfed)
    dat = f"{ROOT}/logs/start_{name}.dat"
    deck = deck.replace("TRANFILE", dat)
    out = run(f"start_{name}", deck, 0, tran=True)
    rows = []
    if os.path.exists(dat):
        for line in open(dat):
            f_ = [float(x) for x in line.split()]
            if len(f_) == 16:   # wrdata pairs (scale,value) per vector; 1st vector is time itself
                rows.append([f_[0]] + [f_[2 * k + 3] for k in range(7)])
            elif len(f_) == 8:
                rows.append(f_)
    if len(rows) < 10:
        res["startup"][name] = {"parse_fail": True, "nrows": len(rows)}
        print("START PARSE FAIL", name, len(rows)); continue
    # cols: t vdd vb top midr mido out i(vsense)
    tail = rows[int(len(rows) * 0.9):]
    i_final = st.mean(r[7] for r in tail)
    i_peak = max(r[7] for r in rows); i_min_after = min(r[7] for r in rows if r[0] >= tr)
    def settle(band):
        # last time outside +-band of final, after t=0; settle time = that + step
        bad = [r[0] for r in rows if abs(r[7] - i_final) > band * abs(i_final)]
        return max(bad) if bad else 0.0
    m = dict(corner=corner, temp_C=temp, vdd=vdd, ramp_us=tr * 1e6, cload_pF=cl,
             resistor_fed=rfed, tstop_us=tstop * 1e6, npts=len(rows),
             iout_final_uA=i_final * 1e6, err_final_pct=(i_final / 400e-6 - 1) * 100,
             iout_peak_uA=i_peak * 1e6,
             overshoot_vs_final_pct=(i_peak / i_final - 1) * 100 if i_final else None,
             iout_min_after_ramp_uA=i_min_after * 1e6,
             settle_2pct_us=settle(0.02) * 1e6, settle_1pct_us=settle(0.01) * 1e6,
             vb_final_V=st.mean(r[2] for r in tail), vb_peak_V=max(r[2] for r in rows),
             vtop_final_V=st.mean(r[3] for r in tail), vtop_peak_V=max(r[3] for r in rows),
             vout_final_V=st.mean(r[6] for r in tail), vout_peak_V=max(r[6] for r in rows),
             latched_zero=bool(abs(i_final) < 40e-6))
    res["startup"][name] = m
    print(f"START {name}: Ifin={m['iout_final_uA']:.1f}uA err={m['err_final_pct']:+.2f}% "
          f"Ipk={m['iout_peak_uA']:.1f} ov={m['overshoot_vs_final_pct']:+.1f}% "
          f"settle2%={m['settle_2pct_us']:.2f}us settle1%={m['settle_1pct_us']:.2f}us "
          f"Vb_pk={m['vb_peak_V']:.3f} Vout_fin={m['vout_final_V']:.3f} latch0={m['latched_zero']}")
save()

# ---------- Mismatch MC ----------
for label, corner, temp, vdd, n in [("tt_V3p3_T27", "typical", 27, 3.3, 50),
                                    ("ss_V3p0_T125", "ss", 125, 3.0, 30)]:
    samp, routs, vbs = [], [], []
    for i in range(n):
        pts = parse(run(f"mc_{label}_{i:02d}",
                        op_deck(corner, temp, vdd, (1.4, 1.65, 1.9), mismatch=True), 3))
        if 1.65 not in pts:
            print("MC PARSE FAIL", label, i); continue
        m = metrics(pts)
        samp.append(m["iout_uA"]); routs.append(m["Rout_kohm"]); vbs.append(m["vb_V"])
        if i == 2 and len(set(round(x, 6) for x in samp)) == 1:
            B["early_stop"] = "MC samples identical (agauss not varying)"
            save(); print("EARLY STOP", B["early_stop"]); sys.exit(4)
    mu, sd = st.mean(samp), st.stdev(samp)
    errs = [(x / 400 - 1) * 100 for x in samp]
    mc = dict(corner=corner, temp_C=temp, vdd=vdd, n=len(samp), samples_uA=samp,
              mean_uA=mu, sigma_uA=sd, sigma_pct=sd / 400 * 100,
              sigma_rel_uncertainty_pct=100 / math.sqrt(2 * (len(samp) - 1)),
              min_uA=min(samp), max_uA=max(samp), mean_err_pct=(mu / 400 - 1) * 100,
              mean_plus_3sigma_err_pct=(mu + 3 * sd) / 400 * 100 - 100,
              mean_minus_3sigma_err_pct=(mu - 3 * sd) / 400 * 100 - 100,
              frac_within_2pct=sum(392 <= x <= 408 for x in samp) / len(samp),
              Rout_kohm_samples=routs, Rout_min_kohm=min(routs), Rout_median_kohm=st.median(routs),
              frac_Rout_ge_500k=sum(r >= 500 for r in routs) / len(routs),
              vb_mean_V=st.mean(vbs), vb_sigma_mV=st.stdev(vbs) * 1e3,
              model="sw_stat_mismatch=1, sw_stat_global=0, par=m, unseeded agauss per invocation")
    res["mismatch"][label] = mc
    print(f"MC {label}: n={mc['n']} mean={mu:.2f}uA sigma={sd:.2f}uA ({mc['sigma_pct']:.3f}%) "
          f"min-max={min(samp):.1f}-{max(samp):.1f} within2%={mc['frac_within_2pct']*100:.0f}% "
          f"mean+-3sig err {mc['mean_minus_3sigma_err_pct']:+.2f}..{mc['mean_plus_3sigma_err_pct']:+.2f}% "
          f"Rout min/med={mc['Rout_min_kohm']:.0f}/{mc['Rout_median_kohm']:.0f}k")
    save()

# ---------- summary ----------
pvt = [v for v in res["pvt"].values() if "err_pct" in v]
res["summary"] = dict(
    decks_used=B["invocations"], deck_cap=CAP, op_points=B["op_points"],
    pvt_n=len(pvt), pvt_pass=sum(v["pass"] for v in pvt),
    pvt_err_range_pct=[min(v["err_pct"] for v in pvt), max(v["err_pct"] for v in pvt)],
    pvt_Rout_min_kohm=min(v["Rout_kohm"] for v in pvt),
    pvt_Rout_min_at=min(pvt, key=lambda v: v["Rout_kohm"]).get("corner"),
    pvt_vov_max_mV=max(v["vov_max_mV"] for v in pvt),
    pvt_comp98_range_V=[min(v["compliance_98pct_V"] for v in pvt),
                        max(v["compliance_98pct_V"] for v in pvt)],
    pvt_compSat_range_V=[min(v["compliance_sat_est_V"] for v in pvt),
                         max(v["compliance_sat_est_V"] for v in pvt)],
    igen_Rout_kohm={k: v["Rout_kohm"] for k, v in res["igen_sens"].items()},
    mc={k: dict(n=v["n"], mean_uA=v["mean_uA"], sigma_pct=v["sigma_pct"],
                frac_within_2pct=v["frac_within_2pct"]) for k, v in res["mismatch"].items()},
    startup_latched_any=any(v.get("latched_zero") for v in res["startup"].values()))
save()
with open(f"{ROOT}/summary.json", "w") as f: json.dump(res["summary"], f, indent=1)
print("SUMMARY", json.dumps(res["summary"], indent=1))
print(f"DECKS {B['invocations']}/{CAP} OP {B['op_points']}")
