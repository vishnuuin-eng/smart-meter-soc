# MISSION006 CONDITIONAL_PASS
Heads verified smart 42c59a2 AEIC 9dc285c. Auth local 15/15+12/12+12/12, restart replay denied; remote legacy B1-B4 found, promoted files synced in this push (verify heads after). KLayout foundry BLOCKED reproduced, exact >=0.30.9 side-by-side package, no install.
Two-row R-PEX PVT9/9 err+0.231..+0.386% Routmin887k Vovmax295mV(5mV margin) compRout500 Vout>=0.75V; MC tt n50 sigma0.488 mean+3s+1.82 Routmin979k, ss125 n30 sigma0.326. Extracted MC scale bug preserved/fixed rewrite.
Generator cliff ratio error: fix ratio-track Igen1.10-1.25xIref Rout1656/3425k ss125 Vov290/286, tolerates -18/-28%; Wgen7.5 respin alternative. Igen75 FAIL retained.
Reference: direct bandgap current absolute +-2% FAILED -34.6..+63.3%; correlated feed ratio+0.152..+0.273 Rout930-1270k all points; Vref accurate hi-Z; Vref/Rset servo+trim proposal est +-0.6% TC.
Layout two-row preferred verified; GEN-split/pitch/bus alternatives not adopted. Reliability classified, EM/aging/ESD NOT_RUN/BLOCKED.
Learning unseen holdout learned6/10 77q vs baseline2/10 126q shuffled2/10, p=0.125 not significant; break-even corrected ~89.6 tasks, CPA UNKNOWN.
Smartmeter chop/flicker/20mV/AFE/POR FAILs retained, POR42 reserved.
Verdicts: auth CONDITIONAL_PASS(pending remote verify), provenance CONDITIONAL, postlayout PVT PASS, MC CONDITIONAL, generator CONDITIONAL_PASS(fix screened), reference FAIL absolute/CONDITIONAL ratio, DRC/LVS/PEX CONDITIONAL(KLayout BLOCKED), area PASS3560, reliability BLOCKED/NOT_RUN, learning CONDITIONAL, smartmeter FAIL retained, production NOT approved.
Next: verify remote auth, KLayout owner install, GEN-split LVS/PEX, Vref servo sim, chop MC, fresh holdout.
