#!/usr/bin/env python3
"""Mission168 support audit DC sims (scratch only).
1) CLK pb/nb diode V at iref 10/12.5/15/18, 5 corners, AVDD=3.3
2) PB_BIAS tie: 7x pfet10/2 diodes sink42u, +/- CLK pb diode 2.2/1
3) Resistor-set ECO: ppolyf_u R sized tt27 for 18u each diode; PVT + Vdd 3.0/3.6 tt27
4) Mirror-set ECO: nb fed by pfet30/2 gate=pb_bias (7-diode net, sink42);
   pb sunk by nfet31.3/6 gate=pb_fold (single diode20/6 @11.5u fixture)
"""
import subprocess, pathlib, re, json
NG = str(pathlib.Path.home()/'workspace/tools/ngspice42/usr/bin/ngspice')
LIB = {'tt':'typical','ss':'ss','ff':'ff'}
RES = {'tt':'res_typical','ss':'res_ss','ff':'res_ff'}
CORNERS = [('tt',27),('ss',105),('ff',-40),('ss',-40),('ff',105)]
OUT = pathlib.Path('/tmp/m168'); OUT.mkdir(exist_ok=True)

def run(name, corn, temp, body, prints, vdd=3.3):
    deck = (f"{name}\n"
      ".include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice\n"
      f".lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice {LIB[corn]}\n"
      f".lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice {RES[corn]}\n"
      f".options temp={temp}\nVdd vdd 0 {vdd}\n{body}\n.op\n.control\nrun\necho OPRES\n"
      f"print {' '.join(prints)}\n.endc\n.end\n")
    p = OUT/f"{name}.spice"; p.write_text(deck)
    r = subprocess.run([NG,'-b',str(p)], capture_output=True, text=True, timeout=120)
    (OUT/f"{name}.log").write_text(r.stdout+r.stderr)
    vals = {}
    for line in r.stdout.splitlines():
        m = re.match(r'\s*([a-z0-9_()]+)\s*=\s*([-\d.e+]+)', line, re.I)
        if m: vals[m.group(1).lower()] = float(m.group(2))
    return vals

res = {}
for corn,temp in CORNERS:
    for iref in (10,12.5,15,18):
        body = (f"Xbn nb nb 0 0 nfet_03v3 w=0.92u l=1u m=1 par=1\nIrefn 0 nb {iref}u\n"
                f"Xbp vdd pb pb vdd pfet_03v3 w=2.2u l=1u m=1 par=1\nIrefp pb 0 {iref}u\n")
        v = run(f"diode_{corn}{temp}_i{iref}", corn, temp, body, ['v(nb)','v(pb)'])
        res[f"diode_{corn}{temp}_i{iref}"] = v
        print(f"diode {corn}{temp} i={iref}: Vnb={v.get('v(nb)'):.3f} Vpb={v.get('v(pb)'):.3f}")

for corn,temp in CORNERS:
    diodes = "".join(f"Xd{k} pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1\n" for k in range(7))
    v = run(f"pb7_{corn}{temp}", corn, temp, diodes+"Ipb pb_bias 0 42u\n", ['v(pb_bias)'])
    body = diodes + ("Vsclk vdd clksrc 0\nXbp clksrc pb_bias pb_bias clksrc pfet_03v3 w=2.2u l=1u m=1 par=1\n"
                     "Ipb pb_bias 0 42u\n")
    v2 = run(f"pb7clk_{corn}{temp}", corn, temp, body, ['v(pb_bias)','i(vsclk)'])
    res[f"pb7_{corn}{temp}"]=v; res[f"pb7clk_{corn}{temp}"]=v2
    print(f"PB {corn}{temp}: Vpb7={v['v(pb_bias)']:.3f} Vpb7+CLK={v2['v(pb_bias)']:.3f} "
          f"dV={1000*(v2['v(pb_bias)']-v['v(pb_bias)']):+.1f}mV Iclk_diode={-v2['i(vsclk)']*1e6:.2f}uA")

vnb18 = res['diode_tt27_i18']['v(nb)']; vpb18 = res['diode_tt27_i18']['v(pb)']
rnb_k = (3.3-vnb18)/18e-6/1e3; rpb_k = vpb18/18e-6/1e3
lnb = rnb_k*1e3/350.0; lpb = rpb_k*1e3/350.0
print(f"R sizing tt27/18u: Rnb={rnb_k:.1f}k L~{lnb:.0f}u/1u ; Rpb={rpb_k:.1f}k L~{lpb:.0f}u/1u [350ohm/sq nominal]")

def rbody():
    return (f"Vsnb vdd rn1 0\nXRnb rn1 nb 0 ppolyf_u r_length={lnb:.1f}u r_width=1.0u mis_r=0\n"
            "Xbn nb nb 0 0 nfet_03v3 w=0.92u l=1u m=1 par=1\n"
            "Xbp vdd pb pb vdd pfet_03v3 w=2.2u l=1u m=1 par=1\n"
            f"XRpb pb rp1 0 ppolyf_u r_length={lpb:.1f}u r_width=1.0u mis_r=0\nVspb rp1 0 0\n")

for corn,temp in CORNERS:
    v = run(f"rset_{corn}{temp}", corn, temp, rbody(), ['v(nb)','v(pb)','i(vsnb)','i(vspb)'])
    res[f"rset_{corn}{temp}"]=v
    print(f"Rset {corn}{temp}: Inb={-v['i(vsnb)']*1e6:.2f}u Vnb={v['v(nb)']:.3f} | Ipb={v['i(vspb)']*1e6:.2f}u Vpb={v['v(pb)']:.3f}")
for vdd in (3.0,3.6):
    v = run(f"rset_tt27_v{vdd}", 'tt', 27, rbody(), ['v(nb)','v(pb)','i(vsnb)','i(vspb)'], vdd=vdd)
    res[f"rset_tt27_v{vdd}"]=v
    print(f"Rset tt27 Vdd={vdd}: Inb={-v['i(vsnb)']*1e6:.2f}u Ipb={v['i(vspb)']*1e6:.2f}u")

for corn,temp in CORNERS:
    diodes = "".join(f"Xd{k} pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1\n" for k in range(7))
    body = (diodes + "Ipb pb_bias 0 42u\n"
            "Vsnb vdd mn1 0\nXmnb nb pb_bias mn1 mn1 pfet_03v3 w=30u l=2u m=1 par=1\n"
            "Xbn nb nb 0 0 nfet_03v3 w=0.92u l=1u m=1 par=1\n"
            "Xdfold pb_fold pb_fold 0 0 nfet_03v3 w=20u l=6u m=1 par=1\nInb vdd pb_fold 11.5u\n"
            "Xbp vdd pb pb vdd pfet_03v3 w=2.2u l=1u m=1 par=1\n"
            "Xmpb pb pb_fold mp1 0 nfet_03v3 w=31.3u l=6u m=1 par=1\nVspb mp1 0 0\n")
    v = run(f"mir_{corn}{temp}", corn, temp, body, ['v(nb)','v(pb)','v(pb_bias)','v(pb_fold)','i(vsnb)','i(vspb)'])
    res[f"mir_{corn}{temp}"]=v
    print(f"Mirror {corn}{temp}: Inb={-v['i(vsnb)']*1e6:.2f}u Vnb={v['v(nb)']:.3f} | Ipb={v['i(vspb)']*1e6:.2f}u Vpb={v['v(pb)']:.3f} Vpb_bias={v['v(pb_bias)']:.3f} Vpb_fold={v['v(pb_fold)']:.3f}")

(OUT/'results168.json').write_text(json.dumps(res,indent=1))
print("done")
