"""Flicker fnoicor=1 / k<=1.320 / chop residual arithmetic (analysis only).
Anchors: corrected noise grid (continuous-next-mission/task1-2): total ND budget
85dB@201mVpk/500Hz = 7.992471uVrms, non-flicker floor 3.25uV, flicker allowance
7.301855uV, f0 per condition, f1/f0~3.35-3.38. SNDR(k)=20log10(201mV/sqrt2 /
sqrt(3.25^2+(k*f0)^2) uV). Chop model: residual flicker ND = r*k*f0 (r = residual
fraction after chop+decimation, ripple/alias/injection NOT included -> optimistic)."""
import json, math, pathlib
M = pathlib.Path(__file__).parent
grid = {  # condition: (f0 uV, f1 uV) from task1-2 annex
 'ss125': (5.533462, 18.519), 'ss27': (5.138, None), 'ssm40': (4.862, None),
 'tt27': (4.803, 16.09)}
allow = math.sqrt(7.992471**2 - 3.25**2)
def sndr(flicker_uv):
    return 20*math.log10(201000/math.sqrt(2)/math.sqrt(3.25**2+flicker_uv**2))
out = {'allowance_uV': round(allow, 4), 'rows': {}}
for cond, (f0, f1) in grid.items():
    row = {'f0_uV': f0, 'k_max': round(allow/f0, 4),
           'SNDR_f0_dB': round(sndr(f0), 2),
           'SNDR_k1.32_dB': round(sndr(1.32*f0), 2)}
    if f1:
        row.update(f1_uV=f1, k_f1=round(f1/f0, 3), SNDR_f1_dB=round(sndr(f1), 2),
                   chop_r_max=round(allow/f1, 3),
                   chop_suppression_dB_needed=round(20*math.log10(f1/allow), 2),
                   sizing_area_factor_vs_kmax=round((f1/allow)**2, 2))
        for r in (0.4, 0.3, 0.2, 0.1):
            row[f'SNDR_chop_r{r}_dB'] = round(sndr(r*f1), 2)
    out['rows'][cond] = row
    print(cond, row)
# 20mV ceiling check with same ND
out['SNDR_20mV_f0_tt27_dB'] = round(20*math.log10(20000/math.sqrt(2)/
    math.sqrt(3.25**2+grid['tt27'][0]**2)), 2)
print('20mV f0 tt27', out['SNDR_20mV_f0_tt27_dB'])
json.dump(out, open(M/'flicker_results.json', 'w'), indent=1)
