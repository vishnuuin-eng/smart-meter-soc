#!/usr/bin/env python3
"""Mission169 support sims (no layout): verify CLK nb/pb disconnect mirror
generator iref18 electrically. Rail A AFE 3.3V frozen (M168).
Stages: clk | mc_mirror | pga | mc_pga   (results_<stage>.json)
CLK134 extracted from mission168 analog168_augmented.spice, converted
M->X (mismatch-visible), MIM caps ideal fF; lumped routing caps + 50f
loads as Mission139 clk method [E]. PGA decks: mission150 pvt/mc decks
transformed to mission167 globB exactly, +/- mirror clockgen bias load.
"""
import concurrent.futures as cf, json, math, pathlib, re, statistics, subprocess, sys, time
import numpy as np
H = pathlib.Path(__file__).resolve().parent
REC = H.parents[1]
NG = str(pathlib.Path.home()/'workspace/tools/ngspice42/usr/bin/ngspice')
PDK = '/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice'
LIB = {'tt':'typical','ss':'ss','ff':'ff'}; RES = {'tt':'res_typical','ss':'res_ss','ff':'res_ff'}
(H/'decks').mkdir(exist_ok=True); (H/'logs').mkdir(exist_ok=True); (H/'sim').mkdir(exist_ok=True)

def clk134_sim():
    src = (REC/'mission168_rail_a/analog168_augmented.spice').read_text().splitlines()
    i = next(k for k,l in enumerate(src) if l.startswith('.subckt CLK134'))
    j = next(k for k,l in enumerate(src) if l.startswith('.ends CLK134'))
    out = []
    for ln in src[i:j+1]:
        m = re.match(r'C(\S+) (\S+) (\S+) cap_mim_2f0fF W=([\d.]+)u L=([\d.]+)u', ln)
        if m:
            out.append(f"C{m.group(1)} {m.group(2)} {m.group(3)} {float(m.group(4))*float(m.group(5))*2:g}f"); continue
        if ln.startswith('M'):
            p = ln.split(); p[0] = 'X'+p[0][1:].replace('.','p'); mm = 1
            for k,pt in enumerate(p):
                if pt.startswith('w='):
                    W = float(pt[2:-1])
                    if W > 10: mm = math.ceil(W/10); p[k] = f'w={W/mm:g}u'
            out.append(' '.join(p)+f' m={mm} par={mm}'); continue
        out.append(ln)
    p = H/'sim/clk134_sim169.spice'; p.write_text('\n'.join(out)+'\n'); return p

CLK = clk134_sim()
OUTS = ['cmdA','cmdA_b','cmdB','cmdB_b','divA','divA_b','divB','divB_b','chbr','chbr_b']
PEX = {'cmdA':86,'cmdA_b':67,'cmdB':67,'cmdB_b':67,'divA':58,'divA_b':58,
       'divB':67,'divB_b':77,'chbr':58,'chbr_b':67,'clknb':115,'clkpb':115,
       'enb':144,'chbrpre':38,'chbrbpre':38}
for i in range(1,11): PEX[f'n{i}']=48; PEX[f'u{i}_x']=24; PEX[f'u{i}_xp']=19; PEX[f'u{i}_xn']=19

PB7 = "".join(f"Xd{k} pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1\n" for k in range(7)) + "Ipb pb_bias 0 42u\n"
MIRROR_CLK = PB7 + (
 "Vsnb vdd mn_src 0\nXmnb clknb pb_bias mn_src mn_src pfet_03v3 w=30u l=2u m=1 par=1\n"
 "Xdfold pb_fold pb_fold 0 0 nfet_03v3 w=20u l=6u m=1 par=1\nInbf vdd pb_fold 11.5u\n"
 "Xmpb clkpb pb_fold mp_src 0 nfet_03v3 w=31.3u l=6u m=1 par=1\nVspb mp_src 0 0\n")
GLOB_CLK = PB7 + (
 "Vspb pb_bias clkpb 0\n"
 + "".join(f"Xsrcnb{k} nb_cascn pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1\n"
           f"Xdnb{k} nxb{k} nxb{k} 0 0 nfet_03v3 w=10u l=8u m=1 par=1\n"
           f"XRnb{k} nb_cascn nxb{k} 0 ppolyf_u r_length={r}u r_width=1.0u mis_r=0\n"
           for k,r in enumerate([244,244,244,257.14]))
 + "Cnbtot nb_cascn 0 11p\nVsnb nb_cascn clknb 0\n")
IDEAL_CLK = "Irefn 0 clknb 18u\nIrefp clkpb 0 18u\nVsnb vsnb_p vsnb_n 0\nRsnb vsnb_n 0 1k\nVspb vspb_p vspb_n 0\nRspb vspb_n 0 1k\n"

def run_deck(name, text, timeout=1200):
    (H/'decks'/f'{name}.spice').write_text(text)
    t0 = time.time()
    try:
        r = subprocess.run([NG,'-b',str(H/'decks'/f'{name}.spice')], capture_output=True, text=True, timeout=timeout)
        out, rc = r.stdout+r.stderr, r.returncode
    except subprocess.TimeoutExpired:
        out, rc = 'TIMEOUT', -9
    (H/'logs'/f'{name}.log').write_text(out)
    return out, rc, round(time.time()-t0,1)

def header(name, corn, temp, mismatch=0, seed=None):
    return (f"{name}\n.include {PDK}/design.ngspice\n.param fnoicor=0\n"
      f".param sw_stat_mismatch={mismatch}\n.param sw_stat_global=0\n"
      f".lib {PDK}/sm141064.ngspice {LIB[corn]}\n.lib {PDK}/sm141064.ngspice {RES[corn]}\n"
      f".options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6"
      + (f" seed={seed}" if seed is not None else "") + "\n")

# ---------------- CLK tran ----------------
def clk_job(job):
    var, corn, temp = job
    name = f'clk169_{var}_{corn}{temp}'
    bias = {'ideal18':IDEAL_CLK,'mirror':MIRROR_CLK,'glob':GLOB_CLK}[var]
    b = [f'.include {CLK}',
      'Xclk en m cmdA_b clknb vdd cmdA clkpb divA_b divA cmdB cmdB_b chbr v16 divB divB_b chbr_b 0 CLK134',
      'Vdd vdd 0 DC 3.3','V16 v16 0 DC 1.6','Ven en 0 DC 3.3',
      'Vm m 0 PULSE(0 3.3 100n 0.5n 0.5n 1.220703u 2.441406u)', bias]
    for net,cf_ in PEX.items():
        node = net if net in OUTS+['clknb','clkpb'] else f'xclk.{net}'
        b.append(f'Cpex_{net} {node} 0 {cf_}f')
    b += [f'Cload_{o} {o} 0 50f' for o in OUTS]
    wr = ' '.join(f'v({o})' for o in OUTS) + ' v(clknb) v(clkpb) i(Vdd) i(Vsnb) i(Vspb)'
    if var != 'ideal18': wr += ' v(pb_bias)'
    if var == 'mirror': wr += ' v(pb_fold)'
    if var == 'glob': wr += ' v(nb_cascn)'
    text = header(name,corn,temp) + '\n'.join(b) + \
      f"\n.control\ntran 0.1n 1.7u 0 0.5n\nset filetype=ascii\nwrdata {H}/sim/{name}.csv {wr}\n.endc\n.end\n"
    out, rc, dt = run_deck(name, text, timeout=600)
    p = H/'sim'/f'{name}.csv'
    if not p.exists():
        print(name,'FAIL no_csv',rc,dt,flush=True); return dict(name=name,var=var,corner=corn,temp=temp,rc=rc,dt=dt,fail='no_csv')
    rows = []
    for ln in p.read_text().splitlines():
        v = [float(x) for x in ln.split()]
        if len(v) >= 2: rows.append([v[0]]+[v[1+2*k] for k in range(len(v)//2)])
    p.unlink()
    cols = wr.split(); idx = {c:i+1 for i,c in enumerate(cols)}
    def cross(col,thr,rising,tmin,tmax):
        i = idx[col]
        for a,b_ in zip(rows,rows[1:]):
            if a[0]<tmin or a[0]>tmax: continue
            va,vb = a[i],b_[i]
            if rising and va<thr<=vb or (not rising and va>thr>=vb):
                return a[0]+(b_[0]-a[0])*(thr-va)/(vb-va)
        return None
    rec = dict(name=name,var=var,corner=corn,temp=temp,rc=rc,dt=dt)
    for edge,rising,tmin,tmax in [('rise',True,50e-9,600e-9),('fall',False,1.2e-6,1.9e-6)]:
        tref = cross('v(cmdA)',1.65,rising,tmin,tmax); d = {}
        for o in OUTS[1:]:
            thr = 0.8 if o.startswith('chbr') else 1.65
            cand = [t for t in (cross(f'v({o})',thr,rising,tmin,tmax),
                                cross(f'v({o})',thr,not rising,tmin,tmax)) if t is not None]
            t = min(cand,key=lambda t:abs(t-tref)) if cand and tref else None
            d[o] = round((t-tref)*1e9,2) if t else None
        rec[edge+'_rel_ns'] = d
    def both_high(o1,o2,thr=1.65):
        i1,i2 = idx[f'v({o1})'],idx[f'v({o2})']; tot=0.0
        for a,b_ in zip(rows,rows[1:]):
            if 0.2e-6<a[0]<1.65e-6 and a[i1]>thr and a[i2]>thr: tot += b_[0]-a[0]
        return round(tot*1e9,2)
    rec['both_high_ns'] = {'divA_divAb':both_high('divA','divA_b'),'divB_divBb':both_high('divB','divB_b'),
                           'cmdA_cmdB':both_high('cmdA','cmdB'),'chbr_chbrb_0p8':both_high('chbr','chbr_b',0.8)}
    seg = [r for r in rows if 0.5e-6<r[0]<1.65e-6]
    pre = [r for r in rows if 40e-9<r[0]<95e-9]
    def twmean(rs,col,scale=1.0):
        i = idx[col]
        num = sum(0.5*(a[i]+b_[i])*(b_[0]-a[0]) for a,b_ in zip(rs,rs[1:]))
        return round(num/(rs[-1][0]-rs[0][0])*scale,4)
    rec['Idd_avg_uA'] = twmean(seg,'i(Vdd)',-1e6)
    # sense signs: mirror Vsnb vdd->mn_src current into pfet source = +I into nb diode branch supply;
    # glob Vsnb nb_cascn->clknb + = into CLK nb diode. Vspb: mirror mp_src->0 + = sunk from clkpb;
    # glob pb_bias->clkpb + = into CLK pb diode. Report raw signed means, interpret in report.
    rec['i_vsnb_pre_uA'] = twmean(pre,'i(Vsnb)',1e6); rec['i_vsnb_win_uA'] = twmean(seg,'i(Vsnb)',1e6)
    rec['i_vspb_pre_uA'] = twmean(pre,'i(Vspb)',1e6); rec['i_vspb_win_uA'] = twmean(seg,'i(Vspb)',1e6)
    for col in ['v(clknb)','v(clkpb)'] + (['v(pb_bias)'] if var!='ideal18' else []) + \
               (['v(pb_fold)'] if var=='mirror' else []) + (['v(nb_cascn)'] if var=='glob' else []):
        key = col[2:-1]
        rec[f'{key}_pre_V'] = twmean(pre,col); rec[f'{key}_mean_V'] = twmean(seg,col)
        rec[f'{key}_pp_mV'] = round((max(r[idx[col]] for r in seg)-min(r[idx[col]] for r in seg))*1000,2)
    for o in ('chbr','chbr_b','divB'):
        vals = [r[idx[f'v({o})']] for r in seg]
        rec[o+'_swing_V'] = [round(min(vals),3), round(max(vals),3)]
    print(name, rec['rise_rel_ns'], 'bh', rec['both_high_ns'], 'Idd', rec['Idd_avg_uA'],
          'Isnb_pre', rec['i_vsnb_pre_uA'], 'Ispb_pre', rec['i_vspb_pre_uA'],
          'Vnb', rec['clknb_pre_V'], 'Vpb', rec['clkpb_pre_V'], dt, flush=True)
    return rec

def do_clk():
    jobs = [(v,c,t) for v in ('ideal18','mirror','glob') for c,t in [('tt',27),('ss',105),('ff',-40)]]
    with cf.ThreadPoolExecutor(3) as ex: out = list(ex.map(clk_job,jobs))
    (H/'results_clk.json').write_text(json.dumps(out,indent=1)); print('saved results_clk.json')

# ---------------- mirror DC MC ----------------
def mc_mirror_job(job):
    corn,temp,seed = job
    name = f'mcmir169_{corn}{temp}_s{seed}'
    body = ("Vdd vdd 0 3.3\n" + PB7 +
      "Vsnb vdd mn1 0\nXmnb nb pb_bias mn1 mn1 pfet_03v3 w=30u l=2u m=1 par=1\n"
      "Xbn nb nb 0 0 nfet_03v3 w=0.92u l=1u m=1 par=1\n"
      "Xdfold pb_fold pb_fold 0 0 nfet_03v3 w=20u l=6u m=1 par=1\nInbf vdd pb_fold 11.5u\n"
      "Xbp vdd pb pb vdd pfet_03v3 w=2.2u l=1u m=1 par=1\n"
      "Xmpb pb pb_fold mp1 0 nfet_03v3 w=31.3u l=6u m=1 par=1\nVspb mp1 0 0\n")
    text = header(name,corn,temp,mismatch=1,seed=seed) + body + \
      ".control\nop\necho OPRES\nprint v(nb) v(pb) v(pb_bias) v(pb_fold) i(vsnb) i(vspb)\n.endc\n.end\n"
    out,rc,dt = run_deck(name,text,timeout=300)
    vals = {}
    for ln in out.splitlines():
        m = re.match(r'\s*([a-z0-9_()]+)\s*=\s*([-\d.e+]+)', ln, re.I)
        if m: vals[m.group(1).lower()] = float(m.group(2))
    rec = dict(name=name,corner=corn,temp=temp,seed=seed,rc=rc,
               i_nb_uA=round(vals.get('i(vsnb)',float('nan'))*1e6,3),
               i_pb_uA=round(vals.get('i(vspb)',float('nan'))*1e6,3),
               v_nb=vals.get('v(nb)'), v_pb=vals.get('v(pb)'),
               v_pb_bias=vals.get('v(pb_bias)'), v_pb_fold=vals.get('v(pb_fold)'))
    print(name, rec['i_nb_uA'], rec['i_pb_uA'], flush=True); return rec

def stats(vals):
    v=[x for x in vals if x is not None and not math.isnan(x)]
    return dict(n=len(v),mean=round(statistics.mean(v),4),sd=round(statistics.pstdev(v),4),
                min=round(min(v),4),max=round(max(v),4)) if v else None

def do_mc_mirror():
    jobs = [('ss',105,16900+s) for s in range(1,33)] + [('tt',27,16900+s) for s in range(1,17)]
    with cf.ThreadPoolExecutor(4) as ex: out = list(ex.map(mc_mirror_job,jobs))
    summ = {}
    for corn,temp in [('ss',105),('tt',27)]:
        sel=[r for r in out if r['corner']==corn]
        summ[f'{corn}{temp}'] = {k:stats([r[k] for r in sel]) for k in ('i_nb_uA','i_pb_uA','v_nb','v_pb','v_pb_bias','v_pb_fold')}
    (H/'results_mc_mirror.json').write_text(json.dumps(dict(runs=out,summary=summ),indent=1))
    print(json.dumps(summ,indent=1))

# ---------------- PGA tran (167 globB transform) ----------------
GLOBAL = """
* --- mission167 global NB_CASCN generators (2 extra PGA + BIAS) ---
Xsrcnb2 nb_cascn pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xdnb2 nxb2 nxb2 0 0 nfet_03v3 w=10u l=8u m=1 par=1
XRnb2 nb_cascn nxb2 0 ppolyf_u r_length=244u r_width=1.0u mis_r=0
Xsrcnb3 nb_cascn pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xdnb3 nxb3 nxb3 0 0 nfet_03v3 w=10u l=8u m=1 par=1
XRnb3 nb_cascn nxb3 0 ppolyf_u r_length=244u r_width=1.0u mis_r=0
Xsrcnbb nb_cascn pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xdnbb nxbb nxbb 0 0 nfet_03v3 w=10u l=8u m=1 par=1
XRnbb nb_cascn nxbb 0 ppolyf_u r_length=257.14u r_width=1.0u mis_r=0
Cnbextra nb_cascn 0 9p
Xd1 pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xd2 pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xd3 pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xd4 pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xd5 pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xd6 pb_bias pb_bias vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
"""
MIRROR_LOAD = """
* --- mission169 mirror clockgen bias load (gate-only on globals) ---
Vsmnb vdd mn_src 0
Xmirnb clk_nb pb_bias mn_src mn_src pfet_03v3 w=30u l=2u m=1 par=1
Xclkbn clk_nb clk_nb 0 0 nfet_03v3 w=0.92u l=1u m=1 par=1
Xmirpb clk_pb pb_fold mp_src 0 nfet_03v3 w=31.3u l=6u m=1 par=1
Vsmpb mp_src 0 0
Xclkbp vdd clk_pb clk_pb vdd pfet_03v3 w=2.2u l=1u m=1 par=1
"""
TCHOP = 2.44140625e-6
def pga_make(name, src, mirror):
    t = src.read_text(); t = t.replace(t.splitlines()[0], name, 1)
    t,n = re.subn(r'Rnb nb_cascn nxb 90k','XRnb nb_cascn nxb 0 ppolyf_u r_length=244u r_width=1.0u mis_r=0',t); assert n==1
    t,n = re.subn(r'Ipb2 pb_bias 0 6\.0u','Ipb2 pb_bias 0 42.0u',t); assert n==1
    add = GLOBAL + (MIRROR_LOAD if mirror else '')
    t = t.replace('Ipb pb_tail 0 18.0u', add+'Ipb pb_tail 0 18.0u',1)
    t = re.sub(r'(write \S+raw)', rf'write {H}/sim/{name}.raw', t)
    extra = 'v(nb_cascn) v(bnb_cascn) v(pb_bias) v(pb_fold)' + \
            (' v(clk_nb) v(clk_pb) i(vsmnb) i(vsmpb)' if mirror else '')
    t = t.replace('v(vdd)\n', f'v(vdd) {extra}\n',1)
    return t

def pga_job(job):
    name, srcname, mirror = job
    src = REC/'mission150_caps/pga/decks'/srcname
    out,rc,dt = run_deck(name, pga_make(name,src,mirror), timeout=1500)
    p = H/'sim'/f'{name}.raw'
    if not p.exists():
        print(name,'FAIL no_raw',rc,dt,flush=True); return dict(name=name,rc=rc,dt=dt,fail='no_raw')
    txt = p.read_text(errors='ignore'); head,_,body = txt.partition('Values:')
    vs = [ln.split()[1] for ln in head.splitlines() if len(ln.split())>=3 and ln.split()[0].isdigit()]
    a = np.fromstring(body,sep=' ')
    if len(a) % (len(vs)+1):
        print(name,'FAIL raw_shape',flush=True); return dict(name=name,rc=rc,dt=dt,fail='raw_shape')
    a = a.reshape(-1,len(vs)+1)[:,1:]; d = {v:a[:,j] for j,v in enumerate(vs)}; p.unlink()
    tt,outv = d['time'],d['v(out)']; v=[];rip=[];idd=[]
    for a_,b_ in [(4,6),(10,12),(16,18)]:
        sel=(tt>=a_*TCHOP)&(tt<b_*TCHOP)
        v.append(float(outv[sel].mean())); rip.append(float((outv[sel].max()-outv[sel].min())*1000))
        idd.append(float(-d['i(vdd)'][sel].mean()*1000))
    vm,v0,vp=v; gp,gm,g=abs(vp-v0)/.02,abs(v0-vm)/.02,abs(vp-vm)/.04
    sel=(tt>=10*TCHOP)&(tt<18*TCHOP)
    rec=dict(name=name,src=srcname,mirror=mirror,rc=rc,dt=dt,
        gain_err_pct=round((g/8-1)*100,3), asym_pct=round(abs(gp-gm)/g*100,3),
        offset_uV_inref=round((v0-1.45)*1e6/8,2), ripple_mVpp=[round(x,2) for x in rip],
        idd_mA=[round(x,4) for x in idd], vout_m20_0_p20=[round(x,6) for x in v],
        vnb_mean_V=round(float(d['v(nb_cascn)'][sel].mean()),4),
        vnb_pp_mV=round(float((d['v(nb_cascn)'][sel].max()-d['v(nb_cascn)'][sel].min())*1000),3),
        vpb_bias_V=round(float(d['v(pb_bias)'][sel].mean()),4),
        vpb_fold_V=round(float(d['v(pb_fold)'][sel].mean()),4))
    if mirror:
        rec['clk_i_nb_uA']=round(float(d['i(vsmnb)'][sel].mean()*1e6),3)
        rec['clk_i_pb_uA']=round(float(d['i(vsmpb)'][sel].mean()*1e6),3)
        rec['vclk_nb_V']=round(float(d['v(clk_nb)'][sel].mean()),4)
        rec['vclk_pb_V']=round(float(d['v(clk_pb)'][sel].mean()),4)
    print(name,rec['gain_err_pct'],rec['asym_pct'],rec['ripple_mVpp'],'Vnb',rec['vnb_mean_V'],
          'Vpbias',rec['vpb_bias_V'],'Vpbfold',rec['vpb_fold_V'],
          rec.get('clk_i_nb_uA'),rec.get('clk_i_pb_uA'),dt,flush=True)
    return rec

def do_pga():
    jobs=[('pga169_globB_tt27','pvt150_c20n2_tt27.spice',False),
          ('pga169_globBmir_tt27','pvt150_c20n2_tt27.spice',True),
          ('pga169_globBmir_ss105','pvt150_c20n2_ss105.spice',True)]
    with cf.ThreadPoolExecutor(3) as ex: out=list(ex.map(pga_job,jobs))
    (H/'results_pga.json').write_text(json.dumps(out,indent=1)); print('saved results_pga.json')

def do_mc_pga():
    # ss105 mismatch seeds 15001-16, deck Vdd=3.0 kept for seed-paired
    # comparison vs mission150 mc2 anchors (labelled limit vs 3.3V nominal)
    jobs=[(f'mcpga169_globBmir_s{s}',f'mc150_c20n2_s{s}.spice',True) for s in range(15001,15017)]
    with cf.ThreadPoolExecutor(4) as ex: out=list(ex.map(pga_job,jobs))
    ok=[r for r in out if 'gain_err_pct' in r]
    summ={k:stats([r[k] for r in ok]) for k in ('gain_err_pct','asym_pct','offset_uV_inref','clk_i_nb_uA','clk_i_pb_uA','vnb_mean_V')}
    (H/'results_mc_pga.json').write_text(json.dumps(dict(runs=out,summary=summ),indent=1))
    print(json.dumps(summ,indent=1))

if __name__=='__main__':
    {'clk':do_clk,'mc_mirror':do_mc_mirror,'pga':do_pga,'mc_pga':do_mc_pga}[sys.argv[1]]()
    print('DONE',sys.argv[1])
