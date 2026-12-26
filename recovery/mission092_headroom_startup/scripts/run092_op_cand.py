#!/usr/bin/env python3
"""092-A candidate OP: vref/idd/nb/pg + exact startup bleed currents
(seedA/B/C switches, sseed, seedd, clamp, sup/sdet, inverter) ff-40
(re-trigger/leakage check), tt27, ss105, ff105. Params from argv."""
import sys, json, re
sys.path.insert(0, 'scripts')
from common092 import *
BLEED = ["sup", "sdet", "seedd", "sseed", "seeda", "seedb", "seedc",
         "clamp1", "clamp2", "invp", "invn"]
def job(spec):
    name, corner, temp, params = spec
    pr = " ".join(f"@m.xbg.x{d}.m0[id]" for d in BLEED)
    deck = (hdr(LIB[corner], temp) + BGINC + body(temp, params) + NODESET +
            f".control\nop\nprint v(vref) i(vdd) v(xbg.pg) v(xbg.nb) v(xbg.st) v(xbg.stb) v(xbg.nt1)\n"
            f"print {pr}\n.endc\n.end\n")
    out = run_deck(name, deck)
    vals = {k: float(v) for k, v in re.findall(r'([@\w.()\[\]]+)\s*=\s*([-+.0-9eE]+)', out)}
    return name, dict(corner=corner, temp=temp, params=params, vref=vals.get("v(vref)"),
        idd_uA=-vals.get("i(vdd)", 0)*1e6, pg=vals.get("v(xbg.pg)"), nb=vals.get("v(xbg.nb)"),
        st=vals.get("v(xbg.st)"), stb=vals.get("v(xbg.stb)"), nt1=vals.get("v(xbg.nt1)"),
        bleed_nA={d: vals.get(f"@m.xbg.x{d}.m0[id]", 0)*1e9 for d in BLEED})
if __name__ == "__main__":
    tag, params = sys.argv[1], sys.argv[2]
    specs = [(f"op092_{tag}_{c}{t}", c, t, params)
             for c, t in (("ff",-40),("tt",27),("ss",105),("ff",105),("ss",-40))]
    res = parallel(specs, job, workers=3)
    old = {}
    if (M/"results/op_cand092.json").exists():
        old = json.load(open(M/"results/op_cand092.json"))
    old.update(res); json.dump(old, open(M/"results/op_cand092.json", "w"), indent=1)
    for n, r in sorted(res.items()):
        print(n, "vref=%.4f idd=%.2fu pg=%.3f nb=%.3f st=%.3f stb=%.2f" %
              (r["vref"], r["idd_uA"], r["pg"], r["nb"], r["st"], r["stb"]),
              "bleed_nA", {k: round(v, 3) for k, v in r["bleed_nA"].items()})
