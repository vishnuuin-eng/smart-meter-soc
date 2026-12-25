#!/usr/bin/env python3
"""m059b: ripple mitigation variants, chopped PGA gain8, tailx2 requal."""
import os, json, sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from run059 import run, head, BIAS, ROOT

def ripple2(name,extra,decap='20p',diff=False,cc='2p',rz='2k'):
    # extra: external network between buffer out (vcmbuf) and load node vcm
    sc2=""
    if diff:
        sc2="""Xsw3 y vhi phib phi vdd 0 tg049
Xsw4 y vcm phi phib vdd 0 tg049
Csc2 y vcm 2.02p
"""
    src=f"""m059 ripple2 {name}
{head('tt',25)}Vdd vdd 0 3.3
{BIAS}Vref vref 0 1.216
Xvcm vref vcmbuf vdd 0 pb_tail pb_fold nb_cascn refgen059 cc={cc} rz={rz}
{extra}Vhi vhi 0 2.05
Vphi phi 0 PULSE(0 3.3 1u 2n 2n 7.8125u 15.625u)
Vphib phib 0 PULSE(3.3 0 1u 2n 2n 7.8125u 15.625u)
Xsw1 x vhi phi phib vdd 0 tg049
Xsw2 x vcm phib phi vdd 0 tg049
Csc x vcm 2p
{sc2}Cdec vcm 0 {decap}
.ic v(vcm)=1.65 v(vcmbuf)=1.65 v(x)=1.65
.tran 10n 62.5u uic
.meas tran vcm_max max v(vcm) from=46.875u to=62.5u
.meas tran vcm_min min v(vcm) from=46.875u to=62.5u
.meas tran vcm_avg avg v(vcm) from=46.875u to=62.5u
.end
"""
    return run(f"ripple2_{name}",src)

def pga_chop(corner,temp):
    src=f"""m059 pga chop gain8 {corner}{temp}
{head(corner,temp)}Vdd vdd 0 3.3
{BIAS}Vcm vcm 0 1.65
Vin inp 0 1.67
Vchop chop 0 PULSE(0 3.3 1u 2n 2n 7.8125u 15.625u)
Vchopb chopb 0 PULSE(3.3 0 1u 2n 2n 7.8125u 15.625u)
Vchbr chbr 0 PULSE(0 3.3 1.1u 2n 2n 7.8125u 15.625u)
Vchbrb chbrb 0 PULSE(3.3 0 1.1u 2n 2n 7.8125u 15.625u)
Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn chop chopb chbr chbrb nd1c nd2c ota_fcmid_chop
Rin inn vcm 10k
Rf out inn 70k
Cl out 0 3p
.ic v(out)=1.81 v(inn)=1.67
.tran 10n 62.5u uic
.meas tran out_avg avg v(out) from=46.875u to=62.5u
.meas tran out_max max v(out) from=46.875u to=62.5u
.meas tran out_min min v(out) from=46.875u to=62.5u
.end
"""
    d=run(f"pgachop_{corner}{temp}",src); d.update(corner=corner,temp=temp); return d

def tail_ac():
    src=f"""m059 tailx2 ss-40 v3.0 cm1.65
{head('ss',-40)}Vdd vdd 0 3.0
{BIAS}Vin inp 0 1.65 ac 0.5
Vinn inn 0 1.65 ac -0.5
Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn ota_I_tailx2
Cl out 0 3p
.control
op
print v(out) v(xota.nt) i(Vdd)
ac dec 20 10 100Meg
meas ac gain_db max vdb(out) from=10 to=100Meg
meas ac ugb when vdb(out)=0 from=10 to=100Meg
.endc
.end
"""
    return run("pgaac_tailx2_ss-40_v3.0",src)

if __name__=='__main__':
    # pga059.spice must be included: patch head via extra include in decks
    import run059
    orig=head
    res={}
    res['ripple2']=[
        ripple2('riso1k_20p',"Riso vcmbuf vcm 1k\n"),
        ripple2('riso200_20p',"Riso vcmbuf vcm 200\n"),
        ripple2('cc10p_riso200_20p',"Riso vcmbuf vcm 200\n",cc='10p',rz='500'),
        ripple2('diff_riso200_20p',"Riso vcmbuf vcm 200\n",diff=True),
        ripple2('diff_direct_20p',"Riso vcmbuf vcm 0.01\n",diff=True),
    ]
    json.dump(res,open(os.path.join(ROOT,'results','results_ripple2.json'),'w'),indent=1)
