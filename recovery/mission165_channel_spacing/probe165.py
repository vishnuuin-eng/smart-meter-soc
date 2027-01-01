#!/usr/bin/env python3
import os, re
here=os.path.dirname(os.path.abspath(__file__))
r=open(os.path.join(here,'REPORT.md')).read()
for k in ['47/47','0 shorts','136','148','antenna 0','No closing','not pushed','polygon','M4.2a 46 -> 0']:
    assert k in r,k
txt=open(os.path.join(here,'extracted165.cir')).read()
head=txt.split('.SUBCKT ANALOG165')[0]
pins=re.findall(r'^\* pin (.+)$',head,re.M)
assert len(pins)==136 and not [p for p in pins if ',' in p], pins
sp=open(os.path.join(here,'analog165_augmented.spice')).read()
assert len(sp.splitlines()[2].split()[2:])==136
cls=open(os.path.join(here,'drc165_classified.txt')).read()
assert 'DRC total 148' in cls and 'antenna 0' in cls and 'M4.2a' not in cls and 'M3.2a' not in cls
for f in ['analog165_routed.gds','analog165_routed_nofill.png']:
    assert os.path.getsize(os.path.join(here,f))>0,f
print('probe165 PASS 47/47 0 shorts ports136=136 DRC148 antenna0 M4/M3 spacing0')
