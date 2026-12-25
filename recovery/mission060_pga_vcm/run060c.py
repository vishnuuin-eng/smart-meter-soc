import json,sys
import run060
from run060 import vcm_ripple, ROOT
# monkeypatch comp/ff polarity via packet_vhi trick not possible; edit source strings:
# compcap flipped: patch vcm_ripple by swapping Vy pulse in generated deck is inside fn;
# instead reimplement by temporarily flipping sign through compcap negative handled below
orig = run060.run
def ripple2():
    V=[]
    def add(name,**kw):
        d=vcm_ripple(name,**kw); d['variant']=name; d['params']={k:str(v) for k,v in kw.items()}; V.append(d)
    add("rip2_split8",split=8)
    add("rip2_split4_kelvin5k",split=4,kelvin_r=5000)
    add("rip2_split4_kelvin10k",split=4,kelvin_r=10000)
    add("rip2_split4_strong",split=4,isink='300u',passm=60)
    add("rip2_split4_decap50",split=4,decap='50p')
    add("rip2_split4_kelvin5k_strong",split=4,kelvin_r=5000,isink='300u',passm=60)
    add("rip2_kelvin5k_decap50",kelvin_r=5000,decap='50p')
    return V
if __name__=='__main__':
    res=ripple2(); json.dump(res,open(f"{ROOT}/results/results_ripple2.json",'w'),indent=1)
    for r in res: print(r['variant'],'pp %.2f'%r['ripple_pp_mV'],'avgerr %.2f'%r['avg_err_mV'],('clean %.2f/%.2f'%(r['clean_ripple_pp_mV'],r['clean_avg_err_mV'])) if 'clean_ripple_pp_mV' in r else '')
