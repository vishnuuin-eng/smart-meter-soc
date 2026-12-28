"""ZIP-alone probe (stdlib only): verify artifacts + headline verdicts."""
import json, pathlib, re, sys
M = pathlib.Path(__file__).parent
ok = True
def chk(name, cond):
    global ok; print(('PASS' if cond else 'FAIL'), name); ok = ok and cond
for f in ['bg119_notchbuf.gds','bg119_notchbuf_augmented.spice',
          'bg119_notchbuf_nofill.png','bg119_notchbuf_nofill.svg',
          'gen119_notchbuf.py','draw119_notchbuf.py','drc.log','lvs.log',
          'extracted.cir','info119_notchbuf.json','REPORT_NOTCHBUF119.md']:
    chk(f, (M/f).exists() and (M/f).stat().st_size > 0)
info = json.loads((M/'info119_notchbuf.json').read_text())
chk('bbox 386.5x296.7', info['width_um'] == 386.5 and info['height_um'] == 296.7)
chk('area 114676', info['area_um2'] == 114676)
chk('routing overlaps 0', info['routing_overlap_count'] == 0)
drc = (M/'drc.log').read_text()
rules = re.findall(r"'([A-Z0-9_.]+)'\s+:\s+\d+ violation", drc)
chk('DRC density-only ' + str(rules),
    set(rules) <= {'DCF.1a','DCF.1b','M1.4','M2.4','PL.8'} and len(rules) > 0)
chk('LVS match', 'Congratulations! Netlists match' in (M/'lvs.log').read_text())
aug = (M/'bg119_notchbuf_augmented.spice').read_text()
chk('pins 23', len(info['pins']) == 23 and '.subckt BG119_NOTCHBUF' in aug)
chk('caps 11', aug.count('cap_mim_2f0fF') == 11)
print('PROBE', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
