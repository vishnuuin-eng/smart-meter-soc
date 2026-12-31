#!/usr/bin/env python3
import pathlib, re, sys
root = pathlib.Path(__file__).parent
def count(p): return len(re.findall(r'^violation type:', (root/p).read_text(), re.M))
assert count('chip_pads.drc') == 118, count('chip_pads.drc')
assert count('run2/chip_pads.drc') == 115, count('run2/chip_pads.drc')
log = (root/'drt154_rerun9.log').read_text()
traj = [int(x) for x in re.findall(r'Number of violations = (\d+)', log)]
assert traj == [330,330,328,226,155,141,129,120,119,118], traj
log2 = (root/'drt154_run2_rerun4.log').read_text()
traj2 = [int(x) for x in re.findall(r'Number of violations = (\d+)', log2)]
assert traj2 == [171,171,171,116,115], traj2
assert 'ANT-0002] Found 31 net' in log2
print('probe154 PASS best=115 call1=118')
