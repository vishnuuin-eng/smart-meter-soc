#!/usr/bin/env python3
"""092-A OP headroom: saturation margins |Vds|-|Vdsat|, Vov, Id for
all bg092 core/mirror/servo/startup devices; corners x VDD; wider-
mirror variant. Also final startup bleed currents (seed/clamp/det)."""
import sys, json, re
sys.path.insert(0, 'scripts')
from common092 import *

DEV = ("mp1 mc1 mp2 mc2 mp3 mc3 mp6 mc6 mp7 mc7 mp8 mc8 mp9 mc9 "
       "mn0 mn1 mnc1 mn2 mnc2 mvb1 mvb2 mvbn mnb1 mnb2 "
       "stail sin1 sin2 sfd1 sfd2 snc1 snc2 outd spref spout spc1 spc2 "
       "sup sdet seedd sseed invp invn seedA seedB seedC clamp1 clamp2").split()
NODES = "vref pg vbc nb nt1 nt2 st stb nn x1 x2 x3 x6 x9 e2 e3 stt snd1 snd2 sna pgd snb sno xb yb y1 y2 seedm seedA seedB seedC clm ddet".split()

def job(spec):
    name, corner, temp, vdd, params = spec
    pr = " ".join(f"@m.xbg.x{d}.m0[{k}]" for d in DEV for k in ("id", "vgs", "vds", "vth", "vdsat"))
    pn = " ".join("v(vref) i(vdd)" .split() + [f"v(xbg.{n})" for n in NODES[1:]])
    deck = (hdr(LIB[corner], temp) + BGINC + body(temp, params, str(vdd)) + NODESET +
            f".control\nop\nprint {pn}\nprint {pr}\n.endc\n.end\n")
    out = run_deck(name, deck)
    vals = {}
    for k, v in re.findall(r'([@\w.()\[\]]+)\s*=\s*([-+.0-9eE]+)', out):
        vals[k] = float(v)
    dev = {}
    for d in DEV:
        g = lambda k: vals.get(f"@m.xbg.x{d}.m0[{k}]")
        if g("id") is None: continue
        dev[d] = dict(id_uA=g("id")*1e6, vgs=g("vgs"), vds=g("vds"), vth=g("vth"),
                      vdsat=g("vdsat"), vov_mV=(abs(g("vgs"))-abs(g("vth")))*1e3,
                      sat_margin_mV=(abs(g("vds"))-abs(g("vdsat")))*1e3)
    nodes = {n: vals.get("v(vref)" if n == "vref" else f"v(xbg.{n})") for n in NODES}
    return name, dict(corner=corner, temp=temp, vdd=vdd, params=params,
                      idd_uA=-vals.get("i(vdd)", 0)*1e6, nodes=nodes, dev=dev)

if __name__ == "__main__":
    specs = []
    for corner, temp in (("ff",-40),("ff",105),("ss",-40),("ss",105),("tt",27),("tt",-40),("ss",27)):
        specs.append((f"op092_base_{corner}{temp}_v3.3", corner, temp, 3.3, ""))
    for corner, temp in (("ff",-40),("ss",-40)):
        for vdd in (3.0, 2.7, 2.5):
            specs.append((f"op092_base_{corner}{temp}_v{vdd}", corner, temp, vdd, ""))
    for corner, temp in (("ff",-40),("ss",105),("tt",27)):
        specs.append((f"op092_mirw12_{corner}{temp}_v3.3", corner, temp, 3.3, "mirw=12u"))
        specs.append((f"op092_mircasc12_{corner}{temp}_v3.3", corner, temp, 3.3, "mirw=12u cascw=12u"))
    res = parallel(specs, job)
    json.dump(res, open(M/"results/op092.json", "w"), indent=1)
    for name, r in res.items():
        worst = sorted(r["dev"].items(), key=lambda kv: kv[1]["sat_margin_mV"])[:4]
        print(name, "vref=%.4f idd=%.1fu pg=%.3f vbc=%.3f nb=%.3f nt1=%.3f st=%.3f" %
              (r["nodes"]["vref"], r["idd_uA"], r["nodes"]["pg"], r["nodes"]["vbc"],
               r["nodes"]["nb"], r["nodes"]["nt1"], r["nodes"]["st"]),
              "worstMargin", [(d, round(v["sat_margin_mV"]), round(v["id_uA"],2)) for d, v in worst])
    print("OP092_DONE", len(res))
