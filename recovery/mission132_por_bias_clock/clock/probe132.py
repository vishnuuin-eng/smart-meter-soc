import json,pathlib
M=pathlib.Path(__file__).parent
info=json.load(open(M/'info132.json')); res=json.load(open(M/'sim/results132.json'))
assert info['area_um2']==39370 and info['devices']==122
assert info['ports']==['m','en','vdd','vss','v16','cmdA','cmdA_b','cmdB','cmdB_b','divA','divA_b','divB','divB_b','chbr','chbr_b','pb','nb']
assert len(info['caps'])==15
assert 'Netlists match' in (M/'lvs132.log').read_text()
drc=(M/'drc132.log').read_text()
assert '14 violation' in drc and 'M1.2a' not in drc.split('DRC RESULT')[1]
tt=res['tt27_pexest']
assert 20<tt['rise']['divA_rel_ns']<27 and 70<tt['rise']['divB_rel_ns']<82
assert all(v==0.0 for v in res['tt27_en0_pexest']['final'].values())
assert (M/'clk132.gds').stat().st_size>100000
assert (pathlib.Path.home()/'workspace/clk132_nofill.png').exists()
print('probe132 PASS',info['w_um'],info['h_um'],info['area_um2'],
      'tt pexest divA/divB',tt['rise']['divA_rel_ns'],tt['rise']['divB_rel_ns'])
