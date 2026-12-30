#!/usr/bin/env python3
"""Standalone probe: verify Mission145 headline numbers from bundled logs."""
import re, sys
log = open('run145_stage2j.log').read()
grt = open('grt145_congestion.txt').read()
checks = []
def chk(name, cond):
    checks.append((name, bool(cond)))
chk('density 0.540', 'Minimum Feasible Density        0.5400' in log)
chk('GRT congestion 371', re.search(r'Total\s+1979418\s+662650\s+33.48%\s+3 /  8 / 371', grt))
chk('wirelength 6764352', 'Total wirelength: 6764352' in grt)
chk('DRT iter0 4462', 'Completing 100% with 4462 violations' in log)
chk('slow packed 663', 'PACK145 placed 663 failed 0' in open('pack145.log').read())
for n, ok in checks:
    print(('PASS' if ok else 'FAIL'), n)
print('PROBE145', 'PASS' if all(o for _, o in checks) else 'FAIL')
sys.exit(0 if all(o for _, o in checks) else 1)
