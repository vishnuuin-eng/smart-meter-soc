#!/usr/bin/env python3
import os
here=os.path.dirname(os.path.abspath(__file__))
r=open(os.path.join(here,'REPORT.md')).read()
for k in ['closing0.16','AVSS|PHI1B','CLK_V16|PHI1|RST','2.493','VDAC','v16','x2448','not pushed']:
    assert k in r,k
print('probe162 PASS')
