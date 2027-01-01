#!/usr/bin/env python3
import pathlib, re
root = pathlib.Path(__file__).parent
assert (root/'drt156o/chip_pads.drc').read_text() == ''
assert (root/'drt156o/antenna_after.rpt').read_text() == ''
log = (root/'drt156o.log').read_text()
traj = [int(x) for x in re.findall(r'Number of violations = (\d+)', log)]
assert traj == [84,52,47,4,4,0], traj
assert 'ANT-0002] Found 0 net violations' in log
assert 'Total wire length = 5692368' in log
j = (root/'drt156j.log').read_text()
assert [int(x) for x in re.findall(r'Number of violations = (\d+)', j)] == [54,54,54,0]
n = (root/'drt156n.log').read_text()
assert 'ANT-0002] Found 3 net violations' in n
for c, wns in [('tt','54.7276'),('ss','49.5884'),('ff','57.0474')]:
    assert wns in (root/f'sta156_{c}.log').read_text(), c
print('probe156 PASS DRT0 antenna0 traj=', traj)
