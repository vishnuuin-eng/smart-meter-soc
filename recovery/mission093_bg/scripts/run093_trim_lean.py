#!/usr/bin/env python3
"""Mission093 trim MC, lean execution (CPU quota under parallel missions
made full per-seed-gain + full-verify ~1150 OP decks infeasible;
run093_trim_mc.py retains the full procedure). Lean differences, stated:
- gains gc/gp measured nominal per corner (W9), shared all seeds/variants
  (LSB variation across seeds absorbed by Newton iteration on verify set);
- phase1 untrim27/85 for ALL sets/variants n=16 (mis tt/ss/ff seeds301-316,
  glob tt seeds401-416, W9/W8.5 paired) -> untrim sigma, required codes,
  saturation tails for every set;
- gate verify (-40/27/85/105, iterate once) only mis_tt both variants;
  ss/ff/glob gate verify owed [U] (091 bounded verify 18/18 prior basis).
Deck-hash cache reuses range/phase1 decks from the full run attempt."""
import sys, json
sys.path.insert(0, 'scripts')
from common093 import *
from run093_trim_mc import SETS, VARIANTS, op_job, solve_codes
import numpy as np
from scipy import stats

def main():
    # nominal range + gains
    jobs = []
    for vname, standw in VARIANTS:
        for corner in ("tt", "ss", "ff"):
            for cc in (0, 128, 255):
                jobs.append((f"range093_{vname}_{corner}_c{cc}", corner, 27, cc, 32, standw, 0, 0, None))
    for corner in ("tt", "ss", "ff"):
        jobs.append((f"gain093_{corner}_gc_27", corner, 27, 144, 32, "4.5u", 0, 0, None))
        jobs.append((f"gain093_{corner}_gp_85", corner, 85, 128, 48, "4.5u", 0, 0, None))
        jobs.append((f"gain093_{corner}_untrim_85", corner, 85, 128, 32, "4.5u", 0, 0, None))
    rng = parallel(jobs, op_job, workers=12)
    range_res, gains = {}, {}
    for vname, standw in VARIANTS:
        for corner in ("tt", "ss", "ff"):
            v = {cc: rng[f"range093_{vname}_{corner}_c{cc}"]["v(vref)"] for cc in (0, 128, 255)}
            range_res[f"{vname}_{corner}"] = dict(v_code0=v[0], v_code128=v[128], v_code255=v[255],
                corr_up_mV=(v[0] - v[128]) * 1e3, corr_dn_mV=(v[128] - v[255]) * 1e3,
                lsb_mV=(v[0] - v[255]) / 255 * 1e3, off128_mV=(v[128] - 1.216) * 1e3)
            print("range", vname, corner, {k: round(x, 3) for k, x in range_res[f"{vname}_{corner}"].items()}, flush=True)
    for corner in ("tt", "ss", "ff"):
        gc = (rng[f"gain093_{corner}_gc_27"]["v(vref)"] - rng[f"range093_W9_{corner}_c128"]["v(vref)"]) / 16
        gp = (rng[f"gain093_{corner}_gp_85"]["v(vref)"] - rng[f"gain093_{corner}_untrim_85"]["v(vref)"]) / 16
        gains[corner] = dict(gc_mV=gc * 1e3, gp85_mV=gp * 1e3)
        print("gains", corner, gains[corner], flush=True)
    # phase1 untrim
    jobs = []
    for vname, standw in VARIANTS:
        for sname, corner, seeds, mis, glob in SETS:
            for s in seeds:
                for t in (27, 85):
                    jobs.append((f"mc093_{vname}_{sname}_s{s}_untrim_{t}", corner, t, 128, 32, standw, mis, glob, s))
    r1 = parallel(jobs, op_job, workers=12); print("phase1", len(jobs), flush=True)
    codes = {}
    for vname, standw in VARIANTS:
        for sname, corner, seeds, mis, glob in SETS:
            for s in seeds:
                v = {t: r1[f"mc093_{vname}_{sname}_s{s}_untrim_{t}"]["v(vref)"] for t in (27, 85)}
                if any(x is None for x in v.values()):
                    codes[(vname, sname, s)] = None; continue
                gc = gains[corner]["gc_mV"] * 1e-3; gp = gains[corner]["gp85_mV"] * 1e-3
                cc, pc, sat, cc_raw, pc_raw = solve_codes(v[27], v[85], gc, gp)
                codes[(vname, sname, s)] = dict(const=cc, ptat=pc, sat=sat, cc_raw=cc_raw,
                    pc_raw=pc_raw, untrim=v, iter=1, corner=corner)
    # verify mis_tt only, both variants
    for it in (1, 2):
        jobs = []
        for vname, standw in VARIANTS:
            for s in range(301, 317):
                c = codes[(vname, "mis_tt", s)]
                if c is None or c.get("done"): continue
                for t in TEMPS_MC:
                    jobs.append((f"mc093_{vname}_mis_tt_s{s}_trim{it}_{t}", "tt", t,
                                 c["const"], c["ptat"], standw, 1, 0, s))
        if not jobs: break
        r = parallel(jobs, op_job, workers=12); print(f"verify{it}", len(jobs), flush=True)
        for vname, standw in VARIANTS:
            for s in range(301, 317):
                c = codes[(vname, "mis_tt", s)]
                if c is None or c.get("done"): continue
                v = {t: r[f"mc093_{vname}_mis_tt_s{s}_trim{it}_{t}"]["v(vref)"] for t in TEMPS_MC}
                c[f"trim{it}"] = v; c["iter"] = it
                if any(x is None for x in v.values()):
                    c["done"] = True; c["fail"] = "no_op_trim"; continue
                e27, e85 = (v[27] - 1.216) * 1e3, (v[85] - 1.216) * 1e3
                if it == 1 and (abs(e27) > 0.35 or abs(e85) > 0.35) and not c["sat"]:
                    gc = gains["tt"]["gc_mV"] * 1e-3; gp85 = gains["tt"]["gp85_mV"] * 1e-3
                    gp27 = gp85 * 300.15 / 358.15
                    A = np.array([[gc, gp27], [gc, gp85]])
                    dcc, dpc = np.linalg.solve(A, np.array([1.216 - v[27], 1.216 - v[85]]))
                    c["const"] = min(255, max(0, int(round(c["const"] + dcc))))
                    c["ptat"] = min(63, max(0, int(round(c["ptat"] + dpc))))
                else:
                    c["done"] = True
    res = dict(range_nominal=range_res, gains_nominal=gains, sets={},
               lean_note="nominal gains; gate verify mis_tt only; ss/ff/glob verify owed")
    for vname, standw in VARIANTS:
        for sname, corner, seeds, mis, glob in SETS:
            rows = []
            for s in seeds:
                c = codes[(vname, sname, s)]
                if c is None:
                    rows.append(dict(seed=s, fail="no_op_untrim")); continue
                row = dict(seed=s, const=c["const"], ptat=c["ptat"], sat=c["sat"],
                    cc_raw=c["cc_raw"], pc_raw=c["pc_raw"],
                    untrim_err27_mV=(c["untrim"][27] - 1.216) * 1e3,
                    untrim_err85_mV=(c["untrim"][85] - 1.216) * 1e3)
                v = c.get(f"trim{c['iter']}")
                if v and all(v.get(t) is not None for t in TEMPS_MC):
                    V = np.array([v[t] for t in TEMPS_MC]); err = (V - 1.216) * 1e3
                    row.update(iter=c["iter"], err_mV={str(t): float(e) for t, e in zip(TEMPS_MC, err)},
                        max_err_mV=float(np.max(np.abs(err))),
                        box_ppmK=float((V.max() - V.min()) / 1.216 / 145 * 1e6))
                rows.append(row)
            ok = [x for x in rows if "untrim_err27_mV" in x]
            ver = [x for x in rows if "max_err_mV" in x]
            npass = sum(1 for x in ver if x["max_err_mV"] <= GATE_ERR_MV and x["box_ppmK"] <= GATE_BOX)
            un = sigma_ci([x["untrim_err27_mV"] for x in ok])
            ccraw = sigma_ci([x["cc_raw"] for x in ok]); pcraw = sigma_ci([x["pc_raw"] for x in ok])
            def tail(mu, sig, lo, hi):
                return float(stats.norm.cdf((lo - mu) / sig) + 1 - stats.norm.cdf((hi - mu) / sig))
            entry = dict(corner=corner, n=len(seeds),
                yield_gate=(f"{npass}/{len(ver)}" if ver else "not_verified"),
                n_no_op=len(rows) - len(ok), n_sat=sum(1 for x in ok if x["sat"]),
                untrim_err27_mV=un, const_code=sigma_ci([x["const"] for x in ok]),
                const_code_raw=ccraw, ptat_code=sigma_ci([x["ptat"] for x in ok]),
                ptat_code_raw=pcraw,
                gauss_sat_tail_const=tail(ccraw["mean"], ccraw["sigma"], -0.5, 255.5),
                gauss_sat_tail_ptat=tail(pcraw["mean"], pcraw["sigma"], -0.5, 63.5),
                max_err_max_mV=max([x["max_err_mV"] for x in ver], default=None),
                box_max_ppmK=max([x["box_ppmK"] for x in ver], default=None),
                per_seed=rows)
            res["sets"][f"{vname}_{sname}"] = entry
            print(vname, sname, entry["yield_gate"], "untrim mean/sig", round(un["mean"], 2),
                  round(un["sigma"], 2), "CI", [round(x, 2) for x in un["sigma_ci95"]],
                  "const", round(entry["const_code"]["mean"], 1),
                  [entry["const_code"]["min"], entry["const_code"]["max"]],
                  "ptat", round(entry["ptat_code"]["mean"], 1),
                  [entry["ptat_code"]["min"], entry["ptat_code"]["max"]],
                  "satTailC %.2e" % entry["gauss_sat_tail_const"],
                  "maxerr", entry["max_err_max_mV"], "box", entry["box_max_ppmK"], flush=True)
    paired = {}
    for sname, corner, seeds, mis, glob in SETS:
        a = {x["seed"]: x for x in res["sets"][f"W9_{sname}"]["per_seed"] if "untrim_err27_mV" in x}
        b = {x["seed"]: x for x in res["sets"][f"W85_{sname}"]["per_seed"] if "untrim_err27_mV" in x}
        common = sorted(set(a) & set(b))
        paired[sname] = dict(n=len(common),
            d_untrim27_mV=sigma_ci([b[s]["untrim_err27_mV"] - a[s]["untrim_err27_mV"] for s in common]),
            d_const_code=sigma_ci([b[s]["const"] - a[s]["const"] for s in common]))
        print("paired", sname, "dUntrim", round(paired[sname]["d_untrim27_mV"]["mean"], 3),
              "+/-", round(paired[sname]["d_untrim27_mV"]["sigma"], 3),
              "dConst", round(paired[sname]["d_const_code"]["mean"], 2), flush=True)
    res["paired_W85_minus_W9"] = paired
    json.dump(res, open(M / "results/trim_mc093.json", "w"), indent=1)
    print("TRIM_LEAN093_DONE")

if __name__ == "__main__":
    main()
