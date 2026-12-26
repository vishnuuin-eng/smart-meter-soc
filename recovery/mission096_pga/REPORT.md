# Mission096 — PGA only close: resistor recentre, larger MC, asym margin
2026-12-26. GF180MCU 3.3V smart-meter PGA only, schematic only, no layout,
no AFE PVT/MC, no push, production HOLD, ≤105°C. ngspice-42.
195 decks, all rc=0, no error/abort/timestep lines in logs.
Labels: [M] measured, [E] arithmetic on measured, [U] scenario/unqualified.
Gate (as 090–095): fold ≤0.55µV, asym ≤0.5%, |gain err| ≤2%, SNDR20 ≥85dB.

**Headline: PGA schematic-level CLOSE candidate [M] — w1.25 switches,
real ppolyf_u R1 (W4×L22.227µ) / Rf (W4×L182.286µ, scale 1.0),
real clockgen093 iref raised 12.5→15µA + real bootstrap driver.
Nominal gain −0.505…+0.805%, asym max 0.242% (margin 0.258pp, was
0.121pp), ripple ≤29.8mVpp, fold 0.5076µV ss105. Larger MC n=8/corner
(32 samples, was n=3): 0 gain fails, 0 asym fails, asym max 0.252%,
gain −0.692…+0.915%. THD improved. Failures retired: 2 schematic-level
(real-resistor recentre, thin asym margin). NOT fully qualified: fold MC
margin thin (max 0.5484 vs 0.55), offset MC sd up to 364µV ss105,
resistor Pelgrom scenario [U], ff oxide bound 3.64V, n=8 not yield,
layout/PEX owed. AFE NOT closed.**

## 1. Resistor recentre sweep [M]
Rf length scale ×0.9975/1.0/1.0025/1.005, real ppolyf_u, iref12.5µA,
4 corners × dv −20/0/+20mV:
| Rf scale | gain err range % | centre % | spread pp | asym max % |
|---:|---:|---:|---:|---:|
| 0.9975 | −1.212…+0.317 | −0.448 | 1.529 | 0.346 |
| 1.0000 | −1.001…+0.558 | −0.221 | 1.559 | 0.379 |
| 1.0025 | −0.704…+0.817 | +0.056 | 1.521 | 0.370 |
| 1.0050 | −0.469…+1.077 | +0.304 | 1.546 | 0.345 |
Scale 1.0025 centres gain at iref12.5µA (replicates 095 real-resistor
−1.001…+0.558% at scale 1.0 exactly). Spread ~1.53pp is corner/TC
driven, not removed by recentre; calibration still assumed for metering
accuracy (gain gate ±2% passes uncalibrated at all corners).

## 2. Asym-margin variants [M]
At Rf scale 1.0025, worst corners ssm40/ss105:
| variant | asym ssm40/ss105 % | gain ssm40/ss105 % | ripple max mVpp |
|---|---:|---:|---:|
| w1.25 i12.5 (base) | 0.370 / 0.242 | +0.817 / +0.530 | 24.9 |
| w1.1 i12.5 | 0.352 / 0.263 | +0.820 / +0.562 | 25.1 |
| w1.4 i12.5 | 0.354 / 0.328 | +0.828 / +0.498 | 25.0 |
| w1.25 i10µA | **0.559 FAIL** / 0.315 | +0.377 / +0.012 | 29.5 |
| w1.25 i15µA | **0.239 / 0.232** | +1.040 / +0.820 | 21.9 |
Switch width is not the lever; clockgen iref (guard/lag centring) is.
i10µA falsified (asym fail). i15µA cuts asym ~35% and ripple ~12%,
gain shifts +~0.25pp, Idd +~5µA — compensable by Rf scale 1.0025→1.0.

## 3. Chosen candidate nominal [M]
w1.25, iref15µA, Rf scale 1.0 (L182.286µ), real resistors:
| corner | gain err % | asym % | ripple mVpp | offset µV | Idd mA | oxide V |
|---|---:|---:|---:|---:|---:|---:|
| ss105 | +0.555 | 0.199 | 22.06 | −2.4 | 0.365 | 3.032 |
| ssm40 | +0.805 | 0.242 | 22.46 | +2.6 | 0.369 | 3.142 |
| tt27 | +0.281 | 0.071 | 26.46 | −0.4 | 0.379 | 3.312 |
| ffm40 | −0.505 | 0.049 | 29.75 | −2.6 | 0.396 | 3.641 |
Gain centre +0.15%, spread 1.31pp (better than any i12.5 scale),
asym margin 0.258pp. ff oxide bound 3.64V retained (bound method,
as 093/095; startup oxide NOT_RUN here).

## 4. Larger MC [M+U]
Transistor mismatch (seeds 9601–9608) + real resistors + resistor
mismatch scenario [U: σR1=0.10% assumed, Pelgrom area scaling,
no foundry coefficient in open PDK, as 095], n=8/corner:
| corner | gain mean±sd % | gain range % | asym mean/max % | offset sd µV | fails |
|---|---:|---:|---:|---:|---:|
| ss105 | +0.590±0.100 | +0.452…+0.760 | 0.187 / 0.225 | 364 | 0/8 |
| ssm40 | +0.785±0.065 | +0.711…+0.915 | 0.233 / 0.252 | 94 | 0/8 |
| tt27 | +0.283±0.092 | +0.118…+0.409 | 0.063 / 0.113 | 84 | 0/8 |
| ffm40 | −0.554±0.141 | −0.692…−0.284 | 0.054 / 0.118 | 77 | 0/8 |
All 32: gain −0.692…+0.915%, asym max 0.252% (margin 0.248pp),
ripple max 41.0mVpp (ffm40 seed9602). Offset retained: ss105
range −684…+455µV in-ref — chopping does not remove mismatch offset
at 105°C in this deck; offset calibration / larger input pair is a
system decision, not hidden. n=8/corner is evidence, not yield.

## 5. Fold noise / THD [M+E, static-plateau U]
Fold (091/095 method, fnoicor=1, real resistors): ss105 0.5076µV ✓,
ssm40 0.3138, tt27 0.3359, ffm40 0.2521. MC ss105 n=8:
0.492–0.548µV, 8/8 ≤0.55 but margin only 0.0016µV at max — thin,
retained. SNDR20 ~86.7dB by 095 RSS method [E], unchanged fold.
THD 25.6kHz @20mVpk (rect-DFT demod, 095 estimator): tt27 0.042%,
ss105 0.049%, ssm40 0.068% — improved vs 095 (0.050/0.089%).
50Hz THD NOT_RUN (25.6kHz proxy [U]).

## 6. Verdict / retained
PGA schematic-level closed at chosen candidate; failures retired 2
schematic-level (recentre, asym margin), 0 fully qualified.
Retained: fold-MC thin margin, ss105 offset MC, ff oxide bound,
resistor Pelgrom [U], true PSS/PNoise fold NOT_RUN, layout unit-finger
resistor segmentation + DRC/LVS/PEX owed, clockgen iref15µA change
must propagate to AFE integration (guard/lag re-verify in full AFE).
Next one-by-one per owner: LDO, then BG MC, then AFE PVT/MC, layout.
Reproduce: scripts/run096.py recentre asym;
PGA_IREF=15 PGA_RFSCALE=1.0 scripts/run096.py nominal;
PGA_NSEED=8 PGA_IREF=15 PGA_RFSCALE=1.0 scripts/run096.py mc noise thd;
scripts/analyze096.py → results/results096.json. raw/ 907MB regenerable,
excluded from MANIFEST/ZIP.
