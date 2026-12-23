# AEIC-GF180 MISSION013 CONDITIONAL_PASS (production NOT approved)
Heads reconciled smart 4495f2f AEIC cd2b23a verified remote. Analog sims 36 (chopper24+PGA12).
## Table
|Blocker|Previous|New|Evidence|Verdict|
|Chopper|MOS FAIL -12.4mV tt|C13 merged-fold+NMOS branch+balanced TG: tt+319 ff125+350 PASS, ff-40+1445 ss-40+3050 FAIL|TRANSISTOR_SIM|FAIL|
|PGA servo|FAIL drift514uV/us|drift=5.11fC/cyc charge pumping; SC packet comp residual+0.40uV/us PASS screen, SNDR86.4est; continuous servo/reset FAIL|TRANSISTOR_SIM+EST|CONDITIONAL|
|Firmware|16016B gate FAIL|GET overlay integrated 14708B margin+37 PASS isolated, regressions pass|INTEGRATED_BUILD|PASS(isolated)|
|ADC20mV|FAIL|SNDR est only, fnoicor FAIL, CHOPPED_NOISE_BLOCKED|ESTIMATED|FAIL|
|AFE fit|unproven|OptionC usable+1.9% reserve-90% FAIL|LAYOUT_EST|FAIL|
## A chip
Chopper mechanism: floating gate node dragged via Cgd during nonoverlap + branch TG PMOS never on at 0.45V, charge unbalanced. Ron not cause (ideal ron1k +80uV). C13 39x tt improvement, cold headroom fail fixed 1.6V swing. Next swing{1.6,1.9,2.2}xw{1.5,3} ss/ff-40 <=6 decks.
PGA packet comp needs per-device/temp trim calibration. FW overlay slots from event/billing reserve owner decision, CRC-only, authz costs excluded.
Blockers 12 parents open 0 retired, children MOS-SWITCH/SERVO-DRIFT/PSEUDO-RF open.
## B AEIC
Diagnosis agent seeded 012 matched, R7 claim-evidence seeded DEFECT6/6 clean3/3 holdout47/47 analytic only OOD FAIL retained. Knowledge 14 entries, KB-CHOP-001 invalidated. Tests11/11. CPA UNKNOWN.
Reserved gates preserved.
