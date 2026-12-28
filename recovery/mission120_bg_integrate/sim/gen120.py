#!/usr/bin/env python3
"""Mission120B integrated BG x2 PEX-cap sim deck generator.
Base: mission112 dyn112_x2_<corner>.spice (schematic bg111_r2s15 cores x2
+ const/PTAT DACs + SC notch + chop2 buffer + SC avg, trim codes per corner).
PEX caps added (pex variants only; sch = identical control, no PEX caps):
 - CORE116: mission116 src/bg115_magic_pex.spice Magic caps. named-named
   coupling kept as coupling caps between mapped schematic nets;
   named-anon lumped to vss on the named net; anon-anon dropped (5.2fF/core).
 - AUX119: mission119 aux/pex_caps.spice lumped wire caps, per core.
 - DAC119: mission119 dac/pex119.json analytic wire caps, per DAC.
 - NOTCH119: mission119 notchbuf/sim_119.spice lumped per-pin caps.
Inter-block routing caps NOT included (integration not drawn).
"""
import re, json, collections, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
SIM = pathlib.Path(__file__).resolve().parent
( SIM/'decks').mkdir(exist_ok=True); (SIM/'raw').mkdir(exist_ok=True)

# ---------- PEX cap sources ----------
def core116_caps():
    caps=[]
    for l in open(ROOT/'mission116_bg_pex/src/bg115_magic_pex.spice'):
        m=re.match(r'C\S+ (\S+) (\S+) ([\d.]+)f',l)
        if m: caps.append((m.group(1),m.group(2),float(m.group(3))))
    return caps
AUX={}
for l in open(ROOT/'mission119_bg_blocks/aux/pex_caps.spice'):
    m=re.match(r'Cpex_(\S+) (\S+) vss ([\d.]+)f',l)
    if m: AUX[m.group(2)]=float(m.group(3))
DAC=json.load(open(ROOT/'mission119_bg_blocks/dac/pex119.json'))
NOTCH={}
for l in open(ROOT/'mission119_bg_blocks/notchbuf/sim_119.spice'):
    m=re.match(r'Cpex_(\S+) (\S+) 0 ([\d.]+)f',l)
    if m: NOTCH[m.group(2)]=float(m.group(3))

def map_core(net,K):
    """BG115 pin name -> integrated schematic net for core K (A/B)."""
    if net=='VDD': return 'vdd'
    if net=='VSS': return '0'
    if net=='VREF': return f'vref{K}'
    if net in ('IBP','IBN','ICP1','ICN2'): return net.lower()+K
    if net in ('PH1','PH2','PH3'):
        # A: ph1,ph2,ph3 ; B instance pins rotated ph2,ph3,ph1
        rot={'A':{'PH1':'ph1','PH2':'ph2','PH3':'ph3'},
             'B':{'PH1':'ph2','PH2':'ph3','PH3':'ph1'}}
        return rot[K][net]
    return f'xbg{K}.{net.lower()}'

def pex_block():
    L=[]; stats=collections.Counter()
    caps=core116_caps()
    for K in 'AB':
        lump=collections.Counter()
        i=0
        for a,b,c in caps:
            na,nb=map_core(a,K) if not a.startswith('a_') else None, \
                  map_core(b,K) if not b.startswith('a_') else None
            if na and nb:
                if na==nb: continue
                L.append(f'Cp116{K}_{i} {na} {nb} {c:.4f}f'); i+=1; stats[f'core116_{K}_fF']+=c
            elif na or nb:
                lump[na or nb]+=c; stats[f'core116_{K}_fF']+=c
            else:
                stats['core116_dropped_anonanon_fF']+=c
        for net,c in sorted(lump.items()):
            L.append(f'Cp116{K}L_{net.replace(".","_")} {net} 0 {c:.4f}f')
        stats[f'core116_{K}_ncaps']=i+len(lump)
        # AUX119
        for net,c in AUX.items():
            if net=='vdd': continue
            if net=='vref': tgt=f'vref{K}'
            elif net in ('ch','chb'):
                tgt=('sch' if net=='ch' else 'schb') if K=='A' else ('schb' if net=='ch' else 'sch')
            else: tgt=f'xbg{K}.{net}'
            L.append(f'Cpaux{K}_{net} {tgt} 0 {c:.3f}f'); stats[f'aux119_{K}_fF']+=c
        # DAC const119
        for net,info in DAC['const']['nets'].items():
            if net in ('vdd','vss'): continue
            c=info['cap_fF']
            if net=='vref': tgt=f'vref{K}'
            elif re.fullmatch(r's[0-7]',net): tgt=f's{K}{net[1]}'
            elif re.fullmatch(r'sb[0-7]',net): tgt=f's{K}b{net[2]}'
            else: tgt=f'xdac{K}.{net}'
            L.append(f'Cpdac{K}_{net} {tgt} 0 {c:.3f}f'); stats[f'dacconst119_{K}_fF']+=c
        # DAC ptat119
        for net,info in DAC['ptat']['nets'].items():
            if net in ('vdd','vss'): continue
            c=info['cap_fF']
            if net=='vref': tgt=f'vref{K}'
            elif net=='pg': tgt=f'xbg{K}.pg'
            elif net=='vbc': tgt=f'xbg{K}.vbc'
            elif re.fullmatch(r't[0-5]',net): tgt=f't{K}{net[1]}'
            elif re.fullmatch(r'tb[0-5]',net): tgt=f't{K}b{net[2]}'
            else: tgt=f'xptat{K}.{net}'
            L.append(f'Cpptat{K}_{net} {tgt} 0 {c:.3f}f'); stats[f'dacptat119_{K}_fF']+=c
    for net,c in NOTCH.items():
        L.append(f'Cpnotch_{net} {net} 0 {c:.3f}f'); stats['notch119_fF']+=c
    return L,stats

PEX,STATS=pex_block()
print('PEX cap lines',len(PEX))
for k,v in sorted(STATS.items()): print(k,round(v,1))

CORNERS=['tt27','ss105','ff-40']
# frozen-phase DC values for static op: DEM/chop as 112 stat (A), notch
# sample1+share ON and post sample1+share ON so vnotch/vout DC-defined.
FROZEN={'ph1':0,'ph2':3.3,'ph3':3.3,'sch':3.3,'schb':0,
 'cks1':3.3,'cksb1':0,'cks2':0,'cksb2':3.3,'cks3':0,'cksb3':3.3,
 'cksh':3.3,'ckshb':0,'bch':3.3,'bchb':0,
 'ckq1':3.3,'ckqb1':0,'ckq2':0,'ckqb2':3.3,'ckqh':3.3,'ckqhb':0}
NODESET='.nodeset v(xbgA.st)=0.05 v(xbgA.stb)=3.3 v(xbgB.st)=0.05 v(xbgB.stb)=3.3 v(xbgA.nb)=0.9 v(xbgB.nb)=0.9 v(xbgA.vbc)=1.52 v(xbgB.vbc)=1.52 v(xbgA.nn)=0.67 v(xbgB.nn)=0.67 v(vnotch)=1.216 v(vbuf)=1.216 v(vout)=1.216 v(xbgA.nt1)=0.71 v(xbgA.nt2)=0.71 v(xbgB.nt1)=0.71 v(xbgB.nt2)=0.71'
VECS='v(vrefA) v(vrefB) v(vnotch) v(vbuf) v(vout) v(xbgA.nb) v(xbgB.nb) v(xbgA.pg) v(xbgA.st) v(xbgB.st) i(vdd)'

for corner in CORNERS:
    base=open(ROOT/f'mission112_dynshift/decks/dyn112_x2_{corner}.spice').read().splitlines()
    # strip title, .control..end
    body=[l for l in base[1:] if not l.startswith('.control')]
    # remove old control block lines after .control
    out=[]
    skip=False
    for l in base[1:]:
        if l.startswith('.control'): skip=True
        if skip: continue
        out.append(l)
    body=out
    for variant in ('pex','sch'):
        caps = (['* --- Mission120 PEX caps (see gen120.py header) ---']+PEX) if variant=='pex' else ['* schematic control: no PEX caps']
        # dynamic
        deck=[f'm120_dyn120_{corner}_{variant}']+body+[NODESET]+caps+[
          '.control','op','print v(vrefA) v(vrefB) i(vdd)',
          'tran 100n 0.0009375 0 100n',
          f'wrdata {SIM}/raw/dyn120_{corner}_{variant}.csv {VECS}','.endc','.end']
        open(SIM/f'decks/dyn120_{corner}_{variant}.spice','w').write('\n'.join(deck)+'\n')
        # static frozen-phase op
        sbody=[]
        for l in body:
            m=re.match(r'(V\S+) (\S+) 0 PULSE\(.*\)',l)
            if m and m.group(2) in FROZEN:
                sbody.append(f'{m.group(1)} {m.group(2)} 0 {FROZEN[m.group(2)]}')
            elif l.startswith('.ic'):
                continue
            else: sbody.append(l)
        # static = vdd ramp + frozen clocks tran settle (DC OP with PEX caps
        # lands degenerate solver solution, caps DC-open: artifact retained
        # in logs/*_opartifact.log; tran startup is the physical static)
        sbody=['Vdd vdd 0 PWL(0 0 10u 3.3)' if l=='Vdd vdd 0 3.3' else l for l in sbody]
        deck=[f'm120_stat120_{corner}_{variant}']+sbody+[NODESET]+caps+[
          '.control','tran 500n 0.002 0 500n',
          f'wrdata {SIM}/raw/stat120_{corner}_{variant}.csv {VECS}',
          '.endc','.end']
        open(SIM/f'decks/stat120_{corner}_{variant}.spice','w').write('\n'.join(deck)+'\n')
        # startup: vdd ramp 10us, clocks running, no .ic
        ubody=[]
        for l in body:
            if l=='Vdd vdd 0 3.3': ubody.append('Vdd vdd 0 PWL(0 0 10u 3.3)')
            elif l.startswith('.ic'): continue
            else: ubody.append(l)
        deck=[f'm120_start120_{corner}_{variant}']+ubody+caps+[
          '.control','tran 100n 0.002 0 100n',
          f'wrdata {SIM}/raw/start120_{corner}_{variant}.csv {VECS}','.endc','.end']
        open(SIM/f'decks/start120_{corner}_{variant}.spice','w').write('\n'.join(deck)+'\n')
print('decks written')
