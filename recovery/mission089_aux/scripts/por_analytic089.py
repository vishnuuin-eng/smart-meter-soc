#!/usr/bin/env python3
"""POR analytic checks only. NO POR42 decks, no ngspice. Inputs are recorded
measured values cited in report (CHV26, 048, 054, 056, 061)."""
import json,os
OUT=os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission089_aux")
r={}
# L1 raw nb overshoot vs 50mV gate [M CHV26]
r["L1_nb_overshoot_mV"]={"typ":332.2,"ss":406.7,"ff":374.6,"gate":50,
  "exceedance_x":{k:round(v/50,2) for k,v in [("typ",332.2),("ss",406.7),("ff",374.6)]}}
# vref peak: old BG (CHV26) vs bg061 diode-floor [M 061] vs L5 band top 1.276
r["vref_peak_V"]={"chv26_old_bg":[2.32,2.73],"bg061_donly_worst_ssm40_200u":1.252,
  "bg061_tt_ramps_max":1.218,"L5_band":[1.156,1.276],
  "bg061_margin_to_L5_top_mV":round((1.276-1.252)*1e3,1),
  "note":"bg061 fixes vref overshoot on tested ramps/corners; nb overshoot with bg061 feed NOT measured - L1 verdict unchanged"}
# L5 window width vs metering accuracy: +-60mV on 1.216 = +-4.93%
r["L5_window_pct"]=round(60/1216*100,2)
# Dwell L6=20us uninterrupted in-band vs measured settle-to-accuracy times [M]
settle={"048_Cpg50_settle1pct_ssm40_us":24,"054_Cvref47_settle_ssm40_us":193,
        "056_blanking_estimate_us":300,"048_Cpg20_settle01pct_20u_ramp_us":22}
r["settle_vs_L6_dwell"]={k:{"us":v,"x_L6_20us":round(v/20,1)} for k,v in settle.items()}
r["dwell_gap"]="L6 dwell starts at in-band entry (L5 +-4.93% window), not at accuracy settle; "
r["dwell_gap"]+="a vref entering 1.276V early can complete 20us dwell while still >0.1% from final if "
r["dwell_gap"]+="accuracy settle is 193-300us (Cvref47/ss-40). Dwell must be max(20us, t_settle_accuracy - t_inband_entry) "
r["dwell_gap"]+="or window tightened to accuracy band; t_inband_entry not recorded in 054/056/061 decks [U]."
# nb fixed-window impossibility [M chv finals]
finals={"typ":1.459,"ss":1.683,"ff":1.235}
r["nb_finals_V"]=finals; r["nb_final_spread_mV"]=round((max(finals.values())-min(finals.values()))*1e3)
r["nb_fixed_window"]="spread 448mV >> 100mV (+-50) window: fixed absolute nb window cannot pass all corners; tracking replica or settle+vref+dwell required [P]"
# L7 comparator budget: threshold=50-|offset|-hyst/2-|ref err|; brackets 0/5/10mV
r["L7_threshold_mV"]={f"offset{h}_hyst{h}":50-h-h/2 for h in (0,5,10)}
# Kickback charge from 050 [M]: 18.6mV into 2pF
r["kick_charge_fC"]=round(18.6e-3*2e-12*1e15,1)
r["kick_cm_vs_cnode_mV_E"]={f"{c}pF":round(37.2/c,1) for c in (2,5,10,20)}  # Q/C, Q=37.2fC
# LDO: what PSRR-min gap means in volts: 100mVpp supply ripple -> output
import math
r["ldo_ripple_transfer_mVpp_per_100mVpp"]={f"{d}dB":round(100*10**(-d/20),1) for d in (7,9,16.4,20.3,40)}
json.dump(r,open(f"{OUT}/results/por_analytic089.json","w"),indent=1)
print(json.dumps(r,indent=1))
