# Continuous checkpoint — B redesign triple + branch-chop/CDS proposal + offline4 (2026-12-22)
**Verdict: CONDITIONAL_PASS offline preparation; OWNER_APPROVAL_REQUIRED. 0 live/ngspice/MC. Adoption/architecture production HOLD, F5 preferred research, candB fallback, limits 500/500/0.70 unchanged, dual reporting, fnoicor=1 + 20mV FAIL retained, AZ FAIL retained, no AFE fit claim.**
Resume smart c4124a0 AEIC b7c578f.
## B redesign triple (continuous-b-redesign/, tests 13/13)
G1 quasi-static asymptote Q=max_j|e_j(t_long)-s_j*K0*Vos|<=500uV (max parity, tail fence50, K(A) fence); G2 dynamic D=max_j|e_j(t_sample)-e_j(t_long)|<=500; G3 offset sigma_tt<=0.70mV + cold rows. Existing evidence: F5/candB cold Q/D PASS, F5 hot Q675.8 FAIL, candB hot Q2092.2 FAIL/D67.2 (resid37.3 hole closed). C05 MC composed FAIL + tt sigma0.720 retained, C05 hot Q [U].
Cold offset: sigma_cold<=0.93mV consistency candidate (C05 0.954 fails, not fitted); energy HPF absorbs drift (FW 0B mandatory), DC drift gate owner-set (0.1%FS fails single-temp cal vs -0.602mV), cal range +-3.5mV, FW options vs1666B reserve. No pick => triple incomplete => no adoption.
Live proposal exact cap177 (Phase1 30 extraction validation stop gates; Phase2 147 only Phase1 PASS+cold pick). Not approved/executed.
## Branch-chop/CDS + flicker (continuous-branch-chop/, tests ALL_PASS)
Flicker reconciliation: no contradiction, neither supersedes. A2 W-only scalings degenerate (input PSD ratio0.478 = gm effect, not attribution); CP006 constant-W/L fold-dominant for its geometry; C05 shares [U]; offset split is mismatch not flicker. Day2 injection figure x1000 low flagged. Phase0 per-device noise + area scalings resolves.
Proposal exact cap 170 ngspice+32 behavioural 6h: Phase0 6, chop det30, CDS screen9, MC80, winner qual33, contingency12. Acceptance SNDR>=85 f0 AND f1, ND<=7.99uVrms, pair-avg dx<=500, sigma<=0.288mV, PM>=28; 20mV retained. Demod contract cycle-boundary, pair-average+ripple gated, gain-collapse control must FAIL. Area1-3k um2 Int1x3 ping-pong +0.03-0.05mm2, clock1.8-7.1uW/OTA, no fit claim. Flicker policy owner first.
## Offline4 layout/IP/AEIC (tests17/17)
AFE R0 396.89 vs330 keepout/297 reserve: conservative365.9-374.9 moderate348.9-361.9 still over; aggressive crosses only optimistic pair-included, no stack reaches reserve; AZ/ping-pong/sigma-resize adders quantified; baseline signature owner gate.
POR contract v0.2 state machine + parametric equations UNREGISTERED, [U] specs not invented, LDO/RTC untouched.
AEIC dxmax triple-gate evaluator UNREGISTERED synthetic, masking-proof, fences/abstain; registration needs blind holdout approval.
PPA die3.3x3.3 logic1.037 SRAM3.109 AFE4.77mW FW14718 CPA unknown. Gates flicker/freeze/KLayout/RD012/3h unchanged.
Owner next: approve B177 and/or branch-chop170+32 (flicker policy), cold offset/cal pick, baseline record, D31-1(22)/CHV-1(66).
