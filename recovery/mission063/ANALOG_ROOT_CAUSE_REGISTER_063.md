# Mission063 Batch2 — critical analog root-cause register
2026-12-25, local only, no push, production HOLD. Gates provisional
engineering gates ≤105 °C, **none relaxed, fails preserved**.
Labels: VERIFIED = measured in cited decks; ESTIMATE = arithmetic on
measured data; NOT_QUALIFIED / FALSIFIED as marked. New work: 127 decks
(run063.py + run063b.py, ngspice-42), results063.json/results063b.json,
evidence/analytic063.json. Prior: m044–046 PGA, m060 PGA/Vcm, m061 BG,
m062 RC/flicker.

## 1. OTA RC UGB ss105 7.84 < 8 MHz — root cause corrected, fix screened
Fine interpolation (dec100): schematic 8.860 MHz/PM55.4°, RC-extracted
**7.935 MHz/PM52.6°** (m062 grid 7.844; still <8, −0.8%).
- **Gate-contact hypothesis FALSIFIED**: gate-net R×0.25, gate R×0,
  input-gate-only, bias-gate-only, and even **all extracted R×0** leave
  UGB unchanged (7.844 grid). Extracted resistance is not the limiter.
  m062's "RC/gate-R is the delta vs cap-only 8.60" attribution is
  superseded: the delta is extraction-method capacitance/device
  parasitics, not R. Do not spend layout effort on double-ended gate
  contacts for UGB (may still help noise/matching — unmeasured).
- Cap attribution VERIFIED: all-C×0 → 8.398; NA/OUT-C×0 → 8.128;
  internal (NA/NO/NB/NT)-C×0 → 8.303; gate-C×0 → 8.075; fold-C×0 →
  7.994. Caps explain ~50% of the 0.925 MHz gap; remainder is extracted
  device ad/as/bulk + Rnf/NCASC external-link delta vs schematic
  (055 discrepancy retained). Cap inventory (both-ends fF): VSS827
  VDD409 NT268 NB161 NO138 PB_FOLD82 NA72 OUT52.
- **Fix screened VERIFIED**: bias kscale 1.05 → **8.153 MHz PM52.7°**,
  Idd 123.7→129.9 µA (+5%); kscale1.10 → 8.365 MHz, 136.1 µA.
  ks1.05 margin only +1.9% — recommend ks1.10 for margin, subject to
  settling/noise/offset-MC/saturation re-verify at all corners and
  power budget (3ch AFE). NOT adopted here.
- tt27 RC 9.451 MHz, ss−40 RC 10.35 (grid) — ss105 is the only corner
  below pref. PM ≥52° everywhere measured.

## 2. PGA dynamic gain / cal
DC is closed (m060: gain 7.9997–7.9998, offset ±2 µV at CM1.65).
Dynamic chopped gain is not: base −1.73…−3.96%, SC-held −0.60…−2.11%
(045), reproduced at CM1.65 in m060 (−7.71…−7.90). Root cause VERIFIED:
chop charge injection/edge timing (nochop −8.0000 exact; fchop/2 and
5/100 ns edges much worse; buffer×2 worse). Calibration arithmetic on
045 measured gains: per-die 1-pt tt27 cal residual ≤1.24% base /
≤0.83% SC over corners; temp-table ≤1.34/0.89% — process spread
dominates, so **per-die cal mandatory**, temp table secondary.
Asymmetry 0.6–2.6% (SC 0.6–1.75%) → THD 0.19% ss105 / 0.45% ff−40,
**not removable by gain cal** — retained FAIL, needs chop edge/delay
trim study + a THD/energy-accuracy spec from owner to judge 0.83%.
Offset: MC σ_in 144–161 µV (045 n=11), chopped-averaged SAR verified
2 seeds (resid −2.6/+19.4 µV, m060); static SAR FALSIFIED. Corner
trim MC n≥31 + SAR meas path/RTL still owed. Ripple disposition
(LPF50k vs SC+Rser) remains gated by ADC input type (§3).

## 3. ADC flicker / 20 mV
Flicker fnoicor=1: SNDR201 **77.6 dB ss125 / 78.8 tt27 FAIL retained**
(m062); sizing-only closure ×4.9–6.4 area implausible. Chop residual
r≤0.394 (ss125) / 0.454 (tt) closes on paper — ESTIMATE, injection/
ripple/white-folding excluded; integrator chop tran-noise deck is the
qualifying evidence and is still NOT_RUN. ss105 k_max unmeasured
(1.320 is ss125 grid condition, do not cite as ss105).
20 mV direct: 67.7 dB f0 FAIL. Via PGA×8: ESTIMATE 86.9 dB (LPF
R400k/7.95p) / 85.8 dB (SC+Rser) ss105 vs 85 gate (≤0.795 µVrms) —
conditional on ADC input type (LPF cannot drive SC ≥0.5 pF: +23…61 mV
collapse, 046), noise-referral/SC-pin freeze, ADC own noise excluded.
**Owner freezes gating closure: ADC input type, referral, sensor
scaling.** No spec relaxation proposed.

## 4. Bandgap MC / noise — new measurements (m061 pick bg061_donly/chop)
MC mismatch, fresh process/trial, sw_stat_mismatch=1 after PDK include:
- donly tt25 n=31: mean 1.21630 V, **σ=11.44 mV (0.94%)**, range
  1.187–1.244 V. Untrimmed FAIL vs any ≤1% absolute gate at 3σ
  (3σ=34.3 mV=2.82%). Repeat run gave σ=10.97 mV — σ estimate
  itself ±~15% at n=31.
- chop static-phase tt25 n=31: mean 1.21976, σ=7.23 mV (0.59%; repeat run 9.82 mV — unstable) —
  **screen only**: static phase includes servo offset, chop
  cancellation not exercised; do not claim chop σ benefit.
- donly ss105 n=15: σ=9.52 mV — sigma not worse hot (small n).
Trim sizing ESTIMATE: range ≥±2.9%, 0.1% step ⇒ ~57 codes ⇒ 6-bit
class trim; TC penalty at large codes (057) must be rechecked at new
centre. PNP/resistor mismatch coverage in PDK unverified — σ may be
understated. Global MC still NOT_EFFECTIVE (048); corners are global
evidence.
Noise .noise tt25 Cvref47p: **fnoicor0 56.4 µVrms 1–500 Hz**
(43.1 µV 10–500), fnoicor1 **191.2 µVrms** — FAIL vs 048 provisional
≤20 µVrms by 9.0/19.6 dB. Improved vs 048's 81 µV (f0) but not closed.
Cvref47p cuts wideband (1–1 MHz 252→115 µV) with zero in-band effect.
ChopA static-phase .noise = donly (56.5 µV) as expected — **chopped
noise benefit NOT_QUALIFIED**; chopping must supply ≥9 dB in-band
rejection (f0) and only tran-noise/PNoise-style evidence can prove it.
Slow-ramp/TC/ripple passes from m061 stand; POR blanking mandatory.

## 5. Vcm
Split-packet×4 + Kelvin 5k (m060 VERIFIED): clean 1.23–1.62 mVpp,
dirty 9.4–9.8 mVpp, clean avg err +0.33…0.36 mV. **No Vcm ripple spec
exists** — pass/fail cannot be claimed. Budget ESTIMATE (063): if
in-band allocation is 0.2 µVrms, clean node needs 68 dB rejection
(505 µVrms sine-equiv), dirty 85 dB; LPF50k provides only 4.2 dB at
the 64 kHz packet rate, so demod/decimation must supply ~64 dB —
unproven end-to-end. Audit: every Vcm load must be classified
clean (PGA ref/Rin return) vs dirty (SC packet) before layout.
Comp-cap and FF-pulse compensation FALSIFIED (m060), do not retry.

## Retained FAIL / NOT_QUALIFIED (consolidated)
OTA ss105 UGB<8 as-laid (fix screened, not adopted); PGA dynamic
gain/asym/THD, untrimmed offset MC; ADC flicker f1, 20 mV direct;
BG untrimmed MC, noise f0/f1, chopped-noise unproven; Vcm dirty
ripple + missing spec/rejection proof; ADC-input/referral/sensor
freezes; POR42 owner gate; tran-noise qualifications (integrator
chop, PGA, BG chop); layout/PEX for PGA/BG/trim; yield (MC n≤31).
Chip NOT pass, production HOLD.

## Next (priority)
1. OTA ks1.10 full re-verify (PVT/settling/noise/MC/saturation) +
   extracted-vs-schematic parasitic delta audit.
2. BG trim design vs σ=11.4 mV + chopped-averaged MC + tran-noise.
3. Integrator/PGA/BG chop tran-noise decks (one method, three blocks).
4. Owner batch: ADC input type, referral, sensor scaling, Vcm spec,
   THD/energy budget, POR42 fills.
Files: ANALOG_CLOSURE_MATRIX_063.csv, run063.py, run063b.py,
results063.json, results063b.json, decks/ logs/ raw/ evidence/
(127 decks; rc_*.spice scaled-PEX variants labelled diagnostic).
