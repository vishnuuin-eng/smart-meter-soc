#!/usr/bin/env python3
import os, re, json
here=os.path.dirname(os.path.abspath(__file__))
r=open(os.path.join(here,'REPORT.md')).read()
for k in ['47/47','0 shorts','136','146','antenna 0','No closing','not pushed','polygon','netlists match','unnamed top nets 18 -> 0']:
    assert k in r,k
assert 'Netlists match' in open(os.path.join(here,'lvs166.log')).read()
a=json.load(open(os.path.join(here,'audit166.json')))
assert a['dollar_nets']=={}, a['dollar_nets']
assert all(not v.get('sch_only_pins') and not v.get('ext_only_pins') for v in a['cells'].values())
assert all(not t['diffs'] for t in a['top_diffs'])
txt=open(os.path.join(here,'extracted166.cir')).read()
head=txt.split('.SUBCKT ANALOG166')[0]
pins=re.findall(r'^\* pin (.+)$',head,re.M)
assert len(pins)==136 and not [p for p in pins if ',' in p], pins
assert 'D$1 AVSS CHBR_B diode_nd2ps_03v3 A=9P' in txt
assert 'D$2 AVSS RSTB diode_nd2ps_03v3 A=9P' in txt
cls=open(os.path.join(here,'drc166_classified.txt')).read()
assert 'DRC total 146' in cls and 'antenna 0' in cls
for f in ['analog166_routed.gds','analog166_routed_nofill.png']:
    assert os.path.getsize(os.path.join(here,f))>0,f
print('probe166 PASS 47/47 0 shorts ports136=136 DRC146 antenna0 LVS match unnamed0')
