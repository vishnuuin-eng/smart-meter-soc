# Mission 088 — Switch Ron vs charge-injection root-cause closure
2026-12-25. No push, production frozen/HOLD, REQUIRE_MANIFEST off. Failures retired: 0. NOT_QUALIFIED.

## Gate table (inW2 swi1.5; fold<=0.55uV ss105 f1, asym<=0.5%, |gain err|<=2%, SNDR20>=85dB)
| cand | PSD@fc nV/rtHz | fold uV | asym max | gain err max | SNDR20 | ALL |
|---|---:|---:|---:|---:|---:|---|
| base L0.5 (087 reproduced) | 29.10 | 0.624 FAIL | 1.716% FAIL | 2.344% FAIL | 85.62 PASS | FAIL |
| short L0.28 (PDK min) | 23.12 | 0.494 PASS | 2.208% FAIL | 3.882% FAIL | 86.96 PASS | FAIL |
| short L0.30 | 23.64 | 0.505 PASS | 2.066% FAIL | 3.629% FAIL | 86.84 PASS | FAIL |
| boost +0.9V L0.5 | 22.52 | 0.481 PASS | 0.417% PASS | 4.088% FAIL | 87.10 PASS | FAIL |

PDK min L 0.28um verified (model lmin + DRC PL.2_LV). 112 decks rc=0.
Root cause: asym is Ron(Vcm)-driven, not charge-driven — short-L halves injection
charge and Ron 9.33k->3.43k yet asym/gain/ripple worsen; boost flattens Ron(V)
8.2x->3.3x and asym passes despite larger injection. Remaining blocker: gain err
-3.0..-4.1% + ripple 61-69mVpp under boost. Oxide settled 3.27V<3.6V PASS;
startup/driver oxide NOT qualified (ideal clocks, no bootstrap circuit) [U].
Feedthrough/leakage at model floor, not discriminating. Tran-noise NOT_RUN (ngspice limit).
Next single experiment: boost x w{0.75,1.0} and/or boost+0.5V x w1.5, same gate.

## Independent
Firmware slot-load regression PASS (mode0 boot 201.6ms, mode3 wrong-ABI byte-identical log).
Routing A75 artifacts re-verified iter0 6694 (-36.8%), iter1 partial 4244@70%, convergence unproven, DRT not rerun.

## Analog closure matrix update
ADC 20mV NOT_QUALIFIED (noise-only pass, gain FAIL) | Flicker NOT_QUALIFIED |
OTA CONDITIONAL | PGA NOT_QUALIFIED | BG/layout BLOCKED | Secure boot BLOCKED vendor |
Firmware CONDITIONAL | Physical CONDITIONAL trajectory.
Evidence: mission088_analog/ mission088_independent/
