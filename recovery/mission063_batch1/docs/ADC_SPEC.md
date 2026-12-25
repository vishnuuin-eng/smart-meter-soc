# ADC spec — reconciled staged copy (Mission063 Batch1, 2026-12-25)

> Original adc/ADC_SPEC.md (2026-12-19) below, unchanged. Corrections
> that supersede it: (1) apparent SNDR collapse was rect-FFT estimator
> defect — processed SNDR ~91 dB @201 mVpk through CIC+droop, offset
> DC-only; 20 mV still FAIL (~70.9 dB, later 67.7 dB f0 tt27 in 062).
> (2) SNDR >=85 dB/500 Hz provisional at 201 mVpk, NOT relaxed, not a
> customer/regulatory spec. (3) Flicker fnoicor=1 FAIL retained
> (77.6/78.8 dB, Mission062); chop residual r<=0.39-0.45 closes on
> paper, tran-noise qualification owed. (4) Dedicated chopped PGAx8
> (gain 7.9997-7.9998 DC, Mission060), CM<=1.70 V, <=105 C gates.
> (5) OTA post-RC-PEX ss105 UGB 7.84 MHz <8 pref FAIL retained (062).
> (6) Energy accuracy holds (R-EN worst 0.387% vs proposed 0.5%);
> sensor phase calibration mandatory; sensor/referral/ADC-input
> freezes open (owner).


---

## Original (unchanged, for reference)

# Sigma-Delta ADC — GF180MCU smart meter AFE

Reference flow (GitHub, checked 2026-12-17):
- 2AMLogic/sky130-sigma-delta-adc: SC modulator + decimation,
  xschem+ngspice analog, cocotb/Icarus + Yosys/OpenROAD digital,
  behavioural model reconciled with transistor-level corner sims.
- We implement the same structure on GF180MCU:
  spec -> behavioural model -> OTA/integrator/comparator schematics
  (xschem) -> ngspice corners -> layout (Magic/KLayout) -> DRC/LVS
  (Netgen) -> extracted sim -> decimator RTL (done, sinc3 CIC).

## Spec
- 2nd-order switched-capacitor modulator, 1-bit quantizer
- fs = 819.2 kHz, OSR = 128, output 6.4 kHz (128 samples/mains cycle)
- Channels: V, I-phase, I-neutral (time-multiplexed or 3 modulators)
- Target (re-specified 2026-12-19, user decision, milestone 5as):
  SNDR >= 85 dB in the 500 Hz metrology band (not 3.2 kHz;
  85 dB/16-bit in 3.2 kHz was measured unreachable for this
  2nd-order OSR128 loop, SNDR_RESULTS.md), harmonic energy
  accuracy verified separately to 2.5 kHz (49th), amplitude
  error <0.1% over 2000:1, Class 1 meter accuracy with margin.
  Int1 sampling caps Cs1=Cd1=2 pF (Cf1=4 pF) for kT/C, plus
  HP-shaped PRBS dither (15 fF cap pair, peak +/-6 mV
  input-referred, rtl/adc_dither.v) for idle-tone breaking.
  NOTE (5av Monte Carlo, supersedes 5as note): with realistic
  OTA input offset (sigma 2 mV, even down to 20 uV CDS-class)
  SNDR500 >= 85 dB is met in only ~5% of trials at 201 mV
  (median 69 dB); no dither/hysteresis/quantiser-dither lever
  recovers it in the behavioural model. Energy accuracy after
  the metrology HPF is however identical with/without offset
  (P err sd 0.0003%). Re-spec to energy-accuracy criteria
  recommended, decision pending. See adc/MONTE_CARLO_RESULTS.md
  and adc/DITHER_RESULTS.md.
  NOTE (5aw transistor MC, user option B): measured GF180
  Pelgrom distributions -- OTA offset sigma 1.23 mV (par=m
  corrected; naive model trap gives 3.09 mV), comparator
  sigma 0.72 mV, OTA noise 218 uV rms. Behavioural SNDR500
  with measured sigmas: lock 79%, >=85 dB in 4.9% @201 mV --
  5av verdict confirmed at transistor level. Energy accuracy
  with HPF identical to zero-offset. Decision now: re-spec to
  energy-accuracy criteria vs loop redesign. See
  adc/TRANSISTOR_MC_RESULTS.md.
- Behavioural model: sd_model.py, error <0.07% amp 0.01-0.8 (verified)
- Decimator: rtl/cic_decimator.v sinc3, 1,092 cells (verified synth)

## Blocks to design
1. OTA (folded cascode, GF180 3.3V devices) — gain >60dB, GBW >10MHz
2. SC integrator (coefficient 0.5, bottom-plate sampling)
3. Comparator (dynamic latch) + non-overlapping clock generator
4. Bandgap reference + bias
5. Modulator top + decimator integration, corner sims (tt/ss/ff, -10..60C)
