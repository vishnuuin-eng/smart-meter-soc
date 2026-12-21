# P5 — Reusable IP contracts: switches/comparators/bandgap/bias/regulators/amps

**Prep contracts only; no live budget, no adoption, nothing pushed.
Each IP: parameterized cell + equation set (registry, domain
fences, abstention) + failing-first holdout + identical-condition
ngspice verify + DRC/LVS/PEX + PPA table. Owner gate before any
product adoption. GF180MCU first; process-portable RTL/interface.**

| IP | Product need / current state | Contract highlights | Dep |
|---|---|---|---|
| Sampling switches + level shifters | D-27 NOT_STARTED, ideal ron=20 Ω in all sims; blocks AFE + P3 | Ron, charge injection, feedthrough, leakage vs SC ≤500 µV budget; PVT; dummy/bottom-plate options; clock swing/level-shift power | OTA Cp, phi timing |
| Comparator | Double-tail exists; decision tran PASS, offset/noise MC stale | Input noise, offset σ, metastability/regen vs phi window, kickback into Int2; PVT+MC | bias (pb_t1/t2 bandgap) |
| Bandgap | Brokaw servo Vref 1.216 V, TC ±29 ppm/K [M class]; area [U] 0.075 mm² est | TC, PSRR, noise, startup, trim range/step, load regulation; layout to retire area [U] | D-31 supply spectrum |
| Bias generators | bias_gen resistor flaw (P1); replica R1 proposed, servo R3 contingent | nb/pb window ±50 mV [P], PSRR/noise/startup, shared-consumer registry + impact flagging (Day2 D2-07) | P1 approval |
| Regulators (LDO/POR) | P1 product backlog; POR/brown-out, PSU interface undesigned | Dropout, PSRR(f) vs D-31, load/line transients, POR thresholds/hysteresis, power-fail trigger D-24 interface | supply spec [U] |
| Amps (OTA family) | Folded-cascode F5/candB; 17 FC equations, LUT, Day2 corrected model | Parameterized Win/fold/mirror; PM guardband 2°, regime LUT uncertainty; Int1/Int2/comparator-preamp variants; two-stage Miller = SMIC180 MVP adapter (RD-012 HOLD) | C2 router wiring |

## Reuse rules
- One cell, many instances (OTA ×6 precedent); variant = parameter
  change + re-verify matrix, never silent fork (atomic-swap hazard,
  Day2 shared-bias).
- Every IP ships: schematic, layout, PEX, equation set + holdout
  (blind rows pre-registered), CPA telemetry event, defect register
  entries, PASS/FAIL/BLOCKED with FAILs retained.
- Interfaces frozen in contract before design: pins, bias currents,
  clock phases, cap loads, supply domains, test/trim access.
- Priority: switches > comparator noise > bandgap/bias PSRR >
  regulators > amp variants (largest unmodelled error first, per
  IP_BACKLOG.md). Platform breadth (LUT temp/Vsb/fs/sf, layout-
  aware sizing) after product IPs close their contracts.
