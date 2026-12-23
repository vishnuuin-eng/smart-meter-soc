# AEIC-GF180 MISSION015 CONDITIONAL_PASS (production NOT approved)
Heads at start smart dbf1ea4 AEIC 5f11705. Sims chopper 24/24, PGA 18/18 counted (9 valid, invalid preserved), MC 0 (gate correctly OFF at start; nominal precondition now met on D but excursion risk blocks MC/adoption). Reserved gates preserved. Blockers 12 parents open / 0 retired.
## Table
|Blocker|Previous|New|Evidence|Verdict|
|Chopper|4/5 corners, ff-40 +793 FAIL, ss fold 0.121V|Rnb45k+branch w3+pcas m24+branch chop delayed +300ns: tt-234 ff125-295 ss125-183 ss-40-92 ff-40+291 uV, fold>=0.320V all corners, gain ss-40 74.0dB|TRANSISTOR_SIM|PASS screen, FAIL qualification (fold excursion 3.44-3.49V ff, |Vgd|~3.49V rating risk)|
|PGA servo/flicker|fixed trim FAIL corners, f1 3/4 FAIL|MOS bipolar packet DAC 10b + sampled servo PASS screen, intercept <1LSB, quant resid <=0.56uV/us; f1 SNDR20 tt84.63 ss12583.65 ss-40 84.57 FAIL, ff-40 85.30 marginal est|TRANSISTOR_SIM+EST|FAIL flicker retained, CHOPPED_NOISE_BLOCKED|
|MC|protocol gated OFF|n=30 pre-registered ff-40/ss-40, not run; sigma budget warning |Dnom|<=200 advisory|OFFLINE|BLOCKED pending excursion disposition|
|ADC20mV/AFE/FW|FAIL/PASS-isolated|unchanged|EST/LAYOUT/BUILD|FAIL retained|
## A chip
Mechanism: nb raise alone catastrophic (fold switch-current limited); wider switch collapses na; pcas resize restores fold; relative chop timing (+300ns branch) is lever, both-delayed fails. ss power +17% restored bias. PGA: blanked acquisition, fractional servo state, offset feedback mandatory; leakage pause budget <=2.4us.
## B AEIC
R9 opposite-corner/sign-flip compensation gate seeded 12/12, KB-CHOP-006, registry 15->16, tests 20/20. CPA UNKNOWN.
Next: fold excursion mitigation (offset sweep/clamp) + rating disposition, area ledger, then MC n=30; PGA ss125 flicker combined lever / foundry fnoicor; sensor scaling freeze owner.
