# M1.3 Energy-accuracy gap analysis vs 5ba-5bc

Evidence base (not rerun): OPTION_A_ENERGY_STUDY.md (5ba, M=48/point,
1 s windows), OPTION_A_PART2.md (5bb, M=16-24), fw/CAL_RESULTS.md
(5bc phase-cal + Q-frequency firmware). Dual reporting: R-SNDR FAIL
unchanged; below is R-EN only. Proposed R-EN budget |P err|<=0.5%
(0.05Ib..Imax, PF>=0.5) is internal/unconfirmed vs IS 16444 /
IEC 62053-21 class-1 table — that confirmation is itself gap #1.

## Covered (behavioural, after 1-pt gain cal + mandatory HPF)
| item | result | source |
|---|---|---|
| P vs current 0.002-6 Ib, PF 0.1-1 lag/lead | <=0.013% max >=0.05Ib; 0.004Ib p95 0.065% | 5ba |
| Voltage 0.8/1.15 Un; freq 47.5/52.5 Hz | <=0.0006%; <=0.0064% | 5ba |
| Harmonics (study profile, not standard) | <=0.004% | 5ba |
| Creep I=0 | residual ~700x below 0.004Ib power | 5ba |
| Q/Vrms/Irms/S at 50 Hz | Vrms/Irms/S <=0.0012% at Ib; Q bias +0.17..0.41% | 5bb |
| Q vs frequency | +4.05/-4.99% at 47.5/52.5 Hz -> <=0.007% after 5bc firmware | 5bb/5bc |
| Sensor phase | +0.2 deg = +0.604% P @PF0.5 -> -0.0005% after 5bc cal (host test) | 5bb/5bc |
| Bandgap TC +-29 ppm/K shared ref | +-0.203% P at -10/60 C (largest budget item) | 5bb |
| DC-in-AC 0.5 Ipk steady state | <=0.0005% (HPF rejects) | 5bb |
| Long-window starting current | 10x1 s: sd 0.015% vs 1 s 0.044% (~1/sqrt(T)) | 5bb |
| Budget closure | worst-case sum 0.387% (~0.40% post-5bc), RSS 0.235%, vs proposed 0.5% | 5bb/5bc |

## Missing / partial (gap, why it matters, closure)
| # | item | status | risk / quantified sensitivity | closure needed |
|---|---|---|---|---|
| 1 | Exact IS 16444/IEC 62053-21 class-1 limits + influence quantities | MISSING (no standard text in workspace) | proposed 0.5% may not map to per-point limits (PF, low current, temp/voltage/freq influence) | obtain standard, map every R-EN row; gate for spec-change request |
| 2 | Temperature: full chain | PARTIAL — only bandgap TC as shared gain factor | OTA gain/leak TC, offset drift, cap TC/mismatch TC, sensor TC, crystal TC unmodelled; ss/ff offset sigma known (1.29/1.21 mV) but no temp sweep of chain | behavioural corners -10..60 C with TC terms + transistor spot checks |
| 3 | Supply noise / line sensitivity | MISSING | bandgap line +17 mV/V (5w): est. 100 mV supply shift -> ~0.14%/ch ref -> ~0.28% energy if shared (analytic est., unverified); ripple aliasing near fs multiples, PSRR vs freq, digital/substrate coupling unmodelled | analytic budget + behavioural ripple injection at alias-sensitive freqs; transistor PSRR |
| 4 | Clock variation | MISSING | fs error shifts CIC rate/HPF cutoff/Q delay; uncompensated timebase error = clock ppm directly in energy (100 ppm = 0.01%); jitter -> aperture noise/phase; period measurement compensates Q (5bc) but energy timebase path unverified | clock ppm/jitter sensitivity run; confirm firmware energy scaling vs measured period |
| 5 | Long accumulation | PARTIAL — max 10 s windows | hours-days: accumulator rounding/overflow, creep-threshold firmware, RTC drift, power-fail save/restore, HPF limit cycles at near-zero current | RTL/firmware long-run test (accelerated), overflow audit |
| 6 | 3-channel simultaneous | PARTIAL — behavioural channels independent; afe3 transistor DC only, 70-90 bit windows (5aw) | correlated ref/supply noise (V*I product bias), crosstalk, dither-sequence correlation (shared seq would bias P +0.11%, 5as — per-channel seeds used, verify in RTL integration), neutral-channel tamper paths | simultaneous 3ch behavioural with shared-ref noise + correlation; longer-window afe3 density |
| 7 | HPF phase/settling/fixed-point | PARTIAL — double-precision model, pre-initialised steady state | alpha=4095/4096 @6.4 kHz: tau 0.64 s, fc ~0.25 Hz, phase ~0.29 deg @50 Hz (common-mode if identical; differential = mismatch/fixed-point); settling ~3.2 s (5 tau) after DC step/power-up untested in energy path; fixed-point state width, truncation bias, deadband at low current not in model (5bc Q12 lesson: Q8 gave 0.03-sample bias) | bit-true HPF/metrology model vs RTL; power-up/step settling energy error |
| 8 | Sensor chain | MISSING (assumed rows: phase residual 0.02 deg, gain drift 0.100%) | CT/shunt+divider gain/phase/TC, saturation, burden; budget margin 0.11% worst-case rests on these assumptions | sensor selection + datasheet budget; cal procedure incl. sec_store persistence of phase_cal (open in 5bc) |
| 9 | Calibration realism | PARTIAL — perfect 1-pt gain + phase cal assumed | cal measurement noise, fixture accuracy, coefficient quantisation, drift/aging between cal and service, temp at cal | cal error budget; quantisation check in firmware units |
| 10 | Overrange / abnormal | MISSING | Imax crest factor, saturation recovery, voltage sag/swell, DC-in-AC transient energy (tau 0.64 s), anti-alias of out-of-band interference | bounded behavioural abnormal-case set |
| 11 | Layout/PEX parasitics | BLOCKED (gate register) | cap matching, OTA offset/GBW post-layout, coupling into Int1 | after ADC baseline decision; first-block DRC done, LVS/PEX open |

## Uncertainty vs yield (distinction the current numbers blur)
- **Die-to-die variation** (offset MC sd): what 5ba/5bb M=48/16-24
  measure. Tail estimates from M=16-48 are weak: p95 from M=48 has
  order-1-trial granularity; no confidence intervals reported.
- **Measurement uncertainty** (finite window, kT/C, tone floor):
  the 1 s sd at low current (0.044% at 0.004Ib) is mostly this; it
  averages as 1/sqrt(T) and is not a per-die defect.
- **Worst-case budget sum (0.387%) vs RSS (0.235%)**: neither is a
  yield. Two rows are assumed placeholders without distributions;
  bandgap TC is fully correlated between channels (correctly
  doubled), sensor gain/phase vs temperature correlation unknown.
  A yield claim needs distributions + correlations + cal-residual
  distribution, none of which exist yet.
- R-SNDR pass rate (4.9%, M=512, 5aw) is a yield-like number with
  binomial SE ~1 pt; M1 M=64 reproduction (4.7%) SE ~2.6 pts.
  Do not quote either as silicon yield: PDK Pelgrom unvalidated,
  unmodelled randomisation unknown.

## Priority order to close R-EN (before any spec-change request)
1. Standard limits table (#1) — everything maps to it.
2. Sensor selection + cal procedure/persistence (#8, #9).
3. Supply + clock sensitivities (#3, #4) — cheap analytic/behavioural, potentially budget-sized.
4. Bit-true HPF/metrology + settling (#7); 3ch correlated run (#6).
5. Full-chain temperature (#2); long accumulation (#5); abnormal (#10).
None of these requires ADC redesign; all are needed under candidate
A, and most under C as well (see M1_DECISION_MATRIX.md).
