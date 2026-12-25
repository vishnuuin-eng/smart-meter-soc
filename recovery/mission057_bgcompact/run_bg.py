#!/usr/bin/env python3
"""Mission057 bounded ngspice harness. Power-up tran at each point
(.op can land degenerate). Parses .meas results."""
import subprocess, os, re, json, sys, itertools
ROOT=os.path.dirname(os.path.abspath(__file__))
PDK="/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
CORNER={'tt':('typical','bjt_typical','res_typical','mimcap_typical'),
        'ss':('ss','bjt_ss','res_ss','mimcap_ss'),
        'ff':('ff','bjt_ff','res_ff','mimcap_ff'),
        'fs':('fs','bjt_typical','res_typical','mimcap_typical'),
        'sf':('sf','bjt_typical','res_typical','mimcap_typical')}

def deck(name,corner='tt',temp=25,vdd=3.3,ramp=20e-6,tstop=None,
         r1len=57,r2len=581,seed2len=280,ac=False,mc=False,seed=1,extra=""):
    mos,bjt,res,cap=CORNER[corner]
    if tstop is None: tstop=ramp+600e-6
    tmeas=tstop-1e-6
    mcpar=".param sw_stat_global=1\n.param sw_stat_mismatch=1\n" if mc else ""
    # resistor corner follows mos corner naming in PDK? res_ss/res_ff exist (checked in file)
    src=f"""mission057 {name}
.include {PDK}/design.ngspice
{mcpar}.lib {PDK}/sm141064.ngspice {mos}
.lib {PDK}/sm141064.ngspice {bjt}
.lib {PDK}/sm141064.ngspice {res}
.lib {PDK}/sm141064.ngspice {cap}
.options temp={temp} seed={seed} reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12
.include {ROOT}/bgcompact.spice
Vdd vdd 0 PULSE(0 {vdd} 1u {ramp} {ramp} 10 20)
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
{extra}
.tran {max(tstop/4000,1e-8)} {tstop} uic
.meas tran vref_f find v(vref) at={tmeas}
.meas tran vref_max max v(vref) from=0 to={tstop}
.meas tran nt1_f find v(xbg.nt1) at={tmeas}
.meas tran nt2_f find v(xbg.nt2) at={tmeas}
.meas tran pg_f find v(xbg.pg) at={tmeas}
.meas tran st_f find v(xbg.st) at={tmeas}
.meas tran vbc_f find v(xbg.vbc) at={tmeas}
.meas tran nb_f find v(xbg.nb) at={tmeas}
.meas tran idd_f find i(vdd) at={tmeas}
.meas tran ibp_f find i(vsibp) at={tmeas}
.meas tran ibn_f find i(vsibn) at={tmeas}
.meas tran icp_f find i(vsicp) at={tmeas}
.meas tran icn_f find i(vsicn) at={tmeas}
.end
"""
    path=os.path.join(ROOT,'decks',name+'.spice')
    open(path,'w').write(src)
    return path

def run(name,**kw):
    path=deck(name,**kw)
    r=subprocess.run(['ngspice','-b',path],capture_output=True,text=True,timeout=300)
    out=r.stdout+r.stderr
    d={'name':name,**{k:v for k,v in kw.items() if k!='extra'}}
    for m in re.finditer(r'(\w+_f|vref_max)\s*=\s*([-\d.eE+]+)',out):
        d[m.group(1)]=float(m.group(2))
    if 'vref_f' not in d:
        d['error']=out[-2000:]
    return d

if __name__=='__main__':
    print(json.dumps(run(sys.argv[1] if len(sys.argv)>1 else 'tt25'),indent=1))
