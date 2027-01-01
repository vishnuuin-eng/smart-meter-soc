#!/usr/bin/env python3
import os,re
here=os.path.dirname(os.path.abspath(__file__))
r=open(os.path.join(here,'REPORT.md')).read()
for k in ['Rail A','VREG25','netlists match','DRC 117','geometry 0','antenna 0','136 = 136','18.0','not pushed','BG-right']:
    assert k in r,k
assert 'Netlists match' in open(os.path.join(here,'lvs168routed.log')).read()
n=open(os.path.join(here,'drc168routed.lyrdb')).read().count('<item>'); assert n==117,n
t=open(os.path.join(here,'extracted168routed.cir')).read()
pins=re.findall(r'^\* pin (.+)$',t.split('.SUBCKT')[0],re.M)
assert len(pins)==136 and 'VREG25' in pins and 'AVDD_AFE' not in pins,pins
for f in ['analog168_routed.gds','analog168_routed_nofill.png','eco168.py','clk_bias_results.json']:
    assert os.path.getsize(os.path.join(here,f))>0,f
print('probe168 PASS RailA VREG25 LVS match DRC117 geometry0 antenna0 ports136')
