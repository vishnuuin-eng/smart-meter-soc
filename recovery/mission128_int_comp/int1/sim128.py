"""Mission128a Int1 PEX sim: mission086 tg2 anchor (Cs2/Cf4, step
100mV/cyc for +200mV in) vs as-laid bulk ties (mnc bulk vss, mpc2
bulk nb) vs as-laid + Magic lumped per-net caps to vss [E]."""
import collections, json, pathlib, re, subprocess
M=pathlib.Path(__file__).parent
SRC=M.parent.parent/'mission086_analog'/'decks'
NG=str(pathlib.Path.home()/'workspace/tools/ngspice42/usr/bin/ngspice')
caps=collections.defaultdict(float); ncap=0
for ln in open(M/'magic_pex/int1_128_magic_pex.spice'):
    m=re.match(r'C\d+ (\S+) (\S+) ([\d.]+)f',ln)
    if not m: continue
    a,b,v=m.group(1),m.group(2),float(m.group(3)); ncap+=1
    for n in (a,b):
        if not n.startswith(('a_','w_')): caps[n]+=v
MAP={'INN':'n1','NS':'ns','NBS':'nb','OUT':'out','NT':'xota.nt',
 'ND1':'xota.nd1','ND2':'xota.nd2','NA':'xota.na'}
pex_lines=[f'Cpex_{n} {MAP[n]} 0 {caps[n]:.2f}f' for n in sorted(MAP) if n in caps]
(M/'pex_caps128.json').write_text(json.dumps(dict(n_caps=ncap,
  per_net_fF={k:round(v,1) for k,v in sorted(caps.items())},
  total_fF=round(sum(caps.values()),1)),indent=1))
print('pex caps',ncap,'total labelled fF',round(sum(caps.values()),1))
print({k:round(v,1) for k,v in sorted(caps.items()) if v>5})

def run(name,src,variant):
    t=(SRC/src).read_text()
    t=t.replace(t.splitlines()[0],name,1)
    t=re.sub(r'write \S+raw',f'write {M}/sim/{name}.raw',t)
    if variant in ('aslaid','pex'):
        t=t.replace('Xmnc1 na nb_cascn nd1 nd1','Xmnc1 na nb_cascn nd1 vss')
        t=t.replace('Xmnc2 out nb_cascn nd2 nd2','Xmnc2 out nb_cascn nd2 vss')
        t=t.replace('Xmpc2 out na no no','Xmpc2 out na no nb')
    if variant=='pex':
        t=t.replace('.ic ','\n'.join(pex_lines)+'\n.ic ',1)
    (M/'sim'/f'{name}.spice').write_text(t)
    r=subprocess.run([NG,'-b',str(M/'sim'/f'{name}.spice')],
                     capture_output=True,text=True,timeout=900)
    (M/'sim'/f'{name}.log').write_text(r.stdout+r.stderr)
    lines=open(M/'sim'/f'{name}.raw').read().splitlines()
    vi=[i for i,l in enumerate(lines) if l.startswith('Variables:')][0]
    vars_=[]; i=vi+1
    while not lines[i].startswith('Values:'):
        vars_.append(lines[i].split()[1]); i+=1
    data={v:[] for v in vars_}; i+=1
    while i<len(lines):
        parts=lines[i].split()
        if len(parts)>=2:
            vals=[float(parts[1])]
            for k in range(len(vars_)-1):
                i+=1; vals.append(float(lines[i].split()[0]))
            for v,x in zip(vars_,vals): data[v].append(x)
        i+=1
    tt,out,idd=data['time'],data['v(out)'],data['i(vdd)']
    # sample out at end of phi2 each cycle (t=1.14us + k*T), cycles 3..7
    T=1.220703125e-6; samp=[]
    for k in range(3,8):
        ts=1.14e-6+k*T
        j=min(range(len(tt)),key=lambda j:abs(tt[j]-ts)); samp.append(out[j])
    steps=[(samp[i+1]-samp[i])*1000 for i in range(len(samp)-1)]
    sel=[j for j,x in enumerate(tt) if x>9e-6]
    mi=-sum(idd[j] for j in sel)/len(sel)*1000
    print(name,'samples',[round(s,4) for s in samp],
          'steps_mV',[round(s,3) for s in steps],f'Idd={mi:.4f}mA')
    return dict(samples=samp,steps_mV=steps,
                step_err_pct=[(s/100-1)*100 for s in steps],idd_mA=mi)
res={}
for tag,src in [('tt27','scint_cs2_tg2_100n_tt27.spice'),
                ('ss105','scint_cs2_tg2_100n_ss105.spice')]:
    for var in ('anchor','aslaid','pex'):
        res[f'{tag}_{var}']=run(f'{var}128_{tag}',src,var)
(M/'sim/results128.json').write_text(json.dumps(res,indent=1))
