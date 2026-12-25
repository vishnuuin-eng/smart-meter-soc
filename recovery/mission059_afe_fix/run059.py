#!/usr/bin/env python3
"""Mission059 bounded ngspice: Vcm/DAC refs, PGA CM1.65 requal,
Vcm SC-packet ripple A/B, LPF driver chop kickback A/B, chain subset."""
import subprocess, os, re, json, sys
ROOT=os.path.dirname(os.path.abspath(__file__))
PDK="/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
SRC="/home/hatch/workspace/mission058_layout/src"
BG="/home/hatch/workspace/mission057_bgcompact/bgcompact.spice"
CORNER={'tt':('typical','bjt_typical','res_typical','mimcap_typical'),
        'ss':('ss','bjt_ss','res_ss','mimcap_ss'),
        'ff':('ff','bjt_ff','res_ff','mimcap_ff')}
def head(corner,temp):
    mos,bjt,res,cap=CORNER[corner]
    return f""".include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {mos}
.lib {PDK}/sm141064.ngspice {bjt}
.lib {PDK}/sm141064.ngspice {res}
.lib {PDK}/sm141064.ngspice {cap}
.options temp={temp} reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12
.include {SRC}/blocks049.spice
.include {SRC}/blocks054.spice
.include {ROOT}/blocks059.spice
.include {ROOT}/driver059.spice
.include {ROOT}/pga059.spice
.include {BG}
"""
def run(name,src,timeout=240):
    path=os.path.join(ROOT,'decks',name+'.spice'); open(path,'w').write(src)
    try:
        r=subprocess.run(['ngspice','-b',path],capture_output=True,text=True,timeout=timeout)
        out=r.stdout+r.stderr
    except subprocess.TimeoutExpired:
        return {'name':name,'error':'TIMEOUT'}
    d={'name':name}
    for m in re.finditer(r'^(\w[\w_]*)\s*=\s*([-+\d.eE]+)',out,re.M):
        d[m.group(1)]=float(m.group(2))
    for m in re.finditer(r'(v\([\w.]+\))\s*=\s*([-+\d.eE]+)',out):
        d[m.group(1)]=float(m.group(2))
    for m in re.finditer(r'(i\(\w+\))\s*=\s*([-+\d.eE]+)',out):
        d[m.group(1)]=float(m.group(2))
    if len(d)<3: d['error']=out[-1200:]
    print(json.dumps(d)); sys.stdout.flush()
    return d

BIAS="Xbias vdd 0 pb_tail pb_fold nb_cascn bias049\n"
BGIC=".ic v(vref)=1.216 v(xbg.nt1)=0.71 v(xbg.nt2)=0.71 v(xbg.pg)=2.36 v(xbg.nn)=0.75 v(xbg.nb)=1.61 v(xbg.vbc)=1.51 v(xbg.st)=0\n"
BGLD="""Xbg vdd 0 vref ibp ibn icp1 icn2 bgcompact
Xldp1 ibp ibp vdd vdd pfet_03v3 w=10u l=2u m=1
Xldp2 icp1 icp1 vdd vdd pfet_03v3 w=10u l=2u m=1
Xldn1 ibn ibn 0 0 nfet_03v3 w=10u l=2u m=1
Xldn2 icn2 icn2 0 0 nfet_03v3 w=10u l=2u m=1
"""

def vcm_dc(corner,temp,vdd):
    src=f"""m059 vcm_dc {corner} {temp} {vdd}
{head(corner,temp)}Vdd vdd 0 {vdd}
{BIAS}{BGLD}Xvcm vref vcm vdd 0 pb_tail pb_fold nb_cascn refgen059
Xvp vref vdacp vdd 0 pb_tail pb_fold nb_cascn refgen059 rtop=350k rbot=350k
Xvn vcm vdacn vdd 0 pb_tail pb_fold nb_cascn vdacn059
Ccm vcm 0 20p
Cvp vdacp 0 5p
Cvn vdacn 0 5p
{BGIC}.op
.control
run
print v(vref) v(vcm) v(vdacp) v(vdacn) i(Vdd)
.endc
.end
"""
    d=run(f"vcm_{corner}{temp}_v{vdd}",src); d.update(corner=corner,temp=temp,vdd=vdd); return d

def pga_ac(corner,temp,vdd,cm):
    src=f"""m059 pga_ac {corner} {temp} {vdd} cm{cm}
{head(corner,temp)}Vdd vdd 0 {vdd}
{BIAS}Vin inp 0 {cm} ac 0.5
Vinn inn 0 {cm} ac -0.5
Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn ota_I
Cl out 0 3p
.control
op
print v(out) v(xota.nt) v(xota.nd1a) v(xota.na) i(Vdd)
ac dec 20 10 100Meg
meas ac gain_db max vdb(out) from=10 to=100Meg
meas ac ugb when vdb(out)=0 from=10 to=100Meg
.endc
.end
"""
    d=run(f"pgaac_{corner}{temp}_v{vdd}_cm{cm}",src); d.update(corner=corner,temp=temp,vdd=vdd,cm=cm); return d

def pga_gain8(corner,temp):
    # resistive PGA x8, Rin10k Rf70k, noninv in about Vcm=1.65, step +20mV
    src=f"""m059 pga_gain8 {corner} {temp}
{head(corner,temp)}Vdd vdd 0 3.3
{BIAS}Vcm vcm 0 1.65
Vin inp 0 PULSE(1.65 1.67 5u 10n 10n 20u 40u)
Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn ota_I
Rin inn vcm 10k
Rf out inn 70k
Cl out 0 3p
.ic v(out)=1.65 v(inn)=1.65
.tran 20n 30u uic
.meas tran out_pre find v(out) at=4.9u
.meas tran out_1u find v(out) at=6u
.meas tran out_5u find v(out) at=10u
.meas tran out_f find v(out) at=24.9u
.meas tran out_max max v(out) from=5u to=25u
.end
"""
    d=run(f"pgag8_{corner}{temp}",src); d.update(corner=corner,temp=temp); return d

def ripple(name,decap,divider=False):
    # SC packet load: 2pF cap bottom plate x toggled vdacp-ish 2.05 <-> vcm
    # at 64kHz; charge packet Q=2p*0.40=0.8pC/cycle drawn from vcm.
    gen=("Rdiv1 vdd vcm 20k\nRdiv2 vcm 0 20k\n" if divider else
         "Vref vref 0 1.216\nXvcm vref vcm vdd 0 pb_tail pb_fold nb_cascn refgen059\n")
    src=f"""m059 ripple {name}
{head('tt',25)}Vdd vdd 0 3.3
{BIAS}{gen}Vhi vhi 0 2.05
Vphi phi 0 PULSE(0 3.3 1u 2n 2n 7.8125u 15.625u)
Vphib phib 0 PULSE(3.3 0 1u 2n 2n 7.8125u 15.625u)
Xsw1 x vhi phi phib vdd 0 tg049
Xsw2 x vcm phib phi vdd 0 tg049
Csc x vcm 2p
Cdec vcm 0 {decap}
.ic v(vcm)=1.65 v(x)=1.65
.tran 10n 62.5u uic
.meas tran vcm_max max v(vcm) from=46.875u to=62.5u
.meas tran vcm_min min v(vcm) from=46.875u to=62.5u
.meas tran vcm_avg avg v(vcm) from=46.875u to=62.5u
.end
"""
    d=run(f"ripple_{name}",src); d.update(decap=decap,divider=divider); return d

def kick(name,sub):
    src=f"""m059 kick {name}
{head('tt',25)}Vdd vdd 0 3.3
{BIAS}Vs1 vs1 0 1.66
Vs2 vs2 0 1.65
Rs1 vs1 inp 5k
Rs2 vs2 inn0 5k
Cs1 inp 0 2p
Cs2 inn0 0 2p
Vclk clk 0 PULSE(0 3.3 1u 2n 2n 7.8125u 15.625u)
Vclkb clkb 0 PULSE(3.3 0 1u 2n 2n 7.8125u 15.625u)
Xdrv inp out out vdd 0 pb_tail pb_fold nb_cascn clk clkb {sub}
Cl out 0 22p
.ic v(out)=1.66 v(inp)=1.66 v(inn0)=1.65
.tran 10n 62.5u uic
.meas tran inp_max max v(inp) from=46.875u to=62.5u
.meas tran inp_min min v(inp) from=46.875u to=62.5u
.meas tran out_max max v(out) from=46.875u to=62.5u
.meas tran out_min min v(out) from=46.875u to=62.5u
.meas tran out_avg avg v(out) from=46.875u to=62.5u
.end
"""
    d=run(f"kick_{name}",src); d.update(sub=sub); return d

def chain():
    src=f"""m059 chain tt25 subset
{head('tt',25)}Vdd vdd 0 3.3
{BIAS}{BGLD}Xvcm vref vcmbuf vdd 0 pb_tail pb_fold nb_cascn refgen059 cc=10p rz=500
Riso vcmbuf vcm 200
Cdec vcm 0 20p
Vin inp 0 PULSE(1.65 1.67 20u 10n 10n 70u 140u)
Xpga inp inn pgaout vdd 0 pb_tail pb_fold nb_cascn ota_I
Rin inn vcm 10k
Rf pgaout inn 70k
Cl1 pgaout 0 3p
Vclk clk 0 PULSE(0 3.3 1u 2n 2n 7.8125u 15.625u)
Vclkb clkb 0 PULSE(3.3 0 1u 2n 2n 7.8125u 15.625u)
Rs pgaout drvin 5k
Cs drvin 0 2p
Xdrv drvin drvout drvout vdd 0 pb_tail pb_fold nb_cascn clk clkb ota_drv059_small_dummy
Cl2 drvout 0 22p
Vhi vhi 0 2.05
Xsw1 x vhi clk clkb vdd 0 tg049
Xsw2 x vcm clkb clk vdd 0 tg049
Csc x vcm 2p
{BGIC}.ic v(vcm)=1.65 v(pgaout)=1.65 v(drvout)=1.65 v(drvin)=1.65 v(x)=1.65
.tran 20n 80u uic
.meas tran vref_f find v(vref) at=79u
.meas tran vcm_max max v(vcm) from=64.375u to=80u
.meas tran vcm_min min v(vcm) from=64.375u to=80u
.meas tran pga_f find v(pgaout) at=59u
.meas tran drv_avg avg v(drvout) from=64.375u to=80u
.meas tran drv_max max v(drvout) from=64.375u to=80u
.meas tran drv_min min v(drvout) from=64.375u to=80u
.end
"""
    return run("chain_tt25",src,timeout=300)

if __name__=='__main__':
    which=sys.argv[1] if len(sys.argv)>1 else 'all'
    res={}
    if which in ('all','vcm'):
        res['vcm_dc']=[vcm_dc(c,t,v) for c,t,v in
            [('tt',25,3.3),('tt',25,3.0),('tt',25,3.6),('ss',105,3.3),('ss',-40,3.0),
             ('ff',105,3.3),('ff',-40,3.3),('ss',25,3.0),('ff',25,3.6)]]
    if which in ('all','pga'):
        res['pga_ac']=[pga_ac(c,t,v,cm) for c,t,v,cm in
            [('tt',25,3.3,1.65),('tt',25,3.3,1.45),('ss',105,3.3,1.65),
             ('ss',-40,3.0,1.65),('ff',105,3.3,1.65),('ff',-40,3.6,1.65),
             ('ss',105,3.0,1.65)]]
        res['pga_gain8']=[pga_gain8('tt',25),pga_gain8('ss',105)]
    if which in ('all','ripple'):
        res['ripple']=[ripple('buf_0p2',0.2e-12),ripple('buf_5p',5e-12),
                       ripple('buf_20p',20e-12),ripple('div_20p',20e-12,True)]
    if which in ('all','kick'):
        res['kick']=[kick('base_w40','ota_drv2_chop_x2'),
                     kick('small_w4','ota_drv059_small'),
                     kick('small_dummy','ota_drv059_small_dummy')]
    if which in ('all','chain'):
        res['chain']=chain()
    json.dump(res,open(os.path.join(ROOT,'results',f'results_{which}.json'),'w'),indent=1)
