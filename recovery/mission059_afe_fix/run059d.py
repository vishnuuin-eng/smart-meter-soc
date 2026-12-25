import os,json,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from run059 import run,head,BIAS,ROOT,chain
from run059c import gain8
res={}
res['g8_mirL4']=gain8('cm165_mirL4',1.65,'ota_I_mirL4')
res['g8_mirL4_ss105']=gain8('cm165_mirL4_ss105',1.65,'ota_I_mirL4','ss',105)
# ripple diagnosis: switches only, no Csc; and Csc static
def diag(name,sc):
    src=f"""m059 diag {name}
{head('tt',25)}Vdd vdd 0 3.3
{BIAS}Vref vref 0 1.216
Xvcm vref vcmbuf vdd 0 pb_tail pb_fold nb_cascn refgen059 cc=10p rz=500
Riso vcmbuf vcm 200
Vhi vhi 0 2.05
Vphi phi 0 PULSE(0 3.3 1u 2n 2n 7.8125u 15.625u)
Vphib phib 0 PULSE(3.3 0 1u 2n 2n 7.8125u 15.625u)
Xsw1 x vhi phi phib vdd 0 tg049
Xsw2 x vcm phib phi vdd 0 tg049
{sc}Cdec vcm 0 20p
.ic v(vcm)=1.65 v(vcmbuf)=1.65 v(x)=1.65
.tran 10n 62.5u uic
.meas tran vcm_max max v(vcm) from=46.875u to=62.5u
.meas tran vcm_min min v(vcm) from=46.875u to=62.5u
.meas tran vcm_avg avg v(vcm) from=46.875u to=62.5u
.end
"""
    return run(f"diag_{name}",src)
res['diag_swonly']=diag('swonly',"")
res['diag_static']=diag('static',"Csc x vcm 2p\n")
# kick with 22p source cap (LPF cap at driver input)
def kick22(name,sub):
    src=f"""m059 kick22 {name}
{head('tt',25)}Vdd vdd 0 3.3
{BIAS}Vs1 vs1 0 1.66
Rs1 vs1 inp 5k
Cs1 inp 0 22p
Vclk clk 0 PULSE(0 3.3 1u 2n 2n 7.8125u 15.625u)
Vclkb clkb 0 PULSE(3.3 0 1u 2n 2n 7.8125u 15.625u)
Xdrv inp out out vdd 0 pb_tail pb_fold nb_cascn clk clkb {sub}
Cl out 0 22p
.ic v(out)=1.66 v(inp)=1.66
.tran 10n 62.5u uic
.meas tran inp_max max v(inp) from=46.875u to=62.5u
.meas tran inp_min min v(inp) from=46.875u to=62.5u
.meas tran out_max max v(out) from=46.875u to=62.5u
.meas tran out_min min v(out) from=46.875u to=62.5u
.meas tran out_avg avg v(out) from=46.875u to=62.5u
.end
"""
    return run(f"kick22_{name}",src)
res['kick22_base']=kick22('base','ota_drv2_chop_x2')
res['kick22_small_dummy']=kick22('small_dummy','ota_drv059_small_dummy')
res['chain']=chain()
json.dump(res,open(os.path.join(ROOT,'results','results_d.json'),'w'),indent=1)
