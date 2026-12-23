# MISSION015 chopper (workstream A) — nb_cascn raise + fold restore + charge re-tune

**Verdict: candidate passes D gate |D|≤500 µV at all 5 corners with fold
plateau ≥0.316 V (target ≥0.30 V) — first all-corner pass. NOT
production-qualified: fold-node excursion to 3.49 V at ff (device-rating
risk), no MC/layout/noise, ideal clock rails. 24/24 ngspice decks counted
incl. failures and parser-defect reruns (`ledger.json`, `results.json`,
decks/ + logs/). No git push, no zip. Reserved gates untouched.**

Candidate vs Mission014 best (w0.6/TG2/2, Rnb 21k): Rnb 21k→45k
(nb_cascn ss−40 1.292→1.580 V), branch merged NMOS w0.6→3 (swing 0–1.6 V,
gap5), input TG2/2 edge30/gap2 unchanged, cascode mirror mpc1/2 m12→24
and mpref/mpout m3→6, **branch chop delayed +300 ns vs input chop**
(transition moves into SC phi1 sampling phase).

## 1. Candidate PVT (measured, TRANSISTOR_SIM)

| corner | D µV | gate | fold plateau V (min–mean–max) | casc plateau V | ripple mV | power mW | nb_cascn V | fold excursion max V |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| tt27 | −234 | PASS | 0.588–0.592–0.597 | 0.712 | 0.007 | 0.880 | 1.441 | 3.148 |
| ff125 | −295 | PASS | 0.597–1.100–1.638* | 0.835* | 0.028 | 0.958 | 1.285 | 3.438 |
| ss125 | −183 | PASS | 0.349–0.351–0.353 | 0.579 | 0.021 | 0.778 | 1.522 | 2.664 |
| ss−40 | −92 | PASS | 0.316–0.320–0.324 | 0.533 | 0.026 | 0.786 | 1.580 | 2.772 |
| ff−40 | +291 | PASS | 0.631–0.766–1.034* | 0.774* | 0.005 | 0.974 | 1.354 | 3.491 |

\* Plateau extraction samples at fixed mid-phase times assuming unshifted
chop transitions; with +300 ns branch delay the ff samples partly land in
the polarity-mismatch window, inflating mean/max. Min values (≥0.597 V ff)
and the tight ss/tt spreads are the citable fold figures; settled fold at
ff is ≥0.60 V, well above target — nb raise over-raises ff (imperfect
tracking), no D penalty observed.

Mission014 best for comparison: D tt −53 / ff125 −265 / ss125 −76 /
ss−40 +241 / ff−40 +793 FAIL; fold ss−40 0.121 / ss125 0.191 V (mnf
triode starvation); ss ripple 0.68–0.88 mV; ss power 0.667–0.669 mW.
Candidate ss power 0.778–0.786 mW (+17%) is restored bias current, not
overhead; tt/ff power unchanged (0.880/0.958–0.974 vs 0.883/0.965–0.969).

## 2. Gain proxy (static one-phase AC, Cl=5 pF, DC servo Rfb=1 GΩ)

| deck | DC gain dB | gain@100kHz dB | UGB MHz | fold V | na V |
|---|---:|---:|---:|---:|---:|
| ss−40 baseline (w0.6/R21k) | 61.86 | — | — | 0.120 | 0.651 |
| ss−40 candidate | 74.00 | 41.08 | 8.08 | 0.316 | 0.616 |
| tt27 candidate | 111.39 | — | — | 0.588 | 1.571 |

Fold restore buys +12.1 dB DC gain at ss−40. SNDR/noise NOT measured;
CHOPPED_NOISE_BLOCKED retained. Two early gain decks lost gain fields to
an AC-raw parser defect (complex-pair misalignment; op nodes valid), and
three decks have invalid gain@f/UGB fields (180 dB/0 MHz artifacts) —
annotated in `results.json`, reruns counted in the 24.

## 3. Mechanism chain (each step measured at ss−40 unless noted)

1. **nb raise alone is catastrophic.** R45k/w0.6: nb 1.580 V, casc plateau
   0.565 V, but fold pinned 0.137 V, D −6,885 µV, asym −75 mV. R70k/w0.6:
   fold 0.141 V, D −13,299 µV, asym −335 mV. Fold is switch-current /
   mnf-triode limited, not cascode-headroom limited; raising nb puts the
   branch switch in saturation (high-Z fold node, branch imbalance).
2. **Wider switch + nb raise restores fold, breaks D/asym.** R45k/w3:
   fold 0.286 V, D +3,412 µV, asym −185 mV. Root cause: cascode drain
   na = 0.410 V (op), mnc1 Vds ≈ 49 mV — starvation transferred from mnf
   to the diode-side cascode. R32k/w1.0: fold 0.155, D −1,035, asym −16.
3. **Fold-bias rebalance insufficient.** R28k/w1.0 + Inb_f 20.73→19.0 µA:
   fold 0.167 V, D +1,807 µV (w0.75: 0.151 V, +1,245 µV). Asym recovers
   (−2.6 mV) but fold does not reach 0.30 V.
4. **Dummy compensation falsified.** R45k/w3+dummy1.5: D 3,412→3,342 µV.
   R35k/w2+dummy: fold 0.219 V, D −627 µV, asym −79 mV (fragile
   cancellation, rejected).
5. **Pcas mirror resize restores fold + asym.** R45k/w3 + mpc m24 +
   mpref m6: fold 0.320 V, asym −185→−32.8 mV, ripple 0.109 mV, but
   D +4,651 µV (pure injection/systematic, no longer masked).
6. **Charge shrink barely moves D.** w2 + input TG1/1 + edge60:
   D +4,115 µV, fold 0.263 V, ripple 0.99 mV. D is injection-transient
   persistence into the integration phase, not raw channel charge.
7. **Relative chop timing is the lever.** Branch chop +300 ns vs input:
   D +4,651→−92 µV, ripple 0.026 mV, fold 0.320 V. Delaying BOTH chops
   +300 ns: D +4,648 µV (≈ no delay) — relative sequencing, not absolute
   phase, matters. Offset +150 ns at ss−40: D −89 µV (not knife-edge in
   offset at this corner; single-corner evidence only).

## 4. Honest limits — D pass ≠ qualified

- **Excursion/reliability:** during the 300 ns input-swapped/
  branch-not-yet window the fold node flies to 2.66–3.49 V (ff corners
  3.44–3.49 V at Vdd 3.6 V; off switch |Vgd| ≈ 3.49 V on a 03v3 device).
  Needs rating check vs GF180MCU rules, and mitigation (smaller offset,
  clamp, or sequenced dummy) before any adoption. Offset +150 ns did not
  reduce ss excursion (2.79 V).
- Asym at ss−40 remains −33 mV (nd1c−nd2c); D pass relies on timing
  cancellation of a large systematic (+4.65 mV unshifted). Mismatch MC,
  clock jitter/skew sensitivity, and layout parasitics unmeasured — MC
  precondition (nominal all-corner |D|≤350 µV) is now met on D alone
  (worst 295 µV), but excursion must be dispositioned first.
- Area/PPA cost not yet ledgered: mpc w120→240 µm ×2, mpref/mpout
  w30→60 µm, Rnb 21k→45k, branch switches w3. AFE fit impact unknown.
- 1.6 V branch rail, chop clocks (incl. +300 ns sequencing generator)
  ideal PWL; driver power/area, rail PVT not counted. SC switches ideal
  ron20 as before. nb startup tau with R45k/Cnb 10 pF not checked
  (POR42 remains reserved/untouched).
- Single D extraction (pair-mean, same as 012–014); no SNDR, noise,
  settling-to-85 dB, or flicker re-verification at candidate point.

## 5. Next (bounded, in order)

1. Excursion mitigation + rating disposition: offset sweep {50,100,200 ns}
   at ff−40/ss−40 with excursion + D; clamp device if needed (≤6 decks).
2. Only then: mismatch MC n≥12 at ss−40/ff−40, jitter/skew sensitivity,
   area ledger + AFE fit, clock-sequencer/driver design.
3. SNDR/noise at candidate bias (chopped-noise path still blocked).
   Production not approved; all FAILs above preserved.
