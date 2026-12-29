"""Mission122 PEX sim: Magic caps lumped per labelled net to vss [E]
added to Mission111 w1.5/i18 anchor decks; gain/asym/ripple vs anchor."""
import collections, json, pathlib, re, subprocess, sys
M=pathlib.Path(__file__).parent
SRC=M.parent/'mission111_curv_trim_fold'/'decks'
NG=str(pathlib.Path.home()/'workspace/tools/ngspice42/usr/bin/ngspice')
caps=collections.defaultdict(float); ncap=0
for ln in open(M/'magic_pex/pga122_magic_pex.spice'):
    m=re.match(r'C\d+ (\S+) (\S+) ([\d.]+)f',ln)
    if not m: continue
    a,b,v=m.group(1),m.group(2),float(m.group(3)); ncap+=1
    for n in (a,b):
        if not n.startswith('a_'): caps[n]+=v
MAP={'INN':'inn','OUT':'out','MID':'mid','VIN':'vin','INP':'inp',
 'G1':'xpga.g1','G2':'xpga.g2','ND1A':'xpga.nd1a','ND2A':'xpga.nd2a',
 'ND1C':'nd1c','ND2C':'nd2c','NA':'xpga.na','NB':'xpga.nb','NO':'xpga.no',
 'NT':'xpga.nt','CLA0':'xpga.cla0','CLB0':'xpga.clb0',
 'BG1':'xbuf.g1','BG2':'xbuf.g2','BND1A':'xbuf.nd1a','BND2A':'xbuf.nd2a',
 'BND1C':'bnd1c','BND2C':'bnd2c','BNA':'xbuf.na','BNB':'xbuf.nb',
 'BNO':'xbuf.no','BNT':'xbuf.nt','BCLA0':'xbuf.cla0','BCLB0':'xbuf.clb0'}
pex_lines=[]
for n,v in sorted(caps.items()):
    node=MAP.get(n,n.lower())
    if n in ('VDD','VSS'): continue
    pex_lines.append(f'Cpex_{n} {node} 0 {v:.2f}f')
(M/'pex_caps122.json').write_text(json.dumps(
    dict(n_caps=ncap,per_net_fF={k:round(v,1) for k,v in sorted(caps.items())},
         total_fF=round(sum(caps.values()),1)),indent=1))
print('pex caps',ncap,'total labelled fF',round(sum(caps.values()),1))
print({k:round(v,1) for k,v in sorted(caps.items()) if v>20})

def run(name,src,pex):
    t=(SRC/src).read_text()
    t=t.replace(t.splitlines()[0],name,1)
    t=re.sub(r'write \S+raw',f'write {M}/sim/{name}.raw',t)
    if pex:
        t=t.replace('.ic ','\n'.join(pex_lines)+'\n.ic ',1)
    (M/'sim'/f'{name}.spice').write_text(t)
    r=subprocess.run([NG,'-b',str(M/'sim'/f'{name}.spice')],
                     capture_output=True,text=True,timeout=900)
    (M/'sim'/f'{name}.log').write_text(r.stdout+r.stderr)
    # parse ascii raw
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
    t_=data['time']; out=data['v(out)']; idd=data['i(vdd)']
    sel=[j for j,x in enumerate(t_) if x>9.76562e-6]
    mo=sum(out[j] for j in sel)/len(sel)
    rip=(max(out[j] for j in sel)-min(out[j] for j in sel))*1000
    mi=-sum(idd[j] for j in sel)/len(sel)*1000
    print(name,f'vout_mean={mo:.6f} ripple={rip:.2f}mVpp Idd={mi:.4f}mA')
    return dict(vout=mo,ripple_mVpp=rip,idd_mA=mi)

res={}
for tag,src in [('ss105_dcp20','fold111_w1p5i18p0_ss105_dcp20.spice'),
                ('ss105_dcm20','fold111_w1p5i18p0_ss105_dcm20.spice'),
                ('ss105_dc0','fold111_w1p5i18p0_ss105_dc0.spice')]:
    res[tag+'_anchor']=run('anc122_'+tag,src,False)
    res[tag+'_pex']=run('pex122_'+tag,src,True)
for kind in ('anchor','pex'):
    vp=res['ss105_dcp20_'+kind]['vout']; vm=res['ss105_dcm20_'+kind]['vout']
    v0=res['ss105_dc0_'+kind]['vout']
    gp=abs(vp-v0)/0.020; gm=abs(v0-vm)/0.020; g=abs(vp-vm)/0.040
    res[kind+'_gain']=dict(gain=g,gain_err_pct=(g/8.0-1)*100,
                           asym_pct=abs(gp-gm)/g*100,offset_uV=(v0-1.45)*1e6/8.0)
    print(kind,res[kind+'_gain'])
(M/'sim/results122.json').write_text(json.dumps(res,indent=1))
