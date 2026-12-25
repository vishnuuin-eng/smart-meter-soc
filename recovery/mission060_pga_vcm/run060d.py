import json
from run060 import vcm_ripple, ROOT
from run060b import pga_real_tran
V=[]
def add(name,**kw):
    d=vcm_ripple(name,**kw); d['variant']=name; d['params']={k:str(v) for k,v in kw.items()}; V.append(d)
add("rip3_compflip1p",compcap='1p',comp_flip=True)
add("rip3_compflip2p",compcap='2p',comp_flip=True)
add("rip3_compflip15p",compcap='1.5p',comp_flip=True)
add("rip3_ffflip",ff_pulse=(0.8,1.0),ff_flip=True)
add("rip3_compflip2p_split4",compcap='2p',comp_flip=True,split=4)
add("rip3_compflip2p_kelvin5k",compcap='2p',comp_flip=True,kelvin_r=5000)
for c,t in [('ss',105),('ff',-40),('ss',-40),('ff',105)]:
    add(f"rip3_base_{c}{t}",corner=c,temp=t)
    add(f"rip3_split4kelvin5k_{c}{t}",corner=c,temp=t,split=4,kelvin_r=5000)
    add(f"rip3_compflip2p_{c}{t}",corner=c,temp=t,compcap='2p',comp_flip=True)
json.dump(V,open(f"{ROOT}/results/results_ripple3.json",'w'),indent=1)
for r in V: print(r['variant'],'pp %.2f'%r['ripple_pp_mV'],'avgerr %.2f'%r['avg_err_mV'],('clean %.2f/%.2f'%(r['clean_ripple_pp_mV'],r['clean_avg_err_mV'])) if 'clean_ripple_pp_mV' in r else '')
# PGA chopped tran validation: nominal corners code0 (SAR code=0) + MC seed103 static-SAR code20
T=[]
for c,t,vin,code,seed,lab in [('tt',27,1.65,0,None,'nom0'),('tt',27,1.67,0,None,'nom20'),
    ('ss',105,1.65,0,None,'nom0'),('ss',105,1.67,0,None,'nom20'),
    ('ff',-40,1.65,0,None,'nom0'),('ff',-40,1.67,0,None,'nom20'),
    ('tt',27,1.65,0,103,'mc103_untrim'),('tt',27,1.65,20,103,'mc103_sarstatic'),
    ('tt',27,1.65,0,105,'mc105_untrim'),('tt',27,1.65,-10,105,'mc105_sarstatic')]:
    d=pga_real_tran(f"tranval_{c}{t}_v{vin}_{lab}",c,t,vin,code,seed=seed)
    d.update(corner=c,temp=t,vin=vin,code=code,seed=seed,label=lab); T.append(d)
    print(lab,c,t,vin,'avg %.6f'%d.get('out_avg',0),'off_out_uV %.0f'%d.get('offset_out_uV',0),'ripple_pp_mV %.2f'%d.get('ripple_pp_mV',0))
json.dump(T,open(f"{ROOT}/results/results_tranval.json",'w'),indent=1)
