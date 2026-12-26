#!/usr/bin/env python3
"""Mission093 spc2 margin check. 092: servo output cascode spc2 margin
44-102mV nominal, tightest device. Here: nominal corners x VDD,
mismatch MC margin distribution (tt27/ss-40/ff-40 n=16 seeds301-316),
one-variable variants spcw/sprefw/diodw (bg093_spc params, defaults =
bg092_cand). OP only: servo loop stability/AC not measured [U]."""
import sys, json
sys.path.insert(0, 'scripts')
from common093 import *
import numpy as np

DEV = ("mp1 mc1 mc9 mnb1 stail sin1 sfd1 snc1 snc2 outd spref spout spc1 spc2 sup sdet").split()
NODES = "pg vbc nb nt1 st sna pgd snb sno".split()
INC_SPC = BGINC + f".include {M}/src/bg093_spc.spice\n"

def job(spec):
    name, corner, temp, vdd, params, seed = spec
    core = "bg093_spc" if params is not None else "bg092_cand"
    pr = " ".join(f"@m.xbg.x{d}.m0[{k}]" for d in DEV for k in ("id", "vgs", "vds", "vth", "vdsat"))
    pn = " ".join(["v(vref)", "i(vdd)"] + [f"v(xbg.{n})" for n in NODES])
    deck = (hdr(LIB[corner], temp, mismatch=0 if seed is None else 1, seed=seed) + INC_SPC +
            body(temp, vdd_src=str(vdd), core=core,
                 core_params=(" " + params) if params else "") + NODESET +
            f".control\nop\nprint {pn}\nprint {pr}\n.endc\n.end\n")
    out = run_deck(name, deck)
    vals = {}
    for k, v in re.findall(r'([@\w.()\[\]]+)\s*=\s*([-+.0-9eE]+)', out):
        vals[k] = float(v)
    dev = {}
    for d in DEV:
        g = lambda k: vals.get(f"@m.xbg.x{d}.m0[{k}]")
        if g("id") is None: continue
        dev[d] = dict(id_uA=g("id") * 1e6,
                      vov_mV=(abs(g("vgs")) - abs(g("vth"))) * 1e3,
                      sat_margin_mV=(abs(g("vds")) - abs(g("vdsat"))) * 1e3)
    return name, dict(corner=corner, temp=temp, vdd=vdd, params=params, seed=seed,
        vref=vals.get("v(vref)"), idd_uA=-vals.get("i(vdd)", 0) * 1e6,
        nodes={n: vals.get(f"v(xbg.{n})") for n in NODES}, dev=dev)

VARIANTS = {"base": "", "spcw15": "spcw=15u", "spcw20": "spcw=20u",
            "sprefw15": "sprefw=15u", "sprefw20": "sprefw=20u",
            "spcw15ref15": "spcw=15u sprefw=15u",
            "diodw5": "diodw=5u", "diodw20": "diodw=20u"}

if __name__ == "__main__":
    specs = []
    for corner, temp in (("ff", -40), ("ss", -40), ("tt", 27), ("ss", 105), ("ff", 105), ("tt", 105), ("tt", -40)):
        for vdd in (3.0, 3.3, 3.6):
            specs.append((f"spc093_nom_{corner}{temp}_v{vdd}", corner, temp, vdd, None, None))
    for vname, params in VARIANTS.items():
        for corner, temp in (("ff", -40), ("ss", -40), ("tt", 27), ("ss", 105)):
            specs.append((f"spc093_var_{vname}_{corner}{temp}", corner, temp, 3.3, params, None))
    for corner, temp in (("tt", 27), ("ss", -40), ("ff", -40)):
        for s in range(301, 317):
            specs.append((f"spc093_mc_{corner}{temp}_s{s}", corner, temp, 3.3, None, s))
    res = parallel(specs, job, workers=4)
    print("== nominal corners x VDD: spc2 margin mV / vref / idd ==")
    for corner, temp in (("ff", -40), ("ss", -40), ("tt", 27), ("ss", 105), ("ff", 105), ("tt", 105), ("tt", -40)):
        for vdd in (3.0, 3.3, 3.6):
            r = res[f"spc093_nom_{corner}{temp}_v{vdd}"]
            worst = sorted(r["dev"].items(), key=lambda kv: kv[1]["sat_margin_mV"])[:3]
            print(f"{corner}{temp} v{vdd} spc2 {r['dev']['spc2']['sat_margin_mV']:.0f}mV "
                  f"vov {r['dev']['spc2']['vov_mV']:.0f} vref {r['vref']:.4f} idd {r['idd_uA']:.1f} "
                  f"pg {r['nodes']['pg']:.3f} sno {r['nodes']['sno']:.3f} sna {r['nodes']['sna']:.3f} "
                  f"worst {[(d, round(v['sat_margin_mV'])) for d, v in worst]}", flush=True)
    print("== variants (spc2 margin mV, dvref vs base mV, didd uA) ==")
    var_summary = {}
    for vname in VARIANTS:
        var_summary[vname] = {}
        for corner, temp in (("ff", -40), ("ss", -40), ("tt", 27), ("ss", 105)):
            r = res[f"spc093_var_{vname}_{corner}{temp}"]
            b = res[f"spc093_var_base_{corner}{temp}"]
            var_summary[vname][f"{corner}{temp}"] = dict(
                spc2_margin_mV=r["dev"]["spc2"]["sat_margin_mV"],
                spc1_margin_mV=r["dev"]["spc1"]["sat_margin_mV"],
                dvref_mV=(r["vref"] - b["vref"]) * 1e3, didd_uA=r["idd_uA"] - b["idd_uA"],
                pg=r["nodes"]["pg"], sno=r["nodes"]["sno"])
            print(vname, f"{corner}{temp}",
                  f"spc2 {r['dev']['spc2']['sat_margin_mV']:.0f} spc1 {r['dev']['spc1']['sat_margin_mV']:.0f} "
                  f"dvref {(r['vref']-b['vref'])*1e3:+.2f}mV didd {r['idd_uA']-b['idd_uA']:+.2f}uA", flush=True)
    print("== mismatch MC spc2 margin ==")
    mc_summary = {}
    for corner, temp in (("tt", 27), ("ss", -40), ("ff", -40)):
        rows = [res[f"spc093_mc_{corner}{temp}_s{s}"] for s in range(301, 317)]
        margins = [r["dev"]["spc2"]["sat_margin_mV"] for r in rows]
        mc_summary[f"{corner}{temp}"] = dict(
            spc2_margin_mV=sigma_ci(margins),
            n_margin_lt0=sum(m < 0 for m in margins),
            n_margin_lt25=sum(m < 25 for m in margins),
            vref_V=sigma_ci([r["vref"] for r in rows]))
        s = mc_summary[f"{corner}{temp}"]["spc2_margin_mV"]
        print(f"{corner}{temp} spc2 margin mean {s['mean']:.0f} sig {s['sigma']:.0f} "
              f"CI[{s['sigma_ci95'][0]:.0f},{s['sigma_ci95'][1]:.0f}] min {s['min']:.0f} max {s['max']:.0f} "
              f"lt0 {mc_summary[f'{corner}{temp}']['n_margin_lt0']} lt25 {mc_summary[f'{corner}{temp}']['n_margin_lt25']}",
              flush=True)
    json.dump(dict(per_deck=res, variants=var_summary, mc=mc_summary),
              open(M / "results/spc2_093.json", "w"), indent=1)
    print("SPC2_093_DONE", len(res))
