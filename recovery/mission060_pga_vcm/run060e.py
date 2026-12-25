import json
from run060 import ROOT
from run060b import pga_real_tran
def sar_tran(seed):
    cache={}
    def meas(code):
        if code not in cache:
            d=pga_real_tran(f"sartran_s{seed}_c{code}",'tt',27,1.65,code,seed=seed)
            cache[code]=d['offset_out_uV']/8
            print(seed,code,round(cache[code],1),flush=True)
        return cache[code]
    a,b=-31,31; dec=[]
    inc = meas(31)>meas(-31)
    while a<b:
        mid=(a+b)//2; off=meas(mid); dec.append([mid,off])
        if (off<0)==inc: a=mid+1
        else: b=mid
    cand=[c for c in (a-1,a) if -31<=c<=31]
    code=min(cand,key=lambda c:abs(meas(c)))
    return {'seed':seed,'code':code,'untrim_in_uV':meas(0),'residual_in_uV':meas(code),
            'decisions':dec,'cache':{str(k):v for k,v in sorted(cache.items())}}
res=[sar_tran(s) for s in (103,105)]
json.dump(res,open(f"{ROOT}/results/results_sartran.json",'w'),indent=1)
print(res)
