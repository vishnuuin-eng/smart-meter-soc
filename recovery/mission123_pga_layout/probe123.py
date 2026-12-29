import json,pathlib
M=pathlib.Path(__file__).parent
i=json.load(open(M/'info123.json')); r=json.load(open(M/'sim/results123.json'))
assert i['area_um2']==114867 and i['spine_tracks']==31
assert i['area_vs122_pct']>=40
assert abs(r['anchor_gain']['gain_err_pct']-0.757)<0.01
assert r['pex_gain']['gain_err_pct']<2 and r['pex_gain']['asym_pct']<0.5
assert 'Netlists match' in open(M/'lvs123.log').read()
drc=open(M/'drc123.log').read()
assert '13 violation' in drc
print('PROBE123 PASS',i['w_um'],i['h_um'],i['area_um2'],r['pex_gain'])
