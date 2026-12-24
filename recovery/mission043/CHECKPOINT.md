# Mission 043 — CONDITIONAL_PASS (not FULL_ANALOG_CLOSURE), production HOLD
Baseline 042 smart 96d7809 AEIC d922047 preserved.
Schematic 195 decks 0 bad: NCASC bulk=vss adopt (ss105 gain107.28dB UGB8.36 PM40.5, D LSB/codes unchanged, noise unchanged); trim MC room-cal bulk=vss PASS ff/ss/tt screens 153.7-310.4uV vs500 n=11 not yield, untrimmed FAIL retained.
CM2.05V: PMOS FAIL static; NMOS-input core screen gain76.7/UGB13.67/PM37 settle290ns PASS core-only NOT_QUALIFIED integrated; complementary naive FAIL; SF level-shift rejected. Owner: hard 2.05V -> NMOS redesign; CM<=1.70 freeze -> keep PMOS.
PGAx8: BW-limited LPF50-100k estimate 85.75-85.86dB marginal, dedicated pga2 in24/Itail144 estimate ~90dB bracket; resistive/SC kT/C fail; CT cap-feedback chopped PGA preferred, integrated deck owed, 20mV/SC noise NOT qualified.
Physical: segmented drawn core 153.7x100.05=15378 already +440 vs F3 14938 incl aux; +aux/CAP 18690 deficit +3752 (+25.1%) proven bounded. LVS bulk=vss reconciled PASS KLayout+netgen uniquely (dummies documented), bulk discrepancy retired. DRC fill 0, core 6 density-only. PEX segmented 1309fF +76% vs 042 row; 042 row electrically better, post-layout AC segmented NOT_RUN.
Retained FAIL: 20mV, SC-pin noise, PMOS settle2.05, CMRR-DC ss, PSRR@fchop, F3 fit, aux/CAP layout, RC PEX.
Next: owner CM disposition + area restate >=18.7k vs CAP overlay; integrated PGA deck; bulk=vss hot-cal MC.
