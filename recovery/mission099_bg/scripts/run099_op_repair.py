#!/usr/bin/env python3
"""Mission099 OP alternate-state repair probe. Anchor found OP solver
collapses (known 094 fragility): ss-40 centre vref0.945 (tran 1.2100),
ss27 cc144 0.549, ss105 cc255 0.410. Trim MC needs a repair that
reaches the tran-operational state, else collapsed rows must be
tran-verified / counted, never silently dropped.
Variants: base, gminsteps, srcsteps, strong nodeset (st/stb/seed
nodes pinned to started state), dc vdd sweep continuation 0->3.3."""
import sys, json
sys.path.insert(0, 'scripts')
from common099 import *

STRONG = (".nodeset v(xbg.st)=0.07 v(xbg.stb)=3.3 v(xbg.sna)=1.7 v(xbg.sno)=1.7 "
          "v(xbg.snb)=2.3 v(xbg.pgd)=1.0 v(xbg.nn)=0.67 v(xbg.vbc)=1.53 "
          "v(xbg.x1)=2.9 v(xbg.x2)=2.9 v(xbg.x3)=2.9 v(xdac.gpc)=1.6 "
          "v(xdac.vr)=1.216 v(xptat.gn)=0.67\n")
CASES = [("ss-40_c128", "ss", -40, 128), ("ss27_c144", "ss", 27, 144),
         ("ss105_c255", "ss", 105, 255), ("tt27_c128", "tt", 27, 128)]

def job(spec):
    case, corner, temp, cc, variant = spec
    name = f"rep099_{case}_{variant}"
    extra_opts = {"gminsteps": ".options gminsteps=20\n",
                  "srcsteps": ".options srcsteps=20\n"}.get(variant, "")
    ns = NODESET + (STRONG if variant == "strong" else "")
    ctrl = ".control\nop\nprint v(vref) i(vdd) v(xbg.st)\n.endc\n.end\n"
    if variant == "dcsweep":
        ctrl = (".control\ndc vdd 0 3.3 0.05\nprint v(vref) i(vdd) v(xbg.st)\n.endc\n.end\n")
        # dc sweep prints vectors; last values parsed in analysis from raw? use wrdata
        csv = M / f"raw/{name}.csv"
        ctrl = (f".control\ndc vdd 0 3.3 0.05\nwrdata {csv} v(vref) v(xbg.st)\n.endc\n.end\n")
        d = (hdr(LIB[corner], temp) + INC +
             body(temp, const_code=cc) + ns + ctrl)
        out = run_deck(name, d, rawfile=csv)
        if csv.exists():
            import numpy as np
            a = np.loadtxt(csv)
            return name, dict(vref=float(a[-1, 1]), st=float(a[-1, 3]), variant=variant, case=case)
        return name, dict(vref=None, variant=variant, case=case, tail=out[-300:])
    d = (hdr(LIB[corner], temp) + extra_opts + INC +
         body(temp, const_code=cc) + ns + ctrl)
    out = run_deck(name, d)
    vals = parse_prints(out)
    return name, dict(vref=vals.get("v(vref)"), st=vals.get("v(xbg.st)"),
                      idd_uA=-vals["i(vdd)"] * 1e6 if "i(vdd)" in vals else None,
                      variant=variant, case=case)

if __name__ == "__main__":
    specs = [(c, co, t, cc, v) for c, co, t, cc in CASES
             for v in ("base", "gminsteps", "srcsteps", "strong", "dcsweep")]
    r = parallel(specs, job, workers=4)
    for c, *_ in CASES:
        print(c, {v: (round(r[f"rep099_{c}_{v}"]["vref"], 4)
                      if r[f"rep099_{c}_{v}"]["vref"] else None)
                  for v in ("base", "gminsteps", "srcsteps", "strong", "dcsweep")}, flush=True)
    json.dump(r, open(M / "results/op_repair099.json", "w"), indent=1)
    print("OP_REPAIR099_DONE")
