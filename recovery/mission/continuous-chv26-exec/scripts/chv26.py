import os,re,json,subprocess,concurrent.futures as cf
B=os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter")
E=f"{B}/recovery/mission/continuous-chv26-exec"; NG=os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")
PDK=os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice")
src=open(f"{B}/recovery/mission/continuous-reg-cold-exec/afe3_reg_c05_gen.spice").read()
# variant B ideal feed: chV bias gen fed ideal 12u like five; bandgap ibp/ibn terminated 12u loads
b=src.replace("afe3_reg_c05","afe3_chv_ideal").replace("sd_channel_reg_c05","sd_channel_reg_c05")
b=b.replace("Vibp ibp pbtv1 0\nVibn ibn pbfv1 0","Ibpv1 pbtv1 vss 12u\nIbnv1 vdd pbfv1 12u\nIbgp ibp vss 12u\nIbgn vdd ibn 12u")
open(f"{E}/afe3_chv_ideal.spice","w").write(b)
# variant D nb decap probe 100p on nbcv1
d=src.replace("afe3_reg_c05","afe3_chv_decap")
d=d.replace("Xchv vinv","Cnbdec nbcv1 vss 100p\nXchv vinv")
open(f"{E}/afe3_chv_decap.spice","w").write(d)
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
"""
def deck(name,corner,ramp,top,extra_inc=""):
 dur=ramp+100e-6; step=min(dur/2000,1e-6)
 nodes=['v(vdd)','v(xafe.vref)','v(xafe.ibp)','v(xafe.ibn)']+[f'v(xafe.nb{c}{i})' for c in 'vin' for i in (1,2)] if False else ['v(vdd)','v(xafe.vref)','v(xafe.ibp)','v(xafe.ibn)','v(xafe.nbcv1)','v(xafe.nbci1)','v(xafe.nbcn1)','v(xafe.nbcv2)','v(xafe.pbtv1)','v(xafe.pbfv1)']
 body=f"""{name}
.include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {corner}
.lib {PDK}/sm141064.ngspice bjt_typical
.lib {PDK}/sm141064.ngspice res_typical
{INC}{extra_inc}.model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)
Vdd vdd 0 PWL(0 0 {ramp:g} 3.3 {dur:g} 3.3)
Vphi1 phi1 0 0
Vphi2 phi2 0 0
Vclk2 clk2 0 0
Ven en 0 0
Vrst rst 0 PWL(0 0 {ramp:g} 3.3 {dur:g} 3.3)
Vdit0 dit0 0 0
Vdit1 dit1 0 0
Vdit2 dit2 0 0
Vdit3 dit3 0 0
Vdit4 dit4 0 0
Vdit5 dit5 0 0
Xafe vinv vini vinn rst phi1 phi2 clk2 en bitv biti bitn vdd 0 dit0 dit1 dit2 dit3 dit4 dit5 {top} params: rdout=11.9k rdinn=3.8k cdvcm=180p cdvdac=90p
Vinv vinv 0 1.85
Vini vini 0 1.45
Vinn vinn 0 1.75
.options abstol=1e-9 vntol=1e-5 reltol=1e-3
.tran {step:g} {dur:g} 0 {step:g} uic
.control
run
set filetype=ascii
write {E}/decks/{name}.raw {' '.join(nodes)}
.endc
.end
"""
 open(f"{E}/decks/{name}.spice","w").write(body); return name
def bgdeck(name,corner,ramp):
 dur=ramp+100e-6; step=min(dur/2000,1e-6)
 body=f"""{name}
.include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {corner}
.lib {PDK}/sm141064.ngspice bjt_typical
.lib {PDK}/sm141064.ngspice res_typical
{INC}.model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)
Vdd vdd 0 PWL(0 0 {ramp:g} 3.3 {dur:g} 3.3)
Xbg vdd 0 vref ibp ibn icp1 icn2 bandgap
Rref vref 0 10meg
* chV-equivalent loads: bias_gen input diodes fed by ibp/ibn + comp loads
Xgv1 vdd 0 ibp ibn nbcv1 pbcv1 bias_gen_reg_c05_exp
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
write {E}/decks/{name}.raw v(vdd) v(vref) v(ibp) v(ibn) v(nbcv1) v(pb_t1) v(pb_t2)
.endc
.end
"""
 open(f"{E}/decks/{name}.spice","w").write(body); return name
jobs=[]
for corner in ('typical','ss','ff'):
 for ramp,tag in ((1e-6,'1us'),(100e-6,'100us')):
  jobs.append(deck(f'chv_base_{corner}_{tag}',corner,ramp,'afe3_reg_c05',f".include {B}/recovery/mission/continuous-reg-cold-exec/afe3_reg_c05_gen.spice\n"))
  jobs.append(deck(f'chv_ideal_{corner}_{tag}',corner,ramp,'afe3_chv_ideal',f".include {E}/afe3_chv_ideal.spice\n"))
  jobs.append(bgdeck(f'chv_bgalone_{corner}_{tag}',corner,ramp))
  jobs.append(deck(f'chv_decap_{corner}_{tag}',corner,ramp,'afe3_chv_decap',f".include {E}/afe3_chv_decap.spice\n"))
print(len(jobs),jobs)
def run(n):
 r=subprocess.run([NG,'-b',f'{E}/decks/{n}.spice'],capture_output=True,text=True,timeout=900)
 open(f'{E}/logs/{n}.log','w').write(r.stdout+r.stderr); return n,r.returncode
with cf.ThreadPoolExecutor(4) as ex:
 for n,rc in ex.map(run,jobs): print(n,rc,flush=True)
