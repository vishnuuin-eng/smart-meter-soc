#!/usr/bin/env python3
"""Mission129: Mosplot optimizer vs our sensitivity solver, one OTA A/B.

Predeclared protocol (written before counted runs):
- Circuit: ota_fc_v3 folded-cascode OTA, CL=1pF, ss/105C ngspice gate
  gain>=60dB, UGB>=10MHz, PM>=45deg (frozen, EVO-001 pilot specs).
- Knobs (identical bounds): input gm/ID [2.5,10], Ibias ref [5,20]uA,
  Ccomp [0,3]pF. Other devices fixed as ota_fc_v3. Objective: minimise
  Ibias subject to analytic margins gain>=63dB, UGB>=11MHz, PM>=48deg
  (margin targets allow analytic-model error; ngspice gate unchanged).
- Analytic equations IDENTICAL both arms (below); arms differ in device
  evaluator + optimizer:
    Arm M: Mosplot Optimizer (CMA-ES+SLSQP) + Mosplot DeviceTable on
           ss LUT (SI table rebuilt here; cgs/cgd/cdd split from cgg
           0.67/0.33/0.33 approx, disclosed).
    Arm O: our sensitivity-guided trust-region solver (FD Jacobian,
           counted) + CP008 PCHIP-log LUT evaluator (ss).
  LUT is T27/Vsb=0 both arms; ngspice ss105 decides.
- Model-eval cap 600/arm. Then quantise W_in to input multiplier
  m=round(W/10um) and identical ngspice verification + identical repair
  rule, budget 8 sims/arm: PM fail -> Ccomp secant/+0.35pF; UGB fail ->
  Ccomp*0.7 (floor 0) else Ibias*1.15; gain fail -> Ibias*1.15.
  Stop at first ngspice PASS. Winner corner spot-check tt27/ff105
  reported separately (not in repair budget).
- Baseline anchor sim shared (m12, Ib12u, Ccomp0), not counted per arm.
No push. Production HOLD.
"""
import hashlib, importlib.util, json, math, os, subprocess, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REC = os.path.dirname(ROOT)
ADC = os.path.join(os.path.dirname(REC), "adc")
PDK = os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice")
NG = os.path.expanduser("~/workspace/tools/ngspice42/usr/bin/ngspice")
M127 = os.path.join(REC, "mission127_gmid_pilot")
CL = 1e-12
BOUNDS = {"gmid_in": (2.5, 10.0), "ib_ua": (5.0, 20.0), "ccomp_pf": (0.0, 3.0)}
TARGETS = {"gain_db": 63.0, "ugb_hz": 11e6, "pm_deg": 48.0}

# ---------- shared analytic equations ----------
def analytic_specs(pt, gmid_in, ib_ua, ccomp_pf):
    """pt(dev,gmid,L_um,vds)->(jd_a_per_um,gds_id,cgg_f_per_um)."""
    ib = ib_ua * 1e-6
    id_in = 4 * ib                      # tail 8*ib, per side
    gm = gmid_in * id_in
    jd_in, gdsid_in, cggw_in = pt("pfet", gmid_in, 2.0, 0.55)
    w_in = id_in / jd_in                # um
    # fixed devices: (dev,gmid,L,vds,W_um,ID)
    _, gdsid_nc, cggw_nc = pt("nfet", 8.0, 4.0, 0.35)    # NMOS cascode W40
    _, gdsid_fold, cggw_fold = pt("nfet", 5.0, 2.0, 1.2)  # fold sink W50,5ib
    _, gdsid_mir, cggw_mir = pt("pfet", 5.0, 2.0, 1.2)    # mirror W30, ib
    _, gdsid_pc, cggw_pc = pt("pfet", 8.0, 4.0, 0.35)      # PMOS cascode W120
    rout_n = (8.0 / gdsid_nc) / (gdsid_fold * 5 * ib)
    rout_p = (8.0 / gdsid_pc) / (gdsid_mir * ib)
    rout = rout_n * rout_p / (rout_n + rout_p)
    gain_db = 20 * math.log10(gm * rout)
    ugb = gm / (2 * math.pi * (CL + ccomp_pf * 1e-12))
    cnode = cggw_in * w_in + cggw_nc * 40 + cggw_fold * 50
    fp2 = (8.0 * ib) / (2 * math.pi * cnode)             # gm_nc=8*ib
    cmir = cggw_mir * 30 + cggw_pc * 120
    fp_mir = (8.0 * ib) / (2 * math.pi * cmir / 2)       # cascode-mirror pole approx
    pm = 90 - math.degrees(math.atan(ugb / fp2)) - math.degrees(math.atan(ugb / fp_mir))
    return dict(gain_db=gain_db, ugb_hz=ugb, pm_deg=pm, ib_ua=ib_ua,
                w_in_um=w_in, gm_us=gm * 1e6, fp2_hz=fp2, fp_mir_hz=fp_mir)

def cost(specs):
    """Same softplus cost shape as Mosplot Optimizer.compute_cost."""
    def softplus(x, beta=20.0):
        return x if x > 1.0 else math.log1p(math.exp(beta * x)) / beta
    c = 0.0
    for k, tgt in TARGETS.items():
        a = specs[k]
        raw = math.log(tgt / a) if a >= tgt / math.e else 2.0 - math.e * a / tgt
        c += 10.0 * softplus(raw) ** 2
    raw = (specs["ib_ua"] - 5.0) / 5.0
    c += 1.0 * (softplus(raw) ** 2 + 0.05 * max(0.0, 1.0 + raw))
    return c

# ---------- Arm M: Mosplot ----------
def build_si_table():
    z = np.load(os.path.join(M127, "results/tables/gf180_mosplot.npz"),
                allow_pickle=True)
    mos = z["lookup_table"].item()
    out = {}
    for key, d in mos.items():
        nd = dict(length=np.asarray(d["length"]) * 1e-6, vbs=d["vbs"],
                  vds=d["vds"], vgs=d["vgs"], model_name=key,
                  device_parameters={"w": 10e-6},
                  parameter_names=["id", "gm", "gds", "cgg", "vth", "vdsat",
                                   "cgs", "cgd", "cdd"])
        for k in ("id", "gm", "gds", "cgg", "vth", "vdsat"):
            nd[k] = d[k]
        nd["cgs"] = 0.67 * d["cgg"]; nd["cgd"] = 0.33 * d["cgg"]
        nd["cdd"] = 0.33 * d["cgg"]
        if key.startswith("pfet"):
            # Mosplot DeviceTable looks up PFET at negative vds/vgs; our
            # Mission127 export stored positive magnitudes -> flip axes
            # (v1 run: pfet gds_id 215x off from axis extrapolation).
            nd["vds"] = -np.asarray(d["vds"])[::-1]
            nd["vgs"] = -np.asarray(d["vgs"])  # sweep 0 -> -VDD descending
            for k in ("id", "gm", "gds", "cgg", "vth", "vdsat",
                      "cgs", "cgd", "cdd"):
                nd[k] = nd[k][:, :, ::-1, :]
        out[key] = nd
    path = os.path.join(ROOT, "results/gf180_mosplot_si.npz")
    np.savez(path, lookup_table=np.array(out, dtype=object))
    return path

def arm_mosplot(eval_cap=600):
    from mosplot.optimizer.corner import Corner
    from mosplot.optimizer.datatypes import Knob, Spec
    from mosplot.optimizer.optimizer import Optimizer
    from mosplot.optimizer.template import CircuitModel, State
    counter = [0]
    table = build_si_table()

    class OtaModel(CircuitModel):
        NAME = "ota_fc_v3_ab"
        KNOBS = [Knob("gmid_in", None, "op", sets_width_of="input"),
                 Knob("ib_ua", None, "external"),
                 Knob("ccomp_pf", None, "geom")]
        UNKNOWNS = []
        def solve_point(self, v, dev, cond):
            counter[0] += 1
            def pt(d, gmid, L, vds):
                tab = dev.pmos if d == "pfet" else dev.nmos
                p = tab(gmid, L * 1e-6, vds)
                return p.jd / 1e6, p.gds_id, (p.cgs + p.cgd) / 10.0
            s = analytic_specs(pt, v.gmid_in, v.ib_ua, v.ccomp_pf)
            return State(specs=s, W={"input": s["w_in_um"] * 1e-6},
                         L={"input": 2e-6})
        def residuals(self, b):
            return []
        def specs(self, b, cond):
            return dict(b.specs)

    corner = Corner(name="ss", lut_path=table, nmos_name="nfet_03v3_ss",
                    pmos_name="pfet_03v3_ss", conditions={},
                    cache_dir=os.path.join(ROOT, "results/fastcache"))
    params = [Knob("gmid_in", BOUNDS["gmid_in"], "op", sets_width_of="input"),
              Knob("ib_ua", BOUNDS["ib_ua"], "external"),
              Knob("ccomp_pf", BOUNDS["ccomp_pf"], "geom")]
    specs = {"gain_db": Spec(63.0, "max", 10.0),
             "ugb_hz": Spec(11e6, "max", 10.0),
             "pm_deg": Spec(48.0, "max", 10.0),
             "ib_ua": Spec(5.0, "min", 1.0)}
    opt = Optimizer(OtaModel(), params, specs, [corner])
    t0 = time.time()
    # CMA pop ~7 for 3 vars; maxiter 40 -> ~280 evals + SLSQP polish.
    opt.optimize(maxiter=40, seed=42, n_restarts=1, workers=1)
    wall = time.time() - t0
    knobs = opt.get_opt_params()
    return knobs, counter[0], wall

# ---------- Arm O: our solver + CP008 evaluator ----------
def arm_ours(eval_cap=600):
    p = os.path.join(REC, "cp008-integration/lut/scripts/lut_eval.py")
    spec = importlib.util.spec_from_file_location("lut_eval", p)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    lut = mod.Gf180GmIdLut()
    cache = {}
    def pt(d, gmid, L, vds):
        key = (d, round(gmid, 3), L, vds)
        if key not in cache:
            dev = "pfet_03v3" if d == "pfet" else "nfet_03v3"
            r = lut.inverse_gm_id(dev, "ss", gm_id_target_per_v=gmid,
                                  l_um=L, vds_or_v=vds)
            if r["status"] != "ok":
                raise ValueError(f"abstain {r.get('reason')}")
            v = r["values"]
            cache[key] = (v["id_per_w_a_um"], v["gds_id_per_v"],
                          v["cgg_per_w_f_um"])
        return cache[key]
    counter = [0]
    names = list(BOUNDS)
    lo = np.array([BOUNDS[n][0] for n in names]); hi = np.array([BOUNDS[n][1] for n in names])
    def evaluate(x):
        counter[0] += 1
        s = analytic_specs(pt, *x)
        return cost(s), s
    # sensitivity-guided trust region in normalised coords, FD Jacobian
    x = np.array([3.0, 12.0, 1.0])          # baseline-ish start
    fx, sx = evaluate(x)
    step = np.array([0.5, 1.0, 0.25])       # FD steps (physical units)
    trust = np.array([1.5, 3.0, 0.75])
    t0 = time.time()
    it = 0
    while counter[0] < eval_cap and it < 60:
        it += 1
        grad = np.zeros(3)
        for i in range(3):
            xp = x.copy(); xp[i] = min(hi[i], x[i] + step[i])
            if xp[i] == x[i]:
                xp[i] = max(lo[i], x[i] - step[i])
            fp, _ = evaluate(xp)
            grad[i] = (fp - fx) / (xp[i] - x[i])
        if np.linalg.norm(grad * trust) < 1e-9:
            break
        # normalised steepest descent with trust-region clip + backtracking
        gt = grad * trust
        d = -trust * gt / (np.linalg.norm(gt) + 1e-30)
        d = np.clip(d, -trust, trust)
        improved = False
        for bt in range(8):
            xn = np.clip(x + d * (0.5 ** bt), lo, hi)
            if np.allclose(xn, x):
                break
            fn, sn = evaluate(xn)
            if fn < fx - 1e-12:
                x, fx, sx = xn, fn, sn; improved = True; break
        if not improved:
            trust *= 0.5; step *= 0.5
            if np.max(trust / (hi - lo)) < 1e-4:
                break
    wall = time.time() - t0
    knobs = {n: float(v) for n, v in zip(names, x)}
    return knobs, counter[0], wall, sx

# ---------- identical ngspice verification ----------
OTA = open(os.path.join(ADC, "ota_fc_v3.spice")).read()
BIAS = open(os.path.join(ADC, "bias_gen.spice")).read()
def simulate(minput, ib_ua, ccomp_pf, corner="ss", temp=105, tag="x"):
    ota = OTA.replace("m=12 par=12", f"m={minput} par={minput}", 2)
    raw = os.path.join(ROOT, "raw", f"{tag}.raw")
    deck = f"""mission129 {tag}
.include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {corner}
{BIAS}
{ota}
Vdd vdd 0 3.3
Ipb pb_tail 0 {ib_ua}u
Inb 0 pb_fold {ib_ua}u
Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_gen
Va inp 0 DC 1.65 AC 0.5
Vb innsrc 0 DC 0 AC -0.5
Cac innsrc inn 10n
Lservo out inn 100
Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn ota_fc_v3
Cl out 0 1p
Ccomp out 0 {ccomp_pf}p
.temp {temp}
.ac dec 20 1k 10g
.control
run
set filetype=ascii
write {raw} v(out) i(vdd)
.endc
.end
"""
    dpath = os.path.join(ROOT, "decks", f"{tag}.spice")
    open(dpath, "w").write(deck)
    t0 = time.time()
    subprocess.run([NG, "-b", dpath], capture_output=True, text=True, timeout=300)
    wall = time.time() - t0
    toks = []
    txt = open(raw).read()
    for t in txt[txt.index("Values:") + 7:].split():
        for q in t.split(","):
            try: toks.append(float(q))
            except ValueError: pass
    rows, idd = [], None
    for k in range(0, len(toks) - 6, 7):
        v = toks[k:k + 7]
        rows.append((v[1], complex(v[3], v[4])))
        if idd is None: idd = abs(complex(v[5], v[6]))
    gain = abs(min(rows, key=lambda z: abs(math.log10(z[0] / 1e4)))[1])
    ugb = pm = None
    for a, b in zip(rows, rows[1:]):
        if a[0] > 1e5 and abs(a[1]) >= 1 > abs(b[1]):
            t = math.log10(abs(a[1])) / (math.log10(abs(a[1])) - math.log10(abs(b[1])))
            ugb = 10 ** (math.log10(a[0]) + t * (math.log10(b[0]) - math.log10(a[0])))
            ph = math.degrees(math.atan2(a[1].imag, a[1].real))
            pm = 180 + ph if ph < 0 else ph - 180
            break
    res = dict(tag=tag, minput=minput, ib_ua=ib_ua, ccomp_pf=ccomp_pf,
               corner=corner, temp_c=temp, gain_db=round(20 * math.log10(gain), 3),
               ugb_hz=ugb, pm_deg=round(pm, 3) if pm else None, idd_a=idd,
               wall_s=round(wall, 3),
               deck_sha256=hashlib.sha256(deck.encode()).hexdigest())
    res["pass"] = bool(res["gain_db"] >= 60 and ugb and ugb >= 10e6
                       and pm and pm >= 45)
    return res

def verify_repair(arm, knobs, w_in_um, budget=8):
    minput = int(min(24, max(3, round(w_in_um / 10.0))))
    ib, cc = float(knobs["ib_ua"]), float(knobs["ccomp_pf"])
    runs = []
    for i in range(budget):
        r = simulate(minput, round(ib, 4), round(cc, 4), tag=f"{arm}{i}")
        runs.append(r)
        if r["pass"]:
            break
        if r["pm_deg"] is not None and r["pm_deg"] < 45:
            if len(runs) >= 2 and runs[-2]["pm_deg"] is not None and cc != runs[-2]["ccomp_pf"]:
                slope = (r["pm_deg"] - runs[-2]["pm_deg"]) / (cc - runs[-2]["ccomp_pf"])
                cc = cc + (47.0 - r["pm_deg"]) / slope if slope > 0 else cc + 0.35
            else:
                cc = cc + 0.35
            cc = min(cc, 4.0)
        elif r["ugb_hz"] and r["ugb_hz"] < 10e6:
            if cc > 0.05: cc *= 0.7
            else: ib *= 1.15
        elif r["gain_db"] < 60:
            ib *= 1.15
        else:
            break
    return runs

def main():
    os.makedirs(os.path.join(ROOT, "decks"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "raw"), exist_ok=True)
    out = {"protocol": "see module docstring", "specs_ngspice_ss105":
           {"gain_db_min": 60, "ugb_hz_min": 10e6, "pm_deg_min": 45, "CL_pF": 1.0}}
    out["baseline_anchor_shared"] = simulate(12, 12.0, 0.0, tag="base")
    print("baseline", out["baseline_anchor_shared"], flush=True)

    km, em, wm = arm_mosplot()
    # analytic specs at Mosplot optimum via its own evaluator not retained;
    # recompute W from knobs through shared equations is arm-specific, so
    # store knobs and derive minput from a fresh Mosplot point lookup.
    print("mosplot knobs", km, "evals", em, "wall", wm, flush=True)
    out["arm_mosplot"] = dict(knobs=km, model_evals=em, opt_wall_s=round(wm, 2))

    ko, eo, wo, so = arm_ours()
    print("ours knobs", ko, "evals", eo, "wall", wo, "analytic", so, flush=True)
    out["arm_ours"] = dict(knobs=ko, model_evals=eo, opt_wall_s=round(wo, 2),
                           analytic_specs=so)

    # W_in for Mosplot arm: rerun its model once via Corner table
    from mosplot.optimizer.corner import Corner
    corner = Corner(name="ss", lut_path=os.path.join(ROOT, "results/gf180_mosplot_si.npz"),
                    nmos_name="nfet_03v3_ss", pmos_name="pfet_03v3_ss",
                    conditions={}, cache_dir=os.path.join(ROOT, "results/fastcache"))
    def pt_m(d, gmid, L, vds):
        tab = corner.pmos if d == "pfet" else corner.nmos
        p = tab(gmid, L * 1e-6, vds)
        return p.jd / 1e6, p.gds_id, (p.cgs + p.cgd) / 10.0
    sm = analytic_specs(pt_m, km["gmid_in"], km["ib_ua"], km["ccomp_pf"])
    out["arm_mosplot"]["analytic_specs"] = sm
    print("mosplot analytic", sm, flush=True)

    for arm, knobs, s in (("M", km, sm), ("O", ko, so)):
        runs = verify_repair(arm, knobs, s["w_in_um"])
        key = "arm_mosplot" if arm == "M" else "arm_ours"
        out[key]["ngspice_runs"] = runs
        out[key]["sims_to_first_pass"] = next(
            (i + 1 for i, r in enumerate(runs) if r["pass"]), None)
        print(arm, runs, flush=True)
        if runs and runs[-1]["pass"]:
            w = runs[-1]
            out[key]["corner_spotcheck"] = [
                simulate(w["minput"], w["ib_ua"], w["ccomp_pf"],
                         corner="typical", temp=27, tag=f"{arm}_tt27"),
                simulate(w["minput"], w["ib_ua"], w["ccomp_pf"],
                         corner="ff", temp=105, tag=f"{arm}_ff105")]
    json.dump(out, open(os.path.join(ROOT, "results/ab_results.json"), "w"), indent=1)
    print(json.dumps(out, indent=1)[:4000])

if __name__ == "__main__":
    main()
