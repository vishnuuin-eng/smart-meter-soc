#!/usr/bin/env python3
"""DC op with .ic near operating point (startup verified separately by tran).
For PVT/PSRR-DC/MC sweeps where tran is too slow."""
import subprocess, os, re
ROOT=os.path.dirname(os.path.abspath(__file__))
PDK="/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
CORNER={'tt':('typical','bjt_typical','res_typical','mimcap_typical'),
        'ss':('ss','bjt_ss','res_ss','mimcap_ss'),
        'ff':('ff','bjt_ff','res_ff','mimcap_ff'),
        'fs':('fs','bjt_typical','res_typical','mimcap_typical'),
        'sf':('sf','bjt_typical','res_typical','mimcap_typical')}
def run_op(name,corner='tt',temp=25,vdd=3.3,r1len=57,r2len=581,seed2len=280,mc=False,seed=1,ac=False):
    mos,bjt,res,cap=CORNER[corner]
    mcpar=".param sw_stat_global=1\n.param sw_stat_mismatch=1\n" if mc else ""
    acsrc="Vdd vdd 0 DC %s AC 1"%(vdd) if ac else f"Vdd vdd 0 {vdd}"
    analysis=".ac dec 10 1 10meg\n.meas ac psrr_dc find vm(vref) at=1\n.meas ac psrr_100k find vm(vref) at=100k\n.meas ac psrr_1m find vm(vref) at=1meg\n" if ac else ".op\n"
    src=f"""mission057 op {name}
.include {PDK}/design.ngspice
{mcpar}.lib {PDK}/sm141064.ngspice {mos}
.lib {PDK}/sm141064.ngspice {bjt}
.lib {PDK}/sm141064.ngspice {res}
.lib {PDK}/sm141064.ngspice {cap}
.options temp={temp} seed={seed} reltol=0.001 abstol=1e-12 vntol=1e-6
.include {ROOT}/bgcompact.spice
{acsrc}
Xbg vdd 0 vref ibp ibn icp1 icn2 bgcompact r1len={r1len}u r2len={r2len}u seed2len={seed2len}u
Vsibp ibp ibpx 0
Vsicp icp1 icp1x 0
Vsibn ibnx ibn 0
Vsicn icn2x icn2 0
Xldp1 ibpx ibpx vdd vdd pfet_03v3 w=10u l=2u m=1
Xldp2 icp1x icp1x vdd vdd pfet_03v3 w=10u l=2u m=1
Xldn1 ibnx ibnx 0 0 nfet_03v3 w=10u l=2u m=1
Xldn2 icn2x icn2x 0 0 nfet_03v3 w=10u l=2u m=1
Rref vref 0 100meg
.ic v(vref)=1.216 v(xbg.nt1)=0.71 v(xbg.nt2)=0.71 v(xbg.pg)=2.36 v(xbg.nn)=0.85 v(xbg.nb)=1.6 v(xbg.vbc)=1.51 v(xbg.st)=0
{analysis}.control
run
print v(vref) v(xbg.nt1) v(xbg.nt2) v(xbg.pg) v(xbg.st) v(xbg.vbc) v(xbg.nb) v(xbg.nn) i(vdd) i(vsibp) i(vsibn) i(vsicp) i(vsicn)
.endc
.end
"""
    path=os.path.join(ROOT,'decks',name+'.spice'); open(path,'w').write(src)
    r=subprocess.run(['ngspice','-b',path],capture_output=True,text=True,timeout=180)
    out=r.stdout+r.stderr
    d={'name':name,'corner':corner,'temp':temp,'vdd':vdd}
    # print block: lines "v(vref) = 1.216" etc in control print
    for m in re.finditer(r'(v\([\w.]+\)|i\(\w+\))\s*=\s*([-\d.eE+]+)',out):
        d[m.group(1)]=float(m.group(2))
    for m in re.finditer(r'(psrr_\w+)\s*=\s*([-\d.eE+]+)',out):
        d[m.group(1)]=float(m.group(2))
    if 'v(vref)' not in d: d['error']=out[-1500:]
    return d
if __name__=='__main__':
    import json,sys; print(json.dumps(run_op('op_tt25'),indent=1))
