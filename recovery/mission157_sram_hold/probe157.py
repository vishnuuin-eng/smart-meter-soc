#!/usr/bin/env python3
import pathlib, re
root = pathlib.Path(__file__).parent
assert (root/'drt157x/chip_pads.drc').read_text() == ''
assert (root/'drt157x/antenna_after.rpt').read_text() == ''
def traj(name):
    return [int(x) for x in re.findall(r'Number of violations = (\d+)', (root/name).read_text())]
assert traj('drt157h.log') == [5545,1343,1225,217,97,29,27,25,25,0]
assert traj('drt157i.log') == [4022,482,390,2,1,1,0]
assert traj('drt157j.log') == [154,57,54,2,2,0]
assert traj('drt157x.log') == [68,68,68,44,0]
x = (root/'drt157x.log').read_text()
assert 'ANT-0002] Found 0 net violations' in x
assert 'Total wire length = 5505469' in x
assert 'Inserted 95 hold buffers' in (root/'eco157c.log').read_text()
for c, hold in [('tt','0.224986'),('ss','0.031769'),('ff','0.236345')]:
    log = (root/f'sta157x_{c}.log').read_text()
    assert hold in log and 'hold WNS 0.' in log, c
print('probe157 PASS DRT0 antenna0 hold PASS all corners')
