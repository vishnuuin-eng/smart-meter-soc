#!/usr/bin/env python3
import json,pathlib
d=json.load(open(pathlib.Path(__file__).parent/'area144.json'))
assert d['density_now']==0.5592
assert 260000<d['need_free_for_0p50']<280000
assert d['combos']['split+fanout+A137+SRAMrow']<0.50
print('PROBE144 PASS')
