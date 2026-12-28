"""ZIP-alone probe (stdlib only): verify artifacts + headline verdicts."""
import json, pathlib, re, sys
M = pathlib.Path(__file__).parent
ok = True
def chk(name, cond):
    global ok
    print(('PASS' if cond else 'FAIL'), name)
    ok = ok and cond
for f in ['bg118_dac.gds', 'bg118_dac_nofill.png', 'bg118_dac_nofill.svg',
          'bg118_dac_const_augmented.spice',
          'bg118_dac_ptat_augmented.spice', 'REPORT_DAC.md',
          'gen118_dac.py', 'draw118_dac.py', 'run_verify118_dac.sh',
          'drc_const.log', 'drc_ptat.log', 'lvs_const.log',
          'lvs_ptat.log', 'extracted_const.cir', 'extracted_ptat.cir']:
    chk(f, (M/f).exists() and (M/f).stat().st_size > 0)
info = json.loads((M/'info118_dac.json').read_text())
for k in ('const', 'ptat'):
    c = info[k]
    chk(f'{k} area=w*h', abs(c['area_um2']-c['w_um']*c['h_um']) < 2)
    chk(f'{k} no warnings', c['warnings'] == [])
comb = info['combined_stacked']
chk('combined h = const+ptat+10',
    abs(comb['h_um']-(info['const']['h_um']+info['ptat']['h_um']+10)) < 0.1)
chk('combined w = max cell w',
    abs(comb['w_um']-max(info['const']['w_um'],
                         info['ptat']['w_um'])) < 0.1)
DENSITY = {'DCF.1a', 'DCF.1b', 'M1.4', 'M2.4', 'M3.4', 'M4.4', 'MT.3',
           'PL.8'}
for k in ('const', 'ptat'):
    log = (M/f'drc_{k}.log').read_text()
    rules = set(re.findall(r"'\s*([A-Z][A-Z0-9.]*[a-z]?)\s*'\s*:\s*\d+ "
                           r"violation", log))
    chk(f'DRC {k} density-only {sorted(rules)}',
        bool(rules) and rules <= DENSITY)
    chk(f'LVS {k} match',
        'Congratulations! Netlists match' in (M/f'lvs_{k}.log').read_text())
aug = (M/'bg118_dac_const_augmented.spice').read_text()
chk('const Rref L4514', 'L=4514U' in aug)
chk('const XCgp 160x25', 'l=160u w=25u' in aug)
chk('const stand W88.23', 'w=88.23u l=6u' in aug)
augp = (M/'bg118_dac_ptat_augmented.spice').read_text()
chk('ptat stand 13.13/40', 'w=13.13u l=40u' in augp)
print('PROBE', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
