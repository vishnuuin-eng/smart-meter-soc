# Mission047-A verdict — LPF-to-ADC interface closure (2026-12-24)

**ADC input is SC, VERIFIED from repo** (`adc/sd_mod2.spice`): Cs1=2 pF,
Fs=819.2 kHz, phi1=534 ns. Req=1/(Fs·Cs)=610 kΩ explains Mission046
+61.4 mV shift exactly (analytic 63.3 mV, behavioral deck 64.5 mV
sampled err, node ripple 21.7 mVpp). The Mission046 "ADC input type
freeze" is closed: LPF-direct is structurally incompatible.

## Verdict
- **Pick: LPF R400k/C7.95p fc50k (Mission046) + bandlimited driver
  fc≈1 MHz, en≤50 nV/√Hz + charge bucket Cb=20 pF.** Behavioral deck
  sampled err +0.64 mV at 160 mV (0.40% uniform gain err, cal'able),
  SNDR20 est. 86.2–86.6 dB ss105 (driver alias 0.16–0.27 µV in-ref
  RSS on 046 base 0.641 µV). Labels: deck VERIFIED (behavioral),
  noise REPORTED-estimate, transistor design NOT_QUALIFIED.
- **Fallback: SC 4-phase sinc canceller Ch=16 pF refresh@Fs**
  (uniform ×0.889 droop, err 17.8 mV deck), if driver flicker/area
  fails. NOT_QUALIFIED.
- **FAIL retired**: LPF direct (R400k/R100k), wideband buffer after LPF
  (alias noise, Mission045), SC 2-sample canceller as-is — new finding:
  ADC samples held 8 pF twice/refresh → alternating gain ×0.80/×0.64
  (err 32.0/57.6 mV deck); Mission045 85.8 dB excluded ADC load and
  must not be cited as interface-closed.
- Parked: active-RC merged filter, precharge buffer, CT first
  integrator (owner-gated architecture change).

## Driver spec handed to transistor slice (derived, not yet designed)
fc≈1 MHz into Cb20p+Cs2p; en≤50 nV/√Hz white; flicker ≤0.2 µV in-ref
10–500 Hz (large pair / MOS-cap Cb voltage-coeff. check); offset
absorbed by system cal; slew ≥ droop 14.5 mV recovery in phi1
(peak I ≈ Cb·ΔV/τ ≈ 2 µA class, arithmetic); PM into cap load +
kickback transient; PVT: sampled gain err sensitivity to fc spread
(fc500k→1.9% at Cb20p) — design fc margin or cal temp-table.
Area est. ~9–10k µm²/ch incl. LPF+Cb (MOS-cap assumption), power
est. 0.05–0.1 mW/ch. Both NOT_QUALIFIED.

## Retained FAIL / NOT_QUALIFIED
FAIL: A/A2/B3/C above. NOT_QUALIFIED: driver transistor design
(noise/flicker/PM/PVT/MC), Cb MOS-cap density/Vco/leakage @105 °C,
LPF R TC/fc spread, SC4 timing/injection/noise, ADC noise referral
×1.0 (B) vs ×1.125 (D) in system SNDR, layout/PEX, tran-noise
(all SNDR here are estimates chained from Mission045/046).
Production HOLD. No zip/push (parent).

## Files
research_registry.md, candidates.md, lpf_adc_verdict.md (this file),
lpf_adc/run047a.py, lpf_adc/decks/*.spice (11 behavioral decks),
lpf_adc/results/results047a.json + logs. Note: mission047/ root also
holds parallel parts' files (run047.py etc.) — Part A decks isolated
under lpf_adc/ to avoid collision.
