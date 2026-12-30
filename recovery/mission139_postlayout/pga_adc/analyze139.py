#!/usr/bin/env python3
"""Mission139 analysis: gate summary + SNDR20 roll-up [E] from results139_partial.json"""
import json, math, pathlib
import numpy as np
M = pathlib.Path(__file__).parent
d = json.load(open(M/'results139_partial.json'))
out = {'pex_caps': d['pex_caps']}
def stats(vals):
    a = np.array(vals, float)
    return dict(n=len(a), mean=round(float(a.mean()),4), sd=round(float(a.std(ddof=1)),4) if len(a)>1 else 0,
                min=round(float(a.min()),4), max=round(float(a.max()),4),
                vals=[round(float(x),4) for x in a])
if 'pga_anchor' in d: out['pga_anchor'] = d['pga_anchor']
if 'pga_pvt' in d:
    out['pga_pvt'] = d['pga_pvt']
    rows = [v for v in d['pga_pvt'].values() if 'gain_err_pct' in v]
    out['pga_pvt_summary'] = dict(
        n=len(rows), gain_err_range=[min(r['gain_err_pct'] for r in rows), max(r['gain_err_pct'] for r in rows)],
        asym_max=max(r['asym_pct'] for r in rows),
        offset_range_uV=[min(r['offset_uV_inref'] for r in rows), max(r['offset_uV_inref'] for r in rows)],
        ripple_max_mVpp=max(max(r['ripple_mVpp']) for r in rows),
        idd_range_mA=[min(min(r['idd_mA']) for r in rows), max(max(r['idd_mA']) for r in rows)],
        pass_gain_asym=f"{sum(abs(r['gain_err_pct'])<=2 and r['asym_pct']<=0.5 for r in rows)}/{len(rows)}")
if 'pga_mc' in d:
    rows = [r for r in d['pga_mc'] if 'gain_err_pct' in r]
    out['pga_mc'] = d['pga_mc']
    out['pga_mc_summary'] = dict(
        gain_err_pct=stats([r['gain_err_pct'] for r in rows]),
        asym_pct=stats([r['asym_pct'] for r in rows]),
        offset_uV=stats([r['offset_uV_inref'] for r in rows]),
        pass_gain=f"{sum(abs(r['gain_err_pct'])<=2 for r in rows)}/{len(rows)}",
        pass_asym=f"{sum(r['asym_pct']<=0.5 for r in rows)}/{len(rows)}")
if 'pga_noise' in d:
    out['pga_noise'] = d['pga_noise']
    mc = [r for r in d['pga_noise'] if r.get('seed') and 'fold_uV' in r]
    if mc:
        s = stats([r['fold_uV'] for r in mc])
        s['n_pass_0p55'] = int(sum(r['fold_uV']<=0.55 for r in mc))
        s['yield_gauss_E'] = round(0.5*(1+math.erf((0.55-s['mean'])/(s['sd']*math.sqrt(2)))),4) if s['sd'] else None
        out['pga_fold_mc_summary'] = s
for k in ('int1','int2','comp','comp_mc'):
    if k in d: out[k] = d[k]
if 'comp_mc' in d:
    ops = [r for r in d['comp_mc']['op'] if 'diff_mV' in r]
    # preamp gain from nominal ss105 op vid5 (diff_mV/5) if present
    gain = None
    if 'comp' in d:
        nom = [r for r in d['comp']['op'] if r.get('corner')=='ss' and r.get('vid_mV')==5.0 and 'diff_mV' in r]
        nom0 = [r for r in d['comp']['op'] if r.get('corner')=='ss' and r.get('vid_mV')==0.0 and 'diff_mV' in r]
        if nom and nom0: gain = (nom[0]['diff_mV']-nom0[0]['diff_mV'])/5.0
    out['comp_mc_summary'] = dict(
        preamp_gain_ss105=round(gain,3) if gain else None,
        op_diff_mV=stats([r['diff_mV'] for r in ops]),
        offset_inref_mV=stats([r['diff_mV']/gain for r in ops]) if gain else None,
        kick5m_cm_peak_mV=stats([r['cm_peak_mV'] for r in d['comp_mc']['kick5m'] if 'cm_peak_mV' in r]),
        kick5m_correct=f"{sum(r.get('correct',False) for r in d['comp_mc']['kick5m'])}/{len(d['comp_mc']['kick5m'])}",
        kick1m_correct=f"{sum(r.get('correct',False) for r in d['comp_mc']['kick1m'])}/{len(d['comp_mc']['kick1m'])}",
        kick1m_cm_peak_mV=stats([r['cm_peak_mV'] for r in d['comp_mc']['kick1m'] if 'cm_peak_mV' in r]))
# SNDR20 roll-up [E]: 20mVpk signal, Mission103/109 method.
# total_inref^2 = fold^2 + other^2 + (BG_uV/1.216V * 14.142mVrms)^2 ; other=0.413uV [103, retained U post-layout]
fold = None
if 'pga_noise' in d:
    r = [x for x in d['pga_noise'] if x['name']=='noise139_pex_ss105']
    if r: fold = r[0]['fold_uV']
if fold:
    sndr = {}
    for bg in (33, 36, 38.9, 39):
        bg_term = bg/1.216*14.142/1000  # uV inref
        tot = math.sqrt(fold**2 + 0.413**2 + bg_term**2)
        sndr[f'BG{bg}uV'] = dict(bg_term_uV=round(bg_term,4), total_uV=round(tot,4),
                                  sndr20_dB=round(20*math.log10(14142/tot),2))
    out['sndr20_rollup_E'] = dict(fold_uV_ss105_pex=fold, other_uV=0.413,
                                  method='Mission103/109: RSS fold+other+BG multiplicative (BG/1.216*14.142mVrms), 20mVpk',
                                  cases=sndr)
json.dump(out, open(M/'results.json','w'), indent=1)
print(json.dumps({k:v for k,v in out.items() if 'summary' in k or 'rollup' in k}, indent=1))
