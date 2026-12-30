#!/usr/bin/env python3
"""Mission139 BG dyn remaining corners + vout-cap ablation tt27."""
import pathlib, re
src=pathlib.Path('run_bg139.py').read_text(); src=src[:src.index('JOBS=[]')]
g={'__file__':'run_bg139.py'}; exec(src,g)
from concurrent.futures import ThreadPoolExecutor
import json
JOBS=[]
for c in ('ss-40','ss27','ss105','ff-40','ff27','ff105'): JOBS.append(g['make_dyn'](c,'pex'))
for c in ('ss105','ff-40'): JOBS.append(g['make_dyn'](c,'sch'))
for abl in ('novout','nobch','noclock'):
    name,deck=g['make_dyn']('tt27','pex')
    name=f'bg_dyn_tt27_abl_{abl}'
    deck=deck.replace('pex_bg136.spice',f'pex_bg136_{abl}.spice')
    deck=re.sub(r'wrdata \S+',f"wrdata {g['HERE']}/raw/{name}.csv",deck)
    JOBS.append((name,deck))
with ThreadPoolExecutor(max_workers=2) as ex:
    res=list(ex.map(g['run'],JOBS))
json.dump(res,open('results_bg_dyn2.json','w'),indent=1,default=str)
print('done',len(res))
