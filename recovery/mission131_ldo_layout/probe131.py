import json,pathlib
M=pathlib.Path(__file__).parent
info=json.load(open(M/'info131.json')); res=json.load(open(M/'sim/results131.json'))
assert info['area_um2']==288223
assert res['tt27_anchor']['psrrmin_dB']>35 and res['ss105_pexest']['psrrmin_dB']>30
print('probe131 PASS',info['w_um'],info['h_um'],info['area_um2'])
