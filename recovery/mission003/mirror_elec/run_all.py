#!/usr/bin/env python3
"""MISSION003 slice B: GF180MCU NMOS current mirror characterization/sizing/prelayout.
Research only. Targets (not relaxed): VDD 3.3V, Iref=100uA, Iout=100uA@Vout=1.65V,
|err|<=2% main, <=2.5% holdouts, Rout>=500kohm, Vov=Vgs-Vth<=300mV.
PDK: ~/workspace/pdk/gf180mcuD (as in recovery/mission + cp008 decks), nfet_03v3.
Budget: <=120 ngspice invocations total incl. 3 pre-probes (recorded). Each
invocation may contain multiple OP points (alter+op); both counts recorded.
"""
import subprocess, re, json, os, math, csv, statistics as st

ROOT = os.path.dirname(os.path.abspath(__file__))
NG = os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")
PDK = os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice")
os.makedirs(f"{ROOT}/data", exist_ok=True); os.makedirs(f"{ROOT}/decks", exist_ok=True)
BUDGET = {"cap_invocations": 120, "pre_probes": 3, "invocations": 3, "op_points": 3, "log": []}
def run(name, deck, n_op):
    assert BUDGET["invocations"] < BUDGET["cap_invocations"], "BUDGET CAP"
    open(f"{ROOT}/decks/{name}.spice", "w").write(deck)
    p = subprocess.run([NG, "-b", f"{ROOT}/decks/{name}.spice"], capture_output=True, text=True, timeout=300)
    BUDGET["invocations"] += 1; BUDGET["op_points"] += n_op
    BUDGET["log"].append({"name": name, "op_points": n_op, "rc": p.returncode})
    open(f"{ROOT}/data/{name}.log", "w").write(p.stdout + p.stderr)
    if p.returncode != 0 or "Error" in p.stdout:
        print("FAIL", name, p.returncode); print(p.stdout[-2000:])
    return p.stdout

def head(corner="typical", temp=None, mismatch=False):
    s = [f".include {PDK}/design.ngspice"]
    if mismatch: s.append(".param sw_stat_mismatch=1")  # global stays 0 (design.ngspice default)
    s.append(f".lib {PDK}/sm141064.ngspice {corner}")
    if temp is not None: s.append(f".options temp={temp}")
    return s

def fingers(wtot):
    nf = max(1, math.ceil(wtot / 10.0)); return wtot / nf, nf

def parse_pts(out):
    pts, cur = {}, None
    for line in out.splitlines():
        m = re.match(r"PT ([\d.eE+-]+)", line.strip())
        if m: cur = float(m.group(1)); pts[cur] = {}; continue
        m = re.match(r"([\w@.\[\]()]+) = ([-\d.eE+]+)", line.strip())
        if m and cur is not None: pts[cur][m.group(1)] = float(m.group(2))
    return pts

# ---------- 1. Characterization: single device W=10u, Vds=1.65, Vgs sweep ----------
LS = [0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0]
VGS = [round(0.55 + 0.05*i, 2) for i in range(15)]  # 0.55..1.25
char = {}
for L in LS:
    lines = [f"char L={L}"] + head() + ["Vd d 0 1.65", f"Vg g 0 {VGS[0]}",
             f"Xdut d g 0 0 nfet_03v3 w=10u l={L}u m=1 par=1", ".control"]
    for v in VGS:
        lines += [f"alter Vg = {v}", "op", f"echo PT {v}",
                  "print @m.xdut.m0[id] @m.xdut.m0[gm] @m.xdut.m0[gds] @m.xdut.m0[vth] @m.xdut.m0[vdsat]"]
    lines += [".endc", ".end"]
    pts = parse_pts(run(f"char_L{L}", "\n".join(lines)+"\n", len(VGS)))
    char[L] = pts
# W-scaling check at L=2: Wtot 5 / 20 / 40 (finger width <=10u)
wscale = {}
for wt in [5.0, 20.0, 40.0]:
    wf, nf = fingers(wt)
    lines = [f"wscale W={wt}"] + head() + ["Vd d 0 1.65", f"Vg g 0 {VGS[0]}",
             f"Xdut d g 0 0 nfet_03v3 w={wf}u l=2u m={nf} par={nf}", ".control"]
    for v in VGS:
        lines += [f"alter Vg = {v}", "op", f"echo PT {v}",
                  "print @m.xdut.m0[id] @m.xdut.m0[gm] @m.xdut.m0[gds] @m.xdut.m0[vth] @m.xdut.m0[vdsat]"]
    lines += [".endc", ".end"]
    wscale[wt] = parse_pts(run(f"wscale_W{wt:g}", "\n".join(lines)+"\n", len(VGS)))

with open(f"{ROOT}/data/characterization.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["L_um","Wtot_um","Vgs_V","Vds_V","Id_uA","Id_per_W_uA_per_um","gm_uS","gm_Id_per_V","gds_uS","lambda_per_V","Vth_V","Vov_mV","Vdsat_mV","Rout_kohm_at_this_Id"])
    for L in LS:
        for v in VGS:
            q = char[L][v]; i = q["@m.xdut.m0[id]"]
            w.writerow([L,10,v,1.65,i*1e6,i*1e6/10,q["@m.xdut.m0[gm]"]*1e6,q["@m.xdut.m0[gm]"]/i,
                        q["@m.xdut.m0[gds]"]*1e6,q["@m.xdut.m0[gds]"]/i,q["@m.xdut.m0[vth]"],
                        (v-q["@m.xdut.m0[vth]"])*1e3,q["@m.xdut.m0[vdsat]"]*1e3,1/q["@m.xdut.m0[gds]"]/1e3])

def interp(xs, ys, x):
    for i in range(len(xs)-1):
        if xs[i] <= x <= xs[i+1]:
            t = (x-xs[i])/(xs[i+1]-xs[i]); return ys[i]+t*(ys[i+1]-ys[i])
    return None
def lut_at(L, vov_target):
    """LUT sizing point: Vgs s.t. Vgs-Vth(Vgs)=vov_target (Vds=1.65 char)."""
    vovs = [v-char[L][v]["@m.xdut.m0[vth]"] for v in VGS]
    vgs = interp(vovs, VGS, vov_target)
    g = lambda k: interp(VGS, [char[L][v][f"@m.xdut.m0[{k}]"] for v in VGS], vgs)
    return dict(vgs=vgs, id10=g("id"), gm=g("gm"), gds=g("gds"), vth=g("vth"), vdsat=g("vdsat"))

# ---------- 2. Equation + LUT sizing, Pareto ----------
sizing = []
for L in LS:
    for vov in [0.20, 0.25, 0.30]:
        q = lut_at(L, vov); wreq = 10*100e-6/q["id10"]
        lam = q["gds"]/q["id10"]
        # equation: Id=0.5*kn'*(W/L)*Vov^2*(1+lam*Vds) -> kn' implied by LUT point
        kn = 2*q["id10"]/((10/L)*vov**2*(1+lam*1.65))
        # equation-only W using kn' from L=2,Vov=0.25 reference (filled below approx per-row self kn shown)
        gds_s = q["gds"]*wreq/10
        sizing.append(dict(L=L, vov_t=vov, vgs=q["vgs"], vth=q["vth"], id_per_W_uA_um=q["id10"]*1e6/10,
            gm_id=q["gm"]/q["id10"], lambda_per_V=lam, kn_uA_V2=kn*1e6, Wreq_um=wreq,
            Rout_pred_kohm=1/gds_s/1e3, err_pred_pct=gds_s*(1.65-q["vgs"])/100e-6*100,
            area_pair_um2=2*wreq*L, vdsat_mV=q["vdsat"]*1e3))
kn_ref = [s for s in sizing if s["L"]==2.0 and s["vov_t"]==0.25][0]["kn_uA_V2"]*1e-6
for s in sizing:  # equation-only prediction with single kn_ref + per-L lambda unknown -> use lam=0.01 nominal? No: use LUT lambda, isolate kn error
    s["Wreq_eq_um"] = 100e-6/(0.5*kn_ref*(1/s["L"])*s["vov_t"]**2*(1+s["lambda_per_V"]*1.65))
    s["W_eq_vs_lut_pct"] = (s["Wreq_eq_um"]/s["Wreq_um"]-1)*100
with open(f"{ROOT}/data/sizing_pareto.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(sizing[0].keys())); w.writeheader(); w.writerows(sizing)

# candidates: Vov=0.25 target, L in subset, W rounded to 0.5um grid
cands = []
for L in [0.5, 1.0, 1.5, 2.0, 3.0, 4.0]:
    s = [x for x in sizing if x["L"]==L and x["vov_t"]==0.25][0]
    wt = round(s["Wreq_um"]*2)/2; wf, nf = fingers(wt)
    cands.append(dict(name=f"C_L{L:g}", L=L, Wtot=wt, Wf=wf, NF=nf, pred=s))

# ---------- 3. Mirror verification ----------
VOUTS = [0.1,0.2,0.3,0.4,0.6,0.9,1.2,1.55,1.6,1.625,1.64,1.65,1.66,1.675,1.7,1.75,2.0,2.5,3.0,3.3]
def mirror_deck(wref, wout, L, iref=100e-6, corner="typical", temp=None, vdd=3.3,
                vouts=(1.65,), mismatch=False, rref=None):
    wfr, nfr = fingers(wref); wfo, nfo = fingers(wout)
    lines = ["mirror"] + head(corner, temp, mismatch) + [f"Vdd vdd 0 {vdd}"]
    lines.append(f"Rref vdd ref {rref}" if rref else f"Iref vdd ref {iref}")
    lines += [f"Xref ref ref 0 0 nfet_03v3 w={wfr}u l={L}u m={nfr} par={nfr}",
              f"Xout out ref 0 0 nfet_03v3 w={wfo}u l={L}u m={nfo} par={nfo}",
              f"Vout out 0 {vouts[0]}", ".control"]
    for v in vouts:
        lines += [f"alter Vout = {v}", "op", f"echo PT {v}",
                  "print v(ref) i(vout) i(vdd) @m.xref.m0[vth] @m.xref.m0[vdsat] @m.xout.m0[gds] @m.xout.m0[gm] @m.xout.m0[id]"]
    lines += [".endc", ".end"]
    return "\n".join(lines)+"\n"
def mirror_metrics(pts, ratio=1.0, iref=100e-6):
    q = pts[1.65]; iout = -q["i(vout)"]; vgs = q["v(ref)"]; vth = q["@m.xref.m0[vth]"]
    rout = {}
    for d in [0.01, 0.025, 0.05, 0.10]:
        rout[d] = (2*d)/((-pts[round(1.65+d,3)]["i(vout)"])-(-pts[round(1.65-d,3)]["i(vout)"]))
    return dict(iout_uA=iout*1e6, err_pct=(iout/(ratio*iref)-1)*100, vgs=vgs, vth=vth,
                vov_mV=(vgs-vth)*1e3, vdsat_mV=q["@m.xref.m0[vdsat]"]*1e3,
                gm_id=q["@m.xout.m0[gm]"]/q["@m.xout.m0[id]"],
                Rout_gds_kohm=1/q["@m.xout.m0[gds]"]/1e3,
                Rout_deriv_kohm={str(k): v/1e3 for k, v in rout.items()})

cand_res = {}
for c in cands:
    pts = parse_pts(run(f"cand_{c['name']}_tt_sweep", mirror_deck(c["Wtot"], c["Wtot"], c["L"], vouts=VOUTS), len(VOUTS)))
    m = mirror_metrics(pts)
    # compliance: lowest Vout with Iout >=98% of Iout@1.65 (interp on sweep)
    i165 = -pts[1.65]["i(vout)"]; comp = None
    vs = sorted(pts)
    for i in range(len(vs)-1):
        a, b = -pts[vs[i]]["i(vout)"], -pts[vs[i+1]]["i(vout)"]
        if a < 0.98*i165 <= b: comp = vs[i] + (0.98*i165-a)/(b-a)*(vs[i+1]-vs[i]); break
    m["compliance_98pct_V"] = comp
    m["sweep"] = {str(v): -pts[v]["i(vout)"]*1e6 for v in vs}
    m["pass"] = abs(m["err_pct"])<=2 and m["Rout_gds_kohm"]>=500 and m["vov_mV"]<=300
    cand_res[c["name"]] = {**{k: c[k] for k in ("L","Wtot","Wf","NF")}, **m}
    print(c["name"], {k: (round(v,3) if isinstance(v,float) else v) for k,v in m.items() if k!="sweep"})

passing = [c for c in cands if cand_res[c["name"]]["pass"]]
chosen = min(passing, key=lambda c: 2*c["Wtot"]*c["L"]) if passing else None
runner = None
if chosen:
    bigger = [c for c in passing if c["L"] > chosen["L"]]
    runner = min(bigger, key=lambda c: c["L"]) if bigger else None
print("CHOSEN", chosen, "RUNNER", runner)

# ---------- 4. Corners / temp / supply for chosen + runner ----------
env = {}
for c in [x for x in (chosen, runner) if x]:
    for corner in ["ss", "ff"]:
        pts = parse_pts(run(f"env_{c['name']}_{corner}", mirror_deck(c["Wtot"], c["Wtot"], c["L"], corner=corner, vouts=(1.6,1.65,1.7)), 3))
        env[f"{c['name']}_{corner}"] = mirror_metrics({**pts, 1.625:pts[1.65],1.675:pts[1.65],1.64:pts[1.65],1.66:pts[1.65],1.55:pts[1.6],1.75:pts[1.7]}) if False else \
            dict(iout_uA=-pts[1.65]["i(vout)"]*1e6, err_pct=(-pts[1.65]["i(vout)"]/100e-6-1)*100,
                 vgs=pts[1.65]["v(ref)"], vov_mV=(pts[1.65]["v(ref)"]-pts[1.65]["@m.xref.m0[vth]"])*1e3,
                 Rout_deriv50m_kohm=0.1/((-pts[1.7]["i(vout)"])-(-pts[1.6]["i(vout)"]))/1e3,
                 Rout_gds_kohm=1/pts[1.65]["@m.xout.m0[gds]"]/1e3)
    for T in [-40, 85, 125]:
        pts = parse_pts(run(f"env_{c['name']}_T{T}", mirror_deck(c["Wtot"], c["Wtot"], c["L"], temp=T, vouts=(1.6,1.65,1.7)), 3))
        env[f"{c['name']}_T{T}"] = dict(iout_uA=-pts[1.65]["i(vout)"]*1e6, err_pct=(-pts[1.65]["i(vout)"]/100e-6-1)*100,
            vgs=pts[1.65]["v(ref)"], vov_mV=(pts[1.65]["v(ref)"]-pts[1.65]["@m.xref.m0[vth]"])*1e3,
            Rout_deriv50m_kohm=0.1/((-pts[1.7]["i(vout)"])-(-pts[1.6]["i(vout)"]))/1e3,
            Rout_gds_kohm=1/pts[1.65]["@m.xout.m0[gds]"]/1e3)
    # supply: ideal Iref (isolates mirror) + resistor-ref sized at tt/3.3V (real sensitivity)
    vgs_tt = cand_res[c["name"]]["vgs"]; rref = (3.3-vgs_tt)/100e-6
    for vdd in [3.0, 3.3, 3.6]:
        pts = parse_pts(run(f"env_{c['name']}_Vdd{vdd}_ideal", mirror_deck(c["Wtot"], c["Wtot"], c["L"], vdd=vdd), 1))
        env[f"{c['name']}_Vdd{vdd}_idealIref"] = dict(iout_uA=-pts[1.65]["i(vout)"]*1e6, err_pct=(-pts[1.65]["i(vout)"]/100e-6-1)*100, vgs=pts[1.65]["v(ref)"])
        pts = parse_pts(run(f"env_{c['name']}_Vdd{vdd}_Rref", mirror_deck(c["Wtot"], c["Wtot"], c["L"], vdd=vdd, rref=f"{rref:.1f}"), 1))
        env[f"{c['name']}_Vdd{vdd}_Rref{rref/1e3:.1f}k"] = dict(iout_uA=-pts[1.65]["i(vout)"]*1e6,
            iref_uA=-pts[1.65]["i(vdd)"]*1e6, err_vs_100u_pct=(-pts[1.65]["i(vout)"]/100e-6-1)*100,
            ratio_err_pct=((-pts[1.65]["i(vout)"])/(-pts[1.65]["i(vdd)"])-1)*100, vgs=pts[1.65]["v(ref)"])

# ---------- 5. Mismatch MC (chosen; model supports sw_stat_mismatch) ----------
mc = []
if chosen:
    for i in range(30):
        pts = parse_pts(run(f"mc_{i:02d}", mirror_deck(chosen["Wtot"], chosen["Wtot"], chosen["L"], mismatch=True), 1))
        mc.append(-pts[1.65]["i(vout)"]*1e6)
mc_stats = dict(n=len(mc), mean_uA=st.mean(mc), sigma_uA=st.stdev(mc), sigma_pct=st.stdev(mc)/st.mean(mc)*100,
                min_uA=min(mc), max_uA=max(mc), err_mean_pct=st.mean(mc)-100) if mc else {"verdict":"ABSTAIN"}

# ---------- 6. Learning holdouts ----------
# Knowledge-assisted: scale chosen unit (same L, W proportional to current) from LUT/char knowledge, 1 verify deck each.
# Conventional: executed blind trial procedure, no LUT: start L=1,W=20u(unit), measure, adjust
# W *= (Vov/0.25)^2 to hit Vov, if Rout<500k step L up (1->1.5->2->3), repeat; count trial decks.
holdouts = [("H1_50u_1to1", 50e-6, 1), ("H2_100u_1to2", 100e-6, 2), ("H3_100u_1to4", 100e-6, 4)]
learn = {}
for name, iref, ratio in holdouts:
    wunit = chosen["Wtot"] * (iref/100e-6)
    pts = parse_pts(run(f"hold_{name}_knowledge", mirror_deck(wunit, wunit*ratio, chosen["L"], iref=iref, vouts=(1.6,1.65,1.7)), 3))
    k = dict(wref=wunit, wout=wunit*ratio, L=chosen["L"], decks=1, op_points=3,
             iout_uA=-pts[1.65]["i(vout)"]*1e6, err_pct=((-pts[1.65]["i(vout)"])/(ratio*iref)-1)*100,
             vov_mV=(pts[1.65]["v(ref)"]-pts[1.65]["@m.xref.m0[vth]"])*1e3,
             Rout_kohm=1/pts[1.65]["@m.xout.m0[gds]"]/1e3)
    k["pass"] = abs(k["err_pct"])<=2.5 and k["Rout_kohm"]>=500 and k["vov_mV"]<=300
    # conventional
    L, wu, trials, hist = 1.0, 20.0*(iref/100e-6), 0, []
    while trials < 8:
        pts = parse_pts(run(f"hold_{name}_conv{trials}", mirror_deck(wu, wu*ratio, L, iref=iref, vouts=(1.6,1.65,1.7)), 3))
        trials += 1
        err = ((-pts[1.65]["i(vout)"])/(ratio*iref)-1)*100
        vov = (pts[1.65]["v(ref)"]-pts[1.65]["@m.xref.m0[vth]"])*1e3
        rout = 1/pts[1.65]["@m.xout.m0[gds]"]/1e3
        hist.append(dict(trial=trials, L=L, wunit=wu, err_pct=err, vov_mV=vov, Rout_kohm=rout))
        if abs(err)<=2.5 and rout>=500 and vov<=300: break
        if rout < 500 and vov <= 300: L = {1.0:1.5,1.5:2.0,2.0:3.0,3.0:4.0}.get(L, L*1.5)
        elif vov > 300: wu *= (vov/250)**2; wu = round(wu*2)/2
        elif rout < 500: L = {1.0:1.5,1.5:2.0,2.0:3.0,3.0:4.0}.get(L, L*1.5)
        else: break
    learn[name] = dict(iref_uA=iref*1e6, ratio=ratio, knowledge=k,
                       conventional=dict(decks=trials, op_points=3*trials, history=hist,
                                         final=hist[-1] if hist else None))
    print(name, "know", k, "conv decks", trials, hist[-1] if hist else None)

ws = {}
for wt, pts in wscale.items():
    v = 0.95; ws[str(wt)] = dict(vgs=v, id_uA=pts[v]["@m.xdut.m0[id]"]*1e6, id_per_W=pts[v]["@m.xdut.m0[id]"]*1e6/wt)
result = dict(budget=BUDGET, sizing=sizing, candidates=cand_res,
              chosen={k: chosen[k] for k in ("name","L","Wtot","Wf","NF")} if chosen else None,
              runner={k: runner[k] for k in ("name","L","Wtot","Wf","NF")} if runner else None,
              env=env, mismatch=dict(samples_uA=mc, stats=mc_stats), learning=learn, wscale_at_Vgs0p95=ws)
json.dump(result, open(f"{ROOT}/data/results.json", "w"), indent=1)
print("BUDGET", BUDGET["invocations"], "/", BUDGET["cap_invocations"], "OP points", BUDGET["op_points"])
print("MC", mc_stats)
