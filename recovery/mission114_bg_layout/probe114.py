"""ZIP-alone probe: verify artifacts + headline numbers from files."""
import json,pathlib,sys
M=pathlib.Path(__file__).parent
ok=True
def chk(name,cond):
 global ok; print(('PASS' if cond else 'FAIL'),name); ok=ok and cond
for f in ['bg114_core.gds','bg114_fill.gds','bg114_x2.gds',
          'bg114_core_nofill.svg','bg114_core_nofill.png','REPORT.md',
          'extracted_augmented.cir','magic_pex/bg114_magic_pex.spice']:
 chk(f,(M/f).exists() and (M/f).stat().st_size>0)
info=json.loads((M/'info114.json').read_text())
chk('core area 159746',info['core_area_um2']==159746)
chk('spine tracks 26',info['spine_tracks']==26)
chk('DRC fill SUCCESS','SUCCESS (0 violations)' in (M/'drc_fill.log').read_text())
chk('LVS match','Congratulations! Netlists match' in (M/'lvs_augmented.log').read_text())
chk('Magic DRC 0','Total DRC errors found: 0' in (M/'magic_pex/magic_pex.log').read_text())
chk('PEX caps 495',json.loads((M/'pex_caps.json').read_text())['n_caps']==495)
print('PROBE','PASS' if ok else 'FAIL'); sys.exit(0 if ok else 1)
