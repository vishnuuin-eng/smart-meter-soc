"""Stdlib-only probe: verify info119_aux.json against delivered files."""
import json, pathlib, re, struct, sys
M = pathlib.Path(__file__).parent
ok = True
def chk(name, cond):
    global ok
    print(('PASS' if cond else 'FAIL'), name); ok = ok and bool(cond)
for f in ['bg119_aux.gds', 'bg119_aux_augmented.spice', 'bg119_aux_nofill.png',
          'bg119_aux_nofill.svg', 'drc_aux.log', 'lvs_aux.log', 'magic_drc.log',
          'extracted_aux.cir', 'REPORT_AUX119.md', 'gen119_aux.py',
          'PEX_AUX119.md', 'pex_caps.spice', 'sim119_pex.log']:
    chk(f, (M / f).exists() and (M / f).stat().st_size > 0)
info = json.loads((M / 'info119_aux.json').read_text())
bb = info['bbox_um']
chk('bbox 266.0x202.4', abs((bb[2]-bb[0])-266.0) < 0.01 and abs((bb[3]-bb[1])-202.4) < 0.01)
chk('area 53838', info['area_um2'] == 53838)
chk('aspect 1.314', abs(info['aspect_ratio']-1.314) < 0.01)
chk('devices 61=38+23', info['device_count'] == 61
    and info['active_device_count'] + info['dummy_device_count'] == 61)
caps = {c['name']: c for c in info['cap_list']}
chk('cap values pF', [caps[n]['cap_pf'] for n in
    ('Cvref', 'Cpg', 'Cnb', 'Cnt1', 'Cnt2', 'Cst')] == [7.0, 3.0, 1.0, 20.0, 20.0, 0.25])
gds = (M / 'bg119_aux.gds').read_bytes()
chk('GDS cell BG119_AUX', b'BG119_AUX' in gds)
aug = (M / 'bg119_aux_augmented.spice').read_text()
dev_lines = [l for l in aug.splitlines() if re.match(r'[MRC][A-Za-z]', l)]
chk('augmented device lines=61', len(dev_lines) == info['device_count'])
ext = (M / 'extracted_aux.cir').read_text()
chk('extracted caps exact', all(s in ext for s in
    ['1e-12 cap_mim_2f0fF', '3e-12 cap_mim_2f0fF', '2e-11 cap_mim_2f0fF',
     '7e-12 cap_mim_2f0fF']))
chk('extracted Rseedpg 1000u', 'ppolyf_u_3k L=1000U W=1U' in ext)
chk('DRC geometry clean, 9 density', 'Geometry violations: 0' in (M / 'drc_aux.log').read_text()
    and 'FAILURE (9 violation' in (M / 'drc_aux.log').read_text())
chk('LVS match', 'Congratulations! Netlists match' in (M / 'lvs_aux.log').read_text())
chk('Magic honest segfault', 'SEGFAULT' in (M / 'magic_drc.log').read_text())
chk('PEX 26 caps 938.6fF', '26 lumped net caps' in (M / 'PEX_AUX119.md').read_text()
    and '938.6 fF' in (M / 'PEX_AUX119.md').read_text())
chk('sim pex stb final', 'stb_final' in (M / 'sim119_pex.log').read_text())
png = (M / 'bg119_aux_nofill.png').read_bytes()
chk('PNG signature', png[:8] == b'\x89PNG\r\n\x1a\n')
pw, ph = struct.unpack('>II', png[16:24])
chk('PNG dims ~3px/um', abs(pw-798) <= 2 and abs(ph-607) <= 2)
chk('SVG dims', '266.0x202.4um' in (M / 'bg119_aux_nofill.svg').read_text())
print('PROBE', 'PASS' if ok else 'FAIL')
sys.exit(0 if ok else 1)
