"""ZIP-alone probe (stdlib only): verify artifacts + headline verdicts."""
import json, pathlib, re, sys
M = pathlib.Path(__file__).parent
ok = True
def chk(name, cond):
    global ok; print(('PASS' if cond else 'FAIL'), name); ok = ok and cond
for f in ['bg118_notchbuf.gds','bg118_notchbuf_augmented.spice',
          'bg118_notchbuf_nofill.png','bg118_notchbuf_nofill.svg',
          'gen118_notchbuf.py','draw118_notchbuf.py','drc.log','lvs.log',
          'extracted.cir','info118_notchbuf.json','REPORT_NOTCHBUF.md']:
    chk(f, (M/f).exists() and (M/f).stat().st_size > 0)
info = json.loads((M/'info118_notchbuf.json').read_text())
chk('bbox 447.8x329.0', info['width_um'] == 447.8 and info['height_um'] == 329.0)
chk('area 147326', info['area_um2'] == 147326)
chk('routing overlaps 0', info['routing_overlap_count'] == 0)
drc = (M/'drc.log').read_text()
rules = re.findall(r"'([A-Z0-9_.]+)'\s+:\s+\d+ violation", drc)
chk('DRC density-only ' + str(rules),
    set(rules) <= {'DCF.1a','DCF.1b','M1.4','M2.4','PL.8'} and len(rules) > 0)
chk('LVS match', 'Congratulations! Netlists match' in (M/'lvs.log').read_text())
aug = (M/'bg118_notchbuf_augmented.spice').read_text()
chk('pins 23', len(info['pins']) == 23 and '.subckt BG118_NOTCHBUF' in aug)
chk('caps 11', aug.count('cap_mim_2f0fF') == 11)
print('PROBE', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
