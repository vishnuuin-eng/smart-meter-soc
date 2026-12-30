"""Mission139 POR+BIAS+CLK post-layout (Mission134 as-laid augmented
netlists [M devices] + lumped routing caps [E], scaled from M132 by
linear bbox shrink POR 0.93 / BIAS 0.93 / CLK 0.96). Magic GDS PEX
attempted, BLOCKED (magic 8.3 tech-file incompatibility) -> [E] only.
Usage: run139.py por|bias|clk|clk_mc  (results merged into results.json)
"""
import json, math, pathlib, re, statistics, subprocess, sys, time
M = pathlib.Path(__file__).parent; SIM = M/'sim'; SIM.mkdir(exist_ok=True)
REC = M.parents[1]
NG = str(pathlib.Path.home()/'workspace/tools/ngspice42/usr/bin/ngspice')
PDK = '/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice'
RES = {'tt':'res_typical','ss':'res_ss','ff':'res_ff'}
LIB = {'tt':'typical','ss':'ss','ff':'ff'}
PVT = [(c,t) for c in ('tt','ss','ff') for t in (-40,27,105)]

def sim_netlist(src, dst):
    """augmented -> simulatable: MIM caps ideal, w>10 split m, de-dot names"""
    out=[]
    for ln in pathlib.Path(src).read_text().splitlines():
        m=re.match(r'C(\S+) (\S+) (\S+) cap_mim_2f0fF W=([\d.]+)u L=([\d.]+)u',ln)
        if m:
            out.append(f"C{m.group(1)} {m.group(2)} {m.group(3)} {float(m.group(4))*float(m.group(5))*2:g}f"); continue
        m=re.match(r'R(\S+) (\S+) (\S+) (\S+) [\d.e+]+ (\S+) L=([\d.]+)U W=([\d.]+)U',ln)
        if m:  # 4-term LVS resistor -> GF180 subckt form
            out.append(f"XR{m.group(1)} {m.group(2)} {m.group(3)} {m.group(4)} {m.group(5)} r_length={m.group(6)}u r_width={m.group(7)}u"); continue
        if ln.startswith('M'):
            p=ln.split(); p[0]='X'+p[0][1:].replace('.','p'); mm=1  # X-form: M-form bypasses mismatch subckt
            for k,pt in enumerate(p):
                if pt.startswith('w='):
                    W=float(pt[2:-1])
                    if W>10: mm=math.ceil(W/10); p[k]=f'w={W/mm:g}u'
            out.append(' '.join(p)+f' m={mm}'); continue
        out.append(ln)
    pathlib.Path(dst).write_text('\n'.join(out)+'\n')

sim_netlist(REC/'mission134c_shared_floorplan/por/por134_augmented.spice', SIM/'por134_sim.spice')
sim_netlist(REC/'mission134c_shared_floorplan/bias/bias134_augmented.spice', SIM/'bias134_sim.spice')
sim_netlist(REC/'mission134c_shared_floorplan/clock/clk134_augmented.spice', SIM/'clk134_sim.spice')

def run(name, corner, temp, body, analysis, wr, mismatch=0, seed=None, timeout=600):
    lines=[name, f'.include {PDK}/design.ngspice', '.param fnoicor=0',
      f'.param sw_stat_mismatch={mismatch}', '.param sw_stat_global=0',
      f'.lib {PDK}/sm141064.ngspice {LIB[corner]}',
      f'.lib {PDK}/sm141064.ngspice {RES[corner]}',
      f'.options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6'
      + (f' seed={seed}' if seed is not None else '')]
    lines += body + ['.control', analysis]
    if wr: lines += ['set filetype=ascii', f'wrdata {SIM}/{name}.csv {wr}']
    lines += ['.endc','.end']
    p=SIM/f'{name}.spice'; p.write_text('\n'.join(lines)+'\n')
    t0=time.time()
    r=subprocess.run([NG,'-b',str(p)],capture_output=True,text=True,timeout=timeout)
    (SIM/f'{name}.log').write_text(r.stdout+r.stderr)
    rows=[]
    if wr and (SIM/f'{name}.csv').exists():
        for ln in (SIM/f'{name}.csv').read_text().splitlines():
            v=[float(x) for x in ln.split()]
            if len(v)>=2: rows.append([v[0]]+[v[1+2*k] for k in range(len(v)//2)])
    return rows, r.stdout, round(time.time()-t0,1)

def crossing(rows, idx, thr=1.65):
    for a,b in zip(rows,rows[1:]):
        y0,y1=a[1+idx],b[1+idx]
        if (y0-thr)*(y1-thr)<=0 and y0!=y1:
            return a[0]+(b[0]-a[0])*(thr-y0)/(y1-y0)
    return None

def stats(vals):
    v=[x for x in vals if x is not None]
    if not v: return None
    return {'n':len(v),'mean':round(statistics.mean(v),4),
            'sd':round(statistics.pstdev(v),4) if len(v)>1 else 0,
            'min':round(min(v),4),'max':round(max(v),4)}

RFILE=M/'results.json'
res=json.loads(RFILE.read_text()) if RFILE.exists() else {}
def save(): RFILE.write_text(json.dumps(res,indent=1))

# ---------------- POR ----------------
PORCAPS=[('xpor.p_db',74),('xpor.p_da',46),('xpor.p_tail',56),('xpor.p_hysn',74),
         ('xpor.b_db',74),('xpor.b_da',46),('xpor.b_tail',56),('xpor.b_hysn',74),
         ('xpor.b_vdiv',56),('por_out',93),('bo_valid',93),('vref',46),('nt1',46)]
def por_body(pex=True):
    b=[f'.include {SIM}/por134_sim.spice','Xpor vdd 0 vref nt1 por_out bo_valid POR134']
    if pex: b+=[f'Cpex{i} {n} 0 {c}f' for i,(n,c) in enumerate(PORCAPS)]
    return b
def por_point(corner,temp,pex=True,tag='',mismatch=0,seed=None):
    d={}
    rows,_,_=run(f'por_dn_{tag}',corner,temp,por_body(pex)+
        ['Vdd vdd 0 3.3','Vref vref 0 1.216','Vnt1 nt1 0 1.216'],
        'dc Vnt1 1.216 0.3 -0.002','v(por_out) v(bo_valid)',mismatch,seed)
    nt=crossing(rows,0); d['assert_delta_mV']=round((1.216-nt)*1000,1) if nt else None
    rows,_,_=run(f'por_up_{tag}',corner,temp,por_body(pex)+
        ['Vdd vdd 0 3.3','Vref vref 0 1.216','Vnt1 nt1 0 0.3'],
        'dc Vnt1 0.3 1.216 0.002','v(por_out) v(bo_valid)',mismatch,seed)
    nt=crossing(rows,0); d['deassert_delta_mV']=round((1.216-nt)*1000,1) if nt else None
    if d['assert_delta_mV'] and d['deassert_delta_mV']:
        d['hyst_mV']=round(d['assert_delta_mV']-d['deassert_delta_mV'],1)
    for tg,dc in [('up','dc Vdd 2.5 3.6 0.002'),('dn','dc Vdd 3.6 2.5 -0.002')]:
        rows,_,_=run(f'bo_{tg}_{tag}',corner,temp,por_body(pex)+
            ['Vdd vdd 0 2.5','Vref vref 0 1.216','Vnt1 nt1 0 0.71'],
            dc,'v(bo_valid) v(por_out)',mismatch,seed)
        rows2=[[x,y-x/2,z] for x,y,z in rows]; c=crossing(rows2,0,0.0)
        d[f'bo_{tg}_V']=round(c,4) if c else None
    if d.get('bo_up_V') and d.get('bo_dn_V'):
        d['bo_hyst_mV']=round((d['bo_up_V']-d['bo_dn_V'])*1000,1)
    rows,_,_=run(f'por_idd_{tag}',corner,temp,por_body(pex)+
        ['Vdd vdd 0 3.3','Vref vref 0 1.216','Vnt1 nt1 0 0.71'],
        'dc Vdd 3.3 3.3 0.1','i(Vdd) v(por_out) v(bo_valid)',mismatch,seed)
    d['idd_uA']=round(-rows[0][1]*1e6,3); d['por_out_V']=round(rows[0][2],3)
    d['bo_valid_V']=round(rows[0][3],3)
    return d

def do_por():
    import os
    out=res.get('por',{}) if os.environ.get('MC_ONLY') else {}
    if not __import__('os').environ.get('MC_ONLY'):
        out['anchor_tt27_nopex']=por_point('tt',27,pex=False,tag='anchor_tt27')
        print('anchor',out['anchor_tt27_nopex'],flush=True)
        for c,t in PVT:
            tag=f'{c}{t}_pex139'; out[tag]=por_point(c,t,True,tag); print(tag,out[tag],flush=True)
        # tran ramp tt27 + ss105 (cap effect)
        for c,t in [('tt',27),('ss',105)]:
            rows,_,_=run(f'por_tran_{c}{t}',c,t,por_body(True)+
              ['Vdd vdd 0 3.3','Vref vref 0 1.216','Vnt1 nt1 0 PWL(0 1.216 200u 0.5 300u 0.5)'],
              'tran 0.5u 300u','v(por_out) v(nt1)')
            tt=crossing(rows,0)
            out[f'tran_{c}{t}']={'assert_us':round(tt*1e6,2) if tt else None,
              'delta_at_assert_mV':round((1.216-(1.216-0.716*tt/200e-6))*1000,1) if tt and tt<200e-6 else None}
            print(f'tran_{c}{t}',out[f'tran_{c}{t}'],flush=True)
    # MC n=16 tt27 mismatch: assert delta + bo_dn
    mc=[]
    for s in range(1,17):
        d={}
        rows,_,_=run(f'por_mc{s}_dn','tt',27,por_body(True)+
            ['Vdd vdd 0 3.3','Vref vref 0 1.216','Vnt1 nt1 0 1.216'],
            'dc Vnt1 1.00 0.87 -0.001','v(por_out) v(bo_valid)',1,1000+s)
        nt=crossing(rows,0); d['assert_delta_mV']=round((1.216-nt)*1000,1) if nt else None
        rows,_,_=run(f'por_mc{s}_bo','tt',27,por_body(True)+
            ['Vdd vdd 0 3.6','Vref vref 0 1.216','Vnt1 nt1 0 0.71'],
            'dc Vdd 3.02 2.87 -0.001','v(bo_valid) v(por_out)',1,1000+s)
        rows2=[[x,y-x/2,z] for x,y,z in rows]; cc=crossing(rows2,0,0.0)
        d['bo_dn_V']=round(cc,4) if cc else None
        mc.append(d); print('mc',s,d,flush=True)
    out['mc_tt27_n16']={'runs':mc,
        'assert_delta_mV':stats([x['assert_delta_mV'] for x in mc]),
        'bo_dn_V':stats([x['bo_dn_V'] for x in mc])}
    res['por']=out; save()

# ---------------- BIAS ----------------
def bias_body(ks,pex=True,startup=False):
    b=[f'.include {SIM}/bias134_sim.spice',
       'Xbias vdd 0 pb_tail pb_fold pb_bias nb_cascn BIAS134',
       # replica output-current fixtures [E]: unit mirrors, drain at 1.65V
       'Vrep vrepl 0 1.65',
       'Xrep_tail vrepl pb_tail vdd vdd pfet_03v3 w=10u l=1u',
       'Xrep_fold vrepl pb_fold 0 0 nfet_03v3 w=10u l=6u',
       'Xrep_bias vrepl pb_bias vdd vdd pfet_03v3 w=10u l=2u']
    if pex:  # trunk caps [E] 0.93x M132
        b+=['Cpt pb_tail 0 0.14p','Cpf pb_fold 0 0.56p','Cpb pb_bias 0 0.19p',
            'Cnbpar nb_cascn 0 0.02p']
    if startup:
        b+=['Vdd vdd 0 PWL(0 0 10u 3.3 60u 3.3)',
            f'Ipb pb_tail 0 PWL(0 0 10u {9.0*ks}u 60u {9.0*ks}u)',
            f'Ipb2 pb_bias 0 PWL(0 0 10u {6.0*ks}u 60u {6.0*ks}u)',
            f'Inb vdd pb_fold PWL(0 0 10u {11.5*ks}u 60u {11.5*ks}u)']
    else:
        b+=['Vdd vdd 0 DC 3.3 AC 1',f'Ipb pb_tail 0 {9.0*ks}u',
            f'Ipb2 pb_bias 0 {6.0*ks}u',f'Inb vdd pb_fold {11.5*ks}u']
    return b
def bias_op(corner,temp,ks,tag,mismatch=0,seed=None,pex=True):
    rows,out,_=run(f'bias_{tag}',corner,temp,bias_body(ks,pex),
        'op\nprint v(pb_tail) v(pb_fold) v(pb_bias) v(nb_cascn) v(xbias.nxb) i(vdd)',
        None,mismatch,seed)
    d={}
    for k in ('pb_tail','pb_fold','pb_bias','nb_cascn'):
        m=re.search(rf'v\({k}\)\s*=\s*([-\d.e+]+)',out); d[k]=round(float(m.group(1)),4) if m else None
    m=re.search(r'v\(xbias\.nxb\)\s*=\s*([-\d.e+]+)',out); d['nxb']=round(float(m.group(1)),4) if m else None
    m=re.search(r'i\(vdd\)\s*=\s*([-\d.e+]+)',out); d['idd_uA']=round(-float(m.group(1))*1e6,2) if m else None
    if d['nb_cascn'] is not None and d['nxb'] is not None:
        d['i_srcnb_uA']=round((d['nb_cascn']-d['nxb'])/89999*1e6,3)
    return d
def bias_rep(corner,temp,ks,tag,mismatch=0,seed=None):
    # replica currents: sense sources in series with replica drains
    b=[f'.include {SIM}/bias134_sim.spice',
       'Xbias vdd 0 pb_tail pb_fold pb_bias nb_cascn BIAS134',
       'Vrep vrepl 0 1.65','Vst vrepl rt 0','Vsf vrepl rf 0','Vsb vrepl rb 0',
       'Xrep_tail rt pb_tail vdd vdd pfet_03v3 w=10u l=1u',
       'Xrep_fold rf pb_fold 0 0 nfet_03v3 w=10u l=6u',
       'Xrep_bias rb pb_bias vdd vdd pfet_03v3 w=10u l=2u',
       'Cpt pb_tail 0 0.14p','Cpf pb_fold 0 0.56p','Cpb pb_bias 0 0.19p',
       'Vdd vdd 0 DC 3.3',f'Ipb pb_tail 0 {9.0*ks}u',
       f'Ipb2 pb_bias 0 {6.0*ks}u',f'Inb vdd pb_fold {11.5*ks}u']
    rows,_,_=run(f'biasrep_{tag}',corner,temp,b,'dc Vdd 3.3 3.3 0.1',
                 'i(Vst) i(Vsf) i(Vsb)',mismatch,seed)
    return {'i_rep_tail_uA':round(abs(rows[0][1])*1e6,3),
            'i_rep_fold_uA':round(abs(rows[0][2])*1e6,3),
            'i_rep_bias_uA':round(abs(rows[0][3])*1e6,3)}
def do_bias():
    out={}
    out['anchor_tt27_k1_nopex']=bias_op('tt',27,1,'anchor_tt27_k1',pex=False)
    print('anchor',out['anchor_tt27_k1_nopex'],flush=True)
    for c,t in PVT:
        for ks in (1,2):
            tag=f'{c}{t}_k{ks}'
            d=bias_op(c,t,ks,tag); d.update(bias_rep(c,t,ks,tag))
            out[tag]=d; print(tag,d,flush=True)
    # startup tran
    for c,t,ks in [('tt',27,1),('ss',105,1),('ff',-40,1),('tt',27,2)]:
        rows,_,_=run(f'bias_start_{c}{t}_k{ks}',c,t,bias_body(ks,True,startup=True),
            'tran 0.1u 60u','v(nb_cascn) v(pb_bias) v(pb_tail)')
        fin=rows[-1][1]; t90=None; ov=max(r[1] for r in rows)
        for r in rows:
            if r[1]>=0.9*fin: t90=r[0]; break
        out[f'startup_{c}{t}_k{ks}']={'nb_final_V':round(fin,4),
            't90_us':round(t90*1e6,2) if t90 else None,'nb_peak_V':round(ov,4),
            'pb_bias_final_V':round(rows[-1][2],4)}
        print('startup',c,t,ks,out[f'startup_{c}{t}_k{ks}'],flush=True)
    # noise spot: .noise v(nb_cascn) Vdd, and v(pb_tail)
    for c,t,ks,node in [('tt',27,1,'nb_cascn'),('tt',27,2,'nb_cascn'),
                        ('ss',105,1,'nb_cascn'),('tt',27,1,'pb_tail')]:
        rows,outlog,_=run(f'bias_noise_{node}_{c}{t}_k{ks}',c,t,bias_body(ks,True),
            f'noise v({node}) Vdd dec 10 1 1meg\nsetplot noise1','onoise_spectrum')
        # wrdata rows: freq, onoise_spectrum(V/sqrtHz)
        spot={}
        for f in (10,100,1000,10000,100000):
            r=min(rows,key=lambda r:abs(math.log10(r[0]/f))) if rows else None
            spot[f'{f}Hz_nVrtHz']=round(r[1]*1e9,1) if r else None
        # integrate 1Hz-1MHz approx trapz on PSD
        integ=0.0
        for a,b in zip(rows,rows[1:]):
            integ+=0.5*(a[1]**2+b[1]**2)*(b[0]-a[0])
        spot['int_1Hz_1MHz_uVrms']=round(math.sqrt(integ)*1e6,2) if rows else None
        out[f'noise_{node}_{c}{t}_k{ks}']=spot; print('noise',node,c,t,ks,spot,flush=True)
    # MC n=16 tt27 k1 and k2
    for ks in (1,2):
        mc=[]
        for s in range(1,17):
            d=bias_op('tt',27,ks,f'mc{s}_k{ks}',mismatch=1,seed=2000+s)
            d.update(bias_rep('tt',27,ks,f'mc{s}_k{ks}',mismatch=1,seed=2000+s))
            mc.append(d); print('mc',ks,s,d,flush=True)
        out[f'mc_tt27_k{ks}_n16']={'runs':mc,**{k:stats([x.get(k) for x in mc])
            for k in ('pb_tail','pb_fold','pb_bias','nb_cascn','i_srcnb_uA',
                      'i_rep_tail_uA','i_rep_fold_uA','i_rep_bias_uA')}}
    res['bias']=out; save()

# ---------------- CLK ----------------
OUTS=['cmdA','cmdA_b','cmdB','cmdB_b','divA','divA_b','divB','divB_b','chbr','chbr_b']
PEX={'cmdA':86,'cmdA_b':67,'cmdB':67,'cmdB_b':67,'divA':58,'divA_b':58,
     'divB':67,'divB_b':77,'chbr':58,'chbr_b':67,'pb':115,'nb':115,
     'enb':144,'chbrpre':38,'chbrbpre':38}
for i in range(1,11):
    PEX[f'n{i}']=48; PEX[f'u{i}_x']=24; PEX[f'u{i}_xp']=19; PEX[f'u{i}_xn']=19
def clk_run(tag,corner,temp,iref=12.5,en=1,vdd=3.3,pex=True,mismatch=0,seed=None,tstop='1.7u'):
    b=[f'.include {SIM}/clk134_sim.spice',
       'Xclk m en vdd 0 v16 cmdA cmdA_b cmdB cmdB_b divA divA_b divB divB_b chbr chbr_b pb nb CLK134',
       f'Irefp pb 0 {iref}u', f'Irefn 0 nb {iref}u',
       f'Vdd vdd 0 DC {vdd}','V16 v16 0 DC 1.6',f'Ven en 0 DC {3.3*en}',
       'Vm m 0 PULSE(0 3.3 100n 0.5n 0.5n 1.220703u 2.441406u)']
    if pex:
        for net,cf in PEX.items():
            node=net if net in OUTS+['pb','nb'] else f'xclk.{net}'
            b.append(f'Cpex_{net} {node} 0 {cf}f')
    b+=[f'Cload_{o} {o} 0 50f' for o in OUTS]
    rows,_,dt=run(f'clk_{tag}',corner,temp,b,f'tran 0.1n {tstop} 0 0.5n',
        ' '.join(f'v({o})' for o in OUTS)+' i(Vdd)',mismatch,seed,timeout=900)
    return rows,dt
def clk_measure(rows):
    def cross(idx,thr,rising,tmin,tmax):
        for a,b in zip(rows,rows[1:]):
            if a[0]<tmin or a[0]>tmax: continue
            va,vb=a[1+idx],b[1+idx]
            if rising and va<thr<=vb or (not rising and va>thr>=vb):
                return a[0]+(b[0]-a[0])*(thr-va)/(vb-va)
        return None
    r={}
    for edge,rising,tmin,tmax in [('rise',True,50e-9,600e-9),('fall',False,1.2e-6,1.9e-6)]:
        tref=cross(0,1.65,rising,tmin,tmax)
        r[edge]={'cmdA_ns':round(tref*1e9,2) if tref else None}
        for o in OUTS[1:]:
            idx=OUTS.index(o); thr=0.8 if o.startswith('chbr') else 1.65
            cand=[t for t in (cross(idx,thr,rising,tmin,tmax),
                              cross(idx,thr,not rising,tmin,tmax)) if t is not None]
            t=min(cand,key=lambda t:abs(t-tref)) if cand and tref else None
            r[edge][o+'_rel_ns']=round((t-tref)*1e9,2) if t else None
    # non-overlap: both-high time divA/divA_b, cmdA/divA etc over 0.2-2.4us
    def both_high(o1,o2,thr=1.65):
        i1,i2=OUTS.index(o1),OUTS.index(o2); tot=0.0
        for a,b in zip(rows,rows[1:]):
            if 0.2e-6<a[0]<1.65e-6 and a[1+i1]>thr and a[1+i2]>thr:
                tot+=b[0]-a[0]
        return round(tot*1e9,2)
    r['both_high_ns']={'divA_divAb':both_high('divA','divA_b'),
        'divB_divBb':both_high('divB','divB_b'),
        'cmdA_cmdB':both_high('cmdA','cmdB'),
        'chbr_chbrb_0p8':both_high('chbr','chbr_b',0.8)}
    seg=[x for x in rows if 0.5e-6<x[0]<1.65e-6]
    tw=sum(0.5*(-a[-1]-b[-1])*(b[0]-a[0]) for a,b in zip(seg,seg[1:]))
    r['Idd_avg_uA']=round(tw/(seg[-1][0]-seg[0][0])*1e6,1) if len(seg)>1 else None
    r['final']={o:round(rows[-1][1+OUTS.index(o)],3) for o in OUTS}
    return r
def do_clk():
    out={}
    rows,dt=clk_run('anchor_tt27','tt',27,pex=False)
    out['anchor_tt27_nopex']=clk_measure(rows); print('anchor',dt,out['anchor_tt27_nopex'],flush=True)
    for c,t in PVT:
        tag=f'{c}{t}_i12p5'; rows,dt=clk_run(tag,c,t)
        out[tag]=clk_measure(rows); print(tag,dt,out[tag]['rise'],out[tag]['Idd_avg_uA'],flush=True)
    for tag,c,t,iref in [('tt27_i15','tt',27,15),('tt27_i18','tt',27,18),
                         ('ss105_i18','ss',105,18),('ffm40_i18','ff',-40,18),
                         ('ss105_i15','ss',105,15)]:
        rows,dt=clk_run(tag,c,t,iref=iref); out[tag]=clk_measure(rows)
        print(tag,dt,out[tag]['rise'],out[tag]['Idd_avg_uA'],flush=True)
    for tag,c,t in [('tt27_en0','tt',27),('ss105_en0','ss',105)]:
        rows,dt=clk_run(tag,c,t,en=0); out[tag]=clk_measure(rows)
        print(tag,out[tag]['final'],out[tag]['Idd_avg_uA'],flush=True)
    # supply + iref sensitivity (jitter proxy [E])
    for tag,vdd,iref in [('tt27_v3p0',3.0,12.5),('tt27_v3p6',3.6,12.5),
                         ('tt27_i11p25',3.3,11.25),('tt27_i13p75',3.3,13.75)]:
        rows,dt=clk_run(tag,'tt',27,iref=iref,vdd=vdd); out[tag]=clk_measure(rows)
        print(tag,out[tag]['rise'],flush=True)
    res['clk']=out; save()
def do_clk_mc():
    mc=[]
    for s in range(1,17):
        rows,dt=clk_run(f'mc{s}','tt',27,mismatch=1,seed=3000+s,tstop='0.7u')
        # rise-edge only measure
        def cross(idx,thr,rising):
            for a,b in zip(rows,rows[1:]):
                va,vb=a[1+idx],b[1+idx]
                if rising and va<thr<=vb or (not rising and va>thr>=vb):
                    return a[0]+(b[0]-a[0])*(thr-va)/(vb-va)
            return None
        tref=cross(0,1.65,True); d={}
        for o in ('divA','cmdB','chbr','divB'):
            idx=OUTS.index(o); thr=0.8 if o=='chbr' else 1.65
            cand=[t for t in (cross(idx,thr,True),cross(idx,thr,False)) if t]
            t=min(cand,key=lambda t:abs(t-tref)) if cand else None
            d[o+'_rel_ns']=round((t-tref)*1e9,2) if t else None
        mc.append(d); print('clkmc',s,dt,d,flush=True)
    res['clk_mc_tt27_n16']={'runs':mc,**{k:stats([x[k] for x in mc])
        for k in ('divA_rel_ns','cmdB_rel_ns','chbr_rel_ns','divB_rel_ns')}}
    save()

if __name__=='__main__':
    {'por':do_por,'bias':do_bias,'clk':do_clk,'clk_mc':do_clk_mc}[sys.argv[1]]()
    print('DONE',sys.argv[1])
