# Continuous checkpoint - proposals + offline backlog (2026-12-21)
Verdict CONDITIONAL_PASS offline; OWNER_APPROVAL_REQUIRED. No live evals. F5 preferred research, REG conditional, adoption HOLD. Prior smart 3ac72d6 AEIC 9e6f16a; REG 83/84 ss+V3.0 503.6uV FAIL, fnoicor1/20mV FAIL retained.
## Owner proposals exact, not executed
- REG recentring W90-120: max 248 ngspice (32+64+14+120 MC+18 contingency inside), 4h, SC<=500 (<=450 binding), PM>=28, SNDR f0>=85, power<=0.5323mW, area<=5400um2, MC sigma<=0.70mV, ss+V3.0 max60 & mean+3sigma<=500. <=250 binding not credible (W120 probe 412).
- AZ/CDS: max 60=40 ngspice+20 behavioural, A4->A5 gated, 20mV not closable.
- Blind holdout live: 18 decks, frozen SHA256 7099356a0912f8c5e0d456205602defe3e8c46ee37bca26533278666faa58ec7.
## AEIC PASS offline
Tests 6/6+12/12, regime LUT margins, REG CPA 15+68 wall104.8s headline UNKNOWN, sim reduction PolicyA 0% proven PolicyB not proven.
## Physical no fit claim
Gap mid30k/high90k um2, stacks conservative22-31k moderate35-48k aggressive60-95k conditional; constraints schema + critical path.
PPA die3.3 logic1.037 SRAM3.109 AFE4.77mW FW14718. Gates adoption/flicker/freeze/KLayout/RD012/3h.
