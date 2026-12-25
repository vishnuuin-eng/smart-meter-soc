import json, itertools
from multiprocessing import Pool
from run050b import call, batch
R=json.load(open('results.json'))
R['comp_from_log']=json.load(open('comp_from_log.json'))
with Pool(6) as pool:
    R['comp_bgfed']=batch(pool,[('comp',(f"comp_bgfed_{c}_{t}_1m",),dict(corner=c,temp=t,vid=1e-3,params=(1,2,3,4,1),bgfed=True))
        for c,t in [('tt',27),('ss',-40),('ss',105),('ff',-40)]]+
        [('comp',("comp_bgfed_tt27_5m",),dict(corner='tt',temp=27,vid=5e-3,params=(1,2,3,4,1),bgfed=True)),
         ('comp',("comp_bgfed_ssm40_5m",),dict(corner='ss',temp=-40,vid=5e-3,params=(1,2,3,4,1),bgfed=True))])
    R['bg_ss105_diag']=batch(pool,[
        ('bg_deck',("bg_casc9_ss105_op",),dict(sub='bandgap_casc9',corner='ss',temp=105,mode='op',r2len=1269)),
        ('bg_deck',("bg_base_ss105_op",),dict(sub='bandgap',corner='ss',temp=105,mode='op')),
        ('bg_deck',("bg_casc_ss105_op",),dict(sub='bandgap_casc',corner='ss',temp=105,mode='op')),
        ('bg_deck',("bg_casc9_ss105_start20u_long",),dict(sub='bandgap_casc9',corner='ss',temp=105,ramp='20u',mode='tran',r2len=1269)),
        ('bg_deck',("bg_base_ss105_ac",),dict(sub='bandgap',corner='ss',temp=105,mode='ac')),
        ('bg_deck',("bg_casc9_ss60_op",),dict(sub='bandgap_casc9',corner='ss',temp=60,mode='op',r2len=1269))])
json.dump(R,open('results.json','w'),indent=1,default=str)
print('DONE')
