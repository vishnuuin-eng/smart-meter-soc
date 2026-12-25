# Mission047-A candidates — LPF→SC-ADC interface, hard gates first

Gates (unchanged): SNDR20 ≥85 dB ss105 (≤0.795 µVrms in-ref 10–500 Hz,
estimate-labelled), sampled gain/pattern error calibratable & PVT-stable,
ripple alias ≪ signal, driver stability into cap load, area/power per ch.
Behavioral decks: `lpf_adc/run047a.py`, results `lpf_adc/results/results047a.json`
(ideal PGA source −160 mV rel. Vcm, ADC Cs=2 pF phi1 534 ns/Fs 819.2 kHz,
Ron=200 Ω switches; driver=gm-follower macromodel, no slew limit).
VERIFIED = behavioral deck/analytic only. Transistor qual NOT_RUN for all.

| # | candidate | sampled err @160 mV (deck) | SNDR20 ss105 est. | verdict |
|---|---|---|---|---|
| A | LPF direct R400k/7.95p | +64.5 mV, node 21.7 mVpp | 86.9 dB REPORTED but gain ×0.604 | **FAIL** |
| A2 | LPF direct R100k/31.8p | +23.0 mV, node 8.3 mVpp | 87.4 REPORTED, gain ×0.859 | **FAIL** |
| B | LPF + bandlimited driver fc1MHz + Cb20p bucket | +0.64 mV (0.40% gain) | 86.6 dB (en30n) / 86.2 (en50n) | **PASS-est, NOT_QUALIFIED** |
| B2 | LPF + driver fc500k + Cb40p | +1.60 mV (1.0%) | 86.7 / 86.5 dB | PASS-est, worse drift |
| B3 | LPF + wideband buffer (existing PGA buffer class) | ~0 (stiff) | alias 0.50–0.72 µV in-ref REPORTED 045 → total FAIL | **FAIL noise** |
| C | SC 2-sample canceller+Rser as-is (Ch=8p, refresh fchop, ADC 2×) | +32.0/+57.6 mV alternating | 85.8 dB REPORTED 045 (ADC load excluded) | **FAIL pattern** |
| D | SC 4-phase sinc canceller, Ch=16p, refresh Fs | +17.8 mV uniform (gain ×0.889) | ~85.8+ dB est. (avg-of-4, unrun) | PASS-est, NOT_QUALIFIED |
| E | Active-RC LPF (SK/MFB fc50k) = filter+driver merged + bucket | ≈B if opamp fc≈1MHz | ≈B, en noise-gain HF unrun | NOT_QUALIFIED, no benefit vs B |
| F | Precharge buffer split-phi1 + LPF fine settle | residual ∝ precharge err (÷8 current, source 7) | buffer noise sampled on Cs, unrun | NOT_QUALIFIED, complex |
| G | CT resistive first integrator (Rin≈610k) + LPF | no kickback; LPF loaded by Rin, coeff. recal | Rin thermal ~0.31 µV in-ref arith. | NOT_QUALIFIED, ADC redesign |

## Notes per candidate
- **A/A2 FAIL is structural**: Req=610 kΩ (registry). Gain error is
  linear in principle, but R400k process/TC (±20% class) × sensitivity
  R/(R+Req)=0.40 → gain drift ~±8% pre-cal, TC drift post-cal, plus
  21.7 mVpp sampled ripple alias phase-dependent. Lower R trades cap
  area (R25k/C127p ≈ 32k µm² MOS/ch) and still fails settling gate
  (tACQ≥11τ, source 2). Retire LPF-direct.
- **B is the synthesis pick**: keep Mission046 LPF (best noise/ripple),
  add purpose-designed driver — NOT a wideband buffer. Spec derived:
  closed-loop pole fc≈1 MHz into Cb=20 pF bucket (droop 14.5 mV,
  residual sampled err 0.64 mV=0.40% gain, uniform, cal'able; fc500k/
  Cb20p err 3.03 mV=1.9% and fc200k 9.64 mV — fc is the lever, Cb
  secondary: Cb40p halves err at 2× cap area). No bucket FAILS
  (fc500k no-bucket err 31.7 mV). Noise: en≤50 nV/√Hz at fc1MHz →
  driver 0.27 µV in-ref, total 0.696 µV, SNDR20 86.2 dB est. ss105
  (+1.2 dB margin). Driver flicker/offset: unchopped, offset absorbed
  by system cal (Mission046 §3), flicker budget ≤~0.2 µV in-ref
  (10–500 Hz) → large input pair required, NOT_QUALIFIED. Stability:
  OTA follower into 20 pF is the dominant pole by construction;
  two-stage variant needs PM check into Cb+Cs kick (source 3).
  Area est./ch: LPF 2.8k + Cb20p MOS ~5k + driver OTA ~1–2k µm²
  ≈ 9–10k µm² (MOS-cap density 4 fF/µm² REPORTED assumption 046).
  Power est.: gm=2π·1MHz·22pF=138 µS → ID ~14–28 µA (gm/ID 5–10)
  + output stage; ~0.05–0.1 mW/ch arithmetic, NOT_QUALIFIED.
- **C FAIL is new**: Mission045/046 SC+Rser numbers excluded ADC load
  (1 pF proxy only). With real Cs=2 pF sampled twice per held period,
  gain alternates ×0.80/×0.64 (deck err 32.0/57.6 mV). Alternating
  term is at Fs/2 (CIC null) but SD-loop interaction, integrator swing
  and memory are unmodelled — hard-gate FAIL until proven otherwise.
  Do not carry 85.8 dB as interface-closed.
- **D fixes C by construction**: 4 caps sampled T/4 apart (sinc notch
  all fchop harmonics except 4fchop), share to Ch=16 pF, refresh every
  ADC period → uniform droop ×0.889 (err 17.8 mV, cal'able, cap-ratio
  drift only). Costs: 16 pF caps (~4k µm² MOS/ch) + 4-phase switches/
  injection pattern at Fs/4, ADC noise referral ×1.125, aperture/Rser
  re-size (τ≈62 ns → Rser≈3.9 kΩ at 16 pF... per-cap 4 pF unchanged),
  timing pipeline design. Noise est. ≥ C (avg-of-4 kT/C) but unrun.
  Fallback if driver flicker/area fails.
- **E** merges B's driver into filter opamp; saves passive LPF R/C but
  SK cap area similar, Q/GBW sensitivity and HF noise-gain add risk,
  PGA buffer then drives SK input R. No measured benefit; park.
- **F** (AD7768-style precharge) keeps LPF-direct noise but adds
  split-phase timing, sampled buffer offset/noise on Cs, and residual
  charge ∝ precharge error through 400 kΩ. Complexity > B, park.
- **G** CT first integrator removes kickback/AAF need (sources 5–6)
  but reopens ADC loop design: RC coefficient PVT ±20% class, DAC
  jitter/excess delay, Rin=610 kΩ thermal noise, LPF-R+Rin divider
  recal. Architecture change, owner-gated; not this slice.

## Ranking (hard gates → margin → risk)
1. **B LPF R400k + fc1MHz driver + Cb20p** — only candidate passing
   sampled-error, noise-estimate and ripple gates simultaneously with
   conventional circuit risk. NOT_QUALIFIED transistor-level.
2. **D SC 4-phase sinc Ch16p** — passes pattern gate by construction,
   thinner noise margin, timing/injection risk.
3. E active-RC merged, 4. F precharge, 5. G CT integrator.
FAIL/retired: A, A2, B3, C (as-is).
