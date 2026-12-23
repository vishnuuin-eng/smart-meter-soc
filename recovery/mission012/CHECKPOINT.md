# AEIC-GF180-AUTONOMOUS-MISSION-012 CONDITIONAL_PASS (production NOT approved)
Heads reconciled smart 9630080 AEIC 8771e6e verified remote before work. Analog sims 24/24, FW cap-1 retry 1/1.
## A. Smart-meter chip
- Chopper: MOS TG switches FAIL catastrophic (tt -12.44mV, ff-40 -21.30, ss-40 +132.4; small TG +19.76mV) - SM011 ideal-switch PASS not realizable as drawn, switch architecture redesign P0. Poly-R +-20% worst-direction PASS; foundry mismatch MC samples PASS but shift 89-169uV > ff-40 margin 66uV, yield NOT qualified; inI1.5 -18% power PASS 3 corners, ss-40 margin 26uV binding.
- PGA: corrected Cf1p gain 8.000 measured, nd est 0.527uV SNDR20 est 86.6dB tt (85.4 ss125), fnoicor=1 est 84.7 FAIL; SM011 85.8 rescale refuted. Digital servo FAIL as drawn: intrinsic chop drift 514uV/us dominates leakage, correction every 0.19us needed. Reset startup PASS ideal switch. CHOPPED_NOISE_BLOCKED/SNDR_NOT_QUALIFIED retained.
- Physical: chop_sw_array layout Magic DRC0 hier+flat, netgen LVS PASS unique, PEX cap-only, 1268.8um2/ch, Ron1.40k stated bias; KLayout foundry BLOCKED heap crash. OptionC margins unchanged reserve-90% -4.511k FAIL, no closure.
- FW integrated size RESOLVED measured 16016B delta+1298 gate margin -1271 FAIL reserve 368B=2.25%; sec_provision 478B measured excluded cost. GET overlay net est 2224-2294B clears alone (needs own cap). POR raw/gated separate, POR42 reserved.
- Blockers 12 parents open, 0 retired.
## B. AEIC reusable capability
Prospective gate + R6 claim discipline: seeded defects 5/5, FP 0/6, CPA/sims-avoided UNKNOWN. Agent contracts diagnosis/architecture/sizing tested, 576-case analytic holdout 576/576 vs naive 12/576, abstention 4/4; analytic only, OOD FAIL retained, no learning claim. Knowledge registry 7 entries with limits/invalidation. Tests 13/13.
## Next queue
1. Chopper switch architecture redesign (dummy/bootstrap/bottom-plate/level-shift) bounded screen.
2. PGA drift compensation/continuous servo + flicker; cyclostationary noise method.
3. MC n>=30 ff-40/ss-40, inI1.5 corner completion; GET overlay FW cap; sensor scaling freeze owner.
