# Option A energy-accuracy study, part 2 (5bb, 2026-12-20)

Continues OPTION_A_ENERGY_STUDY.md (5ba). Same user decision: SNDR
>=85 dB/500 Hz NOT removed or relaxed, Option C (chopping + loop
redesign) kept as fallback, dual R-EN/R-SNDR reporting. No spec
changed by this document.

## Dual reporting (mandatory)

- R-SNDR: FAIL as-built (spec met in 4.9% of trials, median
  68.8 dB, 5aw). Unchanged by anything below.
- R-EN (proposed): |P err| <= 0.5% for 0.05Ib..Imax at PF >= 0.5
  after one-point gain cal, HPF mandatory. Part 2 extends the
  evidence to Q, Vrms, Irms, S, temperature, sensor phase,
  DC-in-AC and long-window starting current, and closes the
  error budget.

## Method

adc/run_option_a_part2.c, log adc/option_a_part2_5bb.log. Same
behavioural chain as part 1 (modulator + CIC + droop + HPF,
offset MC sigma 1.23 mV, Ib = 53 mV pk, Imax = 6Ib, one-point
cal factor 1.00265 reproduced exactly). Q uses the RTL method:
V delayed 32 samples at 6.4 kHz (metrology_v4 QDELAY=32).
M = 16-24 offset trials per point, 0.5 s discard + 1.0 s measure.

## Results

### Q / Vrms / Irms / S at 50 Hz

| point | P err % | Q err % | Vrms % | Irms % | S % |
|---|---|---|---|---|---|
| Ib PF1 | max 0.0003 | +0.319 (of S) | 0.0001 | 0.0003 | 0.0003 |
| Ib PF0.8 lag | 0.0003 | +0.408 | 0.0001 | 0.0007 | 0.0007 |
| Ib PF0.5 lag | 0.0009 | +0.167 | 0.0002 | 0.0011 | 0.0012 |
| Ib PF0.5 lead | 0.0009 | -0.201 | 0.0001 | 0.0011 | 0.0012 |
| 0.05Ib PF0.5 | 0.015 | +0.178 | 0.0001 | 0.0092 | 0.0092 |

Vrms/Irms/S are excellent (<=0.0012% at Ib). Q carries a
systematic +0.17..+0.41% bias at 50 Hz (sd ~0.0002%, i.e. a
deterministic phase error in the fixed-delay method + HPF/droop
phase, not noise). It is calibratable at 50 Hz, but see frequency.

### Q frequency sensitivity -- the real Q problem

Fixed 32-sample delay is exactly 90 deg only at 50 Hz:

| freq | Q err % (Ib PF0.5) | P err % |
|---|---|---|
| 47.5 Hz | +4.05 | 0.006 |
| 49 Hz | +1.94 | 0.005 |
| 50 Hz | +0.17 | 0.001 |
| 51 Hz | -1.70 | 0.005 |
| 52.5 Hz | -4.99 | 0.001 |

~1.8% Q error per Hz. P is unaffected. Fix is firmware-only and
PPA-free: metrology_v4 already measures period_samples; apply a
frequency-dependent Q correction coefficient (analytic:
Q_meas = Q cos(d) + P sin(d), d = 90deg*(f/50 - 1) plus the
50 Hz bias term), or interpolate the delay line. Queued as a
firmware step; until then reactive energy accuracy is NOT
claimed off 50 Hz. This is independent of the ADC/SNDR question.

### Temperature (bandgap TC, shared reference)

Worst-sign TC +-29 ppm/K (5w), cal at 25 C, gain factor applied
to both channels: P err +0.203% at -10 C, -0.203% at 60 C,
confirming part 1's analytic +-0.20%. Vrms/Irms move half that
(+-0.102%). This remains the largest single R-EN budget item.
Mitigations if margin is needed: temperature-compensated gain
coefficient in firmware (needs a temp sensor / RTC crystal
proxy), or bandgap TC trim. Not required for the 0.5% budget
alone, but it consumes 40% of it.

### Sensor phase error (injected on I channel)

Matches analytic tan(phi)*dphi exactly: +0.05 deg gives
P +0.151% at PF0.5, +0.868% at PF0.1; +0.2 deg gives +0.604%
at PF0.5 -- over the whole 0.5% budget by itself. Conclusion:
one-coefficient phase calibration is MANDATORY unless the chosen
CT/shunt + divider guarantees < ~0.05 deg over current and
temperature (typical CTs do not). Phase cal is a firmware
coefficient + factory procedure (cal at PF0.5), zero PPA.
Queued with the Q frequency correction as one calibration step.

### DC in AC

DC offset 0.5*Ipk in the current channel, steady state:
P err max 0.0004%, Irms max 0.0005% at Ib and 0.1Ib -- HPF
rejects it completely, as required. (First run showed Irms
+1.67%; that was an HPF pre-init artefact in the testbench --
DC step transient with tau 0.64 s -- fixed and re-run; recorded
here so the number is not rediscovered as a design bug. Real
implication: after a genuine DC step in service, Irms/P settle
with the same 0.64 s tau; energy impact negligible.)

### Long-window starting current

0.004Ib PF1, mean of 10 x 1 s windows: sd 0.015%, p95 0.028%,
max 0.031% (M=32) vs 1 s sd 0.044% (part 1) -- averages down
~1/sqrt(T) as expected. Starting-current detection and energy
accumulation at 0.004Ib are comfortably inside budget.

## Closed R-EN error budget (P, 0.05Ib..Imax, PF >= 0.5)

| item | worst % | basis |
|---|---|---|
| ADC chain (offset MC, tones, kT/C) | 0.013 | 5ba max |
| Bandgap TC -10..60 C (shared ref) | 0.203 | measured above |
| Sensor phase after cal (residual 0.02 deg assumed) | 0.060 | analytic PF0.5 |
| Sensor/divider gain drift (assumed, unverified) | 0.100 | placeholder -- sensor selection open |
| Frequency 47.5-52.5 Hz | 0.006 | 5ba/above |
| Harmonics (study profile) | 0.004 | 5ba |
| DC in AC 0.5 Ipk | 0.001 | measured above |
| **Worst-case sum** | **0.387** | inside proposed 0.5% |
| **RSS** | **0.235** | |

Without phase cal the budget fails at PF0.5 for sensor phase
>= 0.17 deg; with it, margin is 0.11% worst-case. The two
assumed rows (phase residual, sensor gain drift) are the open
items -- they close at sensor selection + cal procedure design,
not by ADC work. Exact IS 16444 / IEC 62053-21 class-1 table
confirmation is still open (no standard text in workspace;
not asserted from memory).

## Recommendation to Vishnuu (spec-change decision input)

Evidence now supports requesting: keep R-SNDR as a reported
(not gating) metric OR re-spec it, with R-EN <= 0.5% as the
gating accuracy requirement, conditional on (a) phase cal +
Q frequency correction firmware step, (b) sensor selection
closing the two assumed budget rows, (c) exact class-1 table
check. Option C remains the fallback if a contractual SNDR/THD
claim appears; nothing in parts 1-2 makes chopping more
attractive for energy. No spec changed until Vishnuu decides.

PPA unchanged: die 3.3x3.3 mm, logic ~1.03 mm2, SRAM 3.109 mm2,
AFE keepout 0.33 mm2, AFE 4.77 mW tt. Calibration fixes are
firmware-only (zero PPA). DRT: 5az full rerun died at iteration
1 start (iter0 end 10,355 violations -- worse than 5at 7,956;
droop_comp + PDN straps added since), relaunched detached
5bb (pnr/run_5bb_drt.log, iteration 0 running); convergence
still unproven. No full-chip analog layout started;
SMIC180/AEIC untouched.
