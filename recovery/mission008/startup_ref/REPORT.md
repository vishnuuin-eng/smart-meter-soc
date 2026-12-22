# Mission008-A — startup containment + trim calibration

**Verdict: CONDITIONAL_PASS. Controlled enable (hold pg2=VDD + isolate OTA
output until enable) contains the Mission007 startup peak at every tested
corner/ramp: peak Iref 1.16–1.22× final (tt27/ff−40/ss125 × ramp
1 µs/100 µs/10 ms), Qex ≤8 pC, settle ≤ ramp_end+41 µs, zero extra static
Idd, final Iref unchanged. MOS output isolation also passes everywhere
(peak ≤1.03×, Qex ≈0) at −0.17 % final-current cost (switch Ron).
Gate precharge (replica) passes tt/ff but FAILs ss125 (2.26–2.58×) and
costs +20–32 µA static. Diode clamp, Miller/Cpg compensation tweaks and
OTA slew limiting all FAIL (preserved below). Trim: two-point
interpolate+verify matches binary search/scan accuracy in 3.0
measurements/die; post-trim σ=0.158 %, p99 |err|=0.27 % at cal temp.
POR42 owner-reserved — NOT executed, NOT assumed; enable here is an ideal
external signal. No git push (parent does).**

Base: mission007/ref servo (bandgap + ota_fc_v3, Miller 50 kΩ+2 pF,
PMOS m4/m16/m18, Rset 556 µm untrimmed, W40/L1.5 cascode mirror),
Vout=1.65 V fixed. 83 ngspice tran decks (`scripts/run_startup.py`,
decks/logs retained) + trim MC (`scripts/trim_cal.py`, 20k dies/scenario,
tests `scripts/test_trim_cal.py` 7/7 pass). Final = last-20 µs mean;
peak ratio vs same-deck final (untrimmed ss/ff finals are 84.3/123.6 µA —
containment judged relative, absolute trim is Mission007's result).

## Predeclared limits (before any Mission008 run)
L1 peak delivered Iref ≤1.5× final · L2 peak Iout ≤1.5× · L3 settle ±2 %
by ramp_end+50 µs · L4 Qex=∫max(Iref−1.02·final,0)dt ≤1000 pC ·
L5 final within ±1 % of same-corner baseline · L6 late swing <1 % ·
L7 extra static Idd ≤10 µA. Enable = ramp_end+20 µs unless stated;
S-switches ideal (Ron=100 Ω, no charge injection) except MOS variants.

## 1. Baseline reproduction — FAIL, mechanism identified
| ramp | tt27 | ff−40 | ss125 | Qex tt/ff/ss |
|---|---|---|---|---|
| 1 µs | 2.34× | 2.05× | 2.53× | 24/19/26 pC |
| 20 µs (m007 condition, tt) | 8.14× | — | — | 2141 pC |
| 100 µs | 7.77× | 8.83× | 6.08× | 8877/13363/5315 pC |
| 10 ms | 7.57× | 8.34× | 5.96× | 724k/1071k/445k pC |

20 µs tt reproduces m007's 8.1×. Mechanism (tt/100 µs waveform): OTA
saturates pg2≈0 V while Vref rises; vs overshoots to 1.89 V; loop only
closes at Vdd≈2.6 V. Fast ramp is benign only because Vdd is still low
while pg2 is railed. Slow ramp = excess current for ~ms (Qex ~1 µC,
Eex ~1.2–1.7 µJ at Vdd, peak Idd 1.36–1.91 mA vs 0.37–0.48 mA final).
**Any containment that only works on fast ramps is worthless — this
killed the compensation tweak (§2).**

## 2. Containment comparison (screen tt27+ff−40 @1 µs, confirm 3 corners × 3 ramps)
| variant | peak Iref | Qex | settle | extra Idd | verdict |
|---|---|---|---|---|---|
| **ctrl_en**: pg2 held VDD + OTA isolated till en | **1.16–1.22× all 9** | ≤8 pC | ramp+22–41 µs | 0 | **PASS L1–L7** |
| ctrl_en soft (en rise 20 µs) | 1.18–1.20× (screen) | 4 pC | ramp+33 µs | 0 | PASS, no benefit vs 1 µs rise |
| **iso_out_mos**: PMOS W40/L1 series + pulldowns till en | **1.00–1.03× all 9** | ≈0 | ramp+21 µs | ~0, final −0.17 % | **PASS** (Ron cost) |
| iso_out S-switch (ideal, abrupt) | 2.09/1.60× screen | 9/6 pC | ramp+21 µs | 0 | FAIL L1 (enable node-cap spike; Iout peak 1.07× passes) |
| ctrl_en+iso_mos combo | 1.19–1.22× (3 decks) | 4 pC | ramp+22 µs | final −0.17 % | PASS, no gain over ctrl_en alone |
| prechgfix replica+OTA-isolate | tt 1.22–1.30×, ff 1.16–1.20×, **ss 2.26–2.58×** | ≤140 pC | ramp+21 µs | **+20–32 µA** | **FAIL ss + L7** |
| prechg first sizing (Rrep 485 µm) | 1.66–2.06× | 1017–3949 pC | — | +49–63 µA | FAIL — my sizing error preserved: Rrep to gnd carries Vpgrep/R, not (Vdd−Vpgrep)/R; fixed at 1024 µm above |
| diode clamp 2×PMOS stack m1/m4/m16 | 2.26–2.33× (≈baseline) | ~24 pC | — | ~0 | FAIL: OTA sink overpowers clamp, pg2 still rails 0 V |
| Miller 5 pF | 2.24–2.44× | — | — | 0 | FAIL (worse than 2 pF) |
| Miller 2 pF + Cpg 5 pF→VDD | 1.14–1.24× @1 µs, **5.96–8.91× @100 µs/10 ms** | up to 1.08 µC | — | 0 | FAIL slow ramp (cap tracks fast ramp only) |
| Miller Rcomp 10 kΩ | 1.93–2.22× | — | — | 0 | FAIL |
| slew limit Rlim 1 MΩ/5 MΩ OTA→pg2 +2 pF | 1.04–1.15× | ≤262 pC | **oscillates, late swing 3.8–21 µA** | ~0 | FAIL L3/L6 stability |

Enable-timing sensitivity (tt, 10 ms ramp, enable at Vdd=2.5 V instead
of ramp_end+20 µs): ctrl_en 1.09× PASS, iso_mos 1.05× PASS,
S-switch iso 1.68× FAIL, prechg (bad sizing) 1.40× but Qex 15,129 pC
FAIL. Controlled enable is not timing-critical down to 2.5 V at tt —
but the enable generator itself (POR/bias-valid) is POR42 territory,
not designed or claimed here.
Numerical note: 10 ms decks used 2 µs max step; late-swing/settle there
were step artifacts — fine-step (0.25 µs) re-runs: ctrl_en tt swing
2.55→0.056 µA, prechgfix ff settle ramp+118→+26 µs (`*_finestep` decks).
Peak/Qex at coarse step were already consistent.

**Recommendation: ctrl_en primary** (no DC cost, no Ron error, peak
1.22× worst). iso_mos as optional second layer only if load must see
literally zero current before enable (it also blocks internal branch
current; ctrl_en peak Idd ≤607 µA vs baseline ≤1914 µA). Real switch
charge injection, enable generation, brownout/re-enable, and extracted
parasitics: NOT_RUN.

## 3. Trim calibration algorithm (python MC, plant from m007)
Code map: c∈[0,100], Rscale=0.80+0.005c (101 codes, 7 bit, 101–127
invalid). Plant s_true lognormal σ=6.8 % (R corner σ6.7 % + Vref
mismatch 1.10 % + ratio 0.48 %, RSS); measurement σ_m/reading, ADC
quantization 0.05 %, averaging N. 20,000 dies/scenario, same dies/seeds
per algorithm.

Nominal (σ_m=0.1 %, N=16): interp+verify 3.03 meas/die, σ_err=0.158 %,
p99 |err|=0.272 % — equal to binary search (9.75 meas, p99 0.277 %) and
101-code scan (p99 0.278 %); ideal quantization bound p99 0.262 %.
Noisy (σ_m=0.3 %, N=16): interp+verify best, p99 0.310 %, frac
|err|>0.35 % = 0.21 % vs binary 0.47 %, no-verify 0.63 %.
No averaging (σ_m=0.3 %, N=1): all FAIL guardband — 20–27 % of dies
|err|>0.35 %, p99 ~0.70–0.87 %. **Averaging is mandatory** (N≥16 at
σ_m=0.3 %, or σ_m≤0.1 % with N≥4 by σ/√N scaling, ESTIMATED).
1 % outliers + median-of-16: p99 0.274 % ≈ nominal — median required,
mean not tested with outliers. Wide plant σ_s=10 %: 1.70 % of dies
outside trim range → railed code + residual >0.35 %; verify step flags
1.66 % (interp) — **range saturation is detectable, must flag/reject,
never ship railed**. Nominal plant: 0.06 % outside range.
Verify-flag false positives: at σ_m=0.3 %/N=16, 3.9 % flagged vs 0.21 %
truly >0.35 % (quantization edge + measurement noise) — production
rule should re-measure flagged dies with larger N before reject.

Calibration flow spec (proposed, not silicon-proven): soak 25±5 °C,
Vdd 3.30±0.05 V, wait ≥ enable+50 µs settle (§2), measure Iout (or Iref
test mux) at c=0 and c=100 (N=16 median each), interpolate, set code,
verify |err|≤0.30 % else ±correction (max 2), accept |err|≤0.35 %,
rail+residual ⇒ reject/bin. Post-trim PVT residual −0.99…+0.99 %
(m007) stacks on cal residual σ0.16 % — total still inside ±2 % with
the m007 caveats (mismatch-TC, switch Ron TC NOT_RUN).

## 4. Trim storage / power-cycle / error detect (bit-flip MC, 20k trials/cell)
| scheme | 1-bit flip | 2-bit flip |
|---|---|---|
| raw 7 b | 90.1 % undetected-wrong (worst Ierr 40 %) | 84.1 % undetected |
| +parity | 100 % detected | 85.4 % undetected |
| +CRC4 | 100 % detected | 100 % detected |
| dual copy +parity | 100 % recovered | 0 % undetected (93.4 % detected, 6.6 % recovered) |
| **dual copy +CRC4** | **100 % recovered** | **0 % undetected (47.7 % recovered)** |

Spec: store dual copy (7 b code + CRC4) in OTP/eFuse, codes 101–127
invalid; power-cycle load only after bias-valid, shadow register +
commit strobe, readback-compare both copies; single-copy CRC fail ⇒ use
other copy + fault flag; both fail/disagree ⇒ default code 40 (1.00×),
metering inhibited + fault flag (never silently use corrupt code).
CRC4 polynomial x⁴+x+1 as simulated; unit tests prove all single-bit
flips detected for every valid code and invalid codes rejected.

## 5. Honest limits / next
- Enable source, switch charge injection/leakage (ss125 hot leakage
  through held-off pg2/iso switches), brownout, extracted layout:
  NOT_RUN. S-switch results are ideal-switch bounds; MOS iso is the
  realistic isolation data point, ctrl_en switches still ideal.
- Startup at trimmed ss/ff codes, supply 3.0/3.6 V startup, mismatch
  MC startup: NOT_RUN (finals here untrimmed).
- Trim MC plant σ_s is a model (corner→σ assumption stated); trim-switch
  Ron/TC and segmented-Rset layout remain m007 open items.
- Production adoption / POR42 / freeze: untouched, owner-gated.

Files: `results.json` (startup+trim), `results_startup.json`,
`results_trim.json`, `scripts/run_startup.py`, `scripts/trim_cal.py`,
`scripts/test_trim_cal.py`, `decks/` (83), `logs/` (raw+logs, ~140 MB —
parent may exclude raw from push).
