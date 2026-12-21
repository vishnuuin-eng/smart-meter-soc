# Continuous checkpoint — offline5 layout/IP/AEIC/smart (2026-12-22)
**Verdict: CONDITIONAL_PASS offline preparation; OWNER_APPROVAL_REQUIRED. 0 live/ngspice/MC. B177 and branch-chop170+32 NOT approved/executed. Adoption/architecture HOLD, F5 preferred research, candB fallback, fnoicor=1 + 20mV + REG C05 MC FAIL retained, no AFE fit claim.**
Resume smart 4f7c399 AEIC 2f0e9e0.
## Layout (continuous-offline5-layout/, tests 17/17)
Shelf packing: height growth ~half as effective as area arithmetic (6.09 vs 12.25 um width/um height); required Hu 274-456um vs 240.5 area frame — O7 sized from area alone under-sizes >=96um width or >=34-102um height unless column-stacking committed. Overhead discipline cannot close gap (m=2.5/f=15% corner 345.64k still over 330k keepout). Adder placement quantified; ping-pong A-vs-C freeze-coupled fork. Physical constraints v1.1 validator forbids fit_claim/unapproved adders.
## IP (continuous-offline5-ip/, tests 12/12)
LDO contract v0.1 + RTC compact v0.1, UNREGISTERED fenced equations, specs [U] none invented. D-31 bypass trap: 0dB parallel bypass caps 60+30dB cascade at ~0.0003dB; bypass-path register must precede LDO PSRR spec.
## AEIC+smart (continuous-offline5-aeic-smart/, tests 11/11)
Sensitivity-guided sizing synthetic plumbing qualified (infeasible->feasible 37 counted evals, random 0/5; ranking != attribution). CPA telemetry v0.1 machine-enforces CPA unknown. Backlog graph 26 nodes: freeze blockers {SEC-T,SEC-FIT,SEC-BOOT,SEC-PROV,DFT-SCOPE,CHOP,POR}; longest chain SEC-T->SEC-PROV->DFT-SCOPE->DFT-FEAS->MFG-SORT->TAPEOUT-READY. 14 proposals NOT APPROVED.
PPA die3.3x3.3 logic1.037 SRAM3.109mm2 AFE4.77mW FW14718B CPA unknown. Gates flicker/freeze/KLayout/RD012/3h unchanged.
Owner next: approve B177 and/or branch-chop170+32+flicker policy; cold offset/cal pick; baseline record; D31-1(22)/CHV-1(66); PSU/LDO+bypass register; SEC-T/DFT-SCOPE decisions.
