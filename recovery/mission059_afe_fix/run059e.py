import os,json,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from run059 import run,head,BIAS,ROOT,chain
def rip(name,cc,rz,passm,isink,decap='20p',riso='200'):
    src=f"""m059 rip {name}
{head('tt',25)}Vdd vdd 0 3.3
{BIAS}Vref vref 0 1.216
Xvcm vref vcmbuf vdd 0 pb_tail pb_fold nb_cascn refgen059 cc={cc} rz={rz} passm={passm} isink={isink}
Riso vcmbuf vcm {riso}
Vhi vhi 0 2.05
Vphi phi 0 PULSE(0 3.3 1u 2n 2n 7.8125u 15.625u)
Vphib phib 0 PULSE(3.3 0 1u 2n 2n 7.8125u 15.625u)
Xsw1 x vhi phi phib vdd 0 tg049
Xsw2 x vcm phib phi vdd 0 tg049
Csc x vcm 2p
Cdec vcm 0 {decap}
.ic v(vcm)=1.65 v(vcmbuf)=1.65 v(x)=1.65
.tran 10n 62.5u uic
.meas tran vcm_max max v(vcm) from=46.875u to=62.5u
.meas tran vcm_min min v(vcm) from=46.875u to=62.5u
.meas tran vcm_avg avg v(vcm) from=46.875u to=62.5u
.end
"""
    return run(f"rip_{name}",src)
res={}
res['cc5_pass30']=rip('cc5_pass30','5p','1k',30,'100u')
res['cc3_pass30']=rip('cc3_pass30','3p','1k',30,'100u')
res['cc10_100p']=rip('cc10_100p','10p','500',10,'30u',decap='100p')
res['chain']=chain()
json.dump(res,open(os.path.join(ROOT,'results','results_e.json'),'w'),indent=1)
