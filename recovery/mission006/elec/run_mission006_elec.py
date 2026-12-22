#!/usr/bin/env python3
"""Mission006 slice B: two-row R-PEX postlayout PVT/MC + generator sensitivity fix.
Bounded: cap 240 ngspice decks. Targets unchanged from mission005:
|err|<=2% (vs 400uA, or 4*Iref for tracking decks), Rout>=500k (1.4-1.9V secant),
Vov<=300mV. Extracted body reused verbatim from mission005 s2_rpex.spice
(X/C/R lines only; that deck reproduced err+0.297% Rout1066k before this run).
"""
import json, math, os, re, statistics, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.abspath(os.path.join(HERE, "..", ".."))
NG = os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")
PDK = os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice")
DECKS, LOGS = os.path.join(HERE, "decks"), os.path.join(HERE, "logs")
os.makedirs(DECKS, exist_ok=True); os.makedirs(LOGS, exist_ok=True)
CAP = 240
count = 0
SWEEP = [0.25,0.3,0.35,0.4,0.45,0.5,0.55,0.6,0.65,0.7,0.75,0.8,0.9,1.0,1.4,1.65,1.9]
MC_PTS = [1.4, 1.65, 1.9]

src = open(os.path.join(BASE, "mission005/physical/results/tworow/s2_rpex.spice")).read().splitlines()
EXTRACTED = [l for l in src if re.match(r"^[XCR]\d+ ", l)]
assert len([l for l in EXTRACTED if l.startswith("X")]) == 46, len(EXTRACTED)

def header(corner, temp, mismatch=False):
    h = ["mission006_sliceB",
         f".include {PDK}/design.ngspice",
         ".options numdgt=10 abstol=1e-13"]
    if mismatch: h.append(".param sw_stat_mismatch=1")
    h += [f".lib {PDK}/sm141064.ngspice {corner}", f".options temp={temp}"]
    return h

def control(pts, prints):
    c = [".control"]
    for v in pts:
        c += [f"alter Vout = {v}", "op", f"echo PT {v}", "print " + " ".join(prints)]
    return c + [".endc", ".end"]

EXT_PRINTS = ["v(VB)","v(TOP)","v(MIDR.t4)","v(MIDO.t18)","i(Vout)",
    "@m.x1.m0[vth]","@m.x1.m0[vdsat]","@m.x0.m0[vth]","@m.x0.m0[vdsat]",
    "@m.x0.m0[gm]","@m.x0.m0[gds]","@m.x9.m0[vth]","@m.x9.m0[vdsat]",
    "@m.x4.m0[vth]","@m.x4.m0[vdsat]","@m.x4.m0[gm]","@m.x4.m0[gds]",
    "@m.x33.m0[vth]","@m.x33.m0[vdsat]","@m.x33.m0[gm]"]
SCH_PRINTS = ["v(vb)","v(top)","v(midr)","v(mido)","i(Vout)",
    "@m.xbref.m0[vth]","@m.xbref.m0[vdsat]","@m.xbout.m0[vth]","@m.xbout.m0[vdsat]",
    "@m.xbout.m0[gm]","@m.xbout.m0[gds]","@m.xcout.m0[vth]","@m.xcout.m0[vdsat]",
    "@m.xcout.m0[gm]","@m.xcout.m0[gds]"]

def run(name, lines):
    global count
    count += 1
    assert count <= CAP, f"deck cap {CAP} exceeded"
    dp, lp = os.path.join(DECKS, name + ".spice"), os.path.join(LOGS, name + ".log")
    open(dp, "w").write("\n".join(lines) + "\n")
    r = subprocess.run([NG, "-b", dp], capture_output=True, text=True, timeout=120)
    open(lp, "w").write(r.stdout + r.stderr)
    pts, cur = {}, None
    for line in (r.stdout + r.stderr).splitlines():
        m = re.match(r"PT ([\d.]+)\s*$", line.strip())
        if m: cur = float(m.group(1)); pts[cur] = {}
        m = re.match(r"(.+?) = ([-\d.e+]+)\s*$", line.strip())
        if m and cur is not None: pts[cur][m.group(1).strip().lower()] = float(m.group(2))
    if not pts or any("i(vout)" not in p for p in pts.values()):
        raise RuntimeError(f"{name}: parse failure, see {lp}")
    return pts

def metrics(pts, iref_uA=100.0, extracted=False):
    i = {v: -p["i(vout)"] * 1e6 for v, p in pts.items()}  # uA sunk
    p = pts[1.65]
    if extracted:
        vb, top = p["v(vb)"], p["v(top)"]
        midr, mido = p["v(midr.t4)"], p["v(mido.t18)"]
        vth_b, vdsat_b = p["@m.x0.m0[vth]"], p["@m.x0.m0[vdsat]"]
        vth_c, vdsat_c = p["@m.x4.m0[vth]"], p["@m.x4.m0[vdsat]"]
        gm_b, gds_b = p["@m.x0.m0[gm]"], p["@m.x0.m0[gds]"]   # per finger
        gm_c, gds_c = p["@m.x4.m0[gm]"], p["@m.x4.m0[gds]"]
        nf = 16  # out fingers: totals = nf*per-finger
        gm_b, gds_b, gm_c, gds_c = gm_b*nf, gds_b*nf, gm_c*nf, gds_c*nf
    else:
        vb, top, midr, mido = p["v(vb)"], p["v(top)"], p["v(midr)"], p["v(mido)"]
        vth_b, vdsat_b = p["@m.xbout.m0[vth]"], p["@m.xbout.m0[vdsat]"]
        vth_c, vdsat_c = p["@m.xcout.m0[vth]"], p["@m.xcout.m0[vdsat]"]
        gm_b, gds_b = p["@m.xbout.m0[gm]"], p["@m.xbout.m0[gds]"]
        gm_c, gds_c = p["@m.xcout.m0[gm]"], p["@m.xcout.m0[gds]"]
    rout = 0.5 / ((i[1.9] - i[1.4]) * 1e-6) / 1e3  # kohm secant +-250mV
    target = 4 * iref_uA
    err = (i[1.65] / target - 1) * 100
    vov_b = (top - vth_b) * 1e3
    vov_c = (vb - mido - vth_c) * 1e3
    # compliance: comp98 interp on sweep; compRout500 = start of first segment
    # with local Rout>=500k sustained (all later segments up to 1.4V also >=500k)
    vs = sorted(i)
    comp98 = None
    for a, b in zip(vs, vs[1:]):
        if i[a] < 0.98 * i[1.65] <= i[b]:
            comp98 = a + (0.98 * i[1.65] - i[a]) * (b - a) / (i[b] - i[a]); break
    seg = {}
    for a, b in zip(vs, vs[1:]):
        if b <= 1.4 and i[b] > i[a]: seg[a] = (b - a) / ((i[b] - i[a]) * 1e-6) / 1e3
    comp_r500 = None
    for a in sorted(seg):
        if all(seg[s] >= 500 for s in seg if s >= a): comp_r500 = a; break
    rout_pred = gm_c / (gds_c * gds_b) / 1e3 if gds_b > 0 and gds_c > 0 else None
    fails = []
    if abs(err) > 2: fails.append("err")
    if rout < 500: fails.append("Rout")
    if max(vov_b, vov_c) > 300: fails.append("Vov")
    return dict(iout_uA=round(i[1.65], 3), err_pct=round(err, 4), Rout_kohm=round(rout, 1),
        vb_V=round(vb, 4), vtop_V=round(top, 4), vmid_ref_V=round(midr, 4), vmid_out_V=round(mido, 4),
        vov_bottom_mV=round(vov_b, 1), vov_cas_mV=round(vov_c, 1),
        sat_margin_bottom_mV=round((mido - vdsat_b) * 1e3, 1),
        vdsat_bottom_mV=round(vdsat_b * 1e3, 1),
        gm_cas_mS=round(gm_c * 1e3, 3), gds_bottom_mS=round(gds_b * 1e3, 4),
        gds_cas_mS=round(gds_c * 1e3, 4),
        Rout_pred_gm_ro_ro_kohm=round(rout_pred, 1) if rout_pred else None,
        comp98_V=round(comp98, 3) if comp98 else None,
        compRout500_V=comp_r500,
        local_Rout_kohm={str(k): round(v) for k, v in seg.items()},
        sweep_uA={str(k): round(v, 3) for k, v in i.items()},
        **({"gen_vth_V": round(p["@m.x33.m0[vth]"], 4),
            "gen_vov_mV": round((vb - p["@m.x33.m0[vth]"]) * 1e3, 1),
            "gen_gm_mS": round(p["@m.x33.m0[gm]"] * 1e3, 3)} if extracted else {}),
        pass_=not fails, fail_reasons=fails)

def extracted_deck(corner, temp, vdd=3.3, iref=100, igen=100, mismatch=False):
    # Mismatch decks MUST rewrite w=2000 l=300 (.option scale=5n) to physical
    # w=10u l=1.5u and drop scale: model mismatch area par_weff=par*(w-par_w)
    # uses the raw subckt w/l numbers, so scaled units make var_vth~0 and MC
    # silently returns sigma=0 (preserved: decks/evidence_mc_zero_mismatch_*).
    if mismatch:
        body = [re.sub(r"w=2000 l=300", "w=10u l=1.5u m=1 par=1", l) if l.startswith("X") else l
                for l in EXTRACTED]
        return (header(corner, temp, mismatch) +
            [f"Vdd vdd 0 {vdd}", f"Iref vdd TOP {iref}u", f"Igen vdd VB {igen}u",
             "Vout OUT 0 1.65", "Vss VSS 0 0"] + body)
    return (header(corner, temp, mismatch) +
        [f"Vdd vdd 0 {vdd}", f"Iref vdd TOP {iref}u", f"Igen vdd VB {igen}u",
         "Vout OUT 0 1.65", "Vss VSS 0 0", ".option scale=5n"] + EXTRACTED)

def schem_deck(corner="typical", temp=27, iref=100, igen=100, wgen=10, wbot_m=4,
               wcas_m=4, gen="diode", rgen=0):
    lines = header(corner, temp) + ["Vdd vdd 0 3.3", f"Iref vdd top {iref}u",
        f"Igen vdd vb {igen}u"]
    if gen == "diode":
        if rgen: lines += [f"Rgen vb vbg {rgen}", f"Xgen vbg vbg 0 0 nfet_03v3 w={wgen}u l=1.5u m=1 par=1"]
        else: lines += [f"Xgen vb vb 0 0 nfet_03v3 w={wgen}u l=1.5u m=1 par=1"]
    elif gen == "replica":  # cascode replica stack, bottom gate = ref top
        lines += ["Xgenc vb vb vx 0 nfet_03v3 w=10u l=1.5u m=4 par=4",
                  "Xgenb vx top 0 0 nfet_03v3 w=10u l=1.5u m=4 par=4"]
    elif gen == "diode_stack":  # bottom diode + cascode diode
        lines += ["Xgenc vb vb vx 0 nfet_03v3 w=10u l=1.5u m=4 par=4",
                  "Xgenb vx vx 0 0 nfet_03v3 w=10u l=1.5u m=4 par=4"]
    lines += [f"Xcref top vb midr 0 nfet_03v3 w=10u l=1.5u m={wcas_m} par={wcas_m}",
              f"Xbref midr top 0 0 nfet_03v3 w=10u l=1.5u m={wbot_m} par={wbot_m}",
              f"Xcout out vb mido 0 nfet_03v3 w=10u l=1.5u m={4*wcas_m} par={4*wcas_m}",
              f"Xbout mido top 0 0 nfet_03v3 w=10u l=1.5u m={4*wbot_m} par={4*wbot_m}",
              "Vout out 0 1.65"]
    return lines

R = {"task": "Mission006 slice B: two-row R-PEX postlayout PVT/MC + generator sensitivity fix",
     "targets": {"err_pct_max": 2, "Rout_kohm_min": 500, "vov_mV_max": 300,
                 "iref_uA": 100, "iout_uA": 400, "vout_V": 1.65},
     "extracted_source": "mission005/physical/results/tworow/s2_rpex.spice body verbatim (46 dev, 254R, 16C)",
     "deck_cap": CAP}

# --- 0. reproduction gate ---
pts = run("ext_repro_tt27", extracted_deck("typical", 27) + control(SWEEP, EXT_PRINTS))
R["reproduction"] = metrics(pts, extracted=True)
print("repro", R["reproduction"]["err_pct"], R["reproduction"]["Rout_kohm"])
assert abs(R["reproduction"]["err_pct"] - 0.297) < 0.01 and abs(R["reproduction"]["Rout_kohm"] - 1056.5) < 15

# --- 1. extracted PVT: corner x T (VDD spot-checks; ideal Iref/Igen => VDD-invariant by construction, verified) ---
R["ext_pvt"] = {}
for corner in ["typical", "ss", "ff"]:
    for temp in [-40, 27, 125]:
        name = f"ext_pvt_{corner}_T{temp}"
        R["ext_pvt"][name] = metrics(run(name, extracted_deck(corner, temp) + control(SWEEP, EXT_PRINTS)), extracted=True)
for vdd in [3.0, 3.6]:
    name = f"ext_pvt_typical_T27_V{vdd}"
    R["ext_pvt"][name] = metrics(run(name, extracted_deck("typical", 27, vdd=vdd) + control(SWEEP, EXT_PRINTS)), extracted=True)

# --- 2. extracted Igen cliff ---
R["ext_igen"] = {}
for corner, temp, igens in [("typical", 27, [50, 75, 85, 90, 100, 110, 125]),
                            ("ff", -40, [75, 85, 90, 110, 125]),
                            ("ss", 125, [75, 90, 110, 125])]:
    for ig in igens:
        name = f"ext_igen{ig}_{corner}_T{temp}"
        R["ext_igen"][name] = metrics(run(name, extracted_deck(corner, temp, igen=ig) + control(SWEEP, EXT_PRINTS)), extracted=True)

# --- 3. extracted mismatch MC (sw_stat_mismatch=1, global off, per-finger par=1,
#        physical w/l rewrite; first check rewrite is DC-identical with mismatch OFF
#        via a mismatch-on deck is not deterministic, so use header mismatch=False
#        but same body transform by temporarily forcing the transform path) ---
_nom = extracted_deck("typical", 27, mismatch=True)
_nom = [l for l in _nom if "sw_stat_mismatch" not in l]
R["mc_transform_nominal_check"] = metrics(run("ext_mc_transform_nominal", _nom + control(SWEEP, EXT_PRINTS)), extracted=True)
print("mc_transform_nominal", R["mc_transform_nominal_check"]["err_pct"], R["mc_transform_nominal_check"]["Rout_kohm"])
assert abs(R["mc_transform_nominal_check"]["err_pct"] - R["reproduction"]["err_pct"]) < 0.005
assert abs(R["mc_transform_nominal_check"]["Rout_kohm"] - R["reproduction"]["Rout_kohm"]) < 10
R["mc_zero_mismatch_failure_preserved"] = ("First MC pass on verbatim scaled deck (w=2000 l=300, "
    ".option scale=5n) gave sigma=0.0% in all 4 groups: mismatch area uses raw w/l. "
    "Evidence: decks/evidence_mc_zero_mismatch_scale_bug.spice + logs/. Fixed by physical-unit rewrite above.")
R["ext_mc"] = {}
for label, corner, temp, vdd, igen, n in [("tt27_igen100", "typical", 27, 3.3, 100, 50),
                                          ("ss125_igen100", "ss", 125, 3.0, 100, 30),
                                          ("tt27_igen75", "typical", 27, 3.3, 75, 30),
                                          ("tt27_igen90", "typical", 27, 3.3, 90, 30)]:
    samples = []
    for k in range(n):
        name = f"ext_mc_{label}_{k:02d}"
        pts = run(name, extracted_deck(corner, temp, vdd=vdd, igen=igen, mismatch=True) + control(MC_PTS, EXT_PRINTS))
        samples.append(metrics(pts, extracted=True))
    iouts = [s["iout_uA"] for s in samples]; routs = [s["Rout_kohm"] for s in samples]
    mu, sd = statistics.mean(iouts), statistics.stdev(iouts)
    R["ext_mc"][label] = dict(n=n, corner=corner, temp_C=temp, igen_uA=igen,
        mean_uA=round(mu, 3), sigma_uA=round(sd, 3), sigma_pct=round(sd / 4, 4),
        min_uA=min(iouts), max_uA=max(iouts),
        mean_pm_3sigma_err_pct=[round((mu - 3 * sd) / 4 - 100, 3), round((mu + 3 * sd) / 4 - 100, 3)],
        frac_within_2pct=sum(abs(s["err_pct"]) <= 2 for s in samples) / n,
        Rout_min_kohm=min(routs), Rout_med_kohm=statistics.median(routs),
        Rout_frac_ge500=sum(r >= 500 for r in routs) / n,
        vb_sigma_mV=round(statistics.stdev([s["vb_V"] for s in samples]) * 1e3, 2),
        samples=[{k: s[k] for k in ("iout_uA", "err_pct", "Rout_kohm", "vb_V", "vtop_V")} for s in samples])
    print("mc", label, R["ext_mc"][label]["mean_uA"], R["ext_mc"][label]["sigma_pct"],
          R["ext_mc"][label]["Rout_min_kohm"], R["ext_mc"][label]["Rout_frac_ge500"])

# --- 4. schematic generator-fix alternatives ---
R["gen_fix"] = {}
def alt(name, **kw):
    iref = kw.get("iref", 100)
    R["gen_fix"][name] = metrics(run("alt_" + name, schem_deck(**kw) + control(SWEEP, SCH_PRINTS)), iref_uA=iref)
    m = R["gen_fix"][name]
    print("alt", name, "err", m["err_pct"], "Rout", m["Rout_kohm"], "Vb", m["vb_V"],
          "Vmid", m["vmid_out_V"], "marg", m["sat_margin_bottom_mV"], "comp98", m["comp98_V"],
          "compR500", m["compRout500_V"], m["fail_reasons"])

for ig in [50, 75, 85, 90, 100, 110, 125]: alt(f"base_igen{ig}_tt27", igen=ig)
for ig in [75, 90, 110, 125]: alt(f"base_igen{ig}_ffm40", corner="ff", temp=-40, igen=ig)
for ig in [75, 110, 125]: alt(f"base_igen{ig}_ss125", corner="ss", temp=125, igen=ig)
# tracking: Igen follows Iref (ratio locked)
for ir in [50, 75, 125]: alt(f"track_ratio1_iref{ir}", iref=ir, igen=ir)
for ir, ig in [(60, 75), (80, 100), (80, 90)]: alt(f"track_ratio125_iref{ir}_igen{ig}", iref=ir, igen=ig)
# generator resizing
for wg in [5, 7.5, 15]:
    for ig in [50, 75, 100]: alt(f"wgen{wg}_igen{ig}_tt27", wgen=wg, igen=ig)
alt("wgen7p5_igen75_ffm40", corner="ff", temp=-40, wgen=7.5, igen=75)
alt("wgen7p5_igen75_ss125", corner="ss", temp=125, wgen=7.5, igen=75)
alt("wgen5_igen75_ffm40", corner="ff", temp=-40, wgen=5, igen=75)
alt("wgen5_igen100_ss125", corner="ss", temp=125, wgen=5, igen=100)
# bigger generator + more current (same Vov, higher gm)
alt("wgen20_igen200_tt27", wgen=20, igen=200)
alt("wgen20_igen150_tt27", wgen=20, igen=150)
# wider cascode / bottom unit (60um)
for ig in [75, 100]: alt(f"wcas60_igen{ig}_tt27", wcas_m=6, igen=ig)
for ig in [75, 100]: alt(f"wbot60_igen{ig}_tt27", wbot_m=6, igen=ig)
alt("wcas60_igen75_ffm40", corner="ff", temp=-40, wcas_m=6, igen=75)
alt("wbot60_igen75_ffm40", corner="ff", temp=-40, wbot_m=6, igen=75)
# replica / diode-stack / R-degenerated generator
for ig in [50, 75, 100, 125]: alt(f"replica_igen{ig}_tt27", gen="replica", igen=ig)
alt("replica_igen75_ffm40", corner="ff", temp=-40, gen="replica", igen=75)
alt("replica_igen100_ss125", corner="ss", temp=125, gen="replica", igen=100)
alt("diode_stack_igen100_tt27", gen="diode_stack", igen=100)
for ig in [75, 100]: alt(f"rgen500_igen{ig}_tt27", rgen=500, igen=ig)
# combined: Wgen7.5 + overbias ratio (igen110 nominal, -25% = 82.5)
alt("wgen7p5_igen110_tt27", wgen=7.5, igen=110)
alt("wgen7p5_igen82p5_tt27", wgen=7.5, igen=82.5)
alt("wgen7p5_igen82p5_ffm40", corner="ff", temp=-40, wgen=7.5, igen=82.5)

R["decks_used"] = count
json.dump(R, open(os.path.join(HERE, "results.json"), "w"), indent=1)
print("decks_used", count, "/", CAP)
