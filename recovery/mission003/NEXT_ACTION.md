# MISSION003 — First Autonomous Physically Verified Analog IP
Verdict: CONDITIONAL_PASS. Heads reconciled smart 9436657 / AEIC 01e603e (re-read live).
Reserved gates preserved: POR42/C35/PhaseB/screen14/foundry/adoption/freeze/A0/tapeout/RD012/G0.

## Current mirror (GF180 nfet_03v3, 100uA 1:1)
Electrical sizing W50/L2: err+1.13% Vov223mV Rout723k corners/temp pass, mismatch sigma0.74% n12 (per-die <=2% not guaranteed). Budget115/120.
Layout corrected W20(Vov~373 FAIL preserved)->W60/L2 ABBA 6+6 units+dummies, 1360um2: Magic DRC0 hier+flat, netgen LVS PASS unique 14dev, PEX cap-only (11.3/15.6/37.4fF, no R), postlayout tt Iout101.24u err+1.24% Vov200mV Rout675k. KLayout foundry DRC BLOCKED deck crash, not pass. Mutations D006-D011 6/6 LVS-detected.
Learning holdouts: knowledge marginal decks fewer (1:2 2 vs7) but characterization 11 decks charged => no net saving claim; 1:4 Rout500k infeasible simple mirror (max~379k) cascode needed, target not relaxed.

## Authorization D001-D013
D001/2/3/5/12/13 fixed in auth/ (typed deny-default durable SQLite+hashchain, proposal!=execution, tool/artifact binding, restart replay deny, 22/22 tests). D004 reproduced; legacy agents manifest stale — promotion must regenerate + retire legacy dispatch in-place (recorded blocker, not hidden). D006-D011 operationalised (no on-disk definitions) fixed/detected in layout. D012 PGA 89.44->86.25dB correct plane. KPI 31/51 no hardcode, CPA UNKNOWN.

## Smart meter
Chop cold H1 headroom/cascode asymmetry ranked, P-CHOP-32 proposal. Cpg cap90 staged vs408, C35/POR42 reserved. AFE nominal396.2 vs330 cannot close discipline alone (+Cpg403, +PGA424), no fit. C05 hot deterministic feasible PM thin, P-HOT-28. FAILs retained f1 78.5-78.7, 20mV72.77, k<=1.320.

## Acceptance A-N
A CONDITIONAL_PASS (in-slice; legacy promotion pending) B VERIFIED_PASS C VERIFIED_PASS D CONDITIONAL_PASS E VERIFIED_PASS F VERIFIED_PASS G CONDITIONAL_PASS (Magic0, KLayout BLOCKED) H VERIFIED_PASS I CONDITIONAL_PASS (cap-only) J CONDITIONAL_PASS (tt only) K VERIFIED_PASS (W20->W60) L CONDITIONAL_PASS (no net learning) M see replay in ZIP N CONDITIONAL_PASS
PPA unchanged die3.3x3.3 logic1.037 SRAM3.109 AFE4.77mW FW14718 CPA UNKNOWN.
Next routine: promote auth+retire legacy, cascode mirror for 1:4, R-PEX, KLayout deck fix (no install w/o permission), P-CPG-90/P-CHOP-32 proposals owner review.
