import json,pathlib
M=pathlib.Path(__file__).parent
i=json.load(open(M/'info128.json')); r=json.load(open(M/'sim/results128.json'))
assert i['area_um2']==44861 and i['w_um']==240.8
assert abs(r['tt27_pex']['steps_mV'][0]-100)<0.1
assert abs(r['ss105_pex']['steps_mV'][0]-100)<0.5
assert 'Netlists match' in open(M/'lvs128.log').read()
assert '14 violation' in open(M/'drc128.log').read()
assert (pathlib.Path.home()/'workspace/int1_128_nofill.png').stat().st_size>0
print('PROBE128 PASS',i['w_um'],i['h_um'],i['area_um2'],
      r['tt27_pex']['steps_mV'],r['ss105_pex']['steps_mV'])
