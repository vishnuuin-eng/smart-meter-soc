# SM-RECOVERY-010 CONDITIONAL_PASS (HEX child retired; analog decisions made; product FAILs retained, production NOT approved)
Sims 24/24 fresh shared chop/PGA cap (3 invalid counted). Reserved preserved: POR42,C35,PhaseB,screen14,foundry,adoption,freeze/A0,tapeout,spec,KLayout install,RD012/G0,cap2.
## A. Smart-meter chip improved
- HEX-padding + pack-tail child defects RETIRED: clean-checkout 11/11, regenerated soc_fw.hex sha256 3522bc01… identical, pads NOP. Parent FW-MEM stays open (811B shortfall; GET cluster 2364B gross overlay candidate, net est ~2.2kB, measured recovery needs cap-2).
- Chopper: lever is input-tail current density, not W/gm. inI1.5 +256.4uV PASS tt @0.686mW (min-power tt), inI2 +83.3 @0.850mW, ss125/ff-40 PASS; ff125 needs nb-src w10 (+394.2 @0.961mW vs global4x ~2.11mW est); cold ss-40 FAIL (D-bias cancellation broken). No single candidate all-corner: nb tracking redesign required. FAIL retained corner-robust.
- PGA feedback: servo as drawn GAIN FAIL (sign), reset offset +788uV, Rf noise blocker stands; CHOPPED_NOISE_BLOCKED, SNDR_NOT_QUALIFIED. Analytic: cap scaling /4 noise at 4x area; servo sign fix + leakage measurement next.
- Sensor mapping: 20mVpk = 28.3A on 500uohm shunt (42.4mV@60A); not evidence-mandatory, owner spec decision.
- AFE: min credible = 1650x275 strip + PGA<=1 + proven packing, or two-region D2; both keepout renegotiation (owner). 3xPGA fits nothing. AFE FAIL retained.
- Blockers: 12 parents open, children 1 open (pseudo-Rf), 2 corrected->retired (HEX, pack-tail).
## B. AEIC reusable capability improved
Executable rules R1-R5 (chop ablation/tau budget, pseudo-Rf noise integral+Rf solver+DC-corner, HEX pad audit, AFE ledger audit, blocker arithmetic), 13/13 tests, validated on 009 values + independent variants + negative controls; own tests caught small-Rf false-pass, fixed. No saving claimed retrospectively; prospective gate test proposed.
## Next queue
1. nb tracking redesign + re-qualify inI1.5-2 all corners/MC (new bounded budget).
2. PGA servo sign fix, leakage@125C, cyclostationary noise method.
3. Owner: AFE keepout C vs D2; 20mV spec status; cap-2 for FW measured recovery.
