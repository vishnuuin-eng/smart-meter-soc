# CP007 — ADC workstream: fold W&L×4 experimental candidate qualification

Date 2026-12-20. Owner scope: fold ×4 is an **experimental candidate, NOT
freeze**; 85 dB @201 mVpk/500 Hz after CIC+droop remains **provisional**;
`fnoicor=0` (as-extracted) and `fnoicor=1` (PDK worst-case) both retained;
transistor-level noise/settling/PVT/mismatch qualification; flicker-model
physical-validity / foundry-applicability research; SNDR/power/area/
settling/yield vs baseline. Low-amplitude (20 mV), supply-noise,
comparator-noise and Int2 defects preserved (§7). **No signoff, no silicon
claim, no git push.** Baseline decks in `adc/` untouched.

## Implementation (experimental copies in this directory)

- `ota_fc_v3_foldWL4_exp.spice` — copy of `adc/ota_fc_v3.spice`, only
  mnf1/mnf2 enlarged W&L×4 at constant W/L: eff 50/2 µm
  (`w=10u l=2u m=5 par=5`) → 200/8 µm (`w=10u l=8u m=20 par=20`),
  gate area/side 100→1600 µm². Header labelled EXPERIMENTAL/NOT FREEZE.
- Candidate **cand** = experimental OTA + baseline `adc/bias_gen.spice`
  (exactly the CP006 `foldWL4` configuration; reproduced bit-for-bit:
  flicker ND 4.979 µVrms tt, Idd 163.2 µA).
- Sub-variant **candB** = experimental OTA + `bias_gen_foldWL4_exp.spice`
  (copy of `adc/bias_gen.spice`, NMOS reference diode + nb_cascn replica
  mirror scaled 10/2→40/8 µm, same L as fold, mirror ratio 5× preserved).
  This tests CP006's caveat that cand's +4.5% power is a bias-reference
  λ/L-mismatch artefact. It is a measured sub-variant, not an owner-approved
  change.
- **base** = `adc/ota_fc_v3.spice` + `adc/bias_gen.spice` (read-only).

Method: `cp007_adc.py` (ngspice-42, GF180MCU `gf180mcuD` PDK), reusing
CP006 `fit_en`/SC-settling topology+timing and CP006 ND budget + CP004
behavioural harness. **Measured** = ngspice `.noise` spectra (direct
25–500 Hz integration, flicker ND = 2.0× in-band e_n per CP006 derivation),
OP, L-servo AC, SC/follower settling, mismatch-MC distributions.
**Estimated** = analytic ND budget (white ND = 2.72·e_w/15.67 µV, kT/C
2.24 µV, residual 0.57 µV; 85 dB @201 mV requires total ND ≤7.99 µVrms)
and CP004 behavioural SNDR (M=32, paired seed 20261224, 225 Hz).
No transistor-level SNDR FFT. Decks/logs in `decks/`,`logs/`
(AC/SC/follower raws deleted for size, regenerable); numbers in
`cp007_results.json`. VDD points use ideal 12 µA bias injection (bandgap/
divider not in deck — supply-noise path not exercised, §7).

## Verdict

**Candidate qualifies electrically at `fnoicor=0` across PVT with margin,
and fails at `fnoicor=1` at every corner — the CP006 conclusion stands,
now with PVT/settling/mismatch evidence. The disposition blocker is
unchanged: which flicker corner represents silicon is unknown (§6).**

1. Noise/SNDR estimate @201 mV, `fnoicor=0`: cand flicker ND
   4.979 µVrms tt / 5.330 ss / 4.671 ff (base 13.092/13.936/12.261);
   behavioural SNDR 87.54 dB 32/32 tt, 87.16 29/32 ss, 87.86 32/32 ff
   (base 80.54 0/32 tt, 79.93 0/32 ss). Temp tt: 87.88 32/32 @−40 °C,
   86.80 28/32 @125 °C. VDD tt: 87.43 31/32 @3.0 V.
   `fnoicor=1`: cand flicker ND 16.752 tt / 17.964 ss µVrms, SNDR
   78.47 / 77.90 dB, 0/32 — flicker ND alone is >2× the entire 85 dB
   ND budget (7.99 µVrms), so no white/kT/C improvement can rescue it.
2. candB (scaled bias ref) is equal-or-better on noise and removes the
   power penalty: flicker ND 4.761 tt / 5.100 ss, SNDR 87.80 32/32 tt,
   87.31 30/32 ss, `fnoicor=1` 78.86 dB 0/32 (still FAIL); power
   0.5140 mW/OTA vs base 0.5154, cand 0.5386 (§3). Cost: +600 µm² bias
   gate area, GBW/PM and ff SC settling slightly worse (§4).
3. Mismatch (new): follower offset σ **halves**, 1.150→0.585 mV tt
   (N=200; ss 1.229→0.566, ff 1.299→0.556, N=100) — fold-device mismatch
   was the dominant offset contributor, as with flicker. candB σ=0.608 mV
   tt but Idd σ 1.51→0.34 µA. All variants 100% within ±5 mV in-sample.
4. Settling/gain preserved: SC Int1 |dx err| ≤65 µV tt cand (base 90),
   ≤185 ss, ≤326 ff, ≤365 @125 °C (budget class: 200 mV step, φ2≈610 ns);
   gain 69.1/69.0/69.3 dB tt/ss/ff cand (≈base), GBW 24.7/24.3/25.4 MHz.
   Thin ss cascode headroom retained: na−nd1 = 57 mV cand (base 63,
   candB 64).
5. 20 mVpk FAIL retained everywhere: cand 67.39 dB tt `fnoicor=0`,
   58.42 `fnoicor=1`, 0/32.

## 1. Noise + OP (measured spectra; SNDR analytic estimate)

Follower CL=1 pF, Ibias=12 µA, `.noise` 10 Hz–100 MHz. Power = OTA+bias_gen.

| case | e_w nV/√Hz | e_n@100Hz | flickND µV | NDtot µV | SNDR201a | SNDR20a | Idd µA | P mW | off mV | na−nd1 mV |
|---|---|---|---|---|---|---|---|---|---|---|
| base tt f0 | 15.67 | 385 | 13.092 | 13.569 | 80.40 | 60.36 | 156.2 | 0.5154 | −0.004 | 173 |
| base ss f0 | 16.26 | 410 | 13.936 | 14.405 | 79.88 | 59.84 | 155.0 | 0.5117 | −0.179 | 63 |
| base ff f0 | 15.10 | 361 | 12.261 | 12.748 | 80.94 | 60.90 | 157.1 | 0.5185 | +0.000 | 326 |
| base tt f1 | 20.81* | 1274 | 43.293 | 43.505 | 70.28 | 50.24 | 156.2 | 0.5154 | −0.004 | 173 |
| base ss f1 | 21.82* | 1356 | 46.101 | 46.314 | 69.74 | 49.70 | 155.0 | 0.5117 | −0.179 | 63 |
| base ff f1 | 19.79* | 1193 | 40.536 | 40.747 | 70.85 | 50.81 | 157.1 | 0.5185 | +0.000 | 326 |
| cand tt f0 | 15.32 | 146 | 4.979 | 6.098 | 87.35 | 67.31 | 163.2 | 0.5386 | −0.008 | 138 |
| cand ss f0 | 15.94 | 157 | 5.330 | 6.433 | 86.89 | 66.84 | 161.9 | 0.5343 | −0.192 | 57 |
| cand ff f0 | 14.79 | 137 | 4.671 | 5.808 | 87.77 | 67.73 | 164.4 | 0.5427 | +0.000 | 290 |
| cand tt f1 | 16.03 | 494 | 16.752 | 17.137 | 78.37 | 58.33 | 163.2 | 0.5386 | −0.008 | 138 |
| cand ss f1 | 16.75 | 529 | 17.964 | 18.343 | 77.78 | 57.74 | 161.9 | 0.5343 | −0.192 | 57 |
| cand ff f1 | 15.44 | 463 | 15.696 | 16.090 | 78.92 | 58.88 | 164.4 | 0.5427 | +0.000 | 290 |
| cand tt −40 °C | 12.87 | 142 | 4.813 | 5.786 | 87.81 | 67.76 | 167.1 | 0.5513 | −0.026 | 88 |
| cand tt 85 °C | 17.40 | 151 | 5.152 | 6.402 | 86.93 | 66.88 | 161.2 | 0.5319 | −0.003 | 188 |
| cand tt 125 °C | 18.82 | 155 | 5.281 | 6.624 | 86.63 | 66.59 | 160.2 | 0.5285 | −0.002 | 225 |
| cand tt V3.0 | 15.42 | 148 | 5.028 | 6.146 | 87.28 | 67.24 | 161.7 | 0.4851 | −0.014 | 127 |
| cand tt V3.6 | 15.32 | 146 | 4.961 | 6.084 | 87.37 | 67.33 | 164.1 | 0.5907 | 0.000 | 144 |
| candB tt f0 | 15.17 | 140 | 4.761 | 5.910 | 87.62 | 67.58 | 155.8 | 0.5140 | −0.002 | 174 |
| candB ss f0 | 15.80 | 150 | 5.100 | 6.233 | 87.16 | 67.12 | 154.9 | 0.5113 | −0.106 | 64 |
| candB ff f0 | 14.64 | 131 | 4.454 | 5.622 | 88.06 | 68.01 | 156.4 | 0.5162 | +0.000 | 326 |
| candB tt f1 | 15.57 | 472 | 16.034 | 16.423 | 78.74 | 58.70 | 155.8 | 0.5140 | −0.002 | 174 |
| candB ss f1 | 16.25 | 507 | 17.204 | 17.586 | 78.15 | 58.11 | 154.9 | 0.5113 | −0.106 | 64 |
| candB tt 125 °C | 18.72 | 151 | 5.144 | 6.508 | 86.79 | 66.74 | 155.8 | 0.5141 | −0.001 | 250 |
| candB tt −40 °C | 12.65 | 132 | 4.495 | 5.509 | 88.23 | 68.19 | 155.7 | 0.5140 | −0.003 | 130 |

f0/f1 = `fnoicor` 0/1. *base f1 e_w contaminated by flicker tail
(CP006 §4); white ND there is an upper bound. Base temp/VDD rows and all
raw values in `cp007_results.json` (base flickND: 12.720 @−40 °C,
13.400 @85, 13.611 @125, 13.067 @V3.0, 13.183 @V3.6).
Corner spread cand flickND −6%/+7% (ff/ss), temp −3%/+6% (−40/125 °C),
VDD ±1% — all dwarfed by fnoicor ×3.37 in flickND (tt).

Behavioural SNDR estimate (CP004 harness, M=32; median, pass85/32):

| case | @201 mV | @20 mV |
|---|---|---|
| base tt f0 | 80.54, 0/32 | 60.47, 0/32 |
| base ss f0 | 79.93, 0/32 | 59.91, 0/32 |
| base tt f1 | 70.28, 0/32 | 50.24, 0/32 |
| cand tt f0 | 87.54, 32/32 | 67.39, 0/32 |
| cand ss f0 | 87.16, 29/32 | 67.07, 0/32 |
| cand ff f0 | 87.86, 32/32 | 68.07, 0/32 |
| cand tt −40 °C | 87.88, 32/32 | 68.00, 0/32 |
| cand tt 125 °C | 86.80, 28/32 | 66.78, 0/32 |
| cand tt V3.0 | 87.43, 31/32 | 67.44, 0/32 |
| cand tt f1 | 78.47, 0/32 | 58.42, 0/32 |
| cand ss f1 | 77.90, 0/32 | 57.82, 0/32 |
| candB tt f0 | 87.80, 32/32 | 67.71, 0/32 |
| candB ss f0 | 87.31, 30/32 | 67.27, 0/32 |
| candB tt f1 | 78.86, 0/32 | 58.77, 0/32 |

Analytic vs behavioural agree within 0.2 dB (cand tt 87.35 vs 87.54).
pass85 counts are noise-realisation trials at a fixed model corner —
**not die yield** (§5).

## 2. PVT OP / gain / GBW / PM (measured, L-servo, CL=1 pF)

| case | gain dB | GBW MHz | PM° (β=1) | Idd µA |
|---|---|---|---|---|
| base tt/ss/ff | 69.15/68.94/69.36 | 23.92/23.84/24.81 | 33.4/34.6/33.3 | 156.2/155.0/157.1 |
| cand tt/ss/ff | 69.14/68.95/69.33 | 24.69/24.28/25.44 | 32.6/33.5/29.5 | 163.2/161.9/164.4 |
| candB tt/ss/ff | 69.13/68.93/69.32 | 23.32/23.25/24.17 | 29.1/30.7/29.4 | 155.8/154.9/156.4 |
| base tt −40/125 °C | 69.72/68.40 | 27.78/20.11 | 35.1/31.3 | 156.1/156.3 |
| cand tt −40/125 °C | 69.70/68.38 | 29.52/20.20 | 34.2/28.4 | 167.1/160.2 |
| base tt V3.0/V3.6 | 69.16/70.55 | 23.78/23.51 | 33.6/34.2 | 154.3/157.3 |
| cand tt V3.0/V3.6 | 69.21/69.88 | 24.46/24.22 | 32.9/33.1 | 161.7/164.1 |

Gain unchanged (fold enlargement does not change branch currents to first
order in candB; cand's extra current raises GBW ~3%). PM at β=1 is low in
all variants (known item; integrator β≈0.4, SC settling §4 is the operative
check) and candB is ~4° below base tt — flag for any freeze review.
Follower BW (noise decks): 28.18 MHz tt/ss/ff base+cand, 25.12 candB tt,
22.39 @125 °C, 31.62 @−40 °C (decade-grid quantised).

## 3. Power / area vs baseline (measured Idd; gate area only)

| | base | cand | candB |
|---|---|---|---|
| Power/OTA tt | 0.5154 mW | 0.5386 (+0.0233, +4.5%) | 0.5140 (−0.0014, −0.3%) |
| OTA gate area | 2240 µm² | 5240 (+3000, +134%) | 5240 |
| bias_gen gate area | 400 µm² | 400 | 1000 (+600) |

cand's power penalty is confirmed as the unscaled-reference artefact:
candB restores base current (155.8 vs 156.2 µA tt) and base headroom
(na−nd1 174 vs 173 mV tt, 64 vs 63 ss). Extrapolation (estimate, CP006
accounting): if applied to all 6 OTAs (2 integrators × 3 channels),
cand = +0.140 mW on the cited 4.77 mW AFE (+2.9%), gate area
+18,000 µm² = 0.018 mm² vs 0.33 mm² keepout; candB ≈ 0 mW, plus
+600 µm² per bias_gen instance (count depends on bias sharing, not
resolved here). Gate area only — layout area larger; fold drain
junction/overlap cap at nd1/nd2 grows with W (50→200 µm/side),
cascode-node pole and layout parasitics not evaluated (no layout).

## 4. Settling (measured)

SC Int1 cycling (Cs=Cd=2 pF, Cf=4 pF, vin=vcm±0.4 V alternating,
ideal |dx|=200 mV, dx err at φ2 end, cycles 4–11):

| case | base dx err µV | cand | candB |
|---|---|---|---|
| tt | −52/−90 | −46/−65 | −62/−100 |
| ss | −174/+158 | −185/+178 | −103/+88 |
| ff | −148/−370 | −226/−326 | −303/−432 |
| tt 125 °C | −222/−476 | −259/−365 | — |
| tt −40 °C | +69/−17 | −24/+7 | — |
| tt V3.0 | 0/−6 | −8/+1 | — |

All |err| ≤476 µV = 0.24% of step, no settling failure introduced;
cand ≈ base, candB worse at ff/tt, better at ss (consistent with its
lower GBW/PM). Follower 100 mV step, CL=1 pF, stay-in-band definition:
100 ppm in 165/146/163 ns base tt/ss/ff, 161/189/175 cand, 190/148/188
candB — all ≪610 ns φ2 budget. (Definition differs from OTA_V3_RESULTS
first-crossing numbers; do not compare directly.)

## 5. Mismatch Monte Carlo + yield (measured distributions)

`sw_stat_mismatch=1`, `par=m` (Pelgrom total finger area, 5aw correction),
follower offset @CM=1.65 V, fresh ngspice process per trial (agauss is
parse-time; distributions only, σ standard error ≈1/√(2N) ≈5% @N=200,
7% @N=100):

| case | N | mean mV | σ mV | p5/p95 mV | min/max mV | |off|≤5 mV | Idd mean/σ µA |
|---|---|---|---|---|---|---|---|
| base tt | 200 | −0.060 | 1.150 | −1.869/+1.843 | −2.877/+3.762 | 200/200 | 156.1/1.56 |
| cand tt | 200 | −0.024 | 0.585 | −0.978/+0.913 | −1.385/+1.343 | 200/200 | 163.3/1.51 |
| candB tt | 200 | −0.023 | 0.608 | −0.942/+1.008 | −1.866/+1.484 | 200/200 | 155.7/0.34 |
| base ss | 100 | −0.095 | 1.229 | −2.109/+1.613 | −3.917/+2.735 | 100/100 | 155.1/1.52 |
| cand ss | 100 | −0.186 | 0.566 | −1.124/+0.802 | −1.483/+1.340 | 100/100 | 162.0/1.56 |
| base ff | 100 | +0.029 | 1.299 | −2.347/+2.214 | −3.394/+3.038 | 100/100 | 157.3/1.64 |
| cand ff | 100 | −0.027 | 0.556 | −0.950/+0.799 | −1.392/+1.223 | 100/100 | 164.4/1.44 |

Offset σ improvement ×0.51 tt is far outside MC error. Base σ=1.150 mV
vs 5aw 1.23 mV (N=400) — consistent within combined σ error.
**Yield statement (bounded):** offset yield vs ±5 mV is 100% in-sample for
base and candidate (candidate margin ≈8.5σ vs base 4.3σ, Gaussian
extrapolation only). Behavioural pass85 (§1) is per-noise-realisation at
a fixed flicker corner. **No combined silicon SNDR yield can be stated:**
die-to-die flicker variation is not modelled in this PDK (no statistical
flicker parameters; §6) and `fnoicor=1` has no stated percentile, so
neither corner converts to a yield number. Any yield claim before
foundry/silicon flicker data would be fabricated.

## 6. Flicker model: physical validity + foundry applicability

Terminology first — three different "correlations", only one is in play:
(i) `fnoicor` is **not a correlation coefficient**; it is a GF180MCU PDK
switch selecting the NOIA/NOIB/NOIC parameter set (`design.ngspice`:
0 = "(default) as-extracted simulation", 1 = "worst case simulation" —
the only applicability statement in the open PDK; searched
`libs.tech/ngspice/{design,sm141064}.ngspice`, no percentile/σ/lot/
geometry/bias/temperature qualification found). (ii) Inside BSIM4
`fnoimod=1` (unified model, used here), flicker is the Hung–Ko–Hu
trap-charge model: carrier-number fluctuation and Coulomb-scattering
mobility fluctuation are **correlated** because both come from the same
oxide traps; NOIA/NOIB/NOIC encode that bias-dependent form. That part
is physically well-founded and is why area scaling at constant W/L
works in-model. (iii) Between devices, ngspice `.noise` sums uncorrelated
PSDs; shared-bias/supply correlation between channels is not modelled
(supply defect, §7). Also `tnoimod=0`: holistic thermal/induced-gate
noise correlation is off — not the flicker limiter here, but unquantified.

Applicability limits found in the model files:
- NOIA as-extracted is **identical for nfet_03v3 and pfet_03v3**
  (3.2e41; fnoicor=1: 3.5e42 / 4.0e42, ×10.9/×12.5), NOIB unchanged by
  fnoicor for both, NOIC pfet ×2 only. Identical n/p NOIA is suspicious
  of shared/placeholder extraction (CP006) — device-type flicker ranking
  from this PDK is low-confidence; the fold-NMOS dominance conclusion
  rests on in-circuit group scaling, not on n-vs-p ranking.
- One NOIA/B/C set per device type for all geometry bins (geometry enters
  only through the BSIM equation); ef = 0.95 nfet_03v3, **1.12
  pfet_03v3** (correction to CP006 §1, which stated 0.95 for 03v3).
- No statistical flicker model: real flicker varies device-to-device
  (trap-count/RTN statistics, log-normal-ish spread, worse at small area);
  enlarging fold area ×16 should reduce both mean and spread physically,
  but this PDK cannot quantify the spread, hence §5's no-yield result.
- `fnoicor=1` magnitude (×11–12.5 NOIA) is a PDK-sanctioned uncertainty,
  not a measured bound for this design's geometries/biases.

What would close it (owner/foundry, not done here): foundry statement of
what fnoicor=1 represents (percentile/σ, lots, geometries, bias, temp,
whether as-extracted is mean or median); silicon flicker test structures
at the actual fold geometries (50/2 vs 200/8) and input pair; or a
product-level decision to size to as-extracted with stated risk. Until
then both corners must be reported, as here. References: BSIM4 technical
notes (unified flicker model) https://digicoll.lib.berkeley.edu/record/133952/files/ERL-00-39.pdf ;
Hung/Ko/Hu unified model abstract https://tlooto.com/paper/150150124288 ;
statistical flicker variability https://www2.eecs.berkeley.edu/Pubs/TechRpts/2009/EECS-2009-18.pdf .
No PDK docs found under `workspace/tools/` (only tool binaries); PDK
evidence is from `~/workspace/pdk/gf180mcuD/libs.tech/ngspice/`.

## 7. Preserved defects (unchanged by this candidate)

- **20 mVpk FAIL**: cand 67.39 dB tt f0 / 58.42 f1, 0/32 (§1).
- **Supply noise**: DAC/Vcm divider on VDD, ~1.0× input-referred in-band,
  no supply spectrum — could rival flicker (CP005/CP006). CP007 VDD decks
  use ideal bias injection and do not exercise this path.
- **Comparator noise/metastability**: behavioural only, not re-measured.
- **Int2 standalone zero-injection anomaly**: unresolved (CP005/CP006;
  Int2 flicker itself negligible). Candidate applied to Int1 OTA here;
  Int2 reuse is an area/power accounting question (§3), not qualified.
- Layout/PEX of enlarged fold, nd1/nd2 parasitics, common-centroid/
  matching layout, bandgap bias-noise modulation: not evaluated.

## 8. Disposition requested (no action taken)

Candidate is electrically qualified as an **experimental** option at
`fnoicor=0` (SNDR margin +2.5 dB tt behavioural, settling/mismatch
improved or preserved, candB power-neutral) and **fails `fnoicor=1`**
(78.5–78.9 dB). Freeze remains blocked on the flicker-corner policy /
foundry-silicon correlation decision (§6), plus layout/PEX and the §7
defects. If owner later approves a design change, candB (scaled bias
reference) is the better starting point on power/headroom/Idd-spread,
with PM/ff-settling to re-check; that approval is not taken here.
85 dB provisional qualification retained unrelaxed; ADC not closed.
