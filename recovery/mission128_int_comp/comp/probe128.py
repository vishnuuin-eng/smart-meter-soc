import json,pathlib
M=pathlib.Path(__file__).parent
i=json.load(open(M/'info128.json')); r=json.load(open(M/'sim/results128.json'))
assert i['area_um2']==36306 and i['w_um']==184.2 and i['h_um']==197.1
assert 'Netlists match' in open(M/'lvs128.log').read()
assert '10 violation' in open(M/'drc128.log').read()
k={(x['variant'],x['corner'],x['vid_mV']):x for x in r['kick']}
a=k[('anchor','tt27',5.0)]
assert abs(a['cm_peak_mV']-0.167)<0.01 and abs(a['delay_ns']-44.1)<2  # 093 replicate
for key in [('aslaid_pex','tt27',5.0),('aslaid_pex','ss105',5.0),('aslaid_pex','tt27',1.0)]:
    x=k[key]; assert x['correct'] and x['cm_peak_mV']<0.176,x
o={(x['variant'],x['corner'],x['vid_mV']):x for x in r['op']}
assert abs(o[('aslaid_pex','tt27',0.0)]['cm_V']-1.647)<0.01
assert abs(o[('aslaid_pex','ss105',0.0)]['cm_V']-1.646)<0.01
print('PROBE128 PASS',i['w_um'],i['h_um'],i['area_um2'],
      'aslaid kick CM tt/ss',round(k[('aslaid_pex','tt27',5.0)]['cm_peak_mV'],3),
      round(k[('aslaid_pex','ss105',5.0)]['cm_peak_mV'],3))
