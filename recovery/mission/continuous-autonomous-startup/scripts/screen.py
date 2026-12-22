#!/usr/bin/env python3
"""Startup soft-start/feed-filter screen. Max 18 ngspice decks, NOT POR42.
Vehicle: CHV26 bandgap-alone + chV-equivalent load (reproduced 371-403mV).
17 decks phase1: anchor typ + 8 candidates x typ/ss @1us ramp.
18th deck: best-by-ss candidate @ff/1us (rule declared before running)."""
import os, json, subprocess, concurrent.futures as cf, sys
B=os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter")
E=f"{B}/recovery/mission/continuous-autonomous-startup"
PDK=os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice")
NG="/usr/bin/ngspice"
bg=open(f"{B}/adc/bandgap.spice").read()
def variant(name, fn):
    s=fn(bg.replace(".subckt bandgap ", f".subckt bandgap_{name} "))
    assert f"bandgap_{name}" in s
    open(f"{E}/bandgap_{name}.spice","w").write(s); return f"bandgap_{name}"
def rep(s,a,b):
    assert a in s, a; return s.replace(a,b)
V={}
V['base']=("bandgap", "")
V['cpg5']=(variant('cpg5', lambda s: rep(s,".ends bandgap","Cpg pg vdd 5p\n.ends bandgap")),"")
V['cpg20']=(variant('cpg20', lambda s: rep(s,".ends bandgap","Cpg pg vdd 20p\n.ends bandgap")),"")
V['deg15k']=(variant('deg15k', lambda s: rep(rep(s,
  "Xmp7 ibn pg vdd vdd pfet_03v3 w=10u l=2u m=2 par=2",
  "Xmp7 ibn pg srcp7 srcp7 pfet_03v3 w=10u l=2u m=2 par=2\nRdegp vdd srcp7 15k"),
  "Xmn1 ibp nn vss vss nfet_03v3 w=10u l=2u m=2 par=2",
  "Xmn1 ibp nn srcn1 srcn1 nfet_03v3 w=10u l=2u m=2 par=2\nRdegn srcn1 vss 15k")),"")
V['servodec5']=(variant('servodec5', lambda s: rep(s,".ends bandgap",
  "Cst pb_tail vdd 5p\nCsf pb_fold vss 5p\n.ends bandgap")),"")
V['vrefclamp']=(variant('vrefclamp', lambda s: rep(s,".ends bandgap",
  "Xcl1 vref vref clm clm nfet_03v3 w=20u l=2u m=1\nXcl2 clm clm vss vss nfet_03v3 w=20u l=2u m=1\n.ends bandgap")),"")
V['pgclamp']=(variant('pgclamp', lambda s: rep(s,".ends bandgap",
  "Xpgcl pg pg vdd vdd pfet_03v3 w=2u l=20u m=1\n.ends bandgap")),"")
# top-level variants use base bandgap
V['feedrc10k10p']=("bandgap","feedrc")
V['nbdec10p']=("bandgap","nbdec")
CANDS=['cpg5','cpg20','deg15k','servodec5','vrefclamp','pgclamp','feedrc10k10p','nbdec10p']
INC=f"""
.include {B}/adc/bias_gen_lp.spice
.include {B}/adc/bandgap.spice
.include {B}/adc/bias_gen.spice
.include {B}/adc/ota_fc_v2.spice
.include {B}/adc/ota_fc_v3.spice
.include {B}/recovery/mission/candidate-c-settling/ota_fc_v3_aeic_cfix_f5_exp.spice
.include {B}/adc/comp_latch.spice
.include {B}/adc/clkgen_no.spice
.include {B}/adc/sd_mod2.spice
.include {B}/adc/afe3.spice
.include {B}/recovery/mission/continuous-reg-cold-exec/bias_gen_reg_c05_exp.spice
""" + "".join(f".include {E}/bandgap_{c}.spice\n" for c in CANDS if os.path.exists(f"{E}/bandgap_{c}.spice"))
def deck(name,corner,cand,ramp=1e-6):
    top,mode=V[cand]; dur=ramp+100e-6; step=dur/2000
    if mode=="feedrc":
        feed="Rfp ibp pbt 10k\nCfp pbt vdd 10p\nRfn ibn pbf 10k\nCfn pbf vssx 10p\nVssx vssx 0 0\nXgv1 vdd 0 pbt pbf nbcv1 pbcv1 bias_gen_reg_c05_exp"
    elif mode=="nbdec":
        feed="Xgv1 vdd 0 ibp ibn nbcv1 pbcv1 bias_gen_reg_c05_exp\nCnb nbcv1 0 10p"
    else:
        feed="Xgv1 vdd 0 ibp ibn nbcv1 pbcv1 bias_gen_reg_c05_exp"
    body=f"""{name}
.include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {corner}
.lib {PDK}/sm141064.ngspice bjt_typical
.lib {PDK}/sm141064.ngspice res_typical
{INC}.model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)
Vdd vdd 0 PWL(0 0 {ramp:g} 3.3 {dur:g} 3.3)
Xbg vdd 0 vref ibp ibn icp1 icn2 {top}
Rref vref 0 10meg
{feed}
Vicp icp1 pb_t1 0
Vicn icn2 pb_t2 0
IcpX pb_t1 0 48u
IcnX vdd pb_t2 36u
Xldp1 pb_t1 pb_t1 vdd vdd pfet_03v3 w=30u l=2u m=1
Xldn2 pb_t2 pb_t2 0 0 nfet_03v3 w=30u l=2u m=1
.options abstol=1e-9 vntol=1e-5 reltol=1e-3
.tran {step:g} {dur:g} 0 {step:g} uic
.control
run
set filetype=ascii
write {E}/decks/{name}.raw v(vdd) v(vref) v(ibp) v(ibn) v(nbcv1) i(vdd)
.endc
.end
"""
    open(f"{E}/decks/{name}.spice","w").write(body); return name
def run(n):
    r=subprocess.run([NG,'-b',f'{E}/decks/{n}.spice'],capture_output=True,text=True,timeout=900)
    open(f'{E}/logs/{n}.log','w').write(r.stdout+r.stderr); return n,r.returncode
def parse(p):
    vars=[];vals=[];mode=None
    for L in open(p):
        if L.startswith('Variables:'): mode='v';continue
        if L.startswith('Values:'): mode='d';continue
        if mode=='v' and L.strip() and L[0].isspace():
            q=L.split()
            if len(q)>=2 and q[0].isdigit(): vars.append(q[1])
        elif mode=='d' and L.strip():
            vals.extend(float(x) for x in L.split() if ':' not in x)
    n=len(vars); rows=[]
    # each row: index, then n values
    i=0
    while i+n < len(vals)+1 and i+n <= len(vals):
        rows.append(vals[i+1:i+1+n]); i+=n+1
        if i>=len(vals): break
    return vars,rows
def analyze(name):
    v,rows=parse(f"{E}/decks/{name}.raw"); idx={x:i for i,x in enumerate(v)}
    t=[r[idx['time']] for r in rows]; out={}
    for node in ['v(vref)','v(ibp)','v(ibn)','v(nbcv1)']:
        x=[r[idx[node]] for r in rows]; fin=x[-1]
        out[node]={'final':fin,'peak':max(x),'overshoot_mv':(max(x)-fin)*1e3,
                   't_peak_us':t[x.index(max(x))]*1e6}
    nb=[r[idx['v(nbcv1)']] for r in rows]; fin=nb[-1]
    above=[tt*1e6 for tt,x in zip(t,nb) if x-fin>0.05]
    unset=[tt*1e6 for tt,x in zip(t,nb) if abs(x-fin)>0.01]
    out['nb_t_last_above50_us']=max(above) if above else 0.0
    out['nb_t_settle10_us']=max(unset) if unset else 0.0
    out['idd_final_ua']=-rows[-1][idx['i(vdd)']]*1e6
    return out
if __name__=='__main__':
    jobs=[deck('scr_base_typical_1us','typical','base')]
    for c in CANDS:
        for corner in ('typical','ss'):
            jobs.append(deck(f'scr_{c}_{corner}_1us',corner,c))
    assert len(jobs)==17
    with cf.ThreadPoolExecutor(4) as ex:
        for n,rc in ex.map(run,jobs): print(n,rc,flush=True)
    res={n:analyze(n) for n in jobs}
    # 18th: best ss candidate -> ff
    best=min(CANDS,key=lambda c:res[f'scr_{c}_ss_1us']['v(nbcv1)']['overshoot_mv'])
    print('BEST_SS',best,res[f'scr_{best}_ss_1us']['v(nbcv1)']['overshoot_mv'])
    n18=deck(f'scr_{best}_ff_1us','ff',best); print(run(n18))
    res[n18]=analyze(n18); res['_ledger']={'cap':18,'spent':18,'best_ss':best,
      'note':'exploratory screen, NOT POR42 decks; POR42 reserved explicit auth'}
    json.dump(res,open(f"{E}/results.json","w"),indent=1)
    for n in res:
        if n.startswith('_'): continue
        r=res[n]; print(n, 'nb_over',round(r['v(nbcv1)']['overshoot_mv'],1),
          'nb_fin',round(r['v(nbcv1)']['final'],3),'vref_pk',round(r['v(vref)']['peak'],3),
          'vref_fin',round(r['v(vref)']['final'],4),'t50',round(r['nb_t_last_above50_us'],2),
          'tset10',round(r['nb_t_settle10_us'],2),'idd',round(r['idd_final_ua'],1))
