#!/usr/bin/env python3
"""Mission094-B: wide const-trim range. Candidate bg094_dac_wide
attenuation 8:1->4:1 (outw6u, standw10.5u, LSB x2) vs x1.5
(outw4.5u standw7.5u), 9-bit (bg094_dac9), base (bg094_dac standw4.5u),
all with Mission094 compensation params COMP (sec1 chosen values).
Nominal corners range/LSB/Idd + global+mismatch trim MC subset
tt seeds401-416 (paired with 093 glob set): untrim27/85, code solve
(nominal gains), gate verify -40/27/85/105 with one Newton iteration.
Gate: max|err|<=1.824mV vs 1.216V, box<=25ppm/K (093 gates).
Schematic only GF180 3.3V <=105C, no push/layout, production HOLD."""
import sys, json, re
sys.path.insert(0, 'scripts')
from common094 import *
import numpy as np
from scipy import stats

COMP = "rzlen=33u cgplen=160u"  # sec1 chosen compensation
INC = (f".include {M}/src/bg090_ptat_dac.spice\n.include {M}/src/bg092_cand.spice\n"
       f".include {M}/src/bg094_dac.spice\n.include {M}/src/bg094_dac_wide.spice\n"
       f".include {M}/src/bg094_dac9.spice\n")
VARIANTS = {  # name: (subckt, params, bits, centre, endpoint codes)
    "base": ("bg094_dac", f"standw=4.5u {COMP}", 8, 128, (0, 128, 255)),
    "wide15": ("bg094_dac_wide", f"standw=7.5u outw=4.5u {COMP}", 8, 128, (0, 128, 255)),
    "wide2": ("bg094_dac_wide", f"standw=10.5u outw=6u {COMP}", 8, 128, (0, 128, 255)),
    "dac9": ("bg094_dac9", f"standw=10.5u {COMP}", 9, 256, (0, 256, 511)),
}

def op_job(spec):
    name, corner, temp, cc, pc, variant, mis, glob, seed = spec
    sub, params, bits, centre, _ = VARIANTS[variant]
    d = (hdr(LIB[corner], temp, mismatch=mis, glob=glob, seed=seed) + INC +
         body(temp, const_code=cc, ptat_code=pc, dac_sub=sub, dac_params=params,
              dac_bits=bits) + NODESET +
         ".control\nop\nprint v(vref) i(vdd) v(xbg.pg) v(xbg.nb) v(xbg.st)\n.endc\n.end\n")
    out = run_deck(name, d)
    vals = {}
    for k in ("v(vref)", "i(vdd)", "v(xbg.pg)", "v(xbg.nb)", "v(xbg.st)"):
        mm = re.search(re.escape(k) + r'\s*=\s*([-+.0-9eE]+)', out)
        vals[k] = float(mm.group(1)) if mm else None
    return name, vals

def solve_codes(v27, v85, gc, gp85, centre=128):
    gp27 = gp85 * 300.15 / 358.15
    A = np.array([[gc, gp27], [gc, gp85]]); b = np.array([1.216 - v27, 1.216 - v85])
    dcc, dpc = np.linalg.solve(A, b)
    cc, pc = int(round(centre + dcc)), int(round(32 + dpc))
    sat = not (0 <= cc <= 255 and 0 <= pc <= 63)
    return min(255, max(0, cc)), min(63, max(0, pc)), sat, float(centre + dcc), float(32 + dpc)

def main():
    jobs = []
    # wide2 full nominal corners x temps; others tt27/ss-40/ff105
    for corner in ("tt", "ss", "ff"):
        for temp in TEMPS_MC:
            for cc in (0, 128, 255):
                jobs.append((f"rng094_wide2_{corner}{temp}_c{cc}", corner, temp, cc, 32, "wide2", 0, 0, None))
    for variant in ("base", "wide15", "dac9"):
        for corner, temp in (("tt", 27), ("ss", -40), ("ff", 105)):
            for cc in VARIANTS[variant][4]:
                jobs.append((f"rng094_{variant}_{corner}{temp}_c{cc}", corner, temp, cc, 32, variant, 0, 0, None))
    # gains wide2 tt: gc at 27 (code144), gp at 85 (ptat48 vs 32 centre untrim85)
    jobs.append(("gain094_wide2_gc27", "tt", 27, 144, 32, "wide2", 0, 0, None))
    jobs.append(("gain094_wide2_gp85", "tt", 85, 128, 48, "wide2", 0, 0, None))
    jobs.append(("gain094_wide2_untrim85", "tt", 85, 128, 32, "wide2", 0, 0, None))
    rng = parallel(jobs, op_job, workers=8)
    nominal = {}
    for variant in VARIANTS:
        conds = [(c, t) for c in ("tt", "ss", "ff") for t in TEMPS_MC] if variant == "wide2" \
            else [("tt", 27), ("ss", -40), ("ff", 105)]
        for corner, temp in conds:
            codes = VARIANTS[variant][4]; centre = VARIANTS[variant][3]
            v = {cc: rng[f"rng094_{variant}_{corner}{temp}_c{cc}"]["v(vref)"] for cc in codes}
            idd = -rng[f"rng094_{variant}_{corner}{temp}_c{centre}"]["i(vdd)"] * 1e6
            nominal[f"{variant}_{corner}{temp}"] = dict(
                v={str(k): x for k, x in v.items()}, idd_centre_uA=idd,
                corr_up_mV=(v[codes[0]] - v[centre]) * 1e3,
                corr_dn_mV=(v[centre] - v[codes[2]]) * 1e3,
                lsb_mV=(v[codes[0]] - v[codes[2]]) / codes[2] * 1e3,
                off_centre_mV=(v[centre] - 1.216) * 1e3)
            n = nominal[f"{variant}_{corner}{temp}"]
            print(f"nominal {variant} {corner}{temp}: up{n['corr_up_mV']:.1f} dn{n['corr_dn_mV']:.1f} "
                  f"LSB{n['lsb_mV']:.3f} off{n['off_centre_mV']:.2f}mV Idd{idd:.1f}uA", flush=True)
    gc = (rng["gain094_wide2_gc27"]["v(vref)"] - rng["rng094_wide2_tt27_c128"]["v(vref)"]) / 16
    gp = (rng["gain094_wide2_gp85"]["v(vref)"] - rng["gain094_wide2_untrim85"]["v(vref)"]) / 16
    print(f"gains wide2 tt gc {gc*1e3:.3f}mV/code gp85 {gp*1e3:.3f}mV/code", flush=True)

    # trim MC subset: global+mismatch tt seeds401-416, wide2
    jobs = [(f"mc094_wide2_glob_s{s}_untrim_{t}", "tt", t, 128, 32, "wide2", 1, 1, s)
            for s in range(401, 417) for t in (27, 85)]
    r1 = parallel(jobs, op_job, workers=8)
    codes = {}
    for s in range(401, 417):
        v = {t: r1[f"mc094_wide2_glob_s{s}_untrim_{t}"]["v(vref)"] for t in (27, 85)}
        cc, pc, sat, cc_raw, pc_raw = solve_codes(v[27], v[85], gc, gp)
        codes[s] = dict(const=cc, ptat=pc, sat=sat, cc_raw=cc_raw, pc_raw=pc_raw, untrim=v)
    for it in (1, 2):
        jobs = [(f"mc094_wide2_glob_s{s}_trim{it}_{t}", "tt", t, codes[s]["const"],
                 codes[s]["ptat"], "wide2", 1, 1, s)
                for s in range(401, 417) if not codes[s].get("done") for t in TEMPS_MC]
        if not jobs: break
        r = parallel(jobs, op_job, workers=8)
        for s in range(401, 417):
            c = codes[s]
            if c.get("done"): continue
            v = {t: r[f"mc094_wide2_glob_s{s}_trim{it}_{t}"]["v(vref)"] for t in TEMPS_MC}
            c[f"trim{it}"] = v; c["iter"] = it
            e27, e85 = (v[27] - 1.216) * 1e3, (v[85] - 1.216) * 1e3
            if it == 1 and (abs(e27) > 0.35 or abs(e85) > 0.35) and not c["sat"]:
                gp27 = gp * 300.15 / 358.15
                A = np.array([[gc, gp27], [gc, gp]])
                dcc, dpc = np.linalg.solve(A, np.array([1.216 - v[27], 1.216 - v[85]]))
                c["const"] = min(255, max(0, int(round(c["const"] + dcc))))
                c["ptat"] = min(63, max(0, int(round(c["ptat"] + dpc))))
            else:
                c["done"] = True
    rows = []
    for s in range(401, 417):
        c = codes[s]; v = c[f"trim{c['iter']}"]
        V = np.array([v[t] for t in TEMPS_MC]); err = (V - 1.216) * 1e3
        rows.append(dict(seed=s, const=c["const"], ptat=c["ptat"], sat=c["sat"],
            cc_raw=c["cc_raw"], pc_raw=c["pc_raw"], iter=c["iter"],
            untrim_err27_mV=(c["untrim"][27] - 1.216) * 1e3,
            err_mV={str(t): float(e) for t, e in zip(TEMPS_MC, err)},
            max_err_mV=float(np.max(np.abs(err))),
            box_ppmK=float((V.max() - V.min()) / 1.216 / 145 * 1e6)))
    un = sigma_ci([x["untrim_err27_mV"] for x in rows])
    ccraw = sigma_ci([x["cc_raw"] for x in rows])
    def tail(mu, sig, lo=0, hi=255):
        return float(stats.norm.cdf((lo - mu) / sig) + 1 - stats.norm.cdf((hi - mu) / sig))
    npass = sum(1 for x in rows if x["max_err_mV"] <= GATE_ERR_MV and x["box_ppmK"] <= GATE_BOX)
    summary = dict(untrim27=un, cc_raw=ccraw,
        gauss_tail_wide2=tail(ccraw["mean"], ccraw["sigma"]),
        n_sat=sum(x["sat"] for x in rows), gate_pass=f"{npass}/16",
        max_err_max=max(x["max_err_mV"] for x in rows),
        box_max=max(x["box_ppmK"] for x in rows),
        const_range=[min(x["const"] for x in rows), max(x["const"] for x in rows)],
        ptat_range=[min(x["ptat"] for x in rows), max(x["ptat"] for x in rows)])
    print("MC wide2 glob", json.dumps(summary), flush=True)
    json.dump(dict(comp=COMP, nominal=nominal, gains=dict(gc_mV=gc * 1e3, gp85_mV=gp * 1e3),
                   mc_rows=rows, mc_summary=summary),
              open(M / "results/trim_wide094.json", "w"), indent=1)
    print("TRIM_WIDE094_DONE")

if __name__ == "__main__":
    main()
