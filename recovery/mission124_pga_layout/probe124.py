import json,pathlib
M=pathlib.Path(__file__).parent
i=json.load(open(M/'info124.json')); r=json.load(open(M/'sim/results124.json'))
assert i['area_um2']==114860 and i['spine_tracks']==26
assert abs(i['area_vs123_pct'])<0.1
assert abs(r['anchor_gain']['gain_err_pct']-0.757)<0.01
assert r['pex_gain']['gain_err_pct']<2 and r['pex_gain']['asym_pct']<0.5
assert 'Netlists match' in open(M/'lvs124.log').read()
drc=open(M/'drc124.log').read()
assert '15 violation' in drc
print('PROBE124 PASS',i['w_um'],i['h_um'],i['area_um2'],r['pex_gain'])
