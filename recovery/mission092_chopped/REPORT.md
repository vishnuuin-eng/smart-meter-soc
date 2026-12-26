# Mission092-C — Chopped BGR mismatch MC: decomposition, ripple fixes, keep/drop

GF180MCU 3.3 V, schematic only, production HOLD, **nothing pushed**.
Base = Mission091 `bg091_chop` chopw=5u, 100 kHz + `bg091_dac` code128 +
PTAT code32 + Bcurv, 47 pF vref load (deck family identical to
`run091_chop_mc.py`; nominal and seed102 reproduce 091 exactly:
1.214299 V / ripple 0.692 mVpp, seed102 1.220382 V / 3.204 mVpp [M]).
Mismatch-only (`sw_stat_global=0`), `fnoicor=0` — **flicker not measured**.
All σ are sample σ with χ² 95% CI; **no yield claim** at these n.

## Method (paired, same seeds)

Identical instance list in every paired deck ⇒ identical agauss draws;
only clock waveform / chopw value / ideal R,C change.

- **Phase decomposition (OP):** static phase A (clk=3.3, clkb=0) vs
  phase B (swapped), tt27 seeds101–132 (**n=32**), ss105 seeds101–116
  (n=16). mean(A,B) = outside-chopper offset (mirrors / resistors /
  PNPs / DAC / PTAT — everything chopping cannot cancel);
  half-diff(A−B) = servo-amp offset referred to vref (chopping removes
  it from the average, converts it to ripple). Selective per-group
  mismatch-off is not available: PDK `sw_stat_mismatch` is one global
  switch, so this phase split is the decomposition the model allows.
  Validation: seeds101–106 mid σ = 5.661 mV vs 091 chopped-tran
  σ = 5.658 mV [M] — chopped average = phase mid, as theory says.
- **Tran paired on/off:** chop toggling vs static-A, tt27 seeds101–116
  (**n=16**), 200 µs, avg/ripple 150–200 µs. OFF-tran − OP-A =
  −0.008 ± 0.012 mV [M] (sanity).
- **Ripple variants (tran):** nominal + seeds102/104 (091 high-ripple),
  one change at a time. Dummy-switch variant adds instances ⇒ agauss
  draws shift (seed102 avg moves −6.6 mV, confirming unpairing);
  nominal is its clean comparison, seeds indicative only.

## 1. Decomposition: outside-chopper mismatch dominates [M]

| set | n | nominal V | outside (mid) mean/σ mV [σ CI95] | amp (half-diff) mean/σ mV [CI95] | unchopped (A) σ mV [CI95] |
|---|---|---|---|---|---|
| tt27 | 32 | 1.214973 | −1.13 / **8.58** [6.88, 11.40] | +0.67 / **2.77** [2.22, 3.69] | 9.24 [7.41, 12.29] |
| ss105 | 16 | 1.222744 | +1.58 / **9.11** [6.73, 14.09] | −0.17 / **2.02** [1.49, 3.13] | 9.04 [6.68, 13.99] |

- Outside = **90.5% of offset variance** tt27, 95.3% ss105;
  corr(mid, half) ≈ 0.09 / −0.14 (independent, as expected).
- Chopping therefore cuts σ only 9.24 → 8.58 mV (−7%, tt27 OP n=32),
  and static trim absorbs either. **091's σ≈5.7–5.9 mV at n=6 was a
  small-sample underestimate** — true σ ≈ 8.6–9.2 mV. ⚠ Trim-range
  sizing must use this: 3σ outside ≈ 25.7 mV (point estimate, CI on σ
  up to 11.4 mV ⇒ 3σ up to ~34 mV). Flagged for trim/recentre work.
- Amp offset referred to vref σ=2.77 mV; with Vos→vref gain ≈ R2/R1
  ≈ 10 [E], input Vos σ ≈ 0.28 mV (input pair already W160 L4 ×2).

## 2. Paired tran on vs off, tt27 n=16 [M]

| | mean mV | σ mV [CI95] | ripple mean/max mVpp |
|---|---|---|---|
| chop ON (47 pF, w5) | +1.41 | 8.79 [6.49, 13.60] | 1.82 / 3.23 |
| chop OFF (static A) | +1.24 | 8.71 [6.43, 13.48] | ~0.14 (settling) |
| paired ON−OFF | −0.49 | 2.05 | — |
| ON − phase-mid (OP) | **−0.671** | **0.083** | — |

- No σ benefit in tran either (variance ratio 1.02, p≈0.97 unpaired;
  paired difference is the amp term being removed, σ=2.05).
- Chopped average sits a **systematic −0.67 mV below phase-mid**
  (σ only 0.083 mV across seeds; nominal ON−OFF −0.664 mV) —
  switch charge-injection/rectification residual, trim-absorbable
  but it is a real chop cost, and it scales with switch width (§3).
- Idd on/off 120.67 / 120.76 µA — chopping is power-neutral here.
- Ripple is the amp offset square wave, not injection:
  corr(ripple, |half-diff|) = **0.996**, fit ripple_pp ≈ 0.63 +
  0.73·|half| mV [M]. Nominal (zero offset) ripple 0.69 mVpp is the
  injection floor.

## 3. Ripple fixes (nominal / seed102 / seed104, base ripple 0.69/3.20/2.54 mVpp) [M]

| variant | ripple mVpp nom/s102/s104 | Δavg vs base mV | verdict |
|---|---|---|---|
| chopw 5u→**1u** (min switch) | 0.30 / 2.93 / 2.17 | +0.54/+0.53/+0.49 | **adopt if chop kept**: injection floor −56%, residual −0.67→≈−0.14 mV; amp ripple unchanged (expected) |
| chopw 2u | 0.43 / 3.03 / 2.31 | +0.47/+0.47/+0.50 | dominated by 1u |
| half-dummies (w5, 12×) | 0.74 / 3.33* / 2.67* | −0.20 / * / * | **reject**: nominal ripple worse; nodes already see both phases |
| w2 + half-dummies | 0.69 / 3.08* / 2.49* | +0.26 / * / * | reject (worse than w2 alone 0.43) |
| non-overlap 20 ns | 1.20 / 3.38 / 2.70 | −0.28/−0.29/−0.36 | **reject**: dead time opens the loop; present overlap (make-before-break) is better |
| load 47→**220 pF** | 0.18 / 0.79 / 0.64 | −0.01/−0.02/−0.01 | **adopt if chop kept**: ripple ÷4, no avg shift. Area [E]: 220 pF MIM ≈ 0.11 mm² (~1% of 3.3×3.3 die) if on-chip |
| RC 10 kΩ+470 pF (filtered node) | filt 0.05 / 0.40 / 0.28 | core −1.23/−1.08/−1.37 | best filtered ripple but core avg shifts −1.1…−1.4 mV (mechanism [U], re-centre needed), 470 pF ≈ 0.24 mm² [E], SAR kickback/settling through 10 kΩ owed |
| RC 10 kΩ+1 nF | filt 0.06 / 0.46 / 0.27 | core −1.13/−0.36/−1.66 | no better than 470 pF (core-load interaction) |
| **w1 + 220 pF combined** | **0.10 / 0.75 / 0.55** | +0.53/+0.52/+0.51 | best simple combo [M] |
| behavioural SC-notch: 10 µs moving avg of s102 wave | 3.20 → 0.92 mVpp | avg +0.02 mV | [B] residual is non-periodic envelope/drift in-window; a true SC notch must be sized with ADC sampling — owed, not proven |

\* dummy seeds unpaired (extra instances shift agauss draws).

## 4. Decision: DROP chopping for offset; keep only on flicker evidence

- **Offset case for chopping is closed: no.** 90–95% of offset
  variance is outside the chopper (mirrors/resistors/PNP/DAC/PTAT);
  σ gain −7% at best, trim absorbs static offset either way, and
  chopping costs 0.7–3.2 mVpp ripple (47 pF/w5) plus a −0.67 mV
  residual. Owner guidance confirmed by measurement.
- **DEM/area for static offset: poor value.** Halving outside σ
  needs ~4× area of the dominant devices (σ∝1/√area) or mirror-branch
  DEM (switches in cascode current path, own ripple/headroom cost),
  to fix a quantity trim already removes. DEM/area becomes relevant
  only for post-trim **drift/flicker** of the outside term — unmeasured.
- **What could still justify chop: flicker** (Kim & Jang caution,
  reference flicker → DSM SNDR). Not measured here (`fnoicor=0`, no
  noise sim). Owed before any keep decision: chopped vs unchopped
  noise (fnoicor policy per flicker gate) referred to ADC SNDR, plus
  post-trim drift of outside vs amp terms over temperature.
- **If flicker forces chop ON**, the measured recipe is: chopw=1u
  (min switch), keep clock overlap (no non-overlap), no dummies,
  220 pF vref load (ripple ≤0.75 mVpp on tested seeds, residual
  ≈−0.14 mV), RC 10 kΩ+470 pF only if filtered-node ripple
  ≤0.4 mVpp is required and re-centre + kickback are accepted;
  SC-notch/ADC-sync placement still owed.
- **Immediate owed regardless of chop:** re-check const-trim range
  against σ_outside=8.6 mV [CI 6.9–11.4] (091 n=6 σ was understated);
  larger-n/global MC for any saturation/yield statement — none made here.

## Artifacts

`scripts/run092.py` (op/tran/var stages, log-cached), `scripts/analyze092.py`,
`src/bg092_chop_dum.spice` (dummy variant), `decks/ logs/ raw/wave_s102_base.csv`,
`results/{op092,tran092,var092,summary092}.json`. 100 OP + 34 paired-tran +
28 variant/wave tran decks. Nothing pushed, no layout, production HOLD.
