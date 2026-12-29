import json,pathlib
M=pathlib.Path(__file__).parent
info=json.load(open(M/'info132.json')); res=json.load(open(M/'sim/results132.json'))
assert info['area_um2']==17270 and abs(info['AR']-0.955)<0.01
assert 'Netlists match' in (M/'lvs132.log').read_text()
assert '7 violation' in (M/'drc132.log').read_text()
assert abs(res['anchor132_tt27_k1']['nb_cascn']-1.4577)<0.01
assert (M/'bias132_nofill.png').stat().st_size>0
print('probe132 PASS',info['w_um'],info['h_um'],info['area_um2'])
