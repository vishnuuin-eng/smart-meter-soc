# Monte Carlo tone-risk retirement (milestone 5av, 2026-12-19)

Question from 5as: pattern-locking is bimodal (good state SNDR500
~93 dB, locked ~62 dB at 201 mV), the +/-6 mV HP PRBS dither does
not reliably break it, and SNDR >= 85 dB in the 500 Hz metrology
band (user re-spec 2026-12-19) was "not guaranteed until Monte
Carlo with OTA noise/comparator hysteresis retires the tone risk".

## Method

`adc/run_monte_carlo.c` (C core; python loop too slow beside the
concurrent DRT run; `adc/run_monte_carlo.py` is the reference
model), `adc/run_mc_energy.c` for energy impact. Behavioural loop
as run_sndr.py/run_dither.py (a1=b1=0.5, a2=b2=0.25, fs 819.2 kHz,
leak from OTA gain), coherent 225 Hz tone, N=65536, FFT second
half, SNDR in 500 Hz / 2.5 kHz, M=512-1024 trials/config,
randomised initial conditions. Per-trial draws: cap mismatch
sigma 0.15% @2 pF / 0.30% @0.5 pF / 0.11% @4 pF, OTA gain
69 +/- 3 dB, OTA input offset sigma 2 mV, comparator offset
sigma 5 mV, comparator hysteresis |N(0,2 mV)|, input noise
hypot(kT/C 64 uV, OTA 100 uV)/sample, HP PRBS dither as built.
Logs: adc/monte_carlo_5av.log, monte_carlo_decomp_5av.log,
monte_carlo_offset_5av.log, monte_carlo_cds_5av.log,
monte_carlo_energy_5av.log.

## Results at 201 mV (lock = SNDR500 < 75 dB)

| config | lock | SNDR500>=85 | median |
|---|---|---|---|
| exact coeff, kT/C only, dither 6 mV (5as-like, rand IC) | 36-38% | 62-64% | 92.1-92.3 |
| + cap mismatch only | 37.3% | 62.7% | 92.3 |
| + gain spread only | 35.5% | 64.3% | 92.5 |
| + hysteresis sigma 2 mV only | 34.2% | 65.8% | 92.5 |
| + comparator offset sigma 5 mV only | 33.8% | 66.0% | 92.6 |
| + OTA noise 100 uV only | 38.9% | 53.5% | 85.8 |
| + OTA offset sigma 2 mV only | 79.1% | 8.0% | 69.0 |
| all non-idealities (as-built) | 78.5-79.3% | 5.4-6.1% | 69.1-69.3 |
| as-built, 99 mV | 90.5% | 0.3% | 63.1 |

Levers that do NOT fix it (all-nonideal, 201 mV): input dither
12/24/48/96 mV peak (30-240 fF caps) lock 78-80% throughout;
comparator hysteresis sigma 10 mV or fixed 10 mV lock ~78%;
quantiser white dither 10-100 mV referred to x2 lock 77-85%
(worse with amplitude); OTA noise 400 uV lock 81%, spec 0%;
offset scaling x0.5/x0.25/x0.1/x0.05/x0.025/x0.01 (OTA sigma
down to 20 uV, CDS-class) lock 77-79% throughout. Single-trial
sweep: even a fixed 10 uV DC offset moves SNDR500 from the
bimodal 59/90-97 dB to a consistent ~67-68 dB; the in-band floor
is flat (not a single idle-tone bin), ~-72 dBc/bin at 50 uV
offset. Mechanism within this behavioural model: any DC offset
at the first integrator input destroys the good state; the
exact-zero-offset case is a measure-zero special case that
silicon will never hit. Caveat: transistor-level randomisation
(switch charge injection, 1/f noise, comparator metastability)
is not in the model and could soften this; it cannot be claimed
to without extracted/MC transistor sims.

## But energy accuracy is unaffected

`adc/run_mc_energy.c`: 50 Hz V/I, PF 0.8, 201 mV, sinc3 CIC
R=128, 0.1 s window, 128 offset draws, OTA offset sigma 2 mV
independent per channel. P error with mean removal (metrology
HPF proxy, as in metrology_v4 DC-blocking): mean -0.3436%,
sd 0.0003%, p95 |err| 0.3440% -- identical to zero-offset
(-0.3436% / 0.0003% / 0.3441%). The -0.34% is the flat modulator
gain error for factory calibration (cf. 5au decomposition), not
offset. Without HPF: sd 0.023%, max 0.43% -- the HPF is doing
real work and must stay. The offset-raised in-band floor
averages out of the V*I product over the window; SNDR500 is a
pessimistic proxy for metering accuracy in the presence of DC
offset.

## Verdict / decision needed

- SNDR >= 85 dB / 500 Hz as specified at 5as is NOT met under
  realistic OTA offset in the behavioural model (~5% of trials),
  and no PPA-cheap lever tested (bigger dither cap, hysteresis,
  quantiser dither, CDS-class offset) recovers it. Do not spend
  area/power chasing it without transistor-level evidence the
  model is wrong.
- The underlying product requirement -- Class 1 energy accuracy
  with margin, harmonic energy to 2.5 kHz (5as/5au: -0.285%
  before gain calibration) -- is not threatened by this effect
  provided the digital HPF stays in the metrology path.
- Recommended re-spec (needs Vishnuu approval): replace
  SNDR500 >= 85 dB with energy-accuracy criteria (P/Q error
  after HPF + gain calibration over offset/mismatch MC, already
  the method above) plus a good-state SNDR500 >= 85 dB at zero
  offset as a design-health check only. Alternative if SNDR500
  is contractually required: transistor-level MC first to test
  whether the behavioural offset mechanism survives real
  randomisation, before any loop redesign (3rd order / OSR256
  were already rejected on PPA at 5ar/5as).

PPA unchanged this step: die 3.3x3.3 mm, logic ~1.03 mm2,
SRAM 3.109 mm2, AFE keepout 0.33 mm2, AFE 4.77 mW tt.
DRT: 5au resume died iter1 60% 6,905 violations (trend
10,357 -> 8,820 @30% -> 6,905 @60%); relaunched detached
(pnr/run_5av_drt.log), iter0 80% 5,668 at report, convergence
still unproven, SRAM macro PDN still unproven.
