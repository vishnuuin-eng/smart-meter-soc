import json
from multiprocessing import Pool
from run050b import batch
R=json.load(open('results.json'))
with Pool(6) as pool:
    R['bg_casc10']=batch(pool,[
      ('bg_deck',("bg_casc10_ss105_op",),dict(sub='bandgap_casc10',corner='ss',temp=105,mode='op',r2len=1269)),
      ('bg_deck',("bg_casc10_tt27_op",),dict(sub='bandgap_casc10',mode='op',r2len=1269)),
      ('bg_deck',("bg_casc10_ss105_ac",),dict(sub='bandgap_casc10',corner='ss',temp=105,mode='ac')),
      ('bg_deck',("bg_casc10_tt27_ac",),dict(sub='bandgap_casc10',mode='ac')),
      ('bg_deck',("bg_casc10_ss105_start20u",),dict(sub='bandgap_casc10',corner='ss',temp=105,ramp='20u',mode='tran',r2len=1269)),
      ('bg_deck',("bg_casc10_tt27_noise",),dict(sub='bandgap_casc10',mode='noise'))])
json.dump(R,open('results.json','w'),indent=1,default=str)
print('DONE')
