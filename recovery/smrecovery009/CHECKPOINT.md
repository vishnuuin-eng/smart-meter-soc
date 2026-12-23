# SM-RECOVERY-009 CONDITIONAL_PASS (defect corrected + P0 decisions; product FAILs retained, production NOT approved)
Heads verified start: smart 60e68bb, AEIC 1f72a0c. Sims 24/24 shared PGA/chop cap.
## A Feasibility
ADC FAIL/ESTIMATED PGA; chop FAIL root-caused fix measured partial; flicker FAIL; AFE FAIL 0.3969 vs 0.330 placed overflow 260.5um; routing FAIL 259; FW CONDITIONAL hex fixed margin27B authz breaks gate; metrology CONDITIONAL R-EN0.387% sensor OPEN; POR FAIL bias_valid bench only; security FAIL.
## B Progress
Corrected adc_budget JSON valid, PGA max 0.683679uVrms full precision (0.69 fails 84.941dB), target0.50. Chopper E0 is chop-created charge/settling: bias2x157.3uV, bias4x-58.9 tt, ff125 bias4x449.9 PASS (power cost). PGA cap gain7.99 nd est0.481-0.572 total SNDR20 est86.1-87.0, pseudo-Rf 1.23uV blocker, chopped noise BLOCKED. HEX padding FIXED 11/11 + RTL PASS, pack tail second instance. AFE restated, routing ranked. Failures: start12 new2 corrected1 retired0 open12.
## C Verification
24/24 ngspice counted incl invalid; FW tests 11/11, bias_valid 27/27, validate.py PASS. No PSS/PNoise, no MC boosted chop, KLayout BLOCKED.
## D Resource
24 sims, CPA UNKNOWN.
## E Next queue
1. Chop bias-branch separation + ss125/ff-40 min-bias + MC/MOS switches (new bounded budget).
2. PGA servo/reset Rf + ripple phase + cyclostationary noise method.
3. AFE overlap/O6/O7 owner keepout; FW overlay relocation >=811B.
Reserved: POR42,C35,PhaseB,screen14,foundry,adoption,freeze/A0,tapeout,spec,KLayout install,RD012/G0,cap2.
