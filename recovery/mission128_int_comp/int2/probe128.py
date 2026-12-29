import json,pathlib
M=pathlib.Path(__file__).parent
i=json.load(open(M/'info128.json')); r=json.load(open(M/'sim/results128.json'))
assert i['area_um2']==28938 and i['spine_tracks']==21
assert 'Netlists match' in open(M/'lvs128.log').read()
assert '10 violation' in open(M/'drc128.log').read()
pex=[v for k,v in r.items() if k.startswith('pex_')]
assert max(abs(v['step_err_pct']) for v in pex if v['step_err_pct'] is not None)<=0.26
assert abs(r['orig_ss105_typ']['step_median_mV']+0.063)<0.01
png=pathlib.Path.home()/'workspace/int2_128_nofill.png'
assert png.exists() and png.stat().st_size>10000
print('PROBE128 PASS',i['w_um'],i['h_um'],i['area_um2'],
      max(abs(v['step_err_pct']) for v in pex if v['step_err_pct'] is not None))
