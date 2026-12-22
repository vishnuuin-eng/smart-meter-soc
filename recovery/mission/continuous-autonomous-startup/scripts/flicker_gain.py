#!/usr/bin/env python3
"""Offline flicker-k + 20mV gain-ranging arithmetic. 0 decks.
Anchors [M/record]: SNDR 88.11dB f0 / ~78.7 f1 @201mVpk, 500Hz;
corrected noise-grid k_max=1.319582 (ss/125C), closure k<=1.320;
20mV ceiling 72.77dB; candB flicker ND 4.76uV, non-flicker ~3.25-3.29uV."""
import math, json, os
E=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def sndr(amp_mv, nd_uv): return 20*math.log10(amp_mv*1e-3/math.sqrt(2)/(nd_uv*1e-6))
def nd_budget(amp_mv, db=85): return amp_mv*1e-3/math.sqrt(2)/10**(db/20)*1e6
out={}
out['nd_budget_uv']={'201mV':nd_budget(201),'20mV':nd_budget(20)}
out['nd_from_sndr_uv']={'88.11dB@201':nd_budget(201,88.11),'72.77dB@20_ceiling':nd_budget(20,72.77)}
# k = flicker ND multiplier vs f0 model. tt illustration with candB decomposition;
# binding closure is ss/125 k_max=1.319582 from corrected grid (not re-derived here).
out['k_table_tt_illustrative']={str(k):{'nd_uv':math.sqrt(3.29**2+(k*4.76)**2),
    'sndr201_db':sndr(201,math.sqrt(3.29**2+(k*4.76)**2))} for k in (1,1.32,2,3.38)}
out['k_closure']={'k_max_ss125':1.319582,'f1_k':3.38,'nd_excess_factor':3.38/1.32,
  'psd_excess_factor':(3.38/1.32)**2,'db_excess':20*math.log10(3.38/1.32)}
# Ideal preamp gain G before ADC: ADC ND 5.59uV (from 88.11dB) /G, preamp ND adds.
out['preamp_gain']={f'G{G}_pre{p}uV':{'nd_uv':math.sqrt((5.59/G)**2+p**2),
  'sndr20_db':sndr(20,math.sqrt((5.59/G)**2+p**2))}
  for G in (2,4,8,10,16) for p in (0,0.3,0.5)}
# In-modulator ranging: a=Cs/Cf, NG=(Cs+Cd+Cf)/Cf, OTA noise input-ref ~ NG/a * e_n.
# Baseline Cs=Cd=2p Cf=4p. Improvement vs baseline only; asymptote NG/a->1.
rows={}
for Cs,Cd in [(2,2),(4,2),(8,2),(16,2),(8,1),(16,1),(16,0.5),(32,0.25)]:
    a=Cs/4; ng=(Cs+Cd+4)/4
    rows[f'Cs{Cs}p_Cd{Cd}p']={'a':a,'NG':ng,'NG_over_a':ng/a,
      'ota_noise_improv_db':20*math.log10(4.0/(ng/a)),'fs_shrink_x':Cs/Cd}  # (Cd/Cs) vs baseline 1
out['cs_cd_ranging']=rows
out['needed_db']={'20mV_current67.9_to85':85-67.9,'ceiling72.77_to85':85-72.77}
json.dump(out,open(f"{E}/flicker_gain.json","w"),indent=1)
print(json.dumps(out,indent=1))
assert abs(out['nd_budget_uv']['201mV']-7.99)<0.01
assert abs(out['nd_from_sndr_uv']['72.77dB@20_ceiling']-3.25)<0.01
assert out['preamp_gain']['G8_pre0.3uV']['sndr20_db']>85
assert out['preamp_gain']['G8_pre0.5uV']['sndr20_db']<85
assert 9<rows['Cs16p_Cd2p']['ota_noise_improv_db']<10 and rows['Cs16p_Cd2p']['fs_shrink_x']==8
print('ALL CHECKS PASS')
