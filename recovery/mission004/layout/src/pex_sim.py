#!/usr/bin/env python3
"""Post-layout ngspice: schematic vs Magic cap-PEX, wide-swing cascode 1:4.
Iref=100uA into TOP, Igen=100uA into VB, V(OUT)=1.65V, tt/27C.
Reports IOUT + err vs 400uA, Rout +-25mV derivative and +-250mV secant
(cascode_elec WS_L1p5_W40 prelayout: err +0.20%, Rout 1068k secant /
1087k deriv, Vb=1.136V, Vov b/c 221/208mV), node voltages, Vov from
device OP vth. Extracted pin order s g d b -> reorder d g s b.
PEX caps retained; no extracted resistors (cap-only PEX)."""
import json, os, re, subprocess
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(HERE, "results")
LIB = os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice")
DES = os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice")
NG = os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")

NETS = {"BR":("MIDR","TOP","VSS"),"BO":("MIDO","TOP","VSS"),
        "CR":("TOP","VB","MIDR"),"CO":("OUT","VB","MIDO"),
        "GEN":("VB","VB","VSS"),"D":("VSS","VSS","VSS")}
COUNTS = {"BR":4,"BO":16,"CR":4,"CO":16,"GEN":1,"D":4}

def deck(name, body, br, cr):
    return f"""* {name} ws cascode 1to4 Iref100u Igen100u Vout1.65
.include {DES}
.options numdgt=10 abstol=1e-13
.lib {LIB} typical
Vdd vdd 0 3.3
Iref vdd TOP 100u
Igen vdd VB 100u
Vout OUT 0 1.65
Vss VSS 0 0
{body}
.control
op
echo OP_VTOP $&v(TOP)
echo OP_VVB $&v(VB)
echo OP_VMIDR $&v(MIDR)
echo OP_VMIDO $&v(MIDO)
echo OP_IOUT $&i(Vout)
echo OP_VTH_BR $&@m.{br}.m0[vth]
echo OP_VTH_CR $&@m.{cr}.m0[vth]
echo OP_GM_BR $&@m.{br}.m0[gm]
dc Vout 1.4 1.9 0.025
wrdata {name}_dc.txt i(Vout)
.endc
.end
"""

schem = "\n".join(
    f"X{k}{i} {NETS[k][0]} {NETS[k][1]} {NETS[k][2]} VSS nfet_03v3 w=10u l=1.5u m=1 par=1"
    for k in NETS for i in range(1, COUNTS[k]+1))

pex_lines, pex_br, pex_cr, kinds = [], None, None, {}
for line in open(os.path.join(RES, "ws_cascode_1to4_pex.spice")):
    m = re.match(r"(X\S+) (\S+) (\S+) (\S+) (\S+) (nfet_03v3 .*)$", line.strip())
    if m:  # s g d b -> d g s b
        name, s, g, d, b = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)
        pex_lines.append(f"{name} {d} {g} {s} {b} {m.group(6)}")
        for k, (dn, gn, sn) in NETS.items():
            if (d, g, s) == (dn, gn, sn):
                kinds[k] = kinds.get(k, 0) + 1
                if k == "BR" and pex_br is None: pex_br = name.lower()
                if k == "CR" and pex_cr is None: pex_cr = name.lower()
    elif line.startswith("C") or "scale" in line:
        pex_lines.append(line.strip().replace(" **FLOATING",""))
assert kinds == COUNTS, kinds
assert pex_br and pex_cr

def grab(pat, txt):
    m = re.search(pat + r"\s*=?\s*([-\d.eE+]+)", txt)
    return float(m.group(1)) if m else None

out = {"pex_device_kinds": kinds}
for name, body, br, cr in [("schem_sim", schem, "xbr1", "xcr1"),
                           ("pex_sim", "\n".join(pex_lines), pex_br, pex_cr)]:
    path = os.path.join(RES, name + ".spice")
    open(path, "w").write(deck(name, body, br, cr))
    r = subprocess.run([NG, "-b", path], cwd=RES, capture_output=True,
                       text=True, timeout=300)
    open(os.path.join(RES, name + ".log"), "w").write(r.stdout + r.stderr)
    vtop, vvb = grab("OP_VTOP", r.stdout), grab("OP_VVB", r.stdout)
    vmidr, vmido = grab("OP_VMIDR", r.stdout), grab("OP_VMIDO", r.stdout)
    iout = abs(grab("OP_IOUT", r.stdout))
    vth_br, vth_cr = grab("OP_VTH_BR", r.stdout), grab("OP_VTH_CR", r.stdout)
    pts = {}
    for ln in open(os.path.join(RES, name + "_dc.txt")):
        f = ln.split()
        if len(f) >= 2:
            pts[round(float(f[0]), 4)] = abs(float(f[1]))
    rout_deriv = 0.05 / (pts[1.675] - pts[1.625])
    rout_secant = 0.5 / (pts[1.9] - pts[1.4])
    out[name] = dict(
        conditions=dict(iref_uA=100, igen_uA=100, vout_V=1.65,
                        corner="typical/tt", temp_C=27),
        vtop_V=vtop, vvb_V=vvb, vmidr_V=vmidr, vmido_V=vmido,
        iout_uA=round(iout*1e6, 4),
        iout_err_pct_vs_400uA=round((iout/400e-6 - 1)*100, 4),
        ratio_iout_iref=round(iout/100e-6, 6),
        rout_deriv_kohm=round(rout_deriv/1e3, 2),
        rout_secant_pm250mV_kohm=round(rout_secant/1e3, 2),
        vth_bottom_V=vth_br, vov_bottom_mV=round((vtop-vth_br)*1e3, 2),
        vth_cascode_V=vth_cr, vov_cascode_mV=round((vvb-vmidr-vth_cr)*1e3, 2),
        dc_sweep_iout_uA={str(k): round(v*1e6, 4) for k, v in sorted(pts.items())})
print(json.dumps(out, indent=1))
json.dump(out, open(os.path.join(RES, "pex_sim.json"), "w"), indent=1)
