#!/usr/bin/env python3
"""Mission149 slice B bounded cap sensitivity. Reuses M139 decks (ss105, lumped PEX)
with only named cap value changed. No design change."""
import concurrent.futures as cf, json, math, pathlib, re, subprocess
import numpy as np
M=pathlib.Path(__file__).parent; R=M.parents[1]
NG=str(pathlib.Path.home()/'workspace/tools/ngspice42/usr/bin/ngspice')
for d in ('decks','sim','logs'): (M/d).mkdir(exist_ok=True)

def run(name,text):
    (M/'decks'/f'{name}.spice').write_text(text)
    try:
        r=subprocess.run([NG,'-b',str(M/'decks'/f'{name}.spice')],capture_output=True,text=True,timeout=300)
        out,rc=r.stdout+r.stderr,r.returncode
    except subprocess.TimeoutExpired as e:
        out,rc='TIMEOUT',-9
    (M/'logs'/f'{name}.log').write_text(out); return rc
def raw(name):
    p=M/'sim'/f'{name}.raw'
    if not p.exists(): return None
    txt=p.read_text(errors='ignore'); head,_,body=txt.partition('Values:')
    vs=[ln.split()[1] for ln in head.splitlines() if len(ln.split())>=3 and ln.split()[0].isdigit()]
    a=np.fromstring(body,sep=' ')
    if len(a)%(len(vs)+1): return None
    a=a.reshape(-1,len(vs)+1)[:,1:]; return {v:a[:,j] for j,v in enumerate(vs)}
def par(jobs,fn):
    with cf.ThreadPoolExecutor(3) as ex: return list(ex.map(fn,jobs))

# ---- PGA tran triplet ss105@3.0 PEX139, variants ----
PGA={s:(R/f'mission139_postlayout/pga_adc/decks/pex139_ss105_{s}.spice').read_text() for s in ('dcp20','dc0','dcm20')}
def pga_job(job):
    tag,subs,suf=job; name=f'pga149_{tag}_{suf}'; t=PGA[suf]
    for pat,rep in subs: t,n=re.subn(pat,rep,t); assert n>=1,(tag,pat)
    t=re.sub(r'write \S+raw',f'write {M}/sim/{name}.raw',t)
    rc=run(name,t); d=raw(name)
    if d is None: return dict(tag=tag,suf=suf,rc=rc,fail='no_raw')
    sel=d['time']>9.76562e-6; out=d['v(out)']
    return dict(tag=tag,suf=suf,rc=rc,vout=float(out[sel].mean()),
                ripple_mVpp=float((out[sel].max()-out[sel].min())*1000),
                idd_mA=float(-d['i(vdd)'][sel].mean()*1000))
PGA_VAR={
 'base47':[], 'cfb45':[(r'Cfb out inn 47p','Cfb out inn 45p')],
 'cfb30':[(r'Cfb out inn 47p','Cfb out inn 30p')],
 'cfb20':[(r'Cfb out inn 47p','Cfb out inn 20p')],
 'cfb10':[(r'Cfb out inn 47p','Cfb out inn 10p')],
 'cnb5':[(r'Cnb nb_cascn 0 10p','Cnb nb_cascn 0 5p'),(r'Cbnb bnb_cascn 0 10p','Cbnb bnb_cascn 0 5p')],
 'cnb2':[(r'Cnb nb_cascn 0 10p','Cnb nb_cascn 0 2p'),(r'Cbnb bnb_cascn 0 10p','Cbnb bnb_cascn 0 2p')],
 'cnb1':[(r'Cnb nb_cascn 0 10p','Cnb nb_cascn 0 1p'),(r'Cbnb bnb_cascn 0 10p','Cbnb bnb_cascn 0 1p')],
 'cnb0p1':[(r'Cnb nb_cascn 0 10p','Cnb nb_cascn 0 0.1p'),(r'Cbnb bnb_cascn 0 10p','Cbnb bnb_cascn 0 0.1p')],
 'cmid5':[(r'Cmid mid 0 10p','Cmid mid 0 5p')],
 'cmid2':[(r'Cmid mid 0 10p','Cmid mid 0 2p')],
 'cmid0p1':[(r'Cmid mid 0 10p','Cmid mid 0 0.1p')],
 'cl1':[(r'Cl out 0 3p','Cl out 0 1p')],
 'cl0p1':[(r'Cl out 0 3p','Cl out 0 0.1p')],
}
def stage_pga():
    jobs=[(tag,subs,suf) for tag,subs in PGA_VAR.items() for suf in ('dcp20','dc0','dcm20')]
    res=par(jobs,pga_job); out={}
    for tag in PGA_VAR:
        r={x['suf']:x for x in res if x['tag']==tag}
        if any('vout' not in x for x in r.values()): out[tag]=dict(fail=True,runs=r); continue
        vp,v0,vm=r['dcp20']['vout'],r['dc0']['vout'],r['dcm20']['vout']
        gp,gm,g=abs(vp-v0)/.02,abs(v0-vm)/.02,abs(vp-vm)/.04
        out[tag]=dict(gain=round(g,5),gain_err_pct=round((g/8-1)*100,3),
            asym_pct=round(abs(gp-gm)/g*100,3),offset_uV_inref=round((v0-1.45)*1e6/8,2),
            ripple_mVpp=[round(r[s]['ripple_mVpp'],2) for s in ('dcp20','dc0','dcm20')],
            idd_mA=[round(r[s]['idd_mA'],4) for s in ('dcp20','dc0','dcm20')])
        print('PGA',tag,out[tag],flush=True)
    return out

# ---- PGA noise fold ss105 Cfb variants ----
NOISE=(R/'mission139_postlayout/pga_adc/decks/noise139_pex_ss105.spice').read_text()
def fold(f,psd,fc=409600.):
    fb=np.linspace(1,500,200); sb=np.zeros_like(fb)
    for k in (1,3,5,7):
        sb+=8/(math.pi**2*k*k)*(np.interp(k*fc+fb,f,psd)+np.interp(k*fc-fb,f,psd))/2
    return float(np.sqrt(np.trapz(sb,fb))*1e6)
def noise_job(job):
    tag,val=job; name=f'noise149_{tag}'; t=NOISE
    t=t.replace('Cfb out inn 47p',f'Cfb out inn {val}p')
    t=re.sub(r'wrdata \S+_ac\.txt',f'wrdata {M}/sim/{name}_ac.txt',t)
    t=re.sub(r'wrdata \S+\.txt frequency onoise',f'wrdata {M}/sim/{name}.txt frequency onoise',t)
    rc=run(name,t); p=M/'sim'/f'{name}.txt'
    if not p.exists(): return dict(tag=tag,rc=rc,fail='no_txt')
    a=np.loadtxt(p); f,ino=a[:,0],a[:,5]**2; m=(f>=1)&(f<=500)
    ac=np.loadtxt(M/'sim'/f'{name}_ac.txt'); gain=np.abs(ac[:,1]+1j*ac[:,2])
    bw=float(np.interp(20*np.log10(gain[0]/np.sqrt(2)),20*np.log10(gain[::-1]),ac[::-1,0])) if False else None
    # -3dB crossing search
    thr=gain[0]/np.sqrt(2); idx=np.where(gain<thr)[0]; bw=float(ac[idx[0],0]) if len(idx) else None
    rec=dict(tag=tag,cfb_pF=val,fold_uV=round(fold(f,ino),4),
             inref_1_500_uV=round(float(np.sqrt(np.trapz(ino[m],f[m]))*1e6),3),
             ac_gain50=round(float(gain[0]),4),bw_Hz=round(bw) if bw else None)
    print('NOISE',rec,flush=True); return rec
def stage_noise(): return par([(f'cfb{v}',v) for v in (47,45,30,20,10)],noise_job)

# ---- Int1 ss105 anchor (Cs/Cf only in deck; Cd absent as in 139) ----
INT1=(R/'mission139_postlayout/pga_adc/decks/int1_139_anchor_ss105.spice').read_text()
def int1_job(job):
    tag,cs,cfv=job; name=f'int1_149_{tag}'; t=INT1
    t=t.replace('Cs ns nb 2p',f'Cs ns nb {cs}p').replace('Cf out n1 4p',f'Cf out n1 {cfv}p')
    t=re.sub(r'write \S+raw',f'write {M}/sim/{name}.raw',t); rc=run(name,t); d=raw(name)
    if d is None: return dict(tag=tag,rc=rc,fail='no_raw')
    tt,out=d['time'],d['v(out)']; T=1.220703125e-6
    samp=[float(np.interp(1.14e-6+k*T,tt,out)) for k in range(3,8)]
    steps=[round((samp[i+1]-samp[i])*1000,3) for i in range(4)]
    expect=100*cs/2*4/cfv  # 200mV in, a=Cs/Cf; base 100mV
    rec=dict(tag=tag,cs_pF=cs,cf_pF=cfv,steps_mV=steps,expect_mV=expect,
             step_err_pct=[round((s/expect-1)*100,3) for s in steps],
             idd_mA=round(float(-d['i(vdd)'][tt>9e-6].mean()*1000),4))
    print('INT1',rec,flush=True); return rec
def stage_int1():
    return par([('base',2,4),('scale0p5',1,2),('scale0p25',0.5,1),('cf2_only',2,2),('cs1_only',1,4)],int1_job)

# ---- Int2 ss105 sum800 ----
INT2=(R/'mission139_postlayout/pga_adc/decks/int2_139_anchor_ss105_sum800.spice').read_text()
def int2_job(job):
    tag,cs,cfv=job; name=f'int2_149_{tag}'; t=INT2
    t=t.replace('Cs2 ns2 nb2 0.25p',f'Cs2 ns2 nb2 {cs}p').replace('Cd2 ncd nb2 0.25p',f'Cd2 ncd nb2 {cs}p')
    t=t.replace('Cf2 out n2 4p',f'Cf2 out n2 {cfv}p')
    t=re.sub(r'wrdata \S+\.csv',f'wrdata {M}/sim/{name}.csv',t); rc=run(name,t)
    rows=[]
    for ln in open(M/'sim'/f'{name}.csv'):
        q=ln.split()
        if len(q)>=6:
            try: rows.append([float(x) for x in q])
            except ValueError: pass
    tarr=np.array([r[0] for r in rows]); vo=np.array([r[1] for r in rows]); T=1.220703125
    ends=[float(np.interp((1.14+k*T)*1e-6,tarr,vo)) for k in range(5)]
    steps=[round((ends[k+1]-ends[k])*1e3,3) for k in range(4)]
    expect=50*cs/0.25*4/cfv
    rec=dict(tag=tag,cs_cd_pF=cs,cf2_pF=cfv,steps_mV=steps,expect_mV=expect,
             step_med_err_pct=round((float(np.median(steps[1:]))/expect-1)*100,3))
    print('INT2',rec,flush=True); return rec
def stage_int2():
    return par([('base',0.25,4),('scale0p5',0.125,2),('cf2_2_only',0.25,2),('cf2_1_only',0.25,1)],int2_job)

# ---- COMP ss105 kick vid5m: scale Ccomp / buckets by width ----
COMP=(R/'mission139_postlayout/pga_adc/decks/comp139_kick_ss105_vid5m.spice').read_text()
def comp_job(job):
    tag,scale_c,scale_b=job; name=f'comp149_{tag}'; t=COMP
    # XCcomp0/1 c_width=62.5u, XCcomp2 c_width=95u ; XCbp/XCbn c_width=20u
    def sc(m):
        w=float(m.group(2)); s=scale_c if 'Ccomp' in m.group(1) else scale_b
        return f"{m.group(1)}c_width={w*s:g}u"
    t,n=re.subn(r'(X(?:Ccomp\d|Cbp|Cbn) \S+ \S+ cap_mim_2f0ff )c_width=([\d.]+)u',sc,t)
    assert n==5,(tag,n)
    t=re.sub(r'wrdata \S+\.csv',f'wrdata {M}/sim/{name}.csv',t); rc=run(name,t)
    rows=[]
    for ln in open(M/'sim'/f'{name}.csv'):
        q=ln.split()
        if len(q)>=14:
            try: rows.append([float(x) for x in q])
            except ValueError: pass
    ev=[r for r in rows if r[0]>=0.5e-6]
    cm=[(r[1]+r[3])/2-1.65 for r in ev]; diff=[(r[1]-r[3])-0.005 for r in ev]
    delay=None
    for r in ev:
        if r[0]>=0.52e-6 and abs(r[5]-r[7])>1.0: delay=(r[0]-0.52e-6)*1e9; break
    rec=dict(tag=tag,ccomp_pF=round(15*scale_c,3),bucket_pF=round(1*scale_b,3),
             cm_peak_mV=round(max(cm)*1e3,4),cm_pp_mV=round((max(cm)-min(cm))*1e3,4),
             diff_peak_abs_mV=round(max(abs(x) for x in diff)*1e3,4),
             delay_ns=round(delay,2) if delay else None,
             preamp_cm_V=round((ev[0][11]+ev[0][13])/2,5))
    print('COMP',rec,flush=True); return rec
def stage_comp():
    return par([('base',1,1),('ccomp10',10/15,1),('ccomp7p5',0.5,1),('ccomp5',1/3,1),
                ('bucket0p5',1,0.5),('bucket0p25',1,0.25),('bucket2',1,2)],comp_job)

if __name__=='__main__':
    import sys; stages=sys.argv[1:] or ['pga','noise','int1','int2','comp']
    out={}
    if (M/'results149.json').exists(): out=json.loads((M/'results149.json').read_text())
    for s in stages:
        out[s]=globals()[f'stage_{s}']()
        (M/'results149.json').write_text(json.dumps(out,indent=1))
    print(json.dumps(out,indent=1))
