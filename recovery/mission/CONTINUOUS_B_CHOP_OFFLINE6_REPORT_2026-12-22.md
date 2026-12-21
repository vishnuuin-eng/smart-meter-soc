# Continuous checkpoint — B triple Phase1 FAIL + branch-chop G1 FAIL + offline6 freeze prep (2026-12-22)
**Verdict: FAIL retained both live arms, stopped per pre-registered gates; OWNER_APPROVAL_REQUIRED. Adoption/architecture/freeze HOLD, F5 preferred research, candB fallback, fnoicor=1 + 20mV + REG C05 MC + tt sigma0.720 FAIL retained, no AFE fit claim. Owner approved B cap177 + branch-chop170+32 00:42 IST.**
## B triple (continuous-b-triple-exec/, ledger 28/177)
Phase1 28/30 FAIL: amplitude vs K0 Q discrepancy >50uV 6/9 rows (F5hot327.5 candBhot309.2 C05cold112.4). q not amplitude-proportional; Vos definition conflated (ratio0.667) but FAIL robust dual definition. candB-hot G1 FAIL both, cold controls PASS, D<=67uV, C05 hot legacy26.2 clean. Phase2 0/147 BLOCKED Phase1 FAIL + no cold-spec pick recorded. Unspent expires, redesign needs new approval.
## Branch-chop/CDS (continuous-branch-chop-exec/, 45/170 ngspice 0/32 behav)
Phase0 G0 PASS: C05 f1 input54.2 fold34.4 mirror11.4% PSD, methods agree <=7.42pt. Phase1a chop G1 FAIL cold pair-avg 3873-5411uV all ron (no-chop430 PASS), tt/ss/ff/hot pass, ripple<=1.916mV, gain-collapse control FAILs valid. Phase1b CDS G1 FAIL ping-pong dx 0.52-1.13V embedded ~200mV. MC/behav/winner unspent expire. f1 closure not achieved; projected 86-87dB [E] only if cold swap fixed.
## Offline6 freeze prep (tests12/12, 0 live)
256b hash cannot share 32x8 eFuse (326b need); anti-rollback unary 32b=2.67yr monthly; SEC-T leverage14; DFT scan5%=52k um2, MBIST 98-229ms, SRAM test iface [U]; POR save 833uF for 50mA5ms, board cap/save budget precede numbers.
PPA die3.3x3.3 logic1.037 SRAM3.109mm2 AFE4.77mW FW14718B CPA unknown.
Owner next: cold purpose/sigma/cal pick + B extraction redesign approval; flicker policy a/b/c + chop cold-swap design space if c; SEC-T/DFT-SCOPE/POR inputs; freeze/KLayout/RD012/3h unchanged.
