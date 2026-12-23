# AEIC-GF180 MISSION016 CONDITIONAL_PASS (production NOT approved)
Heads start smart e832af7 AEIC 10e6acd. Sims chopper16/18 PGA18/18 MC12/32 (2 nominal+10 MC, futility stop). Reserved gates preserved. Blockers 12 parents open / 0 retired.
|Blocker|Previous|New|Evidence|Verdict|
|Chopper excursion|fold 3.44-3.49V ff, |Vgd|3.49|offset50ns+diode-stack clamp: D all5 tt-246 ff125-313 ss125-186 ss-40-91 ff-40+276uV, excursion<=1.87V, terminals<3.3 class, rating abs-max UNKNOWN|TRANSISTOR_SIM|PASS screen, rating BLOCKED|
|MC|gated excursion|ff-40 n10 mean310 sigma178 max674 |mean|+3s845, futility stop, 20 unspent|TRANSISTOR_SIM MC|FAIL NOT QUALIFIED|
|PGA flicker ss125|83.65dB f1|input WLx2+fchop204.8k pga_nd0.544 SNDR86.24 est, tt87.15, power same, +468um2|PSD+EST|CONDITIONAL PASS est, CHOPPED_NOISE_BLOCKED|
|AFE area|OptionC usable+7.864k|chopper delta x3 +14.316k nominal => OptionC usable -6.452k, x6 -20.393k|LAYOUT_EST|FAIL|
## A chip
Offset-only mitigation rejected knife-edge; clamp+50ns both required, clamp alone at 300ns mp stress3.619 FAIL retained. MC sigma2.56x budget, recentring alone cannot qualify (3sigma535>500). PGA bias lever dead, WL/fchop combined works estimate; packet timing at 204.8k + demod settling open, do not shrink DAC.
## B AEIC
R10 excursion/rating/timing-cancellation/area gate seeded13/13 tests12/12, KB-CHOP-007 registry16->17. CPA UNKNOWN.
Next: mismatch sigma reduction (device upsizing/input-fold Pelgrom, offset trim/cal architecture) + nominal recentre, then fresh MC; PGA fchop system integration + ss-40/ff-40 confirm + fallback WL2+fold4; AFE keepout owner decision; foundry rating/fnoicor S1 owner.
