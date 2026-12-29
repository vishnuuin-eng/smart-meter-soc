import json,pathlib
M=pathlib.Path(__file__).parent
i=json.load(open(M/'info122.json')); r=json.load(open(M/'sim/results122.json'))
assert i['area_um2']==268775 and i['spine_tracks']==28
assert abs(r['anchor_gain']['gain_err_pct']-0.757)<0.01
assert r['pex_gain']['gain_err_pct']<2 and r['pex_gain']['asym_pct']<0.5
assert 'Netlists match' in open(M/'lvs122.log').read()
print('PROBE122 PASS',i['w_um'],i['h_um'],r['pex_gain'])
