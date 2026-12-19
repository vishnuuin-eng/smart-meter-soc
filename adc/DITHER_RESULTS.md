# 2 pF caps + HP-shaped PRBS dither (milestone 5as, 2026-12-19)

User decision implemented: Cs1=Cd1 0.5 pF -> 2 pF, Cf1 1 pF -> 4 pF
(a1=b1=0.5 and feedback factor unchanged), dither for idle-tone
breaking, SNDR re-specified to >=85 dB in the 500 Hz metrology
band (ADC_SPEC.md), harmonic energy accuracy verified to 2.5 kHz
separately. No 3rd-order loop / OSR256.

## Dither design (chosen from measured alternatives)

HP-shaped input-referred PRBS: two 15 fF caps in Int1 sampled to
vdacp/vdacn by dit=p[n] and ditb=NOT p[n-1] (rtl/adc_dither.v,
16-bit LFSR, one step per fs sample, decorrelated seed per
channel), giving d[n] = 3 mV*(p[n]-p[n-1]), peak +/-6 mV, zero
mean, spectrum ~(1-z^-1) so in-band dither power is negligible
and no digital cancellation is needed. Netlists: sd_mod2.spice,
afe3.spice (sd_channel). RTL: adc_dither 37 cells / 0.0019 mm2
per channel (GF180 as_sc_mcu7t3v3), x3 = 111 cells / 0.0057 mm2;
tb_adc_dither PASS (ditb relation, no repeat in 4096, channel
agreement 2072/4096). A shared dither sequence across V/I would
bias active power by E[d^2] ~ +0.11% -- hence per-channel seeds.

Alternatives measured behaviourally and rejected (16 seeds,
lock = SNDR500 < 75 dB): white input dither 1-16 mV with/without
digital cancellation (cancellation only recovers ~11 dB; in-band
SNDR caps at 54-72 dB at 201 mV), quantiser dither 2-320 mV
white or HP-shaped, Int2 dither, out-of-band tone dither,
held-rate PRBS, non-dyadic a2/b2. None reliably broke locking.

## Behavioural verdict (run_dither.py, log dither_behav_5as.log)

kT/C with 2 pF caps: 64 uV/sample RSS (was 129 uV). SNDR is
BIMODAL (pattern-locked state, flat in-band floor, vs good
state). Lock fraction, dither off -> on (peak 6 mV):

| amp | lock off | lock on | SNDR500 med on | min on | SNDR2500 med on |
|---|---|---|---|---|---|
| 317 mV | 6/16 | 5/16 | 96.6 dB | 66.0 | 85.9 |
| 201 mV | 8/16 | 8/16 | 75.9 dB | 62.1 | 68.6 |
| 99 mV | 7/16 | 9/16 | 56.5 dB | 56.1 | 49.4 |
| 20 mV | 14/16 | 13/16 | 70.3 dB | 42.1 | 62.7 |

**The dither does not reliably eliminate pattern locking in the
behavioural model.** SNDR >=85 dB in 500 Hz is met in the good
state (med 93-97 dB at 201-317 mV when unlocked) but is NOT
guaranteed. This is now the top analog risk: retire via Monte
Carlo including OTA thermal noise + comparator hysteresis/
metastability + charge injection (all absent from the
behavioural model and all tone-breaking in silicon), or a loop
architecture change. Do not claim 85 dB/500 Hz as verified.

## Harmonic energy accuracy to 2.5 kHz (run_dither.py part 2)

V/I at 201 mV, PF 0.8, harmonics to 49th (2.45 kHz, harmonic
power share 1.58%), sinc3 CIC R=128, 0.9 s averaging:
active-power error -0.366% (all seeds, dither on/off identical
to 1e-4 -- dither adds no energy bias), Vrms -0.175%,
Irms -0.217%. The error is sinc3 droop, not the modulator:
power factor 0.9994 at 50 Hz, 0.985 at 250 Hz, 0.9295 at
550 Hz, 0.683 at 1.25 kHz, 0.218 at 2.45 kHz. **A droop
compensation FIR in the metrology path is required** before
harmonic energy accuracy can be claimed; queued as its own
step. Pattern locking does not measurably bias long-window
energy (seed spread <0.001%).

## Transistor verification (run_dither_sims.py, log dither_sims_5as.log)

DC +200 mV, density window n=107 cycles (1 count = 0.0093):

| case | density | expect | out1 range | vcm@dec err | Idd | P |
|---|---|---|---|---|---|---|
| tt dither on | 0.243 | 0.250 | 1.48-2.19 V | -1.7..+16.4 mV | 519 uA | 1.71 mW |
| tt dither off (control) | 0.262 | 0.250 | 1.42-2.24 V | -3.3..+18.9 mV | 519 uA | 1.71 mW |
| ss dither on | 0.243 | 0.250 | 1.48-2.17 V | -2.0..+16.4 mV | 487 uA | 1.61 mW |
| ff dither on | 0.243 | 0.250 | 1.46-2.20 V | -1.9..+16.9 mV | 594 uA | 1.96 mW |

Loop locks at all corners with 2 pF caps + dither; density
within ~1 count of expected, no dither-induced density shift
beyond count resolution; OTA1 settling with Cf1=4 pF is not
degraded (density/range match the 0.5 pF design, Idd unchanged
at 519 uA tt 1ch). First run with the old 30 pF vcm decap
measured vcm@decision error up to +30.6 mV (4x charge dump
from 2 pF caps); decap doubled to 60 pF/30 pF per channel
(afe3 default now 180 pF/90 pF with the 105 uA divider)
brought it to +16.4 mV max -- still above the +8.7 mV of the
0.5 pF design, watch in Monte Carlo/layout. Sine transistor
test was cut after two VM restarts killed the suite; DC
corners + behavioural sine/energy cover this step.

## PPA

Cap area: +5 pF/channel (Cs+Cd+Cf 2->8 pF) + 30 fF dither;
at ~1 fF/um2 MIM density ~+0.005 mm2/channel, inside the
0.33 mm2 AFE keepout. Dither RTL +0.0057 mm2 total. AFE power: 1ch 1.71 mW tt unchanged, so 3ch ~4.77 mW tt
stands (afe3 re-sim with 2 pF caps still queued);
divider charge dump per phi2 quadruples with 2 pF caps --
vcm error at the decision instant is reported per test.
Die/logic/SRAM unchanged: 3.3x3.3 mm, logic ~0.966 mm2,
SRAM 3.109 mm2, AFE keepout 0.33 mm2.
