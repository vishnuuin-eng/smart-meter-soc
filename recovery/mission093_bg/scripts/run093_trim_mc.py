#!/usr/bin/env python3
"""Mission093 trim MC: W9 (standw4.5u) vs W8.5 (standw4.25u), paired seeds.
Mismatch tt/ss/ff n=16 seeds301-316; global+mismatch tt n=16 seeds401-416
(tt lib so global not double-counted, as 090). Two-temp joint solve as
091/090, verify -40/27/85/105, one Newton iteration if |err27/85|>0.35mV.
Gate max|err|<=1.824mV, box<=25ppm/K. Also nominal code0/255 range decks.
Trim range checked vs sigma_outside=8.58mV (092-C n=32) and vs measured
untrim sigma here; Gaussian saturation tails [E] from measured mean/sigma."""
import sys, json, math
sys.path.insert(0, 'scripts')
from common093 import *
import numpy as np
from scipy import stats

SETS = [("mis_tt", "tt", list(range(301, 317)), 1, 0),
        ("mis_ss", "ss", list(range(301, 317)), 1, 0),
        ("mis_ff", "ff", list(range(301, 317)), 1, 0),
        ("glob_tt", "tt", list(range(401, 417)), 1, 1)]
VARIANTS = [("W9", "4.5u"), ("W85", "4.25u")]

def op_job(spec):
    name, corner, temp, cc, pc, standw, mis, glob, seed = spec
    d = (hdr(LIB[corner], temp, mismatch=mis, glob=glob, seed=seed) + BGINC +
         body(temp, const_code=cc, ptat_code=pc, standw=standw) + NODESET +
         ".control\nop\nprint v(vref) i(vdd) v(xbg.pg) v(xbg.nb) v(xbg.st)\n.endc\n.end\n")
    out = run_deck(name, d)
    vals = {}
    for k in ("v(vref)", "i(vdd)", "v(xbg.pg)", "v(xbg.nb)", "v(xbg.st)"):
        mm = re.search(re.escape(k) + r'\s*=\s*([-+.0-9eE]+)', out)
        vals[k] = float(mm.group(1)) if mm else None
    return name, vals

def solve_codes(v27, v85, gc27, gp85):
    gp27 = gp85 * 300.15 / 358.15
    A = np.array([[gc27, gp27], [gc27, gp85]]); b = np.array([1.216 - v27, 1.216 - v85])
    dcc, dpc = np.linalg.solve(A, b)
    cc, pc = int(round(128 + dcc)), int(round(32 + dpc))
    sat = not (0 <= cc <= 255 and 0 <= pc <= 63)
    return min(255, max(0, cc)), min(63, max(0, pc)), sat, float(128 + dcc), float(32 + dpc)

def main():
    # nominal range decks
    jobs = []
    for vname, standw in VARIANTS:
        for corner in ("tt", "ss", "ff"):
            for cc in (0, 128, 255):
                jobs.append((f"range093_{vname}_{corner}_c{cc}", corner, 27, cc, 32, standw, 0, 0, None))
    rng = parallel(jobs, op_job, workers=12)
    range_res = {}
    for vname, standw in VARIANTS:
        for corner in ("tt", "ss", "ff"):
            v = {cc: rng[f"range093_{vname}_{corner}_c{cc}"]["v(vref)"] for cc in (0, 128, 255)}
            range_res[f"{vname}_{corner}"] = dict(
                v_code0=v[0], v_code128=v[128], v_code255=v[255],
                corr_up_mV=(v[0] - v[128]) * 1e3, corr_dn_mV=(v[128] - v[255]) * 1e3,
                lsb_mV=(v[0] - v[255]) / 255 * 1e3, off128_mV=(v[128] - 1.216) * 1e3)
            print("range", vname, corner, {k: round(x, 3) if isinstance(x, float) else x
                                           for k, x in range_res[f"{vname}_{corner}"].items()}, flush=True)
    # phase 1
    jobs = []
    for vname, standw in VARIANTS:
        for sname, corner, seeds, mis, glob in SETS:
            for s in seeds:
                for t in (27, 85):
                    jobs.append((f"mc093_{vname}_{sname}_s{s}_untrim_{t}", corner, t, 128, 32, standw, mis, glob, s))
                if vname == "W9":
                    jobs.append((f"mc093_{vname}_{sname}_s{s}_gc_27", corner, 27, 144, 32, standw, mis, glob, s))
                    jobs.append((f"mc093_{vname}_{sname}_s{s}_gp_85", corner, 85, 128, 48, standw, mis, glob, s))
    r1 = parallel(jobs, op_job, workers=12); print("phase1", len(jobs), flush=True)
    codes = {}
    for vname, standw in VARIANTS:
        for sname, corner, seeds, mis, glob in SETS:
            for s in seeds:
                v = {t: r1[f"mc093_{vname}_{sname}_s{s}_untrim_{t}"]["v(vref)"] for t in (27, 85)}
                if any(x is None for x in v.values()):
                    codes[(vname, sname, s)] = None; continue
                # gains measured at W9, shared with W85 (standw changes standing
                # current only, not LSB; Newton iteration absorbs residual)
                gc = (r1[f"mc093_W9_{sname}_s{s}_gc_27"]["v(vref)"] - r1[f"mc093_W9_{sname}_s{s}_untrim_27"]["v(vref)"]) / 16
                gp = (r1[f"mc093_W9_{sname}_s{s}_gp_85"]["v(vref)"] - r1[f"mc093_W9_{sname}_s{s}_untrim_85"]["v(vref)"]) / 16
                cc, pc, sat, cc_raw, pc_raw = solve_codes(v[27], v[85], gc, gp)
                codes[(vname, sname, s)] = dict(const=cc, ptat=pc, sat=sat, cc_raw=cc_raw,
                    pc_raw=pc_raw, gc_mV=gc * 1e3, gp85_mV=gp * 1e3, untrim=v, iter=1)
    for it in (1, 2):
        jobs = []
        for vname, standw in VARIANTS:
            for sname, corner, seeds, mis, glob in SETS:
                for s in seeds:
                    c = codes[(vname, sname, s)]
                    if c is None or c.get("done"): continue
                    for t in TEMPS_MC:
                        jobs.append((f"mc093_{vname}_{sname}_s{s}_trim{it}_{t}", corner, t,
                                     c["const"], c["ptat"], standw, mis, glob, s))
        if not jobs: break
        r = parallel(jobs, op_job, workers=12); print(f"verify{it}", len(jobs), flush=True)
        for vname, standw in VARIANTS:
            for sname, corner, seeds, mis, glob in SETS:
                for s in seeds:
                    c = codes[(vname, sname, s)]
                    if c is None or c.get("done"): continue
                    v = {t: r[f"mc093_{vname}_{sname}_s{s}_trim{it}_{t}"]["v(vref)"] for t in TEMPS_MC}
                    c[f"trim{it}"] = v; c["iter"] = it
                    if any(x is None for x in v.values()):
                        c["done"] = True; c["fail"] = "no_op_trim"; continue
                    e27, e85 = (v[27] - 1.216) * 1e3, (v[85] - 1.216) * 1e3
                    if it == 1 and (abs(e27) > 0.35 or abs(e85) > 0.35) and not c["sat"]:
                        gc = c["gc_mV"] * 1e-3; gp85 = c["gp85_mV"] * 1e-3
                        gp27 = gp85 * 300.15 / 358.15
                        A = np.array([[gc, gp27], [gc, gp85]])
                        dcc, dpc = np.linalg.solve(A, np.array([1.216 - v[27], 1.216 - v[85]]))
                        c["const"] = min(255, max(0, int(round(c["const"] + dcc))))
                        c["ptat"] = min(63, max(0, int(round(c["ptat"] + dpc))))
                    else:
                        c["done"] = True
    res = dict(range_nominal=range_res, sets={})
    for vname, standw in VARIANTS:
        for sname, corner, seeds, mis, glob in SETS:
            rows = []
            for s in seeds:
                c = codes[(vname, sname, s)]
                if c is None:
                    rows.append(dict(seed=s, fail="no_op_untrim")); continue
                v = c.get(f"trim{c['iter']}", {})
                if any(v.get(t) is None for t in TEMPS_MC):
                    rows.append(dict(seed=s, fail="no_op_trim", const=c["const"], ptat=c["ptat"])); continue
                V = np.array([v[t] for t in TEMPS_MC]); err = (V - 1.216) * 1e3
                rows.append(dict(seed=s, const=c["const"], ptat=c["ptat"], sat=c["sat"],
                    cc_raw=c["cc_raw"], pc_raw=c["pc_raw"], iter=c["iter"],
                    untrim_err27_mV=(c["untrim"][27] - 1.216) * 1e3,
                    untrim_err85_mV=(c["untrim"][85] - 1.216) * 1e3,
                    gc_mV=c["gc_mV"], gp85_mV=c["gp85_mV"],
                    err_mV={str(t): float(e) for t, e in zip(TEMPS_MC, err)},
                    max_err_mV=float(np.max(np.abs(err))),
                    box_ppmK=float((V.max() - V.min()) / 1.216 / 145 * 1e6)))
            ok = [x for x in rows if "max_err_mV" in x]
            npass = sum(1 for x in ok if x["max_err_mV"] <= GATE_ERR_MV and x["box_ppmK"] <= GATE_BOX)
            un = sigma_ci([x["untrim_err27_mV"] for x in ok])
            # Gaussian saturation tail [E]: required const code raw distribution
            ccraw = sigma_ci([x["cc_raw"] for x in ok]); pcraw = sigma_ci([x["pc_raw"] for x in ok])
            def tail(mu, sig, lo, hi):
                return float(stats.norm.cdf((lo - mu) / sig) + 1 - stats.norm.cdf((hi - mu) / sig))
            entry = dict(corner=corner, n=len(seeds), yield_gate=f"{npass}/{len(ok)}",
                n_no_op=len(rows) - len(ok), n_sat=sum(1 for x in ok if x["sat"]),
                untrim_err27_mV=un,
                const_code=sigma_ci([x["const"] for x in ok]),
                const_code_raw=ccraw, ptat_code=sigma_ci([x["ptat"] for x in ok]),
                ptat_code_raw=pcraw,
                gauss_sat_tail_const=tail(ccraw["mean"], ccraw["sigma"], -0.5, 255.5),
                gauss_sat_tail_ptat=tail(pcraw["mean"], pcraw["sigma"], -0.5, 63.5),
                max_err_max_mV=max(x["max_err_mV"] for x in ok),
                box_max_ppmK=max(x["box_ppmK"] for x in ok),
                gc_mV=sigma_ci([x["gc_mV"] for x in ok]), per_seed=rows)
            res["sets"][f"{vname}_{sname}"] = entry
            print(vname, sname, entry["yield_gate"], "untrim mean/sig",
                  round(un["mean"], 2), round(un["sigma"], 2),
                  "CI", [round(x, 2) for x in un["sigma_ci95"]],
                  "const", round(entry["const_code"]["mean"], 1),
                  [entry["const_code"]["min"], entry["const_code"]["max"]],
                  "ptat", round(entry["ptat_code"]["mean"], 1),
                  [entry["ptat_code"]["min"], entry["ptat_code"]["max"]],
                  "satTailC %.2e" % entry["gauss_sat_tail_const"],
                  "maxerr", round(entry["max_err_max_mV"], 3),
                  "box", round(entry["box_max_ppmK"], 2), flush=True)
    # paired W85-W9
    paired = {}
    for sname, corner, seeds, mis, glob in SETS:
        a = {x["seed"]: x for x in res["sets"][f"W9_{sname}"]["per_seed"] if "max_err_mV" in x}
        b = {x["seed"]: x for x in res["sets"][f"W85_{sname}"]["per_seed"] if "max_err_mV" in x}
        common = sorted(set(a) & set(b))
        paired[sname] = dict(n=len(common),
            d_untrim27_mV=sigma_ci([b[s]["untrim_err27_mV"] - a[s]["untrim_err27_mV"] for s in common]),
            d_const_code=sigma_ci([b[s]["const"] - a[s]["const"] for s in common]))
        print("paired", sname, "dUntrim", round(paired[sname]["d_untrim27_mV"]["mean"], 3),
              "+/-", round(paired[sname]["d_untrim27_mV"]["sigma"], 3),
              "dConst", round(paired[sname]["d_const_code"]["mean"], 2), flush=True)
    res["paired_W85_minus_W9"] = paired
    json.dump(res, open(M / "results/trim_mc093.json", "w"), indent=1)
    print("TRIM_MC093_DONE")

if __name__ == "__main__":
    main()
