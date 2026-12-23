# SM-RECOVERY-011 CONDITIONAL_PASS (chopper all-corner schematic PASS; PGA/AFE/FW FAILs retained, production NOT approved)
Owner approvals executed: Option C pilot, 20mV/85dB preserved, cap-2 FW. Sims 24/24 analog shared cap. Hard gates preserved.
## A. Smart-meter chip improved
- Chopper bias tracking: partial-Vth diode stack (pfet w10, Rnb21k, diode w11/l7.9 m2, Cnb10pF) + inI2 passes all 5 corners D +187/+298/+408/+434/+251 uV tt/ss125/ff125/ff-40/ss-40 (gate 500), 0.78-0.97mW. Ideal R/switches, no MC - not retired.
- PGA: servo sign hypothesis disproved; digital charge-packet servo defined, gain accounting corrected (Cs8/Cf1/Csv0.25 gain8), nd est 0.603uV marginal, SNDR20 est 85.8dB; startup/leakage FAIL as drawn, CHOPPED_NOISE_BLOCKED/SNDR_NOT_QUALIFIED retained.
- Sensor: 20mVpk=28.28Arms shunt, gain x8 single range, x4 impossible; 85dB not required for Class1 energy analytic but target preserved; scaling conflict OPTION_A vs shunt must freeze.
- Option C 1650x275 1PGA packs geometrically 0 overlaps, usable margin +7.864k (1.9%), reserve90 FAIL -4.511k, sensitivities fail; baseline 1650x200 preserved, no closure.
- FW cap2 2/2: build1 byte-identical reproducible 14718B; build2 harness defect, integrated size NOT measured, not rerun; shortfall 811B arithmetic preserved. Next cap-1 retry build2 only.
- Blockers 12 parents open, 0 retired.
## B. AEIC reusable capability improved
R1-R5 gate integrated pre-sim/pre-commit: 22 checks, known defects 6/6, negative controls 7/7, false positives 0/9, own bug caught/fixed. Sims avoided/CPA UNKNOWN honest, prospective protocol recorded.
## Next queue
1. Chopper MC/MOS switches/poly-R + inI1.5; PGA reset-startup/leakage/servo disturbance.
2. Owner: cap-1 FW retry; sensor scaling freeze; AFE reserve disposition.
