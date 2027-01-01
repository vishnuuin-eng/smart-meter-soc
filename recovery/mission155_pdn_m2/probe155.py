#!/usr/bin/env python3
import pathlib, re
root = pathlib.Path(__file__).parent
def count(p): return len(re.findall(r'^violation type:', (root/p).read_text(), re.M))
assert count('drt155/chip_pads.drc') == 1
log = (root/'drt155/drt155.log').read_text()
traj = [int(x) for x in re.findall(r'Number of violations = (\d+)', log)]
assert traj == [5612,1354,1146,168,77,32,25,25,1,1], traj
assert 'ANT-0002] Found 25 net' in log
assert 'Total wire length = 5715851' in log
sta = (root/'sta155.log').read_text()
assert 'STA155 tt setup WNS 56.74098151933803' in sta
print('probe155 PASS best=1 traj=', traj)
