import os,json,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from run059 import run,head,BIAS,ROOT
from run059b import ripple2
def gain8(name,cm,sub='ota_I',corner='tt',temp=25):
    src=f"""m059 gain8 {name}
{head(corner,temp)}Vdd vdd 0 3.3
{BIAS}Vcm vcm 0 {cm}
Vin inp 0 {cm+0.02}
Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn {sub}
Rin inn vcm 10k
Rf out inn 70k
Cl out 0 3p
.op
.control
run
print v(inp) v(inn) v(out) v(xota.na) v(xota.no) i(Vdd)
.endc
.end
"""
    return run(f"g8_{name}",src)
res={}
res['g8_cm145']=gain8('cm145',1.45)
res['g8_cm165_mirx2']=gain8('cm165_mirx2',1.65,'ota_I_mirx2')
res['g8_cm165_mirx2_ss105']=gain8('cm165_mirx2_ss105',1.65,'ota_I_mirx2','ss',105)
res['g8_cm165_ss105']=gain8('cm165_ss105',1.65,'ota_I','ss',105)
# tailx2 with matched bias diode, ss-40 3.0V CM1.65 AC
src=f"""m059 tailx2bias ss-40
{head('ss',-40)}Vdd vdd 0 3.0
Xbias vdd 0 pb_tail pb_fold nb_cascn bias059_tailx2
Vin inp 0 1.65 ac 0.5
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
res['tailx2bias_ac']=run('pgaac_tailx2bias_ss-40_v3.0',src)
res['ripple_diff_cc10']=ripple2('diff_cc10p_riso200_20p',"Riso vcmbuf vcm 200\n",diff=True,cc='10p',rz='500')
res['ripple_cc10_5p']=ripple2('cc10p_riso200_5p',"Riso vcmbuf vcm 200\n",decap='5p',cc='10p',rz='500')
json.dump(res,open(os.path.join(ROOT,'results','results_c.json'),'w'),indent=1)
