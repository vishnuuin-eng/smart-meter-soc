# SNDR / ENOB characterisation (milestone 5ar, 2026-12-19)

Behavioural FFT of the as-built 2nd-order SC sigma-delta loop
(a1=b1=0.5, a2=b2=0.25, fs=819.2 kHz, OSR=128, BW=3.2 kHz),
model matched to transistor timing (MOD2_RESULTS.md).
Script: `run_sndr.py`, raw output `sndr_run_5ar.log`.
Transistor-level FFT at 131k cycles is not feasible in ngspice;
non-idealities below are calibrated to transistor results
(OTA gain 69 dB tt, caps Cs1=Cd1=0.5 pF / Cf1=1 pF).

## Verdict vs spec (ADC_SPEC.md: SNDR >= 85 dB in-band, >=16-bit eff.)

FAIL as specified, in two independent ways:

1. **Ceiling**: even ideal, good-state SNDR is 84.2-84.9 dB at
   201-317 mV (ENOB 13.7-13.8), not 85 dB / 16 bit. A 2nd-order
   1-bit loop at OSR=128 with these coefficients cannot reach
   16-bit ENOB in a 3.2 kHz band; the spec numbers were
   inconsistent with the chosen topology/OSR.
2. **Idle-tone locking (bimodal)**: over initial conditions /
   noise seeds the loop falls into tone-locked limit cycles with
   SNDR 48-63 dB in a large fraction of runs (below). A single
   FFT number for this modulator is meaningless; every seed is
   reported.

## Measured (5 seeds each, median in bold in script log)

| case | 317 mV | 201 mV | 99 mV |
|---|---|---|---|
| ideal | 58.2-84.8, med 84.2 | 54.2-85.1, med 84.9 | 48.1-81.0, med 48.1 |
| kT/C 0.5 pF (129 uV/sample) | 57.7-82.2, med 58.4 | 74.4-79.9, med 79.3 | 47.4-73.7, med 70.9 |
| kT/C 2 pF (64 uV/sample) | 58.0-83.4, med 58.3 | 54.6-83.3, med 82.8 | 48.1-77.5, med 73.7 |
| kT/C + finite-gain leak + 0.2% mismatch | med 58.7 | med 55.0 | med 48.6 |
| variant a2=0.5, c_ff=0.75, kT/C 129 uV | med 58.4 | med 79.0 | med 70.7 |
| as-built, BW=500 Hz (metrology band) | med 66.5 | med 88.1 | med 80.5 |

Methodology traps measured en route: exact dyadic amplitude
(200 mV = 0.5 FS) or exact rational fin/fs locks tones
deterministically (flat in-band floor, SNDR ~57 dB at 201 mV
equivalent); non-dyadic amplitudes + prime FFT bin + discarded
startup half are required, and still bimodal.

## Root causes, quantified

- **kT/C**: Cs1=Cd1=0.5 pF -> 91 uV rms each, RSS 129 uV/sample
  input-referred. In 3.2 kHz that alone caps SNDR at ~82 dB for
  a 201 mV sine. Cs=Cd=2 pF (Cf1=4 pF) lifts the good state
  79.3 -> 82.8 dB median at 201 mV (+3.5 dB measured).
- **Loop gain / coefficients**: scaling a2=b2 together only
  scales x2 (bits unchanged); a2/b2 > 1 is unstable in this
  excess-delay timing; quantiser feedforward c=0.75 with
  a2=0.5,b2=0.25 does not reliably break tone locking
  (medians unchanged). Quantiser-input dither 5-160 mV at x2
  also did not reliably break it in this model.
- **Tone locking** is a property of the exact-coefficient
  behavioural loop; finite OTA gain leak alone reduced it in
  some seeds, 0.1% DAC asymmetry (0.4 mV offset) triggered it
  in others. The transistor loop has additional tone-breaking
  mechanisms not modelled (OTA noise, comparator hysteresis/
  metastability, switch charge injection), so silicon tone
  probability is unknown -- this is now the top analog risk to
  retire, ahead of Monte Carlo.

## Application impact (why this is not automatically fatal)

Metering accuracy is gain/offset/phase over long averaging, not
per-sample SNDR in 3.2 kHz. In a 500 Hz metrology band the
as-built loop medians 88.1 dB at 201 mV (ENOB 14.3); tone-state
in-band noise (~200 uV rms in 3.2 kHz, flat) averages to
~3.5 uV in a 1 Hz / 1 s energy window. Harmonic measurement
above ~-70 dBc and any 16-bit claim are NOT supported.

## PPA-ranked fixes (decision for Vishnuu)

1. **Cs/Cd 0.5 -> 2 pF, Cf1 1 -> 4 pF** (per channel): +3.5 dB
   good-state SNDR measured; cap area ~+0.004 mm2/ch est
   (inside 0.33 mm2 AFE keepout); OTA1 load x4 -- settling
   re-verify, bias may need raising (AFE now 4.77 mW tt).
2. **Re-spec to metrology band** (500 Hz-2 kHz, ENOB ~14):
   zero PPA cost, honest for Class 1 metering; drop 85 dB /
   16-bit in 3.2 kHz claim.
3. If 85 dB in 3.2 kHz is mandatory: **3rd-order loop**
   (+1 integrator/ch, ~+1.5 mW AFE est) or **OSR 256**
   (fs 1.6384 MHz; comparator ss decision 226 ns vs 267 ns
   phi -- bias up, AFE power up) or multibit DAC + DEM
   (largest change). None is a coefficient tweak.
4. Retire tone risk first: transistor-level long sine with
   mismatch/noise, or behavioural model with OTA noise +
   comparator hysteresis, before committing to 3.

## Limits

Behavioural only; OTA thermal noise, switch charge injection,
comparator hysteresis/metastability, supply/substrate coupling
not modelled. AFE power unchanged this step: 4.77 mW tt (5ap).
Next analog: Monte Carlo (mismatch/offset) + tone-risk
retirement, then layout+LVS/PEX.
