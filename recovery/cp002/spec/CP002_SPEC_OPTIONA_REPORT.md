# CP002-02 — Spec / Option A+ closure (workstream B, 2026-12-20)

Scope honoured: no sims rerun, no design files edited, no git push, no spec
relaxed, no Option A/C selection. Evidence: RECOVERY_CHECKPOINT_001,
recovery/m1/*, recovery/parallel/M6_TRACEABILITY.md, adc/ADC_SPEC.md
(authoritative internal spec), adc/OPTION_A_ENERGY_STUDY.md (5ba),
adc/OPTION_A_PART2.md (5bb), fw/CAL_RESULTS.md (5bc), plus code inspection
(rtl/metrology_v4.v, fw/dlms_model.c/.h, fw/main.c, fw/sec_store.h) and
official-source web search (CP002_SOURCES.md). Labels: [measured]=repo
evidence, [analytic]=derived here, [assumption], [unverified], [BLOCKED].

## 0. Headline

1. **Regulatory limits remain BLOCKED/TBD-verify.** Official BIS/IEC pages
   confirm editions/scope/applicability only; every numeric limit table
   (error limits per current/PF, influence quantities, starting/creep,
   temperature, harmonics, DC-in-AC, burden, RTC, EMC/insulation) is in
   paywalled/licensed text not in the workspace. No limit is asserted here.
2. **Internal ADC targets ≠ regulatory requirements.** 85 dB SNDR/500 Hz,
   harmonic energy to 2.5 kHz, amplitude error <0.1% over 2000:1 and the
   proposed R-EN |P err|≤0.5% are internal (ADC_SPEC.md, 5ba). Nothing in
   the official scope text found makes an ADC SNDR number a meter-level
   requirement; equally, absence in scope text does **not** prove no
   clause/customer spec imposes one — that check is BLOCKED on licensed
   text + customer/utility spec.
3. **R-SNDR FAIL stands** (4.9% of trials ≥85 dB, median 68.8 dB [measured
   5aw]; M1 repro 4.7%). **R-EN conditional budget now 0.454% worst-case**
   vs proposed internal 0.5% under stated supply/clock/cal assumptions
   (§3) — margin 0.046%, thinner than the 0.11% quoted in 5bb, and it
   collapses if supply regulation or sensor assumptions fail.
4. **Two new analytic defects, independent of A vs C, both must-fix:**
   (a) energy accumulator overflow at ≈1.28 kWh (§2.9); (b) creep
   threshold disabled in product firmware (§2.9). Plus gain+phase cal
   persistence still unwired (§2.2).
5. Decision package in §4: conditional recommendation only, owner gate.

## 1. Applicable standards — what is confirmed, what is BLOCKED

Full citations/URLs in CP002_SOURCES.md. Only scope/edition/applicability
below is sourced; all clause-level limits are TBD-verify-from-standard.

| Standard | Confirmed (official source) | Applicability to this product | BLOCKED |
|---|---|---|---|
| IS 16444 (Part 1):2015, reaffirmed 2020, amendments exist (BIS programme-of-work lists 4; exact current amendment set to confirm at purchase) | BIS preview cl.1: class 1 & 2 static watthour **smart** meters, 50 Hz, 1φ/3φ balanced+unbalanced, type/routine/acceptance tests; direct-connected, measuring element(s)+ToU registers+display+load switch+built-in/plug-in bidirectional comms; indoor/outdoor; import or import+export. Excludes >600 V, external-CT meters, portable, no internal load switch. References IS 13779:1999, IS 15884:2010, IS 15959 Pt1/Pt2 | **Primary candidate** IF product = direct-connected class-1 smart meter with load switch. Product definition (1φ vs 3φ, Ib/Imax, load switch, comms module) is not frozen in repo — applicability itself is owner/product TBD | All numeric limits/clauses |
| IS 16444 (Part 2):2017 (+1 amendment per BIS list) | BIS preview: transformer-operated watthour/var-hour smart meters class 0.2S/0.5S/1.0S, indoor | Only if transformer-operated variant; **not** the direct-connected class-1 baseline. Note: internal "CT sensor" ≠ "transformer-operated meter" — do not conflate | All limits |
| IS 15959 (Part 1):2011 (Amendment No.6 per BIS details page) | BIS: DLMS/COSEM companion specification, static energy meter; references IS/IEC 62056 parts | Data-exchange baseline | Object list, security, conformance criteria |
| IS 15959 (Part 2):2016 (amendments; BIS list shows Amend.3) | Smart-meter companion specification (additional to Part 1); based on CEA functional spec per foreword summaries | Smart-meter DLMS profile | Same |
| IS 15959 Part 3 (transformer-operated) | Existence indicated by secondary sources only | TBD if Pt2 product | Everything — verify edition from BIS |
| IEC 62052-11:2020 (Ed.2.0, CHF 405) | IEC webstore: general requirements/tests/test conditions for type testing AC/DC meters ≤1000 V AC; functional/mechanical/electrical/marking, EMC+climatic immunity, common accuracy-test aspects (reference conditions, repeatability, uncertainty), time-keeping accuracy added; safety moved to IEC 62052-31:2015; tamper detection/prevention **not covered** | General-requirements companion to 62053-xx; relevance to Indian BIS route TBD (IS 16444 references IS 13779 lineage, not confirmed as identical adoption) | All limits/test levels |
| IEC 62053-21:2020 (Ed.2.0, CHF 115) | IEC webstore: static AC active-energy meters classes 0.5/1/2, 50/60 Hz, **type tests only**, ≤1000 V; 2020 ed. contains only accuracy-class-specific requirements, general moved to 62052-11:2020. Preview ToC confirms existence of Table 1 starting current, Table 2 minimum current, Table 3 acceptable % error limits, Table 4 influence-quantity variation limits — **values not in preview** | Class-1 accuracy reference IF invoked by customer/export; Indian legal route is IS 16444/BIS, relationship TBD-verify | Tables 1–4 values, conditions |
| IEC 62053-23/-24 (reactive), 62052-31 (safety), 62056 (DLMS), 62059 (dependability) | Named in IEC scope notes only | TBD by product claims (reactive billing? safety cert?) | Everything |

Regulatory route note [unverified]: secondary sources report BIS
certification mandatory under Smart Meters (Quality Control) Order 2023
for IS 16444 Pt1 products. Not confirmed from Gazette/BIS primary text in
this pass — **TBD-verify** before any compliance/certification claim.
CEA/utility technical specifications may impose requirements beyond BIS
(e.g. comms, prepaid, events) — no authoritative CEA text was retrieved;
utility spec is an owner input, BLOCKED.

### Internal vs regulatory (explicit)
- Regulatory (meter level, values BLOCKED): % error vs current/PF,
  starting current, no-load/creep, influence quantities (voltage, freq,
  temperature, harmonics, DC, external fields…), burden/power, insulation/
  EMC, mechanical/climatic, display, load switch, data exchange/security.
- Internal (ADC/SoC level, adc/ADC_SPEC.md): SNDR ≥85 dB/500 Hz (**FAIL**),
  harmonic energy accuracy to 2.5 kHz, amplitude error <0.1% over 2000:1,
  "Class 1 with margin", proposed R-EN ≤0.5% (0.05Ib..Imax, PF≥0.5),
  ≤1.0% PF0.1, starting detection 0.004Ib [all proposed, 5ba].
- Internal-spec inconsistency to resolve at owner gate [analytic]:
  "amplitude error <0.1%" cannot hold at 2.45 kHz — droop-comp residual is
  ≤1.6% per channel there [measured, DROOP_RESULTS.md]; it can only be a
  fundamental-band (≤500 Hz: ≤0.031% droop residual) amplitude spec, with
  harmonics governed by *energy* error (§2.10). Wording must be fixed in
  whichever option is chosen; not changed here.

## 2. Option A+ gap reduction (analytic / existing evidence only)

### 2.1 Sensor selection + realistic cal error
No sensor is selected in repo; ratings themselves are inconsistent
(behavioural Ib=10 A/Imax=60 A scaling [5ba] vs firmware code scaling
10 Arms [dlms_model.c] vs no frozen product rating). Selection cannot be
completed here; instead the **derived sensor procurement spec** [analytic]:
- Gain drift (sensor+divider+burden, over temp+aging+self-heating):
  ≤0.10% total to keep §3 budget (placeholder row becomes a requirement).
  Equivalent: ≤~28 ppm/K average over −10..60 °C from 25 °C cal if linear
  and sole term — i.e. divider ratio TC and shunt/CT burden TC must be
  specified as *ratio* TC, not absolute.
- Phase: raw phase is calibratable (firmware range ±2° [measured 5bc]);
  **residual phase variation** over current (0.05Ib..Imax), temperature
  and PF after 1-point cal must be ≤0.02° to keep the 0.060% PF0.5 row;
  ≤0.0066° if that row is to shrink to 0.02%. CT phase typically
  0.1–0.3° raw and current-dependent [manufacturer literature, sources
  file]; shunt phase from parasitic inductance (e.g. 2 nH/200 µΩ class
  example in ADI literature) is smaller but non-zero and frequency-
  dependent — harmonic phase error is **not** corrected by the 50 Hz
  rotation. [unverified for any specific part]
- Shunt vs CT trade [analytic + literature]: shunt = no saturation,
  DC-capable, low phase, but I²R heating at Imax (60 A × 200 µΩ = 0.72 W
  illustrative) drives gain drift + isolation/thermal design; CT =
  isolation, low burden, but saturation under DC-in-AC, magnetic-tamper
  shielding, phase-vs-current. Neutral channel + tamper requirements
  (TR-06) may force CT on neutral regardless. **Decision needs frozen
  Imax + isolation architecture — owner/product input, BLOCKED.**
- Cal realism [analytic]: gain coefficient Q14 LSB = 0.0061%, half-LSB
  0.003% [rtl/meter_post_serial.v]; phase coefficient 1 µrad LSB =
  0.00017% at PF0.5 — quantisation negligible. Dominant cal errors will
  be fixture/reference accuracy, thermal state at cal, and single-point
  (PF1 gain / PF0.5 phase) extrapolation. Allocate 0.020% [assumption]
  in §3 until a cal procedure with stated fixture uncertainty exists.
  Q is **not** gain-scaled by meter_post [code comment, dlms_model.c]:
  if GAIN_Q14 ≠ 1.0 materially, Q/reactive inherits the difference —
  cal procedure must either keep gain≈1 by design scaling or scale Q.

### 2.2 Phase/gain cal persistence
[measured/code] `dlms_set_phase_cal()` exists, default 3100 µrad intrinsic
only; `sec_store_t` has **no cal fields**; main.c hardcodes GAIN_Q14=1.0
and never calls set_phase_cal (gc-sectioned out, 5bc). Consequence: after
every reset the meter runs uncalibrated (sensor phase 0.2° ⇒ +0.604% P at
PF0.5 [measured 5bb] — over proposed budget alone). Closure is defined,
not implemented (out of edit scope): add gain+phase (+version/CRC) to
provisioning record, load at boot before first accepted window, fail-safe
flag if absent, factory write path with authentication decision.
Effort small; **gate: no accuracy claim of any kind until wired+tested.**

### 2.3 Supply-noise sensitivity
[measured] Bandgap line sensitivity +17 mV/V, Vref 1.216 V [5w].
[analytic] Shared reference ⇒ energy sensitivity ≈ 2×(17 mV/V)/1.216 V
= **0.28% per 100 mV** DC supply shift; 0.028% per 10 mV. This is the
second-largest budget term unless the AFE supply is regulated: to keep
supply row ≤0.03%, AFE rail must hold ±~11 mV over line/load/temp
[analytic requirement]. Ripple: aliasing near fs (819.2 kHz) multiples
and PSRR-vs-frequency are [unverified] — no transistor PSRR sim exists;
correlated ripple on V and I channels biases P by var(g) (§2.7), small
unless ripple is large/coherent with mains. Closure: PSU spec (±mV,
ripple spectrum) + behavioural ripple injection + transistor PSRR spot
check. PSU is product-level, currently undefined — BLOCKED input.

### 2.4 Clock error / jitter
[code] Energy scaling assumes window = 12800 samples @ exactly 6.4 kHz
(2.0 s); mclk = 16×819.2 kHz from crystal/PLL [rtl/chip_top.v].
[analytic] Fractional clock error ε ⇒ energy error ≈ −ε directly
(100 ppm = 0.010%, 50 ppm = 0.005%, 500 ppm = 0.050%). Q-frequency
correction uses period_samples ratio, so clock error cancels there;
reported freq object and RTC do not cancel. 32.768 kHz tuning-fork
temperature parabola [assumption, typical −0.034 ppm/K²] gives ≈−42 ppm
at both −10 °C and 60 °C ⇒ 0.004% — inside a 50 ppm allocation **iff**
crystal+PLL meet it; no crystal/PLL is selected or simulated [unverified].
Jitter [analytic]: phase jitter 2π·50·tj; even tj=100 ns rms ⇒
0.0018°/sample, 0.0054% at PF0.5 per-sample before averaging over
12800 samples — negligible for energy; jitter matters only via modulator
aperture noise (SNDR, already FAIL) — not an R-EN risk at sane tj.

### 2.5 Bit-true HPF / metrology
[code inspection] HPF y=x−x_prev+y−(y>>>12), 26-bit state (x<<8), 18-bit
saturating output [rtl/metrology_v4.v]. [analytic]:
- Arithmetic-shift asymmetry: for y<0, y>>>12 floors, pushing y toward 0;
  for 0≤y<4096 state units (=16 output codes) y>>>12=0, so positive DC
  residual **sticks** — deadband up to +16 codes, no negative deadband.
  Worst-case DC×DC product 16×16 codes vs Ib signal (Vrms≈70710,
  Irms≈31820 codes in firmware scaling) = 1.1e-5 % at Ib, 0.0029% at
  0.004Ib starting current. Negligible for P; visible only as creep-floor
  asymmetry. Fix (round-to-nearest / sign-symmetric shift) is 1-line RTL
  when editing is authorised; not required for budget.
- Truncations elsewhere: phase_correct >>12 and energy_add >>8 floors
  are <1e-6 relative even at starting current [analytic] — negligible.
- Saturation: HPF output saturates (no wrap) [code]; overrange recovery
  time = HPF tau after saturation ends [analytic, untested].
- Remaining bit-true gap: behavioural 5ba/5bb used double-precision HPF
  pre-initialised to steady state; RTL-vs-model equivalence at low
  current (limit cycles with droop_comp IIR + HPF cascade) is
  [unverified]. Bounded closure: bit-true Python/C model of
  CIC+droop+HPF+metrology vs RTL vectors (existing tb infrastructure).

### 2.6 HPF startup / settling
[measured/code] tau=0.64 s, fc≈0.25 Hz; firmware discards first 2 s
window after reset [fw/main.c]. [analytic] Residual DC-step fraction:
4.4% at t=2 s, average 1.34% of step over the first *accepted* window
(2–4 s), 0.19% at 4 s. Energy impact: (i) discarded window = 2 s of
unregistered energy per power-up — relative error depends on outage
frequency/duration and on whether type-test energy is measured from
energisation [BLOCKED on standard text]; (ii) DC-in-AC step in service:
transient Irms/P error decays with tau, integrated energy error bounded
by ~tau×step-power — negligible over billing periods, material only for
short-window accuracy tests. Closure: define power-up behaviour spec
(register vs discard, flag in event log), test starting-current accuracy
in first accepted window.

### 2.7 3-channel correlated ref/supply noise
[measured] Shared bandgap+divider, simultaneous switching; vcm
disturbance −3.9..+3.8 mV at decision instant, density within 1 count
(6 mV) at tt/ss/ff [5ap]. [analytic] Correlated gain noise g (rms,
shared) biases P by E[(1+g)²]−1 = var(g): g=0.1% rms ⇒ 0.0001% bias;
g=1% rms ⇒ 0.01%. Correlated noise is therefore **not** a budget risk
unless reference noise/ripple exceeds ~1% rms — but the 5ap evidence
only bounds crosstalk at 6 mV/200 mV = 3% density resolution, far too
coarse to verify this. Dither: per-channel seeds required (shared
sequence bias +0.11% [5as]); verify seeds differ in chip_top integration
[unverified in this pass]. Closure: simultaneous 3ch behavioural run
with shared-ref noise + longer-window afe3 density/FFT.

### 2.8 Temperature error budget
[measured] Bandgap TC ±29 ppm/K ⇒ ±0.203% P at −10/60 °C, shared ref —
largest row [5bb]. [analytic additions]: crystal −42 ppm ⇒ 0.004%
(§2.4, assumption); sensor/divider drift inside 0.10% placeholder
(§2.1 requirement); OTA gain-leak TC, cap TC/mismatch TC, offset drift
with temperature: [unverified] — ss/ff offset σ known (1.29/1.21 mV)
but no chain temp sweep. Note −10..60 °C itself is an internal
assumption; regulatory temperature range BLOCKED (§1). Mitigations if
margin needed: firmware temp-compensated gain (needs temp sensor),
bandgap TC trim — both product decisions, neither implemented.

### 2.9 Long-duration accumulation — NEW DEFECTS
[analytic/code] `energy_add()` accumulates into int64 `p_acc_*` in units
1e-2 kWh × 2^56 and never subtracts the whole-unit increment returned.
int64 max / 2^56 = 128 units = **1.28 kWh**, after which signed overflow
(UB in C; wrap in practice) corrupts the fractional accumulator and
hence register increments. At 1840 W this is ~42 minutes of operation.
Same for q_acc_*. Host tests never accumulate this much. **Must-fix
before any long-run or accuracy claim** (mask accumulator to fractional
part after extracting whole units; add accelerated long-run test).
Also: active_import etc. are int64 in 1e-2 kWh — effectively unbounded;
persistence of energy registers across power fail: profile flash exists,
register save/restore path [unverified in this pass].
Creep: main.c sets creep threshold registers to 0 = disabled [code];
behavioural creep residual 0.013 W [measured 5ba] would therefore
register continuously (~0.11 kWh/year illustrative [analytic]) and
no-load behaviour depends entirely on ADC residual. Threshold policy
(value vs starting-current limit) BLOCKED on standard + product spec,
but shipping with threshold=0 must be an explicit decision, not a default.

### 2.10 Harmonic / wide-dynamic-range
[measured] 5ba study profile (not a standard profile): P err ≤0.004%.
Droop-comp residual ≤0.031% to 500 Hz, ≤0.14% to 1.5 kHz, ≤1.6% to
2.45 kHz per channel [DROOP_RESULTS]. [analytic] Harmonic active-power
component at 2.45 kHz carries up to ~3.2% error (V×I both drooped) of
*that harmonic's power*; total-P impact = 3.2% × (harmonic power
fraction). For harmonic power =1% of total ⇒ 0.032% — budget-visible;
=0.1% ⇒ negligible. Which case applies is BLOCKED on the standard's
harmonic influence test profile. Dynamic range: 0.05Ib..Imax P err
≤0.013% max, 0.004Ib p95 0.065% per 1 s window averaging as 1/√T
[measured 5ba/5bb]; amplitude-error <0.1% over 2000:1 as a standalone
ADC spec is [unverified] (evidence is energy-domain, M=16–48 trials,
weak tails — M1_ENERGY_GAPS uncertainty note stands). Overrange/crest-
factor/saturation-recovery: [unverified], bounded abnormal-case set
still needed.

## 3. Updated R-EN error budget (P, 0.05Ib..Imax, PF≥0.5, after cal)

| Row | Worst % | Basis / label |
|---|---|---|
| ADC chain (offset MC, tones, kT/C) | 0.013 | [measured 5ba max] |
| Bandgap TC −10..60 °C shared ref | 0.203 | [measured 5bb] |
| Sensor phase residual after cal (≤0.02°) | 0.060 | [assumption → procurement req §2.1] |
| Sensor/divider gain drift | 0.100 | [assumption → procurement req §2.1] |
| Frequency 47.5–52.5 Hz (post-5bc) | 0.020 | [measured 5bc] |
| Harmonics (study profile only) | 0.004 | [measured 5ba; standard profile BLOCKED] |
| DC-in-AC steady state | 0.001 | [measured 5bb] |
| Supply (AFE rail ±10 mV regulated) | 0.028 | [analytic §2.3; PSU undefined] |
| Clock (≤50 ppm incl. temp) | 0.005 | [analytic §2.4; crystal unselected] |
| Cal fixture + quantisation allocation | 0.020 | [assumption §2.1] |
| Correlated ref noise bias, HPF trunc/deadband, jitter | <0.001 | [analytic §2.5/2.7/2.4] |
| **Worst-case sum** | **0.454** | vs proposed internal 0.5% — margin 0.046% |
| **RSS** | **0.238** | not a yield (no distributions/correlations) |

Sensitivity: unregulated ±100 mV rail ⇒ +0.28% ⇒ 0.71% total (FAIL
proposed). Sensor phase residual 0.05° instead of 0.02° ⇒ +0.09% ⇒
0.54% (FAIL). Bandgap row alone is 40% of proposed budget. Conclusion:
R-EN ≤0.5% is **plausible but not robust** — it is a system budget
(sensor+PSU+crystal+cal), not an ADC budget; ADC contributes 0.013%.

## 4. Option A vs Option C decision package (owner gate, no selection)

Definitions: **A** = retain ADC, R-EN gating, R-SNDR reported-not-gating
(formal spec disposition required); **A+** = A plus §2 closures (sensor
procurement spec, cal persistence, PSU/clock specs, accumulator+creep
fixes, bit-true model) — needed under C as well. **C** = chopping +
loop redesign (3rd-order/OSR256/multibit+DEM) targeting guaranteed
≥85 dB. Chopping alone (B) remains rejected: ideal chop recovers only
to ~55% spec bimodal baseline, 1% residual offset (~12 µV) collapses to
6% [measured M1]; D/E closed by prior evidence.

| Criterion | A/A+ | C |
|---|---|---|
| R-SNDR ≥85 dB/500 Hz | FAIL stands, formally dispositioned | Only plausible path; unproven, needs new MC; residual-offset <<10 µV + baseline lift both required |
| R-EN / class-1 energy | Best evidence; 0.454% conditional budget | Neutral at best; all R-EN re-verified after redesign |
| Regulatory compliance | Depends on BLOCKED limits; no SNDR requirement found in official scope text, not proven absent | Same BLOCKED limits; C buys nothing regulatory unless a clause/customer spec demands SNDR/THD |
| PPA | Zero silicon change: die 3.3×3.3 mm, logic ~1.03 mm², AFE keepout 0.33 mm², AFE 4.77 mW tt [measured anchors] | Est. +~1.5 mW AFE (3rd-order, 5ar) or OSR256 bias-up; est. +0.02–0.05 mm²/ch [estimates, M1] |
| Cost/schedule | Sensor/PSU/cal/product definition + firmware fixes; analog layout proceeds on current AFE | Analog schedule reset: new modulator, MC, layout, LVS/PEX; A+ system work still required in parallel |
| Risk | Contractual/datasheet SNDR-THD claim; thin R-EN margin (§3 sensitivities) | Technical: residual fragility, ripple/injection/stability unverified at transistor level; may still miss 85 dB guarantee |
| Reversibility | C remains fallback until AFE layout freeze | Sunk analog effort if SNDR proves non-contractual |

**Conditional recommendation (not a selection):** IF (i) licensed
IS 16444 Pt1 (+amendments) / IS 15959 Pt2 text and any utility/customer
spec confirm no SNDR/THD/harmonic-amplitude requirement beyond meter-
level energy/influence limits, AND (ii) owner formally dispositions
85 dB to reported-not-gating, THEN A+ is the lower-risk path and C
spend is not justified by energy accuracy. IF any contractual SNDR/THD
claim exists or is planned for datasheet/marketing, THEN C (not B) is
required and A+ system closures proceed in parallel regardless.
Either way, immediate no-regret work: obtain licensed standards,
freeze product definition (phases, Ib/Imax, sensor, PSU, crystal,
load switch, comms), fix accumulator overflow + creep policy +
cal persistence, bit-true HPF model. No full AFE layout freeze until
owner gate decision (per recovery directive).

## 5. Blocked / TBD-verify list (precise)
1. Licensed text: IS 16444 Pt1:2015+all amendments, IS 15959 Pt1/Pt2
   (+Pt3 if applicable), IS 13779 (referenced), IEC 62052-11:2020,
   62053-21:2020 (+62053-23/24, 62052-31 if claimed). All numeric
   limits, test conditions, influence profiles: BLOCKED.
2. BIS QCO/certification route + CEA/utility spec: TBD-verify primary.
3. Product definition: phases, Un/Ib/Imax, sensor type, PSU regulation/
   ripple, crystal/PLL, temperature range, load switch, comms: owner.
4. Sensor part selection vs §2.1 procurement spec: BLOCKED on (3).
5. Transistor PSRR, chain temp sweep, 3ch correlated-noise fine bound,
   bit-true equivalence, overrange set: unverified, bounded closures
   defined in §2; none run in this pass (scope).
