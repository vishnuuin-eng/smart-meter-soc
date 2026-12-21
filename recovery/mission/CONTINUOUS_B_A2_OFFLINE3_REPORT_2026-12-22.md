# Continuous checkpoint — B151/A2-207 execution + offline3 (2026-12-22)
**Verdict: B control-gate FAIL (stopped 10/151); A2 Phase1 feasibility FAIL (stopped 60/207, Phase2 0/147); offline3 CONDITIONAL_PASS. OWNER_APPROVAL_REQUIRED. Adoption/architecture production HOLD, F5 preferred research, candB fallback, limits 500/500/0.70 unchanged, dual reporting, fnoicor=1 + 20mV FAIL retained.**
Resume smart 003f770 AEIC 8173315. Owner approved both 2026-12-22 00:20 IST. Unspent expires.
## B split contract — stopped at control gate
Legacy dxmax reproduced ±20uV all 4 controls PASS (F5 cold24.1/hot696.4, candB cold276.9/hot2436.1uV). candB-hot long-settle residual 37.3uV <=500 fires stop: candB-hot is quasi-static finite-gain/gain-collapse asymptote (long-step error 2368.9uV), not dynamic settling; resid cancels it like offset. Proposal fitted-k +2138uV prediction DISPROVED/superseded. B as proposed would pass gain-collapse failures — do not adopt long-settle resid alone. 19det+120MC unspent. Cold offset spec + ADC cal confirmation still owner-required. ADC cal feasibility (offline3-smart): HPF already absorbs energy row; cal absorbs mean+random at cal temp, drift -0.602mV remains; FW 0-700B options vs 1666 reserve.
## A2 AZ/CDS — Phase1 FAIL
AZ input-offset-storage dxmax ~415k uV tt (Cf charge redistribution destroys state), output-hold also fail; stored Vos correct sigma0.787mV n8. CDS/ping-pong untested cap exhausted. Branch-chop initial decks invalid floating clocks superseded; corrected probe tt dxmax14.8uV credible direction, no mismatch/cold/hot/ron evidence, demod contract needed. Flicker f1 78.8dB FAIL; inputx2 noise dominance contradicts fold-dominant record flagged. AZ area ~1500um2/OTA cap-definition owner; freeze invalidated either way.
## Offline3
Layout: sigma split input60-65/fold17-26/mirror14-18/cascode~0 R2=0.9999, T2 WLx1.51 input+fold; PDK guard/well/tap rules extracted (GR=scribe not block guard); baseline record draft, signing cannot manufacture fit (R0 396.9 vs330).
AEIC: dxmax evaluator UNREGISTERED 8/8 tests both copies, pred err max1.218uV cold, naive K fail, historical gate UNREACHABLE 500 vs2364 required.
Smart: D31 register + D31-1 max22 proposal; chV CHV-1 max66 proposal; cal feasibility above. Proposals NOT approved.
PPA die3.3x3.3 logic1.037 SRAM3.109 AFE4.77mW FW14718 CPA unknown. Gates flicker/freeze/KLayout/RD012/3h unchanged.
Owner next: B redesign gating quasi-static asymptote + cold spec/cal confirm; new bounded branch-chop/CDS proposal; flicker source/policy; baseline record sign/defer; D31-1/CHV-1 proposals.
