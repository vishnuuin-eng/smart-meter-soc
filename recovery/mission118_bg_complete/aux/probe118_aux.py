"""Stdlib-only probe: verify info118_aux.json against delivered files."""
import json, pathlib, re, struct, sys
M = pathlib.Path(__file__).parent
ok = True
def chk(name, cond):
    global ok
    print(('PASS' if cond else 'FAIL'), name); ok = ok and bool(cond)
for f in ['bg118_aux.gds','bg118_aux_augmented.spice','bg118_aux_nofill.png',
          'bg118_aux_nofill.svg','drc_aux.log','lvs_aux.log','magic_drc.log',
          'extracted_aux.cir','REPORT_AUX.md','gen118_aux.py']:
    chk(f, (M/f).exists() and (M/f).stat().st_size > 0)
info = json.loads((M/'info118_aux.json').read_text())
bb = info['bbox_um']
chk('bbox 280.8x255.2', abs((bb[2]-bb[0])-280.8) < 0.01 and abs((bb[3]-bb[1])-255.2) < 0.01)
chk('area=width*height', info['area_um2'] == round(info['width_um']*info['height_um']))
chk('area 71660', info['area_um2'] == 71660)
chk('aspect 1.10', abs(info['aspect_ratio']-1.10) < 0.01)
chk('devices 61=38+23', info['device_count'] == 61
    and info['active_device_count'] + info['dummy_device_count'] == 61)
caps = {c['name']: c for c in info['cap_list']}
chk('cap values pF', [caps[n]['cap_pf'] for n in
    ('Cvref','Cpg','Cnb','Cnt1','Cnt2','Cst')] == [7.0,3.0,1.0,20.0,20.0,0.25])
chk('cap area=w*h', all(c['area_um2'] == c['w_um']*c['h_um'] for c in caps.values()))
gds = (M/'bg118_aux.gds').read_bytes()
chk('GDS cell BG118_AUX', b'BG118_AUX' in gds)
aug = (M/'bg118_aux_augmented.spice').read_text()
dev_lines = [l for l in aug.splitlines() if re.match(r'[MRC][A-Za-z]', l)]
chk('augmented device lines=61', len(dev_lines) == info['device_count'])
chk('augmented pins', '.subckt BG118_AUX vdd vss vref nt1 nt2 pg nb vbc' in aug)
ext = (M/'extracted_aux.cir').read_text()
chk('extracted caps exact', all(s in ext for s in
    ['1e-12 cap_mim_2f0fF','3e-12 cap_mim_2f0fF','2e-11 cap_mim_2f0fF',
     '7e-12 cap_mim_2f0fF']))
chk('extracted Rseedpg 1000u', 'ppolyf_u_3k L=1000U W=1U' in ext)
chk('DRC geometry clean, 11 density', 'Geometry violations: 0' in (M/'drc_aux.log').read_text()
    and 'FAILURE (11 violation' in (M/'drc_aux.log').read_text())
chk('LVS match', 'Congratulations! Netlists match' in (M/'lvs_aux.log').read_text())
chk('Magic DRC 0', 'Total DRC errors found: 0' in (M/'magic_drc.log').read_text())
png = (M/'bg118_aux_nofill.png').read_bytes()
chk('PNG signature', png[:8] == b'\x89PNG\r\n\x1a\n')
pw, ph = struct.unpack('>II', png[16:24])
chk('PNG dims ~3px/um', abs(pw-842) <= 2 and abs(ph-765) <= 2)
chk('SVG dims', '280.8x255.2um' in (M/'bg118_aux_nofill.svg').read_text())
print('PROBE', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
