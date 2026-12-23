# AUTONOMY-014 analog — chopper σ ablation (core×2 area / branch timing) + PGA early packet

**Verdict: measured improvement at ff−40, no candidate qualified. Core×2
(fold/cascode/mirror w,l×√2, input excluded) recentres D mean +266→−21 µV and
cuts σ 139.6→97.6 µV (paired seeds 101–105): |mean|+3σ 685→314 µV ≤500 at
ff−40, excursion 1.83–1.87→1.756–1.784 V, power +0.5%. But it FAILS the
pre-registered success criterion (σ ratio 0.70 >0.6, mean shift −287 µV
>100 µV) and the −287 µV systematic shift, if corner-uniform, predicts
tt27 ≈−533 µV / ff125 ≈−600 µV nominal FAIL — corner transfer UNMEASURED
(reserve sim honoured unspent), so NOT qualified. Branch timing 25/100 ns is
a null for D (paired diffs −0.2/+3.4 µV, σ unchanged): timing-interaction σ
FALSIFIED; offset 25 ns is a free excursion win (1.754–1.766 V, −70 mV, D
unchanged), 100 ns is harmful (excursion 2.026–2.034 V, device stress
2.91 V). PGA early packet placement FALSIFIED as drift cause: drift
unchanged (−2090 ss125 / +3574 ss−40 µV/µs) and zero-swing controls drift
identically (−2105/+3559) — drift is intrinsic to PGA/demod at 204.8 kHz;
packet authority is only +15.3 µV/µs per −3.4 mV swing, ~150–230× too small.
23/24 ngspice, 0 invalid, negative control exact. No push, production NOT
approved, CHOPPED_NOISE_BLOCKED / MC FAIL retained.**

Labels: TRANSISTOR_SIM = ngspice this task · ESTIMATE = analytic ·
PRIOR = autonomy013/mission016 frozen evidence, not rerun.
Pre-registration: scripts/run014.py docstring (written before any 014 sim).

## 0. Frozen baseline + negative control [TRANSISTOR_SIM]

Base = clamp+off50 candidate, ff−40, `.options seed=N` paired MC.
Frozen 013 base D (seeds 101–105): [204.22, 394.47, 243.87, 412.51, 77.13] µV,
mean +266.4, σ(sample) 139.6, |mean|+3σ = 685 µV FAIL vs 500 gate [PRIOR].
Negative control: exact base seed101 rerun → D = **204.22 µV**, excursion
1.8297 V, power 0.9745 mW — bit-identical extraction to 013; deck diff vs
frozen 013 deck verified empty modulo name/raw-path before running.
σ from n=5: CI95 ≈ [0.60σ, 2.87σ]; paired diffs are the discriminating
statistic (013 caveat retained).

## 1. Chopper paired-seed ablation, ff−40 [TRANSISTOR_SIM, 15 MC + 3 nominal]

| variant | D µV seeds101–105 | mean | σ | σ ratio | paired diff mean±sd | \|mean\|+3σ | excursion V | P mW |
|---|---|---:|---:|---:|---|---:|---|---:|
| base off50 [PRIOR] | 204, 394, 244, 413, 77 | +266 | 139.6 | 1.00 | — | 685 FAIL | 1.830–1.867 | 0.975–0.981 |
| core2x: mnf/mpc/mnc/mpref/mpout w,l×√2 | −94, 74, −48, 88, −126 | **−21** | **97.6** | 0.70 | −287±49 | **314** | 1.756–1.784 | 0.980–0.986 |
| off25: branch offset 50→25 ns | 204, 394, 244, 412, 77 | +266 | 139.6 | 1.00 | −0.2±0.0 | 685 FAIL | **1.754–1.766** | 0.973–0.979 |
| off100: branch offset 50→100 ns | 208, 398, 247, 416, 81 | +270 | 139.5 | 1.00 | +3.4±0.2 | 688 FAIL | 2.026–2.034 | 0.994–1.002 |

Nominal ff−40 (no mismatch): core2x **−11.0 µV** (base +275.5 [PRIOR],
shift −286.5, matches paired mean −287.5 ⇒ shift is systematic dynamic-
cancellation recentring, not a mismatch-draw artefact); off25 +275.2 µV,
off100 +279.1 µV. Fold pre-input plateau core2x 0.611–0.630 V — no plateau
collapse (contrast coreWL×4 0.466–0.484 V [PRIOR 013]); ×2 gate caps still
settle in the 1.22 µs half-cycle, ×4 did not.

Findings:
- **H1 core2x: pre-registered criterion FAIL, qualification arithmetic at
  ff−40 PASS (n=5 screen only).** σ ratio 0.70 (need ≤0.6), |shift| 287 µV
  (need ≤100). Improvement is mostly recentring + modest σ cut. Cost:
  scaled-device gate area 4,218→8,436 µm²/OTA (+4,218; ×3 ch = +12.7k µm²
  gate area before layout, AFE keepout already overflowed [PRIOR]) —
  area-expensive. **Corner risk is the blocker**: a corner-uniform −287 µV
  shift predicts tt27 −246.5−287 ≈ −533 µV and ff125 −313−287 ≈ −600 µV
  nominal, both FAIL [ESTIMATE from PRIOR nominals; shift corner-dependence
  unmeasured — 013 input-WL×2 shift was corner-hostile in exactly this way].
  Do not adopt on ff−40 evidence alone.
- **H2 timing: σ/mean lever FALSIFIED** over 25–100 ns (diffs ≤3.4 µV,
  σ ratio 1.00). Residual σ therefore sits in core-device dynamic mismatch
  (core2x moves it), not switch timing, not input pair [PRIOR 013], not
  switch area [PRIOR 013]. **off25 adopted as excursion-only improvement
  candidate**: −70 mV excursion, −2 µW, D identical; off100 rejected
  (excursion +200 mV, all-device |Vg−term| 2.91 V nominal, +20 µW).
  core2x+off25 combination untested — interaction unknown, no claim.
- Seed103 ripple_pk 3.06–3.36 mV in all variants (base 3.36 [PRIOR]):
  pair-asymmetry artefact preserved, variant-independent.
- Rating abs-max still UNKNOWN; excursion ≤1.79 V core2x/off25 is
  provisional-margin improvement only, not a rating pass.

## 2. Per-die D-trim sizing [ESTIMATE, no actuator deck]

Base ff−40: trim must cover mean±3σ = [−152, +685] µV, width 838 µV;
5-bit trim ⇒ 27 µV step, residual ≤±13.5 µV quantisation — range/resolution
are easy. The blocker is temperature: nominal systematic tempco
(275.5−(−313))/165 K ≈ +3.57 µV/K (ff corners [PRIOR]); a one-time trim at
27 °C leaves ≈+239 µV at −40 °C / −350 µV at 125 °C systematic [ESTIMATE,
linear] before σ — trim alone cannot hold |D|≤500 over temperature without
periodic recalibration or tempco compensation. With core2x σ=97.6 µV the
trim width shrinks to 586 µV, but its corner systematic is unmeasured (§1).
Trim is a complement to a corner-centred candidate, not a substitute.

## 3. PGA early packet, fchop 204.8 kHz [TRANSISTOR_SIM, 4 decks]

Early placement charge [0.1,0.6] µs, dump [0.8,1.3] µs, W=0.5 µs, 1.14 µs
margin to chop edge (013 late placement: dump ended 41 ns before edge,
drift −2125 ss125 W=1.0 / +3575 ss−40 W=0.5 µV/µs [PRIOR]).

| deck | swing mV | drift µV/µs | ripple mVpp | ctop charge/dump err mV | P mW |
|---|---:|---:|---:|---|---:|
| ss125 early | −3.4 | **−2090.0 FAIL** | 92.9 | 0.000 / +0.044 | 0.435 |
| ss−40 early | −3.4 | **+3574.4 FAIL** | 151.2 | 0.000 / −0.104 | 0.436 |
| ss125 early, zero-swing control | 0 | −2105.5 | 93.5 | 0.000 / +0.047 | 0.435 |
| ss−40 early, zero-swing control | 0 | +3559.2 | 150.6 | 0.000 / −0.101 | 0.436 |

- **Placement hypothesis FALSIFIED**: early window changes drift by
  ≤35 µV/µs (ss125, confounded W 1.0→0.5) and 0.1 µs placement shift at
  ss−40 changes it by −0.1 µV/µs. **Packet charge exonerated**: zero-swing
  controls drift the same; differential packet authority
  = +15.4 (ss125) / +15.3 (ss−40) µV/µs per −3.4 mV swing — consistent,
  correctly signed as a servo actuator, but ~150–230× too small vs
  intrinsic drift (linear extrapolation needs ~0.5–0.8 V swing [ESTIMATE]).
- Drift is **intrinsic to PGA/demod at 204.8 kHz** (ripple 93/151 mVpp;
  demod gain/settling [PRIOR 016: gain@204k 6.67 vs 8.00 ss125] and/or
  ripple rectification/extraction aliasing — not separable in these decks).
  Packet switch settling PASS again (≤0.104 mV). Pass criterion
  |drift|≤20 µV/µs FAIL by ~100–180×. CHOPPED_NOISE_BLOCKED retained;
  ADC 20 mV/85 dB still ESTIMATE-only [PRIOR 013], FAIL not retired.

## 4. Ledger + next discriminating experiment

23/24 ngspice: 1 negative control + 15 paired MC (5 seeds×3 variants) +
3 nominal + 4 PGA (2 early + 2 zero-swing controls). 0 invalid, 0 reruns,
all rc=0; 1 reserve sim unspent per pre-registration (invalid-rerun only).
Decks/logs/scripts/results.json/ledger.json in this folder.

Next (in order, each bounded):
1. **core2x corner transfer, nominal tt27/ff125/ss−40 (3 sims)** — the
   single discriminating test for the −287 µV shift. If corner-hostile:
   fractional core scale (area ×~1.4) and/or core2x + counter-shift
   (input resize opposite sign [PRIOR 013: inWL×2 = −206 µV]) to centre
   all corners; add off25 (excursion) once D-centring is fixed.
2. Only after nominal all-corner |D|≤~300 µV: seeded MC n≥30 ff−40+ff125
   on frozen candidate; area ledger update (+4.2k µm²/OTA gate) vs AFE
   keepout owner decision.
3. **PGA intrinsic drift root-cause**: fc102.4 kHz control deck + demod
   settling/ripple-rectification separation (save out waveform, windowed
   means per chop phase) before any further packet-servo work; packet
   authority +15 µV/µs/−3.4 mV is the servo gain to design against.
