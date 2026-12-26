# Mission 097 summary — LDO only

CONDITIONAL_PASS / NOT_QUALIFIED, schematic only, layout gated, production
HOLD, no push. Report: mission097_ldo/REPORT.md.

- Divider: 41 unit ppolyf_u (21+20), scenario MC sigma 1.52 mV (x1),
  3sigma 4.57 mV vs provisional +/-25 mV. Pelgrom/layout owed.
- Inrush: tt27 startup peak 26.9 mA at 1-10 us ramp (095: 286/53.9 mA),
  worst corner 35.5 mA, settle10mV <=103.5 us at 10 us ramp.
- Backfeed: prebias worst -1.55 mA (095: -342/-360 mA); brownout
  -23.1..-34.9 mA retained (095 ~-206 mA), 3 timeouts retained.
- Peaking: Cc3p/Cfb6p/Rz150k; worst-seed peak <=1.59 dB PM>=98.3deg;
  MC tt105 n=50 peak <=2.17 dB PSRRmin>=44.24 dB; ss105 n=30 PSRR>=26.35 dB.
- Retained: degenerate OP latch (startup tran passes), short ss105
  20.35 mA + 3 timeouts, Iq 579 uA, ideal vref/bias/passive fixtures,
  no layout/PEX/thermal/board model, owner LDO spec owed.
- Failures retired: 4 schematic-level, 0 fully qualified. AFE NOT closed.
