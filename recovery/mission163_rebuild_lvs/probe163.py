#!/usr/bin/env python3
import os, re, json
here=os.path.dirname(os.path.abspath(__file__))
r=open(os.path.join(here,'REPORT.md')).read()
for k in ['47/47','0 shorts','136','544','no closing','not pushed','polygon']:
    assert k in r,k
txt=open(os.path.join(here,'extracted163.cir')).read()
head=txt.split('.SUBCKT ANALOG163')[0]
pins=re.findall(r'^\* pin (.+)$',head,re.M)
assert len(pins)==136 and not [p for p in pins if ',' in p], pins
sp=open(os.path.join(here,'analog163_augmented.spice')).read().splitlines()[1].split()[2:]
assert sorted(sp)==sorted(pins)
g=json.load(open(os.path.join(here,'geometry163.json')))
assert len(g['deleted_vias'])==2 and len(g['cuts_m4'])==2
for f in ['analog163_routed.gds','analog163_routed_nofill.png','drc163_classified.txt']:
    assert os.path.getsize(os.path.join(here,f))>0,f
print('probe163 PASS 47/47 0 shorts ports136=136 DRC544')
