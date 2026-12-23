# AEIC-GF180 MISSION014 CONDITIONAL_PASS (production NOT approved)
Heads reconciled smart 51e4c7d AEIC 87d500f verified remote at start. Sims: chopper 18/18 cap, PGA 12/12, MC smoke 2/2. Reserved gates preserved.
## Table
|Blocker|Previous|New|Evidence|Verdict|
|Chopper cold|C13 ss-40+3050 ff-40+1445 FAIL|swing-up falsified ss-40 (worsens 3971-5332); shrink w0.6/TG2/2: tt-53 ff125-265 ss125-76 ss-40+241 PASS, ff-40+793 FAIL|TRANSISTOR_SIM|FAIL|
|PGA drift/flicker|packet resid+0.4 tt, f1 84.7 FAIL|fixed tt packet FAILs corners (ss125-372 ff-40-72 ss-40-654 uV/us, sign flip); bipolar temp-tracking trim mandatory 7-10b; f1 SNDR20 83.7-85.4, 3/4 FAIL est|TRANSISTOR_SIM+EST|FAIL|
|MC|not run|protocol ready hard-gated OFF (nominal precondition unmet); smoke shifts -101/-388uV, margin warning|TRANSISTOR_SIM smoke|BLOCKED|
|ADC20mV/AFE/FW|FAIL/PASS-isolated|unchanged this checkpoint|EST/LAYOUT/BUILD|FAIL retained|
## A chip
Chopper cold D injection-dominated not Ron; fold>=0.30V unreachable ss-40 by switch sizing (plateau max0.219, casc 0.26-0.28). Shrink point 4/5 corners but ss fold starvation (0.121V, mnf triode), gain/SNDR unmeasured, D-pass != qualified. Next: tracking rail / nb_cascn raise restore fold then re-tune charge; ff-40 discriminating w0.75.
PGA packet transfer corner-invariant, drift source varies +sign flip ss; room-temp trim insufficient. Flicker f1 needs pga_nd -6..-19% voltage. CHOPPED_NOISE_BLOCKED retained.
Blockers 12 parents open 0 retired.
## B AEIC
R8 ideal-element/cold-headroom gate seeded 7/7, KB-CHOP-005, registry 14->15, tests 22/22. MC stats gate prevents max-only false pass. CPA UNKNOWN.
Next queue: chopper tracking-rail/nb raise + gain/SNDR; PGA MOS bipolar packet DAC + sampled trim servo; MC n=30 only after nominal all-corner |D|<=350.
