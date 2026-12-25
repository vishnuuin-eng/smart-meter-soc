#!/usr/bin/env python3
"""Chopped ripple: casc23 baseline + switch W / edge / fchop / Cvref /
post-filter (RC, SC notch), and bg061_chop integration.
Ripple = pp over last 10 chop cycles, mean over same window."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run061 import batch
# name, sub, corner, temp, fchop, params, cvref, edge, post
J = [
 ('c23_base','bg_casc23_061','tt',27,100e3,'chopw=20u','100p','2n',''),
 ('c23_w10','bg_casc23_061','tt',27,100e3,'chopw=10u','100p','2n',''),
 ('c23_w5','bg_casc23_061','tt',27,100e3,'chopw=5u','100p','2n',''),
 ('c23_w2','bg_casc23_061','tt',27,100e3,'chopw=2u','100p','2n',''),
 ('c23_w5_edge20n','bg_casc23_061','tt',27,100e3,'chopw=5u','100p','20n',''),
 ('c23_w5_edge50n','bg_casc23_061','tt',27,100e3,'chopw=5u','100p','50n',''),
 ('c23_w5_f200k','bg_casc23_061','tt',27,200e3,'chopw=5u','100p','2n',''),
 ('c23_w5_f400k','bg_casc23_061','tt',27,400e3,'chopw=5u','100p','2n',''),
 ('c23_w5_f50k','bg_casc23_061','tt',27,50e3,'chopw=5u','100p','2n',''),
 ('c23_w5_cv470p','bg_casc23_061','tt',27,100e3,'chopw=5u','470p','2n',''),
 ('c23_w5_rc10k','bg_casc23_061','tt',27,100e3,'chopw=5u','100p','2n','rc10k'),
 ('c23_w5_rc47k','bg_casc23_061','tt',27,100e3,'chopw=5u','100p','2n','rc47k'),
 ('c23_w5_scnotch','bg_casc23_061','tt',27,100e3,'chopw=5u','100p','2n','scnotch'),
 ('c23_w5_ss105','bg_casc23_061','ss',105,100e3,'chopw=5u','100p','2n',''),
 ('c23_w5_ffm40','bg_casc23_061','ff',-40,100e3,'chopw=5u','100p','2n',''),
 ('c23_base_ss105','bg_casc23_061','ss',105,100e3,'chopw=20u','100p','2n',''),
 ('bg061chop_w5','bg061_chop','tt',25,100e3,'chopw=5u','7p','2n',''),
 ('bg061chop_w2','bg061_chop','tt',25,100e3,'chopw=2u','7p','2n',''),
 ('bg061choptg_w5','bg061_choptg','tt',25,100e3,'chopw=5u','7p','2n',''),
 ('bg061chop_w5_cv100p','bg061_chop','tt',25,100e3,'chopw=5u','100p','2n',''),
 ('bg061chop_w5_scnotch','bg061_chop','tt',25,100e3,'chopw=5u','7p','2n','scnotch'),
 ('bg061chop_w5_ss105','bg061_chop','ss',105,100e3,'chopw=5u','7p','2n',''),
]
if __name__ == '__main__':
    res = batch('chop', J, 'chop_stage1.json')
    for d in res:
        print(d['name'], 'mean', round(d.get('vref_avg',0)*1000,3),'mV ripple_pp',
              round(d.get('ripple_pp',0)*1e6,1),'uV idd', round(-d.get('idd_avg',0)*1e6,1),'uA',
              'ERR' if 'error' in d else '')
