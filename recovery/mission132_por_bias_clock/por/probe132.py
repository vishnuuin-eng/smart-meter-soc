import json,pathlib,subprocess,sys
M=pathlib.Path(__file__).parent
py=pathlib.Path.home()/'workspace/tools/klayout030-venv/bin/python'
subprocess.run([str(py),str(M/'gen132.py')],check=True,capture_output=True)
info=json.load(open(M/'info132.json')); res=json.load(open(M/'sim/results132.json'))
assert info['area_um2']==37195 and info['w_um']==229.6 and info['h_um']==162.0
assert (M/'por132.gds').stat().st_size>100000
assert 'Netlists match' in (M/'lvs132.log').read_text()
drc=(M/'drc132.log').read_text()
for bad in ("'CO.","'M1.2","'DF.","'V3.","'PL."):
    assert bad not in drc,bad
assert 239<res['tt27_anchor']['por_assert_delta_mV']<458
assert abs(res['tt27_anchor']['bo_trip_up_V']-3.003)<0.01
print('probe132 PASS',info['w_um'],info['h_um'],info['area_um2'],
      res['tt27_anchor'])
