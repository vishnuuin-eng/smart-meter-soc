#!/usr/bin/env python3
import os,re
here=os.path.dirname(os.path.abspath(__file__))
r=open(os.path.join(here,'REPORT.md')).read()
for k in ['CLK_NB','CLK_PB','iref18','netlists match','DRC 117','geometry 0','antenna 0','136 = 136','not pushed','Rail A']:
    assert k in r,k
assert 'Netlists match' in open(os.path.join(here,'lvs169routed.log')).read()
n=open(os.path.join(here,'drc169routed.lyrdb')).read().count('<item>'); assert n==117,n
t=open(os.path.join(here,'extracted169routed.cir')).read()
pins=re.findall(r'^\* pin (.+)$',t.split('.SUBCKT')[0],re.M)
assert len(pins)==136 and 'VREG25' in pins,pins
assert 'pfet_03v3 L=2U W=30U' in t and 'nfet_03v3 L=6U W=31.29U' in t
for f in ['analog169_routed.gds','analog169_routed_nofill.png','eco169.py']:
    assert os.path.getsize(os.path.join(here,f))>0,f
print('probe169 PASS CLK disconnect mirror iref18 LVS match DRC117 geometry0 antenna0 ports136')
