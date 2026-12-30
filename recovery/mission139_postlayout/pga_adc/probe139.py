#!/usr/bin/env python3
"""Mission139 probe: verify results.json gates + artifacts exist. Exit 1 on FAIL."""
import json, pathlib, sys
M = pathlib.Path(__file__).parent
d = json.load(open(M/'results.json'))
fails = []
def chk(name, cond, detail=''):
    print(('PASS' if cond else 'FAIL'), name, detail)
    if not cond: fails.append(name)
for f in ('REPORT.md','results.json','sim139.py','analyze139.py',
          'magic_pex/pga134_magic_pex.spice','magic_pex/int1_134_magic_pex.spice',
          'magic_pex/int2_134_magic_pex.spice','magic_pex/comp134_magic_pex.spice'):
    chk('exists '+f, (M/f).exists() and (M/f).stat().st_size>0)
a = d['pga_anchor']['pex134_ss105_3v0']
chk('pga ss105 gain +-2%', abs(a['gain_err_pct'])<=2, a['gain_err_pct'])
chk('pga ss105 asym <=0.5%', a['asym_pct']<=0.5, a['asym_pct'])
if 'pga_pvt_summary' in d:
    s = d['pga_pvt_summary']
    chk('pga PVT 9/9', s['pass_gain_asym']=='9/9', s['pass_gain_asym'])
if 'pga_mc_summary' in d:
    s = d['pga_mc_summary']
    chk('pga MC gain 16/16', s['pass_gain']=='16/16', s['pass_gain'])
    chk('pga MC asym 16/16', s['pass_asym']=='16/16', s['pass_asym'])
if 'pga_fold_mc_summary' in d:
    chk('fold MC 16/16 <=0.55uV', d['pga_fold_mc_summary']['n_pass_0p55']==16,
        d['pga_fold_mc_summary']['max'])
if 'sndr20_rollup_E' in d:
    chk('SNDR20 BG39 >=85dB [E]', d['sndr20_rollup_E']['cases']['BG39uV']['sndr20_dB']>=85,
        d['sndr20_rollup_E']['cases']['BG39uV']['sndr20_dB'])
if 'comp_mc_summary' in d:
    s = d['comp_mc_summary']
    chk('comp kick MC max <=0.176mV', s['kick5m_cm_peak_mV']['max']<=0.176, s['kick5m_cm_peak_mV']['max'])
    chk('comp decision 1mV 16/16', s['kick1m_correct']=='16/16', s['kick1m_correct'])
print('PROBE', 'FAIL '+str(fails) if fails else 'ALL PASS')
sys.exit(1 if fails else 0)
