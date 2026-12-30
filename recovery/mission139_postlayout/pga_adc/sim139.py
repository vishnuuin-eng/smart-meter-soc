#!/usr/bin/env python3
"""Mission139 PGA+ADC post-layout PVT/MC/noise. Magic lumped per-labelled-net
caps to vss [E] from Mission134 GDS (magic_pex/*_magic_pex.spice), added to
prior schematic decks (111 PGA w1.5/i18, 086 Int1, 094-style Int2, 128 COMP
as-laid augmented). NOTE: cap parser handles pF+fF; Mission124/128 regex
missed pF-unit caps (e.g. PGA NT-VSS 0.72p) - 139 caps more complete.
Stages: pga_anchor pga_pvt pga_mc pga_noise int1 int2 comp comp_mc"""
import collections, concurrent.futures as cf, json, math, pathlib, re, subprocess, sys, time
import numpy as np
M = pathlib.Path(__file__).parent; R = M.parents[1]
NG = str(pathlib.Path.home()/'workspace/tools/ngspice42/usr/bin/ngspice')
PDK = '/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice'
(M/'sim').mkdir(exist_ok=True); (M/'decks').mkdir(exist_ok=True)

def caps_of(fname):
    caps = collections.defaultdict(float); n = 0; tot = 0.0
    for ln in open(M/'magic_pex'/fname):
        m = re.match(r'C\d+ (\S+) (\S+) ([\d.]+)([fp])', ln)
        if not m: continue
        a, b, v = m.group(1), m.group(2), float(m.group(3))*(1000 if m.group(4)=='p' else 1)
        n += 1; tot += v
        for x in (a, b):
            if not x.startswith(('a_', 'w_')): caps[x] += v
    return caps, n, tot

def pex_lines(fname, MAP):
    caps, n, tot = caps_of(fname)
    lines = [f'Cpex139_{k} {MAP[k]} 0 {caps[k]:.2f}f' for k in sorted(MAP) if k in caps]
    return lines, dict(n_caps=n, total_cap_fF=round(tot,1),
                       per_net_fF={k: round(v,1) for k,v in sorted(caps.items())})

PGA_MAP = {'INN':'inn','OUT':'out','MID':'mid','VIN':'vin','INP':'inp',
 'G1':'xpga.g1','G2':'xpga.g2','ND1A':'xpga.nd1a','ND2A':'xpga.nd2a',
 'ND1C':'nd1c','ND2C':'nd2c','NA':'xpga.na','NT':'xpga.nt',
 'BG1':'xbuf.g1','BG2':'xbuf.g2','BND1A':'xbuf.nd1a','BND2A':'xbuf.nd2a',
 'BND1C':'bnd1c','BND2C':'bnd2c','BNA':'xbuf.na','BNT':'xbuf.nt',
 'NB_CASCN':'nb_cascn','BNB_CASCN':'bnb_cascn','NXB':'nxb','BNXB':'bnxb',
 'PB_TAIL':'pb_tail','PB_FOLD':'pb_fold','PB_BIAS':'pb_bias',
 'BPB_TAIL':'bpb_tail','BPB_FOLD':'bpb_fold','BPB_BIAS':'bpb_bias'}
INT1_MAP = {'INN':'n1','NS':'ns','NBS':'nb','NDC':'ndc','NBD':'nbd','OUT':'out',
 'NT':'xota.nt','ND1':'xota.nd1','ND2':'xota.nd2','NA':'xota.na',
 'NB_CASCN':'nb_cascn','PB_TAIL':'pb_tail','PB_FOLD':'pb_fold'}
INT2_MAP = {'NS2':'ns2','NCD':'ncd','NB2':'nb2','N2':'n2','OUT':'out',
 'ND1':'xota.nd1','ND2':'xota.nd2','NA':'xota.na','NB':'xota.nb',
 'NO':'xota.no','NT':'xota.nt','NB_CASCN':'nb_cascn',
 'PB_TAIL':'pb_tail','PB_FOLD':'pb_fold'}
COMP_MAP = {'INP':'inp','INN':'inn','CP':'xdut.cp','CN':'xdut.cn','VO':'xdut.vo',
 'VGAUX':'xdut.vgaux','ND1':'xdut.nd1','NCT1':'xdut.nct1','NCT2':'xdut.nct2',
 'VREFCM':'vrefcm','PB':'xdut.pb','PB_T1':'pb_t1','PB_T2':'pb_t2',
 'OUTP':'outp','OUTB':'outb','CLK1N':'clk1n','CLK2':'clk2',
 'NT2':'xdut.nt2','NB':'nb'}
PEX = {}
for tag, f, mp in [('pga','pga134_magic_pex.spice',PGA_MAP),
                   ('int1','int1_134_magic_pex.spice',INT1_MAP),
                   ('int2','int2_134_magic_pex.spice',INT2_MAP),
                   ('comp','comp134_magic_pex.spice',COMP_MAP)]:
    PEX[tag] = pex_lines(f, mp)

def run_deck(name, text, timeout=600):
    (M/'decks'/f'{name}.spice').write_text(text)
    t0 = time.time()
    try:
        r = subprocess.run([NG,'-b',str(M/'decks'/f'{name}.spice')],
                           capture_output=True, text=True, timeout=timeout)
        out, rc = r.stdout+r.stderr, r.returncode
    except subprocess.TimeoutExpired as e:
        out, rc = (e.stdout or b'').decode(errors='ignore')+'TIMEOUT', -9
    (M/'sim'/f'{name}.log').write_text(out)
    return rc, out, round(time.time()-t0,1)

def parse_raw(name):
    p = M/'sim'/f'{name}.raw'
    if not p.exists(): return None
    txt = p.read_text(errors='ignore'); head, _, body = txt.partition('Values:')
    vars_ = [ln.split()[1] for ln in head.splitlines()
             if len(ln.split())>=3 and ln.split()[0].isdigit()]
    a = np.fromstring(body, sep=' ')
    if len(a) % (len(vars_)+1): return None
    a = a.reshape(-1, len(vars_)+1)[:,1:]
    return {v: a[:,j] for j,v in enumerate(vars_)}

def par(jobs, fn, workers=3):
    with cf.ThreadPoolExecutor(workers) as ex:
        return list(ex.map(fn, jobs))

# ---------------- PGA tran ----------------
PGA_SRC = (R/'mission111_curv_trim_fold/decks/fold111_w1p5i18p0_ss105_dcp20.spice').read_text()
LIB = {'tt':'typical','ss':'ss','ff':'ff'}
def pga_deck(name, corn, temp, vdd, vin, pex=True, seed=None):
    t = PGA_SRC
    t = t.replace(t.splitlines()[0], name, 1)
    t = t.replace('sm141064.ngspice ss', f'sm141064.ngspice {LIB[corn]}')
    t = t.replace('sm141064.ngspice res_ss', f'sm141064.ngspice res_{LIB[corn]}')
    opt = f'.options temp={temp}' + (f' seed={seed}' if seed else '')
    t = t.replace('.options temp=105', opt)
    if seed: t = t.replace(opt, '.param sw_stat_mismatch=1\n.param sw_stat_global=0\n'+opt)
    t = t.replace('Vdd vdd 0 3.0', f'Vdd vdd 0 {vdd}')
    t = t.replace('Vm m 0 PULSE(3.0 0', f'Vm m 0 PULSE({vdd} 0')
    t = t.replace('Ven en 0 3.0', f'Ven en 0 {vdd}')
    t = re.sub(r'Vin vin 0 [\d.]+', f'Vin vin 0 {vin}', t)
    t = re.sub(r'write \S+raw', f'write {M}/sim/{name}.raw', t)
    if pex: t = t.replace('.ic ', '\n'.join(PEX['pga'][0])+'\n.ic ', 1)
    return t

def pga_one(job):
    name, corn, temp, vdd, vin, pex, seed = job
    d = parse_raw(name)
    if d is not None and d['time'].max() > 14e-6:
        rc, dt = 0, 0.0  # cached raw from prior run of same deck
    else:
        rc, _, dt = run_deck(name, pga_deck(name, corn, temp, vdd, vin, pex, seed))
        d = parse_raw(name)
    if d is None: return dict(name=name, rc=rc, fail='no_raw', dt=dt)
    t, out, idd = d['time'], d['v(out)'], d['i(vdd)']
    sel = t > 9.76562e-6
    rec = dict(name=name, rc=rc, dt=dt, vout=float(out[sel].mean()),
               ripple_mVpp=float((out[sel].max()-out[sel].min())*1000),
               idd_mA=float(-idd[sel].mean()*1000))
    print(name, round(rec['vout'],6), round(rec['ripple_mVpp'],2), round(rec['idd_mA'],4), dt, flush=True)
    return rec

def gain_rec(vp, v0, vm):
    gp, gm = abs(vp-v0)/0.020, abs(v0-vm)/0.020; g = abs(vp-vm)/0.040
    return dict(gain=round(g,5), gain_err_pct=round((g/8-1)*100,3),
                asym_pct=round(abs(gp-gm)/g*100,3),
                offset_uV_inref=round((v0-1.45)*1e6/8,2))

def pga_triplet(tag, corn, temp, vdd, pex=True, seed=None):
    jobs = [(f'{tag}_dcp20',corn,temp,vdd,1.47,pex,seed),
            (f'{tag}_dc0',corn,temp,vdd,1.45,pex,seed),
            (f'{tag}_dcm20',corn,temp,vdd,1.43,pex,seed)]
    r = par(jobs, pga_one)
    if any('vout' not in x for x in r): return dict(tag=tag, runs=r, fail=True)
    g = gain_rec(r[0]['vout'], r[1]['vout'], r[2]['vout'])
    return dict(tag=tag, corner=corn, temp=temp, vdd=vdd, pex=pex, seed=seed,
                **g, ripple_mVpp=[round(x['ripple_mVpp'],2) for x in r],
                idd_mA=[round(x['idd_mA'],4) for x in r],
                vout=[round(x['vout'],6) for x in r])

def stage_pga_anchor():
    res = {}
    res['anchor_nopex_ss105_3v0'] = pga_triplet('anc139_ss105','ss',105,3.0,pex=False)
    res['pex134_ss105_3v0'] = pga_triplet('pex139_ss105','ss',105,3.0,pex=True)
    print(json.dumps(res,indent=1)); return res

def stage_pga_pvt():
    res = {}
    for corn in ('tt','ss','ff'):
        for temp in (-40,27,105):
            tag = f'pvt139_{corn}{temp}'
            res[tag] = pga_triplet(tag, corn, temp, 3.3, pex=True)
            print(tag, res[tag].get('gain_err_pct'), res[tag].get('asym_pct'), flush=True)
    return res

def stage_pga_mc():
    res = []
    for s in range(13901, 13917):
        r = pga_triplet(f'mc139_s{s}', 'ss', 105, 3.0, pex=True, seed=s)
        res.append(r); print(s, r.get('gain_err_pct'), r.get('asym_pct'),
                             r.get('offset_uV_inref'), flush=True)
    return res

# ---------------- PGA noise/fold ----------------
NOISE_SRC = (R/'mission111_curv_trim_fold/decks/fold111noise_w1p5i18p0_ss105_f1.spice').read_text()
def noise_deck(name, corn, temp, vdd, pex=True, seed=None):
    t = NOISE_SRC
    t = t.replace(t.splitlines()[0], name, 1)
    t = t.replace('sm141064.ngspice ss', f'sm141064.ngspice {LIB[corn]}')
    t = t.replace('sm141064.ngspice res_ss', f'sm141064.ngspice res_{LIB[corn]}')
    opt = f'.options temp={temp}' + (f' seed={seed}' if seed else '')
    t = t.replace('.options temp=105', opt)
    if seed: t = t.replace(opt, '.param sw_stat_mismatch=1\n.param sw_stat_global=0\n'+opt)
    t = t.replace('Vdd vdd 0 3.0', f'Vdd vdd 0 {vdd}')
    t = t.replace('Vchn chn 0 3.6', f'Vchn chn 0 {vdd+0.6}')
    t = t.replace('Vchp chp 0 3.0', f'Vchp chp 0 {vdd}')
    t = re.sub(r'wrdata \S+_ac\.txt', f'wrdata {M}/sim/{name}_ac.txt', t)
    t = re.sub(r'wrdata \S+\.txt frequency onoise', f'wrdata {M}/sim/{name}.txt frequency onoise', t)
    if pex: t = t.replace('.control', '\n'.join(PEX['pga'][0])+'\n.control', 1)
    return t

def fold_residual(f, psd, fc=409600.0, f1=1, f2=500):
    fb = np.linspace(f1, f2, 200); sb = np.zeros_like(fb)
    for k in (1,3,5,7):
        w = 8/(math.pi**2*k**2)
        sb += w*(np.interp(k*fc+fb,f,psd)+np.interp(k*fc-fb,f,psd))/2
    return float(np.sqrt(np.trapz(sb,fb))*1e6)

def noise_one(job):
    name, corn, temp, vdd, pex, seed = job
    rc, out, dt = run_deck(name, noise_deck(name,corn,temp,vdd,pex,seed))
    p = M/'sim'/f'{name}.txt'
    if not p.exists(): return dict(name=name, rc=rc, fail='no_noise_txt', dt=dt)
    a = np.loadtxt(p); f, ino = a[:,0], a[:,5]**2
    m = (f>=1)&(f<=500)
    rec = dict(name=name, rc=rc, dt=dt, corner=corn, temp=temp, vdd=vdd, pex=pex, seed=seed,
               fold_uV=round(fold_residual(f,ino),4),
               inref_1_500_uV=round(float(np.sqrt(np.trapz(ino[m],f[m]))*1e6),3))
    print(name, rec['fold_uV'], rec['inref_1_500_uV'], dt, flush=True)
    return rec

def stage_pga_noise():
    jobs = [('noise139_anchor_ss105','ss',105,3.0,False,None),
            ('noise139_pex_ss105','ss',105,3.0,True,None),
            ('noise139_pex_tt27','tt',27,3.3,True,None),
            ('noise139_pex_tt105','tt',105,3.3,True,None)]
    jobs += [(f'noise139_mc_s{s}','ss',105,3.0,True,s) for s in range(9601,9617)]
    return par(jobs, noise_one)

# ---------------- Int1 ----------------
INT1_SRC = (R/'mission086_analog/decks/scint_cs2_tg2_100n_tt27.spice').read_text()
def int1_one(job):
    name, corn, temp, vdd = job
    t = INT1_SRC
    t = t.replace(t.splitlines()[0], name, 1)
    t = t.replace('sm141064.ngspice typical', f'sm141064.ngspice {LIB[corn]}')
    t = t.replace('.options temp=27', f'.options temp={temp}')
    t = re.sub(r'(Vdd vdd 0 |PULSE\()3\.3', rf'\g<1>{vdd}', t)
    t = re.sub(r'PULSE\(3\.3 0', f'PULSE({vdd} 0', t)
    # as-laid bulk ties (128)
    t = t.replace('Xmnc1 na nb_cascn nd1 nd1','Xmnc1 na nb_cascn nd1 vss')
    t = t.replace('Xmnc2 out nb_cascn nd2 nd2','Xmnc2 out nb_cascn nd2 vss')
    t = t.replace('Xmpc2 out na no no','Xmpc2 out na no nb')
    t = re.sub(r'write \S+raw', f'write {M}/sim/{name}.raw', t)
    t = t.replace('.ic ', '\n'.join(PEX['int1'][0])+'\n.ic ', 1)
    rc, _, dt = run_deck(name, t)
    d = parse_raw(name)
    if d is None: return dict(name=name, rc=rc, fail='no_raw', dt=dt)
    tt, out, idd = d['time'], d['v(out)'], d['i(vdd)']
    T = 1.220703125e-6; samp = []
    for k in range(3,8):
        samp.append(float(np.interp(1.14e-6+k*T, tt, out)))
    steps = [(samp[i+1]-samp[i])*1000 for i in range(4)]
    rec = dict(name=name, corner=corn, temp=temp, vdd=vdd, rc=rc, dt=dt,
               samples=[round(s,5) for s in samp],
               steps_mV=[round(s,3) for s in steps],
               step_err_pct=[round(s-100,3) for s in steps],
               step_med_err_pct=round(float(np.median(steps))-100,3),
               idd_mA=round(float(-idd[tt>9e-6].mean()*1000),4))
    print(name, rec['steps_mV'], rec['idd_mA'], dt, flush=True)
    return rec

def stage_int1():
    jobs = [('int1_139_anchor_tt27','tt',27,3.3), ('int1_139_anchor_ss105','ss',105,3.0)]
    jobs += [(f'int1_139_{c}{tp}',c,tp,3.3) for c in ('tt','ss','ff') for tp in (-40,27,105)
             if not (c=='tt' and tp==27)]
    return par(jobs, int1_one)

# ---------------- Int2 (128 deck builder, corners expanded) ----------------
ADC = R.parent/'adc'
def int2_one(job):
    name, corn, temp, vdd, vx1, vdac = job
    ota = (ADC/'ota_fc_v3.spice').read_text()
    ota = ota.replace('.subckt ota_fc_v3','.subckt ota_aslaid') \
        .replace('Xmnc1 na nb_cascn nd1 nd1','Xmnc1 na nb_cascn nd1 vss') \
        .replace('Xmnc2 out nb_cascn nd2 nd2','Xmnc2 out nb_cascn nd2 vss') \
        .replace('.ends ota_fc_v3','.ends ota_aslaid')
    T = 1.220703125
    d = (f"{name}\n.include {PDK}/design.ngspice\n.param fnoicor=0\n"
         f".param sw_stat_mismatch=0\n.param sw_stat_global=0\n"
         f".lib {PDK}/sm141064.ngspice {LIB[corn]}\n"
         f".lib {PDK}/sm141064.ngspice res_{LIB[corn]}\n"
         f".options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6\n"
         f".include {ADC}/bias_gen.spice\n" + ota + "\n"
         f"Vdd vdd 0 {vdd}\nVcm vcm 0 1.65\nVx1 vx1 0 {vx1}\nVdac vdac 0 {vdac}\n"
         "Ipb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
         "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_gen\n"
         "Xota vcm n2 out vdd 0 pb_tail pb_fold nb_cascn ota_aslaid\n"
         f"Vphi1 phi1 0 PULSE(0 {vdd} 0.05u 5n 5n 0.5u {T}u)\n"
         f"Vphi1b phi1b 0 PULSE({vdd} 0 0.05u 5n 5n 0.5u {T}u)\n"
         f"Vphi2 phi2 0 PULSE(0 {vdd} 0.65u 5n 5n 0.5u {T}u)\n"
         f"Vphi2b phi2b 0 PULSE({vdd} 0 0.65u 5n 5n 0.5u {T}u)\n"
         f"Vrst rst 0 PULSE(0 {vdd} 0 5n 5n 0.04u 20u)\n"
         f"Vrstb rstb 0 PULSE({vdd} 0 0 5n 5n 0.04u 20u)\n"
         "Cs2 ns2 nb2 0.25p\nCd2 ncd nb2 0.25p\nCf2 out n2 4p\nCl2 out 0 1.0p\n")
    for s,a,b,ph in [('s1','ns2','vx1','phi1'),('s2','ns2','vcm','phi2'),
                     ('s3','nb2','vcm','phi1'),('s4','nb2','n2','phi2'),
                     ('s5','ncd','vdac','phi1'),('s6','ncd','vcm','phi2'),
                     ('srst','out','n2','rst')]:
        d += (f"X{s}n {a} {ph} {b} 0 nfet_03v3 w=2u l=0.5u m=1 par=1\n"
              f"X{s}p {a} {ph}b {b} vdd pfet_03v3 w=2u l=0.5u m=1 par=1\n")
    d += '\n'.join(PEX['int2'][0])+'\n'
    d += (".ic v(out)=1.65 v(n2)=1.65 v(ns2)=1.65 v(ncd)=1.65 v(nb2)=1.65\n"
          f".tran 1n {6*T:.4f}u\n.control\nrun\nset filetype=ascii\n"
          f"wrdata {M}/sim/{name}.csv v(out) v(n2) i(vdd)\n.endc\n.end\n")
    rc, _, dt = run_deck(name, d)
    rows = []
    p = M/'sim'/f'{name}.csv'
    if p.exists():
        for line in open(p):
            q = line.split()
            if len(q)>=6:
                try: rows.append([float(x) for x in q])
                except ValueError: pass
    if not rows: return dict(name=name, rc=rc, fail='no_csv', dt=dt)
    t = np.array([r[0] for r in rows]); vo = np.array([r[1] for r in rows])
    idd = np.array([r[5] for r in rows])
    at = lambda tus: float(np.interp(tus*1e-6, t, vo))
    ends = [at(1.14+k*T) for k in range(5)]
    steps = [(ends[k+1]-ends[k])*1e3 for k in range(4)]
    dec = [at(0.65+0.425+k*T) for k in range(5)]
    expect = 0.0625*((vx1-1.65)+(vdac-1.65))*1e3
    med = float(np.median(steps[1:]))
    rec = dict(name=name, corner=corn, temp=temp, vdd=vdd, rc=rc, dt=dt,
               expect_step_mV=round(expect,3), steps_mV=[round(s,3) for s in steps],
               step_median_mV=round(med,3),
               step_err_pct=round((med/expect-1)*100,3) if expect else None,
               decision_resid_mV=[round((dec[k]-ends[k])*1e3,4) for k in range(5)],
               idd_uA=round(float(-idd[t>2e-6].mean()*1e6),1))
    print(name, rec['steps_mV'], rec['step_err_pct'], dt, flush=True)
    return rec

def stage_int2():
    jobs = []
    for c,tp,v in [('tt',27,3.3),('ss',105,3.0),('ff',-40,3.6)]:
        for case,vx,vd in [('typ',2.05,1.25),('sum800',2.05,2.05),('summ800',1.25,1.25)]:
            jobs.append((f'int2_139_anchor_{c}{tp}_{case}',c,tp,v,vx,vd))
    for c in ('tt','ss','ff'):
        for tp in (-40,27,105):
            if (c,tp)==('tt',27): continue
            jobs.append((f'int2_139_{c}{tp}_sum800',c,tp,3.3,2.05,2.05))
    return par(jobs, int2_one)

# ---------------- COMP as-laid 134 ----------------
def comp_aug():
    aug = (R/'mission134b_pga_adc/comp/comp134_augmented.spice').read_text()
    out = []
    for ln in aug.splitlines():
        m = re.match(r'R(\S+) (\S+) (\S+) (\S+) [\d.]+ (\S+) L=([\d.]+)U W=([\d.]+)U', ln)
        if m:
            out.append(f"X{m.group(1)} {m.group(2)} {m.group(3)} {m.group(4)} {m.group(5)} r_length={m.group(6)}u r_width={m.group(7)}u"); continue
        m = re.match(r'C(\S+) (\S+) (\S+) cap_mim_2f0fF W=([\d.]+)u L=([\d.]+)u', ln)
        if m:
            out.append(f"X{m.group(1)} {m.group(2)} {m.group(3)} cap_mim_2f0ff c_width={m.group(4)}u c_length={m.group(5)}u"); continue
        if ln.startswith('M'): out.append('X'+ln[1:]+' par=1'); continue
        out.append(ln)
    return '\n'.join(out)+'\n'
COMP_AUG = comp_aug()
CORN_LIB = {'tt':('typical','bjt_typical','res_typical','mimcap_typical'),
            'ss':('ss','bjt_ss','res_ss','mimcap_ss'),
            'ff':('ff','bjt_ff','res_ff','mimcap_ff')}
def comp_hdr(corn, temp, seed=None):
    lib,bj,res,mim = CORN_LIB[corn]
    s = (f"m139 comp\n.include {PDK}/design.ngspice\n"
         f".param sw_stat_mismatch={1 if seed else 0}\n.param sw_stat_global=0\n"
         f".lib {PDK}/sm141064.ngspice {lib}\n.lib {PDK}/sm141064.ngspice {bj}\n"
         f".lib {PDK}/sm141064.ngspice {res}\n.lib {PDK}/sm141064.ngspice cap_mim\n"
         f".lib {PDK}/sm141064.ngspice {mim}\n"
         f".options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6"
         + (f" seed={seed}\n" if seed else "\n"))
    return s
def comp_circuit():
    return (COMP_AUG + "Xdut clk1n clk2 inn inp nb outb outp pb_t1 pb_t2 vdd vrefcm 0 COMP134\n"
            + '\n'.join(PEX['comp'][0]) + '\n')

def comp_kick(job):
    name, corn, temp, vid, seed = job
    vcm = 1.65
    d = comp_hdr(corn,temp,seed) + "Vdd vdd 0 3.3\nCinp inp 0 2p\nCinn inn 0 2p\n"
    d += f".ic v(inp)={vcm+vid/2:g} v(inn)={vcm-vid/2:g}\n"
    d += ("Vclk1 clk1n 0 PULSE(3.3 0 0.5u 2n 2n 0.4u 10u)\n"
          "Vclk2 clk2 0 PULSE(0 3.3 0.52u 2n 2n 0.4u 10u)\n"
          "Vpb1 pb_t1 0 2.15\nVpb2 pb_t2 0 0.95\nVrefcm vrefcm 0 1.65\n")
    d += comp_circuit()
    d += "Clp outp 0 20f\nClb outb 0 20f\n.ic v(outp)=3.3 v(outb)=3.3\n"
    d += (f".tran 0.5n 1.7u\n.control\nrun\nset filetype=ascii\n"
          f"wrdata {M}/sim/{name}.csv v(inp) v(inn) v(outp) v(outb) i(vdd) v(xdut.cp) v(xdut.cn)\n.endc\n.end\n")
    rc, _, dt = run_deck(name, d)
    rows = []
    p = M/'sim'/f'{name}.csv'
    if p.exists():
        for line in open(p):
            q = line.split()
            if len(q)>=2:
                try: rows.append([float(x) for x in q])
                except ValueError: pass
    if not rows: return dict(name=name, rc=rc, fail='no_csv', dt=dt)
    ev = [r for r in rows if r[0]>=0.5e-6]
    cm = [(r[1]+r[3])/2-vcm for r in ev]; diff = [(r[1]-r[3])-vid for r in ev]
    delay = None
    for r in ev:
        if r[0]>=0.52e-6 and abs(r[5]-r[7])>1.0: delay=(r[0]-0.52e-6)*1e9; break
    pre = [-r[9] for r in rows if 0.40e-6<=r[0]<=0.49e-6]
    at = lambda tus,arr: min(zip([r[0] for r in ev],arr), key=lambda x:abs(x[0]-tus*1e-6))[1]
    rec = dict(name=name, corner=corn, temp=temp, vid_mV=vid*1e3, seed=seed, rc=rc, dt=dt,
               cm_peak_mV=round(max(cm)*1e3,4), cm_pp_mV=round((max(cm)-min(cm))*1e3,4),
               diff_peak_abs_mV=round(max(abs(x) for x in diff)*1e3,4),
               delay_ns=round(delay,2) if delay else None,
               idd_static_uA=round(sum(pre)/len(pre)*1e6,2) if pre else None,
               correct=bool((at(0.90,[r[5]-r[7] for r in ev])>0)==(vid>0)),
               preamp_cm_pre_V=round((ev[0][11]+ev[0][13])/2,5),
               preamp_diff_pre_mV=round((ev[0][11]-ev[0][13])*1e3,4))
    print(name, rec['cm_peak_mV'], rec['diff_peak_abs_mV'], rec['delay_ns'],
          rec['correct'], dt, flush=True)
    return rec

def comp_op(job):
    name, corn, temp, vid, seed = job
    d = comp_hdr(corn,temp,seed) + "Vdd vdd 0 3.3\n"
    d += f"Vinp inp 0 {1.65+vid/2:g}\nVinn inn 0 {1.65-vid/2:g}\nVrefcm vrefcm 0 1.65\n"
    d += "Vclk1 clk1n 0 3.3\nVclk2 clk2 0 0\nVpb1 pb_t1 0 2.15\nVpb2 pb_t2 0 0.95\n"
    d += comp_circuit()
    d += (".op\n.control\nrun\nprint v(xdut.cp) v(xdut.cn) v(xdut.vo) v(xdut.vgaux) i(vdd)\n.endc\n.end\n")
    rc, txt, dt = run_deck(name, d)
    p = {}
    for m in re.finditer(r"^([vi]\([a-z0-9_.]+\)\)?)\s*=\s*([-\d.e+]+)", txt, re.M):
        p[m.group(1)] = float(m.group(2))
    try:
        rec = dict(name=name, corner=corn, temp=temp, vid_mV=vid*1e3, seed=seed, rc=rc, dt=dt,
                   cm_V=round((p['v(xdut.cp)']+p['v(xdut.cn)'])/2,5),
                   diff_mV=round((p['v(xdut.cp)']-p['v(xdut.cn)'])*1e3,4),
                   vo_V=round(p['v(xdut.vo)'],5), vgaux_V=round(p['v(xdut.vgaux)'],5),
                   idd_uA=round(-p['i(vdd)']*1e6,2))
    except KeyError:
        rec = dict(name=name, rc=rc, fail='op_parse', dt=dt)
    print(name, rec, flush=True)
    return rec

def stage_comp():
    kicks = [(f'comp139_kick_{c}{tp}_vid{int(v*1000)}m',c,tp,v,None)
             for c,tp in [('tt',27),('ss',105),('ff',-40)] for v in (0.005,0.001,-0.001)]
    ops = [(f'comp139_op_{c}{tp}_vid{int(v*1000)}m',c,tp,v,None)
           for c,tp in [('tt',27),('ss',105),('ff',-40)] for v in (0.0,0.005)]
    return dict(kick=par(kicks, comp_kick), op=par(ops, comp_op))

def stage_comp_mc():
    # offset: OP diff at vid=0 -> input offset via preamp gain from nominal vid5 diff/5mV
    ops = [(f'comp139_mc_op_s{s}','ss',105,0.0,s) for s in range(13901,13917)]
    kicks = [(f'comp139_mc_kick_s{s}','ss',105,0.005,s) for s in range(13901,13917)]
    kicks1 = [(f'comp139_mc_kick1m_s{s}','ss',105,0.001,s) for s in range(13901,13917)]
    return dict(op=par(ops, comp_op), kick5m=par(kicks, comp_kick),
                kick1m=par(kicks1, comp_kick))

STAGES = dict(pga_anchor=stage_pga_anchor, pga_pvt=stage_pga_pvt, pga_mc=stage_pga_mc,
              pga_noise=stage_pga_noise, int1=stage_int1, int2=stage_int2,
              comp=stage_comp, comp_mc=stage_comp_mc)
if __name__ == '__main__':
    out = {}
    p = M/'results139_partial.json'
    if p.exists(): out = json.load(open(p))
    out['pex_caps'] = {k: v[1] for k,v in PEX.items()}
    for s in sys.argv[1:]:
        print('STAGE', s, flush=True); t0=time.time()
        out[s] = STAGES[s](); out[s+'_wall_s'] = round(time.time()-t0,1)
        json.dump(out, open(p,'w'), indent=1)
        print('DONE', s, out[s+'_wall_s'], flush=True)
