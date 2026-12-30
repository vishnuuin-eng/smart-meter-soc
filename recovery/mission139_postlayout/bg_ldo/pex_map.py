#!/usr/bin/env python3
"""Mission139: flatten Magic PEX caps from BG136/LDO136 GDS extraction and
map labelled nets to schematic deck nets (Mission120 method):
named-named coupling kept as coupling cap; named-anon lumped to vss on the
named net; anon-anon dropped (accounted). Unmapped named nets lumped/dropped
with accounting. Output cap include files + stats."""
import collections, json, pathlib, re
HERE=pathlib.Path(__file__).resolve().parent
REC=HERE.parents[1]

def parse_magic(path):
    """return {subckt: (ports, [(a,b,fF)])}, top instances [(inst,subckt,[actuals])]"""
    subs={}; cur=None; ports=[]; caps=[]; insts=[]
    lines=[l.rstrip() for l in open(path)]
    # join continuations
    joined=[]
    for l in lines:
        if l.startswith('+') and joined: joined[-1]+=' '+l[1:].strip()
        else: joined.append(l)
    for l in joined:
        if l.startswith('.subckt'):
            cur=l.split()[1]; ports=l.split()[2:]; caps=[]; insts=[]
        elif l.startswith('.ends'):
            subs[cur]=(ports,caps,insts); cur=None
        elif cur:
            m=re.match(r'C\d+ (\S+) (\S+) ([\d.]+)([fp])',l)
            if m: caps.append((m.group(1),m.group(2),float(m.group(3))*(1000 if m.group(4)=='p' else 1)))
            m=re.match(r'(X\S+) (.+) (\S+)$',l)
            if m and m.group(3) in ('BG119_DAC_CONST','BG119_DAC_PTAT','BG119_AUX','BG115_CORE','BG119_NOTCHBUF'):
                insts.append((m.group(1),m.group(3),m.group(2).split()))
    return subs

def anon(n): return n.startswith('a_') or n.startswith('w_') or '/a_' in n or '/w_' in n

# ---------- BG ----------
subs=parse_magic(HERE/'magic/bg136_magic_pex.spice')
top_ports,top_caps,top_insts=subs['BG136_X2']
print('BG top insts:',[(i,s) for i,s,_ in top_insts])
# instance -> (kind, side)  AUX_1/CONST_1/PTAT_1/CORE_1 = A (sA/tA), _0 = B
INST={}
for inst,sub,act in top_insts:
    side='A' if inst.endswith('_1') else 'B'
    kind={'BG119_DAC_CONST':'dac','BG119_DAC_PTAT':'ptat','BG119_AUX':'bg','BG115_CORE':'bg','BG119_NOTCHBUF':'notch'}[sub]
    INST[inst]=(kind,side,sub,act)

def bg_map(net):
    """layout net (top-level name or INST/NET) -> schematic net or None"""
    if '/' in net:
        inst,ln=net.split('/',1)
        if inst not in INST: return None
        kind,side,sub,act=INST[inst]
        return bg_map_local(kind,side,ln)
    return bg_map_top(net)

def bg_map_top(net):
    if net in ('vdd','VDD'): return 'vdd'
    if net in ('vss','VSS'): return '0'
    m=re.fullmatch(r's([AB])b(\d)',net)
    if m: return f's{m.group(1)}b{m.group(2)}' if False else f's{m.group(1)}b{m.group(2)}'
    m=re.fullmatch(r'sb([AB])(\d)',net)
    if m: return f's{m.group(1)}b{m.group(2)}'
    m=re.fullmatch(r'tb([AB])(\d)',net)
    if m: return f't{m.group(1)}b{m.group(2)}'
    if re.fullmatch(r'(s|t)[AB]\d',net): return net
    if net in ('ph1','ph2','ph3','sch','schb','cks1','cks2','cks3','cksb1','cksb2','cksb3',
               'cksh','ckshb','bch','bchb','ckq1','ckq2','ckqb1','ckqb2','ckqh','ckqhb',
               'vout','vbuf','vnotch','vrefA','vrefB','ibpA','ibnA','icp1A','icn2A',
               'ibpB','ibnB','icp1B','icn2B',
               'pb_tail','pb_fold','nb_cascn'): return net
    return None

def bg_map_local(kind,side,ln):
    u=ln.upper()
    if u=='VDD': return 'vdd'
    if u=='VSS': return '0'
    if kind=='notch': return bg_map_top(ln)
    if u=='VREF': return f'vref{side}'
    if u in ('IBP','IBN','ICP1','ICN2'): return u.lower()+side
    if u in ('PH1','PH2','PH3'):
        # B core pins rotated ph2,ph3,ph1 in deck
        if side=='B': return {'PH1':'ph2','PH2':'ph3','PH3':'ph1'}[u]
        return u.lower()
    if u in ('CH','CHB'):
        if side=='A': return 'sch' if u=='CH' else 'schb'
        return 'schb' if u=='CH' else 'sch'
    if u in ('ST','STB'): return f'xbg{side}.'+u.lower()
    m=re.fullmatch(r'S(\d)',u)
    if m and kind=='dac': return f's{side}{m.group(1)}'
    m=re.fullmatch(r'SB(\d)',u)
    if m and kind=='dac': return f's{side}b{m.group(1)}'
    m=re.fullmatch(r'T(\d)',u)
    if m and kind=='ptat': return f't{side}{m.group(1)}'
    m=re.fullmatch(r'TB(\d)',u)
    if m and kind=='ptat': return f't{side}b{m.group(1)}'
    # internal named net -> hierarchical schematic net
    return f'x{kind}{side}.{ln.lower()}'

# schematic net existence check
deck=(REC/'mission120_bg_integrate/sim/decks/dyn120_tt27_sch.spice').read_text()
srcnets=collections.defaultdict(set)
for f in (REC/'mission112_dynshift/src').glob('*.spice'):
    cur=None
    for l in open(f):
        if l.startswith('.subckt'): cur=l.split()[1]
        elif l.startswith('.ends'): cur=None
        elif cur:
            for tok in l.split()[1:6]:
                if re.fullmatch(r'[A-Za-z][\w]*',tok): srcnets[cur].add(tok.lower())
PREFIX={'xbgA':'bg111_r2s15','xbgB':'bg111_r2s15','xdacA':'bg109_dac_attstandwl3',
        'xdacB':'bg109_dac_attstandwl3','xptatA':'bg109_ptat_att3stand2','xptatB':'bg109_ptat_att3stand2'}
topnets=set(re.findall(r'\b[a-z][\w]*\b',deck))
def bg_exists(net):
    if net in ('vdd','0'): return True
    if '.' in net:
        p,n=net.split('.',1)
        return n in srcnets.get(PREFIX.get(p,''),set())
    return net in topnets

flat=[]  # (a,b,fF) layout names resolved to top-level identity
for a,b,v in top_caps: flat.append((a,b,v))
for inst,(kind,side,sub,act) in INST.items():
    ports,caps,_=subs[sub]
    portmap=dict(zip(ports,act))
    for a,b,v in caps:
        ra=portmap.get(a,f'{inst}/{a}'); rb=portmap.get(b,f'{inst}/{b}')
        flat.append((ra,rb,v))

stats=collections.Counter(); lines=[]; lump=collections.Counter(); unmapped=collections.Counter()
for a,b,v in flat:
    stats['total_fF']+=v; stats['n_caps']+=1
    ma=None if anon(a) else bg_map(a); mb=None if anon(b) else bg_map(b)
    if ma and not bg_exists(ma): unmapped[ma]+=v; ma=None
    if mb and not bg_exists(mb): unmapped[mb]+=v; mb=None
    if ma and mb:
        if ma==mb: stats['same_net_fF']+=v; continue
        lines.append((ma,mb,v)); stats['coupling_fF']+=v
    elif ma or mb:
        lump[ma or mb]+=v; stats['lumped_fF']+=v
    else:
        stats['dropped_fF']+=v
out=['* Mission139 BG136 Magic PEX caps mapped to schematic nets [E lumped method, Mission120 style]',
     f'* total {stats["total_fF"]:.0f}fF coupling {stats["coupling_fF"]:.0f} lumped {stats["lumped_fF"]:.0f} dropped {stats["dropped_fF"]:.0f} same-net {stats["same_net_fF"]:.0f}']
for i,(a,b,v) in enumerate(lines): out.append(f'Cp139_{i} {a} {b} {v:.4f}f')
for net,v in sorted(lump.items()): out.append(f'Cp139L_{net.replace(".","_")} {net} 0 {v:.4f}f')
(HERE/'pex_bg136.spice').write_text('\n'.join(out)+'\n')
print('BG',dict(stats),'lines',len(lines)+len(lump))
print('BG unmapped named (fF):',{k:round(v,1) for k,v in unmapped.most_common(20)})
print('BG lump top:',{k:round(v,1) for k,v in lump.most_common(15)})

# ---------- LDO ----------
subs2=parse_magic(HERE/'magic/ldo136_magic_pex.spice')
ports,caps,_=subs2['LDO136']
ldo_src=(REC/'mission136_ldo_shrink/sim/ldo136.spice').read_text()
# internal nets of ldo136 subckt
internal=set(); cur=False
for l in ldo_src.splitlines():
    if l.startswith('.subckt ldo136'): cur=True; continue
    if cur and l.startswith('.ends'): break
    if cur:
        for tok in l.split()[1:6]:
            if re.fullmatch(r'[A-Za-z][\w]*',tok): internal.add(tok.lower())
TOP={'out','vdd','vpre','vsw','fb','fbx','ns','gc','gpre','vref','pb_tail','pb_fold','nb_cascn'}
def ldo_map(net):
    n=net.lower()
    # layout ND1A/ND2A = ota_I internal; layout NA is the as-drawn short of
    # ota na + attenuator na (see REPORT) -> mapped to xldo.na, short added
    # explicitly in as-drawn decks only
    if n=='nd1a': return 'xldo.xerr.nd1a'
    if n=='nd2a': return 'xldo.xerr.nd2a'
    if n=='na': return 'xldo.na'
    if n=='vss': return '0'
    if n in TOP: return n
    if n in internal: return f'xldo.{n}'
    return None
stats2=collections.Counter(); lines2=[]; lump2=collections.Counter(); unm2=collections.Counter()
for a,b,v in caps:
    stats2['total_fF']+=v; stats2['n_caps']+=1
    ma=None if anon(a) else ldo_map(a); mb=None if anon(b) else ldo_map(b)
    if not anon(a) and ma is None: unm2[a]+=v
    if not anon(b) and mb is None: unm2[b]+=v
    if ma and mb:
        if ma==mb: stats2['same_net_fF']+=v; continue
        lines2.append((ma,mb,v)); stats2['coupling_fF']+=v
    elif ma or mb:
        lump2[ma or mb]+=v; stats2['lumped_fF']+=v
    else: stats2['dropped_fF']+=v
out=['* Mission139 LDO136 Magic PEX caps mapped to schematic nets [E lumped method]',
     f'* total {stats2["total_fF"]:.0f}fF coupling {stats2["coupling_fF"]:.0f} lumped {stats2["lumped_fF"]:.0f} dropped {stats2["dropped_fF"]:.0f} same-net {stats2["same_net_fF"]:.0f}']
for i,(a,b,v) in enumerate(lines2): out.append(f'Cp139_{i} {a} {b} {v:.4f}f')
for net,v in sorted(lump2.items()): out.append(f'Cp139L_{net.replace(".","_")} {net} 0 {v:.4f}f')
(HERE/'pex_ldo136.spice').write_text('\n'.join(out)+'\n')
print('LDO',dict(stats2),'lines',len(lines2)+len(lump2))
print('LDO unmapped:',{k:round(v,1) for k,v in unm2.most_common(20)})
print('LDO lump:',{k:round(v,1) for k,v in lump2.most_common(15)})
json.dump(dict(bg=dict(stats),bg_unmapped={k:round(v,1) for k,v in unmapped.items()},
               ldo=dict(stats2),ldo_unmapped={k:round(v,1) for k,v in unm2.items()}),
          open(HERE/'pex_stats.json','w'),indent=1)
