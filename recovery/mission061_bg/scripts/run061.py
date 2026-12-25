#!/usr/bin/env python3
"""Mission061 harness: op / ramp tran / chop tran / AC PSRR, Pool(4).
ngspice-42 at ~/workspace/tools/ngspice42/usr/bin/ngspice (not on PATH).
All decks written to decks/, results JSON to results/."""
import subprocess, os, re, json, sys
from multiprocessing import Pool
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NG = os.path.expanduser('~/workspace/tools/ngspice42/usr/bin/ngspice')
PDK = os.path.expanduser('~/workspace/pdk/gf180mcuD/libs.tech/ngspice')
CORNER = {'tt': ('typical','bjt_typical','res_typical','mimcap_typical'),
          'ss': ('ss','bjt_ss','res_ss','mimcap_ss'),
          'ff': ('ff','bjt_ff','res_ff','mimcap_ff')}
LOADS = """Vsibp ibp ibpx 0
Vsicp icp1 icp1x 0
Vsibn ibnx ibn 0
Vsicn icn2x icn2 0
Xldp1 ibpx ibpx vdd vdd pfet_03v3 w=10u l=2u m=1
Xldp2 icp1x icp1x vdd vdd pfet_03v3 w=10u l=2u m=1
Xldn1 ibnx ibnx 0 0 nfet_03v3 w=10u l=2u m=1
Xldn2 icn2x icn2x 0 0 nfet_03v3 w=10u l=2u m=1
Rref vref 0 100meg
"""
def head(name, corner, temp, extra_inc=''):
    mos,bjt,res,cap = CORNER[corner]
    return f"""mission061 {name}
.include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {mos}
.lib {PDK}/sm141064.ngspice {bjt}
.lib {PDK}/sm141064.ngspice {res}
.lib {PDK}/sm141064.ngspice {cap}
.options temp={temp} reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12
.include {ROOT}/src/bgcompact.spice
.include {ROOT}/src/bg061.spice
{extra_inc}"""
INC052 = (f".include {ROOT}/src/bias_gen_lp.spice\n"
          f".include {ROOT}/src/ota_fc_v3.spice\n"
          f".include {ROOT}/src/bandgap.spice\n"
          f".include {ROOT}/src/variants052.spice\n")

def run_deck(name, src):
    os.makedirs(f'{ROOT}/decks', exist_ok=True)
    path = f'{ROOT}/decks/{name}.spice'; open(path,'w').write(src)
    try:
        r = subprocess.run([NG,'-b',path], capture_output=True, text=True, timeout=600)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        return {'name':name,'error':'TIMEOUT'}
    d = {'name':name}
    for m in re.finditer(r'^(\w+)\s*=\s*([-+\d.eE]+)', out, re.M):
        try: d[m.group(1)] = float(m.group(2))
        except ValueError: pass
    for m in re.finditer(r'(v\([\w.]+\))\s*=\s*([-+\d.eE]+)', out):
        d[m.group(1)] = float(m.group(2))
    if 'vref_f' not in d and 'v(vref)' not in d and 'vref_avg' not in d:
        d['error'] = out[-1200:]
    return d

def op_job(j):
    name, sub, corner, temp, params = j
    chop = ' clk clkb' if 'chop' in sub else ''
    clk = "Vclk clk 0 3.3\nVclkb clkb 0 0\n" if chop else ''
    src = head(name,corner,temp) + f"""Vdd vdd 0 3.3
{clk}Xbg vdd 0 vref ibp ibn icp1 icn2{chop} {sub} {params}
{LOADS}.ic v(vref)=1.216 v(xbg.nt1)=0.71 v(xbg.nt2)=0.71 v(xbg.pg)=2.36 v(xbg.nn)=0.85 v(xbg.nb)=1.6 v(xbg.vbc)=1.51 v(xbg.st)=0
.op
.control
run
print v(vref) v(xbg.nt1) v(xbg.nt2) v(xbg.pg) i(vdd)
.endc
.end
"""
    d = run_deck(name, src); d.update(sub=sub,corner=corner,temp=temp,params=params)
    return d

def ramp_job(j):
    # j: name, sub, corner, temp, ramp_s, params, vdd_final, dip(bool)
    name, sub, corner, temp, ramp, params = j[:6]
    dip = j[6] if len(j) > 6 else False
    if dip:  # 3.3 -> 1.8V hold 200u -> 3.3, PWL
        vsrc = "Vdd vdd 0 PWL(0 0 20u 3.3 300u 3.3 500u 1.8 700u 1.8 900u 3.3 1.4m 3.3)"
        tstop, tmeas = 1.4e-3, 1.399e-3
        meas = f""".meas tran vref_max max v(vref) from=850u to={tstop}
.meas tran vref_dip find v(vref) at=690u
"""
    else:
        vsrc = f"Vdd vdd 0 PULSE(0 3.3 1u {ramp} {ramp} 10 20)"
        tstop = ramp + 600e-6; tmeas = tstop - 1e-6
        meas = f".meas tran vref_max max v(vref) from=0 to={tstop}\n"
    src = head(name,corner,temp) + f"""{vsrc}
Xbg vdd 0 vref ibp ibn icp1 icn2 {sub} {params}
{LOADS}.tran {max(tstop/6000,2e-8)} {tstop} uic
{meas}.meas tran vref_f find v(vref) at={tmeas}
.meas tran pg_f find v(xbg.pg) at={tmeas}
.meas tran idd_f find i(vdd) at={tmeas}
.end
"""
    d = run_deck(name, src); d.update(sub=sub,corner=corner,temp=temp,ramp=ramp,params=params,dip=dip)
    return d

def chop_job(j):
    # name, sub(casc23_061/bg061_chop/...), corner, temp, fchop, params, cvref, edge, post(''|'rc10k'|'rc47k'|'scnotch')
    name, sub, corner, temp, fchop, params, cvref, edge, post = j
    per = 1.0/fchop; tstop = 300e-6; t0 = tstop - 10*per
    inc = INC052 if 'casc23' in sub else ''
    cpg = "Cpg xbg.pg vdd 50p\n" if 'casc23' in sub else ''
    r2par = ".param r2len=1269\n.param r1len=114\n" if 'casc23' in sub else ''
    post_src, outnode = '', 'vref'
    if post.startswith('rc'):
        rk = post[2:]
        post_src = f"Rpost vref vout {rk}\nCpost vout 0 100p\nRload vout 0 10meg\n"
        outnode = 'vout'
    elif post == 'scnotch':
        # ping-pong averaging: sample vref on C1/C2 alternate half-cycles,
        # share to Cout; switches NMOS W5. Clock = chop clock (sync notch)
        post_src = """Xsn1 vref clk s1 0 nfet_03v3 w=5u l=1u m=1 par=1
Xsn2 s1 clkb vout 0 nfet_03v3 w=5u l=1u m=1 par=1
Xsn3 vref clkb s2 0 nfet_03v3 w=5u l=1u m=1 par=1
Xsn4 s2 clk vout 0 nfet_03v3 w=5u l=1u m=1 par=1
Cs1 s1 0 10p
Cs2 s2 0 10p
Cout vout 0 20p
Rload vout 0 100meg
.ic v(vout)=1.216 v(s1)=1.216 v(s2)=1.216
"""
        outnode = 'vout'
    src = head(name,corner,temp,inc) + f"""{r2par}Vdd vdd 0 3.3
Vclk clk 0 PULSE(0 3.3 5u {edge} {edge} {per/2} {per})
Vclkb clkb 0 PULSE(3.3 0 5u {edge} {edge} {per/2} {per})
Xbg vdd 0 vref ibp ibn icp1 icn2 clk clkb {sub} {params}
{LOADS}{cpg}Cvref vref 0 {cvref}
{post_src}.nodeset v(vref)=1.216 v(xbg.nt1)=0.75 v(xbg.nt2)=0.75 v(xbg.pg)=2.3
.tran {per/200} {tstop} 0 {per/200}
.meas tran vref_avg avg v({outnode}) from={t0} to={tstop}
.meas tran vref_max max v({outnode}) from={t0} to={tstop}
.meas tran vref_min min v({outnode}) from={t0} to={tstop}
.meas tran idd_avg avg i(vdd) from={t0} to={tstop}
.end
"""
    d = run_deck(name, src)
    d.update(sub=sub,corner=corner,temp=temp,fchop=fchop,params=params,cvref=cvref,edge=edge,post=post)
    if 'vref_max' in d and 'vref_min' in d:
        d['ripple_pp'] = d['vref_max'] - d['vref_min']
    return d

def ac_job(j):
    name, sub, corner, temp, params = j
    src = head(name,corner,temp) + f"""Vdd vdd 0 DC 3.3 AC 1
Xbg vdd 0 vref ibp ibn icp1 icn2 {sub} {params}
{LOADS}.ic v(vref)=1.216 v(xbg.nt1)=0.71 v(xbg.nt2)=0.71 v(xbg.pg)=2.36 v(xbg.nn)=0.85 v(xbg.nb)=1.6 v(xbg.vbc)=1.51 v(xbg.st)=0
.ac dec 10 1 10meg
.control
run
print v(vref)
.endc
.end
"""
    # parse AC magnitude table crudely in run_deck; instead custom:
    os.makedirs(f'{ROOT}/decks', exist_ok=True)
    path = f'{ROOT}/decks/{name}.spice'; open(path,'w').write(src)
    r = subprocess.run([NG,'-b',path], capture_output=True, text=True, timeout=300)
    out = r.stdout + r.stderr
    pts = []
    for m in re.finditer(r'^\d+\s+([\d.eE+-]+)\s+([\d.eE+-]+),\s*([\d.eE+-]+)', out, re.M):
        f, re_, im = map(float, m.groups()); pts.append((f, (re_**2+im**2)**0.5))
    d = {'name':name,'sub':sub,'corner':corner,'temp':temp,'params':params}
    for tgt, key in [(1,'psrr_dc'),(1e3,'psrr_1k'),(1e5,'psrr_100k'),(1e6,'psrr_1m')]:
        if pts:
            f,mag = min(pts, key=lambda p: abs(p[0]-tgt))
            import math; d[key] = -20*math.log10(mag) if mag>0 else None
    if not pts: d['error'] = out[-1000:]
    return d

def batch(kind, jobs, outfile):
    fn = {'op':op_job,'ramp':ramp_job,'chop':chop_job,'ac':ac_job}[kind]
    with Pool(4) as p:
        res = p.map(fn, jobs)
    os.makedirs(f'{ROOT}/results', exist_ok=True)
    json.dump(res, open(f'{ROOT}/results/{outfile}','w'), indent=1)
    for d in res:
        print(d.get('name'), {k:(round(v,6) if isinstance(v,float) else v)
              for k,v in d.items() if k not in ('name','params') and k!='error'},
              'ERR' if 'error' in d else '')
    return res
