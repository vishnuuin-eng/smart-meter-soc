# Mission 098 summary — LDO brownout/latch (2026-12-27)

CONDITIONAL_PASS / NOT_QUALIFIED, schematic only, layout gated,
production HOLD, no push, AFE NOT closed. Report:
`mission098_ldo/REPORT.md`.

Candidate = 097 final + transistor add/resize only: XcB m2→1,
Xpull m8→32, added Xpd NMOS W1/L5 gate=vsw anti-latch gpre pulldown.

- Root cause: comparator never tripped on 0.7 V dip (cout2 ≤1.02 V);
  OP latch = Xpull/Xrev leakage holding gpre ≈2.2 V vs Rgpd.
- Brownout tt27 drop0.7: peak −27.97→−9.85 mA, charge −0.063→−0.0014 µC.
  Final 24 decks: 19 ok, 5 deep-dip timeouts retained; drop0.7 peak
  −6.86…−13.20 mA, drop2.3 peak −12.41…−16.07 mA (097 −35.04).
- OP 36/36 normal, Iq tt27 579.4 µA. MC OP latch 20/80→2/80
  (remaining = current-limit bistability, gpre≈0; precharge latch gone).
- AC PSRRmin ≥30.7 dB, peaking ≤0.044 dB. Prebias backfeed preserved
  (−1.53 mA worst).
- **Regression**: startup inrush tt27 27.0→58.9 mA (Xpd defeats
  soft-start); weaker/gated/delayed pd failed latch. Board inrush
  limit owed before layout freeze.
- Failures retired schematic-level 2, fully qualified 0.
