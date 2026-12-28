#!/usr/bin/env python3
"""Mission110 trim MC + ff-40 startup + x2 vs x4 decision.
GF180 3.3V schematic only, layout gated, NO push, production HOLD, <=105C.
Chosen stack (Mission109): sin15mir15chop core (DEM+servo-chop) +
const DAC att+stand WL3 standw=10.22u + PTAT att3stand2 standk=7.46.
(1) Anchor OP vs Mission109 exact + per-corner trim gains gc/gp.
(2) FULL trim MC at target 1.2164V (099 candidate), same sets/seeds as
    Mission099 (glob_tt 64 s501-564, mis_ss 32 s601-632, mis_ff 32
    s701-732), two-temp 27+85 closed-loop solve + Newton + const search,
    verify -40/27/85/105. Gates unchanged: max|err|<=1.824mV vs 1.216V,
    box<=25ppm/K. Static frozen-phase OP (ph/sch as Mission109 noise
    decks); dynamic mean shift +0.43mV [M109] reported separately.
    OP alternate states repaired by DC vdd-sweep continuation, counted.
(3) ff-40 startup tran x1/x2/x4 full chain (DEM+notch+chop2 buffer,
    clocks running, discharged caps, vdd ramps 1/50/1000/5000us) +
    x2 mismatch seeds; nb+ overshoot gate <=50mV (092), started/settle.
Modes: anchor | trim | startup | all
"""
import sys, json, math, pathlib, concurrent.futures, re, hashlib, os
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
import run104 as R
M = R.M; T = R.T
LIB = {"tt": "typical", "ss": "ss", "ff": "ff"}
TEMPS = [-40, 27, 85, 105]
VREF_GATE = 1.216; VREF_TGT = 1.2164
GATE_ERR = 1.824; GATE_BOX = 25.0
PHASES = "Vph1 ph1 0 0\nVph2 ph2 0 3.3\nVph3 ph3 0 3.3\nVsch sch 0 3.3\nVschb schb 0 0\n"
CORES = [("A", "ph1 ph2 ph3", "sch schb"), ("B", "ph2 ph3 ph1", "schb sch"),
         ("C", "ph3 ph1 ph2", "sch schb"), ("D", "ph1 ph2 ph3", "schb sch")]
INC = "".join(f".include {M}/src/{f}\n" for f in
    ["bg099_hys.spice", "bg099_chop.spice", "bg109_dac_attstandwl3.spice",
     "por091.spice", "ref_buf104.spice", "bg104_sin15mir15chop.spice",
     "bg109_ptat_att3stand2.spice"])

def head(lib, temp, mismatch=0, glob=0, seed=None):
    bjt = "bjt_typical" if lib == "typical" else f"bjt_{lib}"
    res = "res_typical" if lib == "typical" else f"res_{lib}"
    mim = "mimcap_typical" if lib == "typical" else f"mimcap_{lib}"
    s = (f".include {R.PDK}/design.ngspice\n.param sw_stat_mismatch={mismatch}\n"
         f".param sw_stat_global={glob}\n.param fnoicor=1\n"
         f".lib {R.PDK}/sm141064.ngspice {lib}\n.lib {R.PDK}/sm141064.ngspice {bjt}\n"
         f".lib {R.PDK}/sm141064.ngspice {res}\n.lib {R.PDK}/sm141064.ngspice {mim}\n"
         f".options temp={temp} itl1=500 reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12\n")
    if seed is not None: s += f".options seed={seed}\n"
    return s

BCURV=False
CORE_SUB="bg104_sin15mir15chop"
C_RATIO=0.059648330550785854
def core_block(sfx, ph, sch, cc=128, pc=32, temp=27):
    cp, cvs = R.dac(cc, f"s{sfx}", 8); tp, tvs = R.dac(pc, f"t{sfx}", 6)
    return (f"Xbg{sfx} vdd 0 vref{sfx} ibp{sfx} ibn{sfx} icp1{sfx} icn2{sfx} {ph} {sch} {CORE_SUB}\n"
      f"Cnt1{sfx} xbg{sfx}.nt1 0 20p\nCnt2{sfx} xbg{sfx}.nt2 0 20p\n" + R.loads(sfx) +
      f"Rref{sfx} vref{sfx} 0 100meg\n"
      f"Xdac{sfx} vdd 0 vref{sfx} {cp} bg109_dac_attstandwl3 standw=10.22u outw=6u rzlen=33u cgplen=160u\n{cvs}"
      f"Xptat{sfx} vdd 0 vref{sfx} xbg{sfx}.pg xbg{sfx}.vbc {tp} bg109_ptat_att3stand2 standk=7.46\n{tvs}"
      + R.nodeset(sfx, f"vref{sfx}") +
      (f"Bcurv{sfx} vdd vref{sfx} I={{{-C_RATIO:.8g}*{(lambda T: __import__('math').log(T/300.15)-1+300.15/T)(temp+273.15):.8g}*i(Vsibp{sfx})}}\n" if BCURV else ""))

def run_deck(name, deck, timeout=900, rawfile=None):
    (M / f"decks/{name}.spice").write_text(deck)
    h = hashlib.sha256(deck.encode()).hexdigest()
    hf = M / f"logs/{name}.deckhash"; logf = M / f"logs/{name}.log"
    if hf.exists() and hf.read_text().strip() == h and logf.exists() \
       and (rawfile is None or pathlib.Path(rawfile).exists()):
        return logf.read_text()
    env = dict(os.environ); env["OMP_NUM_THREADS"] = "1"
    import subprocess
    try:
        r = subprocess.run([R.NG, "-b", str(M / f"decks/{name}.spice")],
                           capture_output=True, text=True, timeout=timeout, env=env)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        out = "TIMEOUT"
    logf.write_text(out); hf.write_text(h + "\n")
    return out

def op_job(spec):
    name, corner, temp, cc, pc, mis, glob, seed = spec
    body = core_block("A", "ph1 ph2 ph3", "sch schb", cc, pc, temp) + "CvrefA vrefA 0 47p\n"
    deck = (f"m110_{name}\n" + head(LIB[corner], temp, mis, glob, seed) + INC.replace("bg104_sin15mir15chop.spice", CORE_SUB+".spice") +
            f"Vdd vdd 0 3.3\n{PHASES}{body}"
            f".control\nop\nprint v(vrefA) i(vdd) v(xbgA.st) v(xbgA.nb) v(xbgA.pg)\n.endc\n.end\n")
    out = run_deck(name, deck); vals = R.prints(out)
    v = vals.get("v(vrefa)"); repaired = False
    if v is None or not (1.21 < v < 1.27):
        csv = M / f"raw/{name}_dcs.csv"
        deck2 = (f"m110_{name}_dcs\n" + head(LIB[corner], temp, mis, glob, seed) + INC.replace("bg104_sin15mir15chop.spice", CORE_SUB+".spice") +
                 f"Vdd vdd 0 3.3\n{PHASES}{body}"
                 f".control\ndc vdd 0 3.3 0.05\nwrdata {csv} v(vrefA) v(xbgA.st)\n.endc\n.end\n")
        run_deck(name + "_dcs", deck2, rawfile=csv)
        if csv.exists():
            a = np.loadtxt(csv); v = float(a[-1, 1]); repaired = True
    return name, dict(vref=v, repaired=repaired,
                      idd_uA=abs(vals["i(vdd)"]) * 1e6 if "i(vdd)" in vals and not repaired else None,
                      st=vals.get("v(xbga.st)"), nb=vals.get("v(xbga.nb)"))

def parallel(jobs, fn, workers=4):
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        return dict(ex.map(fn, jobs))

def sigma_ci(vals):
    from scipy import stats
    a = np.array([v for v in vals if v is not None], dtype=float); n = len(a)
    if n < 2: return dict(n=n, mean=float(a[0]) if n else None)
    s = float(np.std(a, ddof=1))
    return dict(n=n, mean=float(np.mean(a)), sigma=s,
                sigma_ci95=[float(s * math.sqrt((n-1)/stats.chi2.ppf(0.975, n-1))),
                            float(s * math.sqrt((n-1)/stats.chi2.ppf(0.025, n-1)))],
                min=float(a.min()), max=float(a.max()))

# ---------- anchor + gains ----------
def anchor():
    jobs = []
    for corner in ("tt", "ss", "ff"):
        for temp in TEMPS:
            jobs.append((f"anc110_nom_{corner}{temp}", corner, temp, 128, 32, 0, 0, None))
        jobs.append((f"anc110_gain_{corner}_gc27", corner, 27, 144, 32, 0, 0, None))
        jobs.append((f"anc110_gain_{corner}_gc85", corner, 85, 144, 32, 0, 0, None))
        jobs.append((f"anc110_gain_{corner}_gp27", corner, 27, 128, 48, 0, 0, None))
        jobs.append((f"anc110_gain_{corner}_gp85", corner, 85, 128, 48, 0, 0, None))
    for cc in (0, 255):
        jobs.append((f"anc110_rng_tt27_c{cc}", "tt", 27, cc, 32, 0, 0, None))
    for pc in (0, 63):
        jobs.append((f"anc110_rng_tt27_p{pc}", "tt", 27, 128, pc, 0, 0, None))
        jobs.append((f"anc110_rng_tt85_p{pc}", "tt", 85, 128, pc, 0, 0, None))
    r = parallel(jobs, op_job)
    gains = {}
    for corner in ("tt", "ss", "ff"):
        gc27 = (r[f"anc110_gain_{corner}_gc27"]["vref"] - r[f"anc110_nom_{corner}27"]["vref"]) / 16
        gc85 = (r[f"anc110_gain_{corner}_gc85"]["vref"] - r[f"anc110_nom_{corner}85"]["vref"]) / 16
        gp27 = (r[f"anc110_gain_{corner}_gp27"]["vref"] - r[f"anc110_nom_{corner}27"]["vref"]) / 16
        gp85 = (r[f"anc110_gain_{corner}_gp85"]["vref"] - r[f"anc110_nom_{corner}85"]["vref"]) / 16
        gains[corner] = dict(gc27_mV=gc27*1e3, gc85_mV=gc85*1e3, gp27_mV=gp27*1e3, gp85_mV=gp85*1e3)
        print(corner, "nom", {t: round(r[f"anc110_nom_{corner}{t}"]["vref"], 5) for t in TEMPS},
              "idd27", round(r[f"anc110_nom_{corner}27"]["idd_uA"], 1),
              "gains mV", {k: round(v, 3) for k, v in gains[corner].items()}, flush=True)
    print("anchor tt27 vref", r["anc110_nom_tt27"]["vref"], "(109 chosen 1.207452)",
          "ss105", r["anc110_nom_ss105"]["vref"], "(109 1.21282)", flush=True)
    print("const range tt27 mV", (r["anc110_rng_tt27_c0"]["vref"]-r["anc110_nom_tt27"]["vref"])*1e3,
          (r["anc110_rng_tt27_c255"]["vref"]-r["anc110_nom_tt27"]["vref"])*1e3,
          "ptat range tt27/85 mV",
          (r["anc110_rng_tt27_p0"]["vref"]-r["anc110_nom_tt27"]["vref"])*1e3,
          (r["anc110_rng_tt27_p63"]["vref"]-r["anc110_nom_tt27"]["vref"])*1e3,
          (r["anc110_rng_tt85_p0"]["vref"]-r["anc110_nom_tt85"]["vref"])*1e3,
          (r["anc110_rng_tt85_p63"]["vref"]-r["anc110_nom_tt85"]["vref"])*1e3, flush=True)
    json.dump(dict(op=r, gains=gains), open(M / "results/anchor110.json", "w"), indent=1)
    return gains

# ---------- trim MC ----------
SETS = [("glob_tt", "tt", 1, 1, range(501, 565)),
        ("mis_ss", "ss", 1, 0, range(601, 633)),
        ("mis_ff", "ff", 1, 0, range(701, 733))]

def trim_mc(gains, sets=SETS, prefix="trim110", outfile="trim_mc110.json"):
    def solve(v27, v85, corner, cc0=128, pc0=32):
        g = gains[corner]
        A = np.array([[g["gc27_mV"]/1e3, g["gp27_mV"]/1e3],
                      [g["gc85_mV"]/1e3, g["gp85_mV"]/1e3]])
        dcc, dpc = np.linalg.solve(A, np.array([VREF_TGT - v27, VREF_TGT - v85]))
        ccr, pcr = cc0 + dcc, pc0 + dpc
        sat = not (0 <= ccr <= 255 and 0 <= pcr <= 63)
        return int(min(255, max(0, round(ccr)))), int(min(63, max(0, round(pcr)))), sat, float(ccr), float(pcr)
    out = {}
    for sname, corner, mis, glob, seeds in sets:
        seeds = list(seeds)
        jobs = [(f"{prefix}_{sname}_s{s}_untrim{t}", corner, t, 128, 32, mis, glob, s)
                for s in seeds for t in (27, 85)]
        r = parallel(jobs, op_job); st = {}
        for s in seeds:
            v = {t: r[f"{prefix}_{sname}_s{s}_untrim{t}"]["vref"] for t in (27, 85)}
            cc, pc, sat, ccr, pcr = solve(v[27], v[85], corner)
            st[s] = dict(seed=s, const=cc, ptat=pc, sat=sat, cc_raw=ccr, pc_raw=pcr,
                         untrim={str(t): v[t] for t in v}, n_meas=2, stage="solve",
                         repairs=sum(r[f"{prefix}_{sname}_s{s}_untrim{t}"]["repaired"] for t in (27, 85)))
        print(sname, "untrim done", flush=True)
        for it in (1, 2):
            todo = [s for s in seeds if st[s]["stage"] in ("solve", "newton")]
            if not todo: break
            jobs = [(f"{prefix}_{sname}_s{s}_trim{it}_{t}", corner, t, st[s]["const"],
                     st[s]["ptat"], mis, glob, s) for s in todo for t in (27, 85)]
            r = parallel(jobs, op_job)
            for s in todo:
                v = {t: r[f"{prefix}_{sname}_s{s}_trim{it}_{t}"]["vref"] for t in (27, 85)}
                st[s]["n_meas"] += 2
                st[s]["repairs"] += sum(r[f"{prefix}_{sname}_s{s}_trim{it}_{t}"]["repaired"] for t in (27, 85))
                st[s][f"trim{it}"] = {str(t): v[t] for t in v}
                st[s]["idd_trim27_uA"] = r[f"{prefix}_{sname}_s{s}_trim{it}_27"]["idd_uA"]
                e27, e85 = (v[27]-VREF_TGT)*1e3, (v[85]-VREF_TGT)*1e3
                if it == 1 and (abs(e27) > 0.35 or abs(e85) > 0.35) and not st[s]["sat"]:
                    cc, pc, sat, _, _ = solve(v[27], v[85], corner, st[s]["const"], st[s]["ptat"])
                    st[s]["const"], st[s]["ptat"] = cc, pc; st[s]["stage"] = "newton"
                else:
                    st[s]["stage"] = "verify"
            print(sname, f"trim{it} done", flush=True)
        jobs = [(f"{prefix}_{sname}_s{s}_ver{t}", corner, t, st[s]["const"], st[s]["ptat"],
                 mis, glob, s) for s in seeds for t in (-40, 105)]
        r = parallel(jobs, op_job)
        for s in seeds:
            last = "trim2" if "trim2" in st[s] else "trim1"
            v = {int(t): x for t, x in st[s][last].items()}
            for t in (-40, 105):
                v[t] = r[f"{prefix}_{sname}_s{s}_ver{t}"]["vref"]
                st[s]["repairs"] += r[f"{prefix}_{sname}_s{s}_ver{t}"]["repaired"]
            st[s]["n_meas"] += 2; st[s]["ver"] = {str(t): v[t] for t in TEMPS}
        def errs(s):
            V = np.array([st[s]["ver"][str(t)] for t in TEMPS])
            return (V - VREF_GATE)*1e3, float((V.max()-V.min())/VREF_GATE/145*1e6)
        bad_all = [s for s in seeds if np.max(np.abs(errs(s)[0])) > 1.0 and not st[s]["sat"]]
        bad = sorted(bad_all, key=lambda s: -np.max(np.abs(errs(s)[0])))[:8]  # capped: systematic curvature cannot be const-searched away; worst-8 proof
        print(sname, "search seeds capped worst8 of", len(bad_all), bad, flush=True)
        if bad:
            def dcs(s):
                e, _ = errs(s)
                return (-3, -2, -1) if e[1] + e[2] < 0.8 else (1, 2, 3)
            jobs = [(f"{prefix}_{sname}_s{s}_srch{dc:+d}_{t}", corner, t,
                     min(255, max(0, st[s]["const"]+dc)), st[s]["ptat"], mis, glob, s)
                    for s in bad for dc in dcs(s) for t in (27, 85)]
            r = parallel(jobs, op_job)
            for s in bad:
                e, _ = errs(s)
                cands = [(0, abs(e[1]-0.4) + abs(e[2]-0.4))]
                for dc in dcs(s):
                    ee = {t: (r[f"{prefix}_{sname}_s{s}_srch{dc:+d}_{t}"]["vref"]-VREF_TGT)*1e3
                          for t in (27, 85)}
                    cands.append((dc, abs(ee[27]) + abs(ee[85])))
                    st[s]["repairs"] += sum(r[f"{prefix}_{sname}_s{s}_srch{dc:+d}_{t}"]["repaired"]
                                            for t in (27, 85))
                dc_best = min(cands, key=lambda x: x[1])[0]
                st[s]["search_dc"] = dc_best; st[s]["n_meas"] += 6
                if dc_best != 0:
                    st[s]["const"] = min(255, max(0, st[s]["const"]+dc_best))
                    for t in (27, 85):
                        st[s]["ver"][str(t)] = r[f"{prefix}_{sname}_s{s}_srch{dc_best:+d}_{t}"]["vref"]
                    jobs2 = [(f"{prefix}_{sname}_s{s}_srchver{t}", corner, t, st[s]["const"],
                              st[s]["ptat"], mis, glob, s) for t in (-40, 105)]
                    r2 = parallel(jobs2, op_job)
                    for t in (-40, 105):
                        st[s]["ver"][str(t)] = r2[f"{prefix}_{sname}_s{s}_srchver{t}"]["vref"]
                        st[s]["repairs"] += r2[f"{prefix}_{sname}_s{s}_srchver{t}"]["repaired"]
                    st[s]["n_meas"] += 2
        rows = []
        for s in seeds:
            e, box = errs(s)
            rows.append(dict(seed=s, const=st[s]["const"], ptat=st[s]["ptat"], sat=st[s]["sat"],
                cc_raw=st[s]["cc_raw"], pc_raw=st[s]["pc_raw"], n_meas=st[s]["n_meas"],
                repairs=st[s]["repairs"], search_dc=st[s].get("search_dc"),
                untrim_err27_mV=(st[s]["untrim"]["27"]-VREF_GATE)*1e3,
                err_mV={str(t): float(x) for t, x in zip(TEMPS, e)},
                max_err_mV=float(np.max(np.abs(e))), box_ppmK=box,
                gate_pass=bool(np.max(np.abs(e)) <= GATE_ERR and box <= GATE_BOX),
                idd_trim27_uA=st[s].get("idd_trim27_uA")))
        from scipy import stats
        def tail(mu, sig, lo, hi):
            return float(stats.norm.cdf((lo-mu)/sig) + 1 - stats.norm.cdf((hi-mu)/sig))
        cc = sigma_ci([x["cc_raw"] for x in rows]); pc = sigma_ci([x["pc_raw"] for x in rows])
        summ = dict(n=len(rows), untrim27_mV=sigma_ci([x["untrim_err27_mV"] for x in rows]),
            cc_raw=cc, pc_raw=pc,
            gauss_tail_const=tail(cc["mean"], cc["sigma"], 0, 255),
            gauss_tail_ptat=tail(pc["mean"], pc["sigma"], 0, 63),
            n_sat=sum(x["sat"] for x in rows),
            gate_pass=f"{sum(x['gate_pass'] for x in rows)}/{len(rows)}",
            max_err_mV=sigma_ci([x["max_err_mV"] for x in rows]),
            box_ppmK=sigma_ci([x["box_ppmK"] for x in rows]),
            err_m40_mV=sigma_ci([x["err_mV"]["-40"] for x in rows]),
            err_27_mV=sigma_ci([x["err_mV"]["27"] for x in rows]),
            const_range=[min(x["const"] for x in rows), max(x["const"] for x in rows)],
            ptat_range=[min(x["ptat"] for x in rows), max(x["ptat"] for x in rows)],
            total_repairs=sum(x["repairs"] for x in rows),
            idd_trim27_uA=sigma_ci([x["idd_trim27_uA"] for x in rows if x["idd_trim27_uA"]]))
        print(sname, json.dumps(summ), flush=True)
        out[sname] = dict(rows=rows, summary=summ)
        json.dump(out, open(M / f"results/{outfile}", "w"), indent=1)
    print("TRIM_MC110_DONE")
    return out

# ---------- ff-40 startup ----------
def startup_job(spec):
    name, n, corner, temp, ramp, seed = spec
    csv = M / f"raw/{name}.csv"
    clocks = R.dem_phases() + R.pulse("sch", "sch", T/4, T/2) + R.pulseb("schb", "schb", T/4, T/2)
    body = "".join(core_block(s, ph, sch) for s, ph, sch in CORES[:n])
    body += "".join(f"Cvref{s} vref{s} 0 0.001p\n" for s, _, _ in CORES[:n])
    notch = R.sc_notch([(f"vref{s}", s) for s, _, _ in CORES[:n]]).replace("=1.207", "=0")
    buf = R.chop2_buffer_chain(cq_p=10, post_wn=1, post_wp=2).replace("=1.207", "=0")
    body += notch + buf
    tend = ramp + 400  # us
    nodes = [f"vref{s}" for s, _, _ in CORES[:n]] + ["vout"] + \
            [f"xbg{s}.nb" for s, _, _ in CORES[:n]] + [f"xbg{s}.st" for s, _, _ in CORES[:n]]
    wr = " ".join(f"v({x})" for x in nodes) + " i(vdd) v(vdd)"
    deck = (f"m110_{name}\n" + head(LIB[corner], temp, mismatch=0 if seed is None else 1, seed=seed) +
            ".options method=gear reltol=0.003 trtol=2 abstol=1e-11 vntol=3e-6\n" + INC.replace("bg104_sin15mir15chop.spice", CORE_SUB+".spice") +
            f"Vdd vdd 0 PWL(0 0 {ramp}u 3.3 {tend}u 3.3)\n{clocks}{body}"
            f".ic v(vout)=0\n.tran 0.2u {tend}u 0 0.2u uic\n"
            f".control\nrun\nwrdata {csv} {wr}\n.endc\n.end\n")
    out = run_deck(name, deck, timeout=1800, rawfile=csv)
    if not csv.exists() or "TIMEOUT" in out:
        return name, dict(fail="no_csv/timeout", log_tail=out[-400:])
    a = np.loadtxt(csv); t = a[:, 0] * 1e6
    col = {node: a[:, 1 + 2*i] for i, node in enumerate(nodes)}
    idd = a[:, 1 + 2*len(nodes)]; vdd = a[:, 3 + 2*len(nodes)]
    late = t > t[-1] - 100
    r = dict(ncore=n, corner=corner, temp=temp, ramp_us=ramp, seed=seed)
    for s, _, _ in CORES[:n]:
        vref, nb, st = col[f"vref{s}"], col[f"xbg{s}.nb"], col[f"xbg{s}.st"]
        vf = float(np.median(vref[late])); nbf = float(np.median(nb[late]))
        over = np.where(np.abs(vref - vf) > 0.001)[0]
        above = st > 1.0
        r[s] = dict(started=bool(vf > 1.1), vref_final=vf,
                    vref_peak_over_mV=float((vref.max()-vf)*1e3),
                    nb_peak_over_mV=float((nb.max()-nbf)*1e3),
                    settle_1mV_us=float(t[over[-1]]) if len(over) else 0.0,
                    st_episodes=int(np.sum(above[1:] & ~above[:-1]) + (1 if above[0] else 0)),
                    st_final=float(np.median(st[late])))
    vout = col["vout"]; vo_f = float(np.median(vout[late]))
    over = np.where(np.abs(vout - vo_f) > 0.001)[0]
    r.update(vout_final=vo_f, vout_pp_mV=float((vout[late].max()-vout[late].min())*1e3),
             vout_settle_1mV_us=float(t[over[-1]]) if len(over) else 0.0,
             idd_final_uA=float(-np.median(idd[late])*1e6),
             idd_peak_uA=float(-idd.min()*1e6))
    print(name, json.dumps(r), flush=True)
    return name, r

def startup():
    specs = []
    for n in (1, 2, 4):
        for ramp in (1, 50, 1000):
            specs.append((f"start110_x{n}_ffm40_r{ramp}", n, "ff", -40, ramp, None))
    specs.append(("start110_x1_ffm40_r5000", 1, "ff", -40, 5000, None))
    for seed in range(801, 809):
        specs.append((f"start110_x2_ffm40_r50_s{seed}", 2, "ff", -40, 50, seed))
    specs.append(("start110_x2_ssm40_r50", 2, "ss", -40, 50, None))
    specs.append(("start110_x2_ss105_r50", 2, "ss", 105, 50, None))
    r = parallel(specs, startup_job, workers=4)
    json.dump(r, open(M / "results/startup110.json", "w"), indent=1)
    print("STARTUP110_DONE")
    return r

if __name__ == "__main__":
    R.buf104_src(); R.bg_variant("sin15mir15chop")
    mode = sys.argv[1] if len(sys.argv) > 1 else "anchor"
    if mode in ("anchor", "all"):
        gains = anchor()
    else:
        gains = json.load(open(M / "results/anchor110.json"))["gains"]
    if mode in ("trim", "all"):
        trim_mc(gains)
    if mode in ("trim_bcurv",):
        BCURV=True; CORE_SUB="bg110_s14m15chop"
        sub=[("glob_tt","tt",1,1,range(501,533)),("mis_ss","ss",1,0,range(601,617)),
             ("mis_ff","ff",1,0,range(701,717))]
        trim_mc(gains, sets=sub, prefix="trim110b", outfile="trim_mc110_bcurv.json")
    if mode in ("startup", "all"):
        startup()
    print("MISSION110_DONE", mode)
