# SAR-assisted offset calibration hardware (Mission047 part B)

Realises the Mission046 SAR concept (`mission046_schematic/sar_cal.py`,
REPORT §3: sign-only binary search on the existing trim DAC, ≤6 decisions,
residual σ 24.5 µV analytic at LSB 85, half-LSB centring) as implementable
hardware. Production HOLD; this is RTL + golden model, not silicon, and the
analog measurement path (comparator/ADC sign + threshold generation) is a
specified interface, **not** a transistor deck — labelled NOT_QUALIFIED below.

## Files
- `sar_offset_cal.v` — synthesizable FSM (Verilog-2001 subset, lint clean).
- `tb_sar_offset_cal.v` — behavioural-measurement TB, 10 scenarios.
- `sar_cal_hw.py` — Python golden model: `SarFsmModel` (mirrors RTL search/
  failure semantics), `MeasurementChannel` (PVT D0/LSB, DAC unit-mismatch
  INL, averaged-meas noise, stuck-sign/no-response faults), `calibrate()`.
- `test_sar_cal_hw.py` — 17 unittests (quantization/noise/PVT/convergence/
  failure handling). `run_tests.sh` runs all + TB + verilator lint.

## Algorithm / interface contract
Search smallest code in [−31,+31] with sign(D(code) − threshold) ≥ 0,
threshold = target − LSB/2 (half-LSB centring: residual vs target centred in
[−LSB/2, +LSB/2) absent noise/clip). Binary search on bounds (identical to
046 `sar_search`): **≤6 sign decisions**; +1 limit-check decision only when
ending on an unmeasured limit (clip detection), +1 optional verify decision
(`cfg_verify_en`, default off).

| signal | dir | meaning |
|---|---|---|
| `trial_code[5:0]` signed | out | to trim DAC; changes only entering SETTLE |
| `meas_req` | out | level: one averaged sign measurement requested at `trial_code`, after `cfg_settle_cycles` |
| `meas_valid` / `meas_sign` | in | response; sign=1 iff averaged D(trial_code) ≥ threshold |
| `committed_code` | out | last good code; updates only on success (double-buffered) |
| `done/success/meas_count` | out | completion pulse, result, decisions consumed |
| `clip_hi/clip_lo` | out | target unreachable: sign still negative at +31 / positive at −31 |
| `err_timeout/err_abort` | out | sticky failure flags; trial code restored to committed |

Measurement block owns: averaging (sets meas-noise σ), threshold generation
(target − LSB/2; LSB knowledge needed only to ±~20% for centring, search
itself is LSB-free), and presenting sign at a defined sampling phase
(chop-synchronous, cf. 046 LPF sample-phase offset absorbed by cal).
Settle budget must cover trim-DAC + OTA settling after a code step
(≥ a few chop periods, T_chop=2.44 µs; e.g. cfg_settle = 8 chop periods
≈ 20 µs at the cal clock — system to freeze). Timeout
(`cfg_timeout_cycles`, 0=off) bounds a hung measurement block.
Refresh policy (046): foreground at power-up / shorted-input / zero-current,
re-SAR if ΔT > ~30 °C since cal (D drift ~3–6 µV/°C); re-cal re-centres at
any temperature, removing hot/cold span-centring (see ../dtrim_mc.md).

## Measured test results (model/TB, labelled)
Python (17 tests PASS, ~10 s):
- Noiseless residual |resid| ≤ LSB/2 for LSB ∈ {51.5, 73.7, 74.8, 85} µV,
  D0 sweep ±2.2 mV; decisions ≤6 unclipped; within 1 code of direct compute.
- Noise MC (20k, LSB 85): σ = 24.5 / 26.5 / 35.0 / 52.9 µV at meas-noise
  0/10/25/50 µV — reproduces 046 analytic 24.5/26.5/35.0/52.3.
  ff-like (LSB 73.7, meas 25 µV): σ 32.7 µV, p99 |resid| 81 µV ≪ 500 gate.
- PVT table points (046 nominal D0/LSB) converge to ≤LSB/2 at targets
  0/−224/−328 µV; LSB ±30% error still centres (sign-only property);
  hot-cal → cold drift centred ±~274 µV (ff model), re-SAR at cold re-centres.
- Failure: clip hi/lo flagged at ±31 with residual honestly out of gate;
  timeout/abort restore committed code, success=0; stuck sign terminates
  at limit with clip flag; DAC unit-mismatch 10% of LSB → σ 22 µV,
  0/3000 non-monotonic; verify step corrected 50/200 runs at 60 µV meas noise.

Verilog TB (PASS, iverilog): ss/ff/tt-like points → codes 13/16/10 in
6 decisions; clip hi/lo at ±31 flagged (6 meas incl. limit check);
timeout/abort restore committed; start-while-busy and spurious valid in
SETTLE ignored; settle timing monitored; reset code loaded; skip-limit-check
ends in 5 meas. Verilator `--lint-only` clean (SYMRSVDWORD waived: `abort`).
TB caught a real RTL bug during development: unsigned concatenation in the
mid-point sum turned `>>>` logical on the clip_lo path — fixed with signed
extension wires, regression in TB.

## NOT_QUALIFIED / next slice
- Analog sign-measurement deck (D averaging through SC/ADC path, comparator
  offset/noise, threshold DAC accuracy) — interface specified, not simulated
  at transistor level. Meas-noise σ ≤25 µV budget assumes ≥1 ms averaging
  (046 estimate, labelled).
- No synthesis/PnR/timing closure; area estimate only (~100 flops class FSM,
  dominated by 16-bit counters — shrink widths if clock is slow).
- PVT defaults in `sar_cal_hw.py` are 046 nominal points with cold-LSB
  ratio placeholder r=0.75 for model tests; 047 measured nominal
  r=LSB_cold/LSB_hot = 0.704 (ss), 0.708 (ff), 0.704 (tt) — update table
  at integration. Conclusions above were also swept generically and do
  not hinge on the placeholder.
- Level-2 digital fine cal (PGA σ_in 144–161 µV, 046 §3) not implemented
  here; SAR level-1 centres D only.
