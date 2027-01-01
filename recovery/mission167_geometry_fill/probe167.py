#!/usr/bin/env python3
import os,re
here=os.path.dirname(os.path.abspath(__file__))
r=open(os.path.join(here,'REPORT.md')).read()
for k in ['47/47','0 shorts','136','geometry 0','antenna 0','No closing','not pushed','netlists match','DRC 117 -> 45','CLK nb']:
    assert k in r,k
assert 'Netlists match' in open(os.path.join(here,'lvs167fill.log')).read()
assert 'Netlists match' in open(os.path.join(here,'lvs167routed.log')).read()
for f,exp in [('drc167f.lyrdb',117),('drc167fill3b.lyrdb',45)]:
    n=open(os.path.join(here,f)).read().count('<item>'); assert n==exp,(f,n)
txt=open(os.path.join(here,'extracted167fill.cir')).read()
pins=re.findall(r'^\* pin (.+)$',txt.split('.SUBCKT')[0],re.M)
assert len(pins)==136 and not [p for p in pins if ',' in p],pins
for f in ['analog167_routed.gds','analog167_fill.gds','analog167_fill.png','pga_nb_cascn_recheck.md','fill_plan.md']:
    assert os.path.getsize(os.path.join(here,f))>0,f
print('probe167 PASS 47/47 0 shorts ports136 geometry0 antenna0 LVS match DRC117->45fill')
