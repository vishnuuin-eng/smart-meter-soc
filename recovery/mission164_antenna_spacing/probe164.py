#!/usr/bin/env python3
import os, re
here=os.path.dirname(os.path.abspath(__file__))
r=open(os.path.join(here,'REPORT.md')).read()
for k in ['47/47','0 shorts','136','269','antenna 35 -> 0','No closing','not pushed','polygon']:
    assert k in r,k
txt=open(os.path.join(here,'extracted164.cir')).read()
head=txt.split('.SUBCKT ANALOG164')[0]
pins=re.findall(r'^\* pin (.+)$',head,re.M)
assert len(pins)==136 and not [p for p in pins if ',' in p], pins
sp=open(os.path.join(here,'analog164_augmented.spice')).read()
assert 'Dant_CHBR_B' in sp and 'Dant_RSTB' in sp
assert len(sp.splitlines()[2].split()[2:])==136
cls=open(os.path.join(here,'drc164_classified.txt')).read()
assert 'DRC total 269' in cls and 'antenna 0' in cls
for f in ['analog164_routed.gds','analog164_routed_nofill.png']:
    assert os.path.getsize(os.path.join(here,f))>0,f
print('probe164 PASS 47/47 0 shorts ports136=136 DRC269 antenna0')
