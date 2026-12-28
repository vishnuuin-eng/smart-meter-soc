"""ZIP-alone probe: verify artifacts + headline numbers from files."""
import json,pathlib,sys
M=pathlib.Path(__file__).parent
ok=True
def chk(name,cond):
 global ok; print(('PASS' if cond else 'FAIL'),name); ok=ok and cond
for f in ['bg113_core.gds','bg113_fill.gds','bg113_x2.gds',
          'bg113_core_nofill.svg','bg113_core_nofill.png','REPORT.md',
          'extracted_augmented.cir','magic_pex/bg113_magic_pex.spice']:
 chk(f,(M/f).exists() and (M/f).stat().st_size>0)
info=json.loads((M/'info113.json').read_text())
chk('core area 342951',info['core_area_um2']==342951)
chk('DRC fill SUCCESS','SUCCESS (0 violations)' in (M/'drc_fill.log').read_text())
chk('LVS match','Congratulations! Netlists match' in (M/'lvs_augmented.log').read_text())
chk('Magic DRC 0','Total DRC errors found: 0' in (M/'magic_pex/magic_pex.log').read_text())
chk('PEX caps',json.loads((M/'pex_caps.json').read_text())['n_caps']==634)
chk('schem sim 1.1904','1.190442' in (M/'schem_op_tt27.log').read_text())
print('PROBE', 'PASS' if ok else 'FAIL'); sys.exit(0 if ok else 1)
