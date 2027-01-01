#!/usr/bin/env python3
"""Mission167 sub-task A: PGA nb_cascn DC generator recheck.
Variants (all pb_bias per-diode current preserved at deck150 6u unless noted):
 A90  single PGA generator, deck150 values (R90k plain)
 A    single PGA generator, drawn values (R 85.4k = 2x42.7k ppolyf_u 122u/1u)
 B    global: 3x PGA gen (85.4k) + BIAS gen (90k, 257.14u/1u), no CLK load
 C    B + CLK134 nb diode load (nfet 0.92/1 diode to vss)
 C6   C but PB_BIAS total current 6u only (not 7x6u) - architecture sensitivity
 D    C but PGA srcnb supplies = AVDD_AFE 2.493V, BIAS 3.3V, pb_bias driven
      by voltage source = A-variant pb_bias at same corner (labelled sens.)
 E    CLK nb alone: diode 0.92/1 at iref=18u (clockgen093 intended)
Also AC impedance at nb (1uA injection) for A and C.
"""
import json, pathlib, re, subprocess
H = pathlib.Path(__file__).resolve().parent
NG = str(pathlib.Path.home()/'workspace/tools/ngspice42/usr/bin/ngspice')
LIB = {'tt':'typical','ss':'ss','ff':'ff'}
CORNERS = [('tt',27),('ss',105),('ff',-40),('ss',-40),('ff',105)]

def gen(prefix, vdd_node, rlen_um, nb='nb'):
    # srcnb pfet 10/2 gate pb_bias; R ppolyf_u; dnb diode nfet 10/8
    return (f"Vs{prefix} {prefix}srcd {nb} 0\n"
            f"X{prefix}src {prefix}srcd pb_bias {vdd_node} {vdd_node} pfet_03v3 w=10u l=2u m=1 par=1\n"
            f"X{prefix}r {nb} {prefix}nxb 0 ppolyf_u r_length={rlen_um}u r_width=1.0u mis_r=0\n"
            f"X{prefix}dnb {prefix}nxb {prefix}nxb 0 0 nfet_03v3 w=10u l=8u m=1 par=1\n")

def deck(name, corn, temp, body, ac=False):
    lib = LIB[corn]
    t = (f"{name}\n"
         ".include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice\n"
         f".lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice {lib}\n"
         f".lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice res_{lib}\n"
         f".options temp={temp}\n{body}\n")
    if ac:
        t += (".ac dec 10 100 10meg\n.control\nrun\n"
              "echo ACRES\nprint vm(nb)\n.endc\n.end\n")
    else:
        t += (".op\n.control\nrun\necho OPRES\n"
              "print v(nb) v(pb_bias) v(anxb) v(p0nxb) v(p1nxb) v(p2nxb) v(biasnxb) v(nxb)\n"
              "print i(vsa) i(vsa90) i(vsp0) i(vsp1) i(vsp2) i(vsbias) i(vsclk) i(vdd) i(vafe)\n"
              ".endc\n.end\n")
    (H/'decks'/f'{name}.spice').write_text(t)
    r = subprocess.run([NG,'-b',str(H/'decks'/f'{name}.spice')],
                       capture_output=True, text=True, timeout=300)
    (H/'logs'/f'{name}.log').write_text(r.stdout+r.stderr)
    return r.stdout+r.stderr

def parse_op(out):
    d = {}
    for ln in out.splitlines():
        m = re.match(r'\s*([a-z0-9_#.]+)\s+([-+0-9.]+e[-+][0-9]+)\s*$', ln, re.I)
        if m: d[m.group(1).lower()] = float(m.group(2))
    if 'nb' in d: d['v(nb)'] = d['nb']
    if 'pb_bias' in d: d['v(pb_bias)'] = d['pb_bias']
    return d

def body(var, vpb=None):
    b = "Vdd vdd 0 3.3\nVafe vafe 0 2.493\n"
    if var == 'E':
        return b + "Xbn nb nb 0 0 nfet_03v3 w=0.92u l=1u m=1 par=1\nIrefn 0 nb 18.0u\n"
    if var == 'A90':
        b += ("Xmbbias pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1\n"
              "Ipb2 pb_bias 0 6.0u\n"
              "VsA90 srcd nb 0\nXsrcnb srcd pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1\n"
              "Xdnb nxb nxb 0 0 nfet_03v3 w=10u l=8u m=1 par=1\n"
              "Rnb nb nxb 90k\nCnb nb 0 2p\n")
        return b
    if var == 'A':
        b += ("Xmbbias pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1\n"
              "Ipb2 pb_bias 0 6.0u\n" + gen('a','vdd',244.0) + "Cnb nb 0 2p\n")
        return b
    # global variants: 7 pb_bias diodes (3 PGA main + 3 booster + BIAS), all 10/2
    ndiode = 7
    itot = 6.0 if var == 'C6' else 6.0*ndiode
    if var == 'D':
        b += f"Vpb pb_bias 0 {vpb}\n"
    else:
        for i in range(ndiode):
            b += f"Xd{i} pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1\n"
        b += f"Ipb2 pb_bias 0 {itot}u\n"
    pga_vdd = 'vafe' if var == 'D' else 'vdd'
    for i in range(3):
        b += gen(f'p{i}', pga_vdd, 244.0)
    b += gen('bias','vdd',257.14)
    b += "Cnb nb 0 11p\n"   # 3x2p PGA + 5p BIAS
    if var in ('C','C6','D'):
        b += "Vsclk nb clkd 0\nXclkbn clkd nb 0 0 nfet_03v3 w=0.92u l=1u m=1 par=1\n"
    return b

res = {}
for corn,temp in CORNERS:
    tag = f'{corn}{temp}'
    res[tag] = {}
    # A first (for D vpb)
    for var in ('A90','A','B','C','C6','E'):
        name = f'dc167_{var}_{tag}'
        d = parse_op(deck(name, corn, temp, body(var)))
        res[tag][var] = d
        print(tag, var, 'Vnb=%.4f'%d.get('v(nb)',float('nan')),
              'Vpb=%.4f'%d.get('v(pb_bias)',float('nan')))
    vpb = res[tag]['A']['v(pb_bias)']
    d = parse_op(deck(f'dc167_D_{tag}', corn, temp, body('D', vpb)))
    res[tag]['D'] = d
    print(tag,'D','Vnb=%.4f'%d.get('v(nb)',float('nan')), 'vpb_fix=%.4f'%vpb)
    # AC impedance A and C: add 1uA ac injection into nb
    for var in ('A','C'):
        b = body(var) + "Iac 0 nb ac 1u\n"
        out = deck(f'ac167_{var}_{tag}', corn, temp, b, ac=True)
        # parse vm(nb) table rows: index freq vm
        rows = []
        for ln in out.splitlines():
            m = re.match(r'\s*\d+\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)', ln)
            if m: rows.append((float(m.group(1)), float(m.group(2))))
        res[tag][var+'_Znb'] = rows
        z = {f'{f:.0f}Hz': round(v/1e-6/1000,2) for f,v in rows if f in (100.,1000.,10000.,100000.,1000000.) or abs(f-819200)<60000}
        print(tag, var, 'Znb_kohm', z)
(H/'dc167_results.json').write_text(json.dumps(res, indent=1))
print('saved dc167_results.json')
