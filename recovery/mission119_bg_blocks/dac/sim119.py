"""Post-layout (analytic-PEX-cap) sim vs schematic, tt27.
Const DAC: vref forced 1.216, trim code s7 only on (mid), measure
DC i(vref) + AC i(vref)/v(vref) at 1k/100k/1M. PTAT: pg=2.36,
vbc=1.70, t5 on. Caps from pex119.json on every routed net.
"""
import json, pathlib, subprocess, re
M = pathlib.Path(__file__).parent
pex = json.loads((M/'pex119.json').read_text())
PDK = '/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice'
HDR = f"""m119
.include {PDK}/design.ngspice
.param sw_stat_mismatch=0
.param sw_stat_global=0
.param fnoicor=1
.lib {PDK}/sm141064.ngspice typical
.lib {PDK}/sm141064.ngspice res_typical
.lib {PDK}/sm141064.ngspice mimcap_typical
.options temp=27 itl1=500 reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12
"""

def sim_netlist(cell):
    """Convert LVS-format augmented netlist to ngspice X-device form."""
    src = (M/f'bg119_dac_{cell}_augmented.spice').read_text().splitlines()
    out = []
    for l in src:
        m = re.match(r'M(\S+) (\S+) (\S+) (\S+) (\S+) (\S+) w=(\S+) l=(\S+)', l)
        if m:
            wv = float(m.group(7).rstrip('u')); mm = max(1, int(-(-wv//40)))
            out.append(f"X{m.group(1)} {m.group(2)} {m.group(3)} {m.group(4)} {m.group(5)} {m.group(6)} w={wv/mm}u l={m.group(8)} m={mm} par={mm}"); continue
        m = re.match(r'R(\S+) (\S+) (\S+) (\S+) \S+ (\S+) L=(\S+) W=(\S+)', l)
        if m:
            out.append(f"X{m.group(1)} {m.group(2)} {m.group(3)} {m.group(4)} {m.group(5)} r_length={m.group(6).lower()} r_width={m.group(7).lower()}"); continue
        m = re.match(r'C(\S+) (\S+) (\S+) cap_mim_2f0fF l=(\S+) w=(\S+)', l)
        if m:
            out.append(f"X{m.group(1)} {m.group(3)} {m.group(2)} cap_mim_2f0_m3m4_noshield c_length={m.group(4)} c_width={m.group(5)}"); continue
        out.append(l)
    f = M/f'bg119_dac_{cell}_sim.spice'; f.write_text("\n".join(out)); return f

def caps(cell, prefix):
    lines = []
    for n, v in pex[cell]['nets'].items():
        if n in ('vdd', 'vss'):
            continue
        lines.append(f"Cp_{n} {prefix}{n} 0 {v['cap_fF']}f")
    return "\n".join(lines)
def run(name, deck):
    (M/f'{name}.spice').write_text(deck)
    r = subprocess.run(['ngspice', '-b', str(M/f'{name}.spice')],
                       capture_output=True, text=True, timeout=300, cwd='/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice')
    (M/f'{name}.log').write_text(r.stdout + r.stderr)
    return r.stdout
results = {}
for tag, withcaps in [('sch', False), ('pex', True)]:
    # const: subckt pins vdd vss vref s0..s7 sb0..sb7 + internal pins
    # internal pins of augmented subckt must be connected: tie each to
    # a unique node named after it (they are the internal nets).
    aug = (M/'bg119_dac_const_augmented.spice').read_text()
    pins = re.search(r'\.subckt BG119_DAC_CONST (.+)', aug).group(1).split()
    nodes = []
    for p in pins:
        if p == 'vdd': nodes.append('vdd')
        elif p == 'vss': nodes.append('0')
        elif p == 'vref': nodes.append('vref')
        elif re.fullmatch(r's[0-7]', p): nodes.append(p)
        elif re.fullmatch(r'sb[0-7]', p): nodes.append(p)
        else: nodes.append('x.' + p)
    sw = "\n".join(
        f"V{p} {p} 0 {3.3 if p=='s7' or (p.startswith('sb') and p!='sb7') else 0}"
        for p in pins if re.fullmatch(r'sb?[0-7]', p))
    deck = HDR + f""".include {sim_netlist('const')}
Vdd vdd 0 PWL(0 0 10u 3.3)
Vref vref 0 1.216
{sw}
Xdac {' '.join(nodes)} BG119_DAC_CONST
{ caps('const','x.') if withcaps else '' }
.nodeset v(x.vr)=1.216 v(x.gp)=2.4 v(x.na)=0.67 v(x.nb)=0.67 v(x.gn)=0.67 v(x.gnb)=0.67 v(x.nbc)=1.53 v(x.gpc)=1.70 v(x.tail)=0.35 v(x.dl)=2.5
.control
tran 2u 3m uic
print i(vref) i(vdd) v(x.gp) v(x.vr) v(x.gpc)
.endc
.end
"""
    out = run(f'sim119_const_{tag}', deck)
    results[f'const_{tag}'] = out
    print(tag, [l for l in out.splitlines() if 'i(vref)' in l or 'v(x.gp)' in l][:4])
for tag, withcaps in [('sch', False), ('pex', True)]:
    aug = (M/'bg119_dac_ptat_augmented.spice').read_text()
    pins = re.search(r'\.subckt BG119_DAC_PTAT (.+)', aug).group(1).split()
    nodes = []
    for p in pins:
        if p == 'vdd': nodes.append('vdd')
        elif p == 'vss': nodes.append('0')
        elif p in ('vref', 'pg', 'vbc'): nodes.append(p)
        elif re.fullmatch(r'tb?[0-5]', p): nodes.append(p)
        else: nodes.append('x.' + p)
    sw = "\n".join(
        f"V{p} {p} 0 {3.3 if p=='t5' or (p.startswith('tb') and p!='tb5') else 0}"
        for p in pins if re.fullmatch(r'tb?[0-5]', p))
    deck = HDR + f""".include {sim_netlist('ptat')}
Vdd vdd 0 3.3
Vref vref 0 1.216 AC 1
Vpg pg 0 2.36
Vvbc vbc 0 1.70
{sw}
Xdac {' '.join(nodes)} BG119_DAC_PTAT
{ caps('ptat','x.') if withcaps else '' }
.nodeset v(x.na)=0.67 v(x.nb)=0.67 v(x.gn)=0.67 v(x.gnb)=0.67 v(x.nbc)=1.53
.control
op
print i(vref) i(vdd) v(x.nbc)
ac dec 10 100 10meg
print i(vref)
.endc
.end
"""
    out = run(f'sim119_ptat_{tag}', deck)
    results[f'ptat_{tag}'] = out
    print('ptat', tag, [l for l in out.splitlines() if 'i(vref)' in l][:4])
(M/'sim119_summary.txt').write_text("\n".join(
    f"== {k}\n" + "\n".join(
        [l for l in v.splitlines()
         if any(t in l for t in ('i(vref) =', 'i(vdd) =', 'v(x.'))][:8])
    for k, v in results.items()))
print((M/'sim119_summary.txt').read_text())
