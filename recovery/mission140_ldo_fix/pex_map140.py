#!/usr/bin/env python3
"""Mission140 LDO140 Magic PEX caps -> schematic nets (M139/M120 method):
named-named coupling kept, named-anon lumped to vss, anon-anon dropped.
140 mapping adds ota-internal renames: na2->xerr.na, nb2->xerr.nb,
nt->xerr.nt, no->xerr.no, nd1a/nd2a->xerr.* (139 left nb2/nt/no unmapped)."""
import collections,json,pathlib,re
HERE=pathlib.Path(__file__).parent; REC=HERE.parent
def parse_magic(path):
    subs={}; cur=None; ports=[]; caps=[]
    joined=[]
    for l in open(path):
        l=l.rstrip()
        if l.startswith('+') and joined: joined[-1]+=' '+l[1:].strip()
        else: joined.append(l)
    for l in joined:
        if l.startswith('.subckt'): cur=l.split()[1]; ports=l.split()[2:]; caps=[]
        elif l.startswith('.ends'): subs[cur]=(ports,caps); cur=None
        elif cur:
            m=re.match(r'C\d+ (\S+) (\S+) ([\d.]+)([fp])',l)
            if m: caps.append((m.group(1),m.group(2),float(m.group(3))*(1000 if m.group(4)=='p' else 1)))
    return subs
def anon(n): return n.startswith('a_') or n.startswith('w_') or '/a_' in n or '/w_' in n
ports,caps=parse_magic(HERE/'magic/ldo140_magic_pex.spice')['LDO140']
src=(HERE/'sim/ldo140.spice').read_text(); internal=set(); cur=False
for l in src.splitlines():
    if l.startswith('.subckt ldo140'): cur=True; continue
    if cur and l.startswith('.ends'): break
    if cur:
        for tok in l.split()[1:6]:
            if re.fullmatch(r'[A-Za-z][\w]*',tok): internal.add(tok.lower())
TOP={'out','vdd','vpre','vsw','fb','fbx','ns','gc','gpre','vref','pb_tail','pb_fold','nb_cascn'}
OTA={'na2':'xldo.xerr.na','nb2':'xldo.xerr.nb','nt':'xldo.xerr.nt','no':'xldo.xerr.no',
     'nd1a':'xldo.xerr.nd1a','nd2a':'xldo.xerr.nd2a'}
def ldo_map(net):
    n=net.lower()
    if n in OTA: return OTA[n]
    if n=='vss': return '0'
    if n in TOP: return n
    if n in internal: return f'xldo.{n}'
    return None
stats=collections.Counter(); lines=[]; lump=collections.Counter(); unm=collections.Counter()
coup=collections.Counter()
for a,b,v in caps:
    stats['total_fF']+=v; stats['n_caps']+=1
    ma=None if anon(a) else ldo_map(a); mb=None if anon(b) else ldo_map(b)
    if not anon(a) and ma is None: unm[a]+=v
    if not anon(b) and mb is None: unm[b]+=v
    if ma and mb:
        if ma==mb: stats['same_net_fF']+=v; continue
        lines.append((ma,mb,v)); stats['coupling_fF']+=v
        coup[tuple(sorted((ma,mb)))]+=v
    elif ma or mb: lump[ma or mb]+=v; stats['lumped_fF']+=v
    else: stats['dropped_fF']+=v
out=['* Mission140 LDO140 Magic PEX caps mapped to schematic nets [E lumped method, M139]',
     f'* total {stats["total_fF"]:.0f}fF coupling {stats["coupling_fF"]:.0f} lumped {stats["lumped_fF"]:.0f} dropped {stats["dropped_fF"]:.0f} same-net {stats["same_net_fF"]:.0f}']
for i,(a,b,v) in enumerate(lines): out.append(f'Cp140_{i} {a} {b} {v:.4f}f')
for net,v in sorted(lump.items()): out.append(f'Cp140L_{net.replace(".","_")} {net} 0 {v:.4f}f')
(HERE/'pex_ldo140.spice').write_text('\n'.join(out)+'\n')
print('LDO140',dict(stats),'lines',len(lines)+len(lump))
print('unmapped:',{k:round(v,1) for k,v in unm.most_common(20)})
for sens in ('fb','xldo.ga'):
    tot=sum(v for (a,b),v in coup.items() if sens in (a,b))
    sup=sum(v for (a,b),v in coup.items() if sens in (a,b) and ({a,b}&{'vdd','vpre','vsw'}))
    print(sens,'coupling total fF',round(tot,1),'to vdd/vpre/vsw fF',round(sup,1),
          sorted([(k,round(v,1)) for k,v in coup.items() if sens in k],key=lambda x:-x[1])[:8])
json.dump(dict(stats={k:round(v,1) for k,v in stats.items()},
               unmapped={k:round(v,1) for k,v in unm.items()}),
          open(HERE/'pex_stats140.json','w'),indent=1)
