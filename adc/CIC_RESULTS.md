# CIC decimator integration + scaling bug fix (2026-12-18, scheduled step 17)

Milestone 5p: the sinc3 CIC decimator (rtl/cic_decimator.v, R=128,
819.2 kHz -> 6.4 kHz) is now verified end-to-end against sigma-delta
bitstreams — behavioural (SC-timing model of sd_mod2) and
transistor-level (step-16 mod2 raws). Integration exposed a real
scaling bug in the RTL, fixed and re-verified here.

## Bug found (pre-fix RTL, measured)
Old scaling: comb output `>>> 3` into an 18-bit signed word.
CIC gain is R^3 = 2,097,152, so >>>3 full scale = 262,144 counts —
which does not fit in signed 18 bits (range +/-131,072). Every
input beyond ~half scale wrapped:
- Behavioural DC +320 mV (u=+0.8): output +52,429 counts
  (expected -209,715 in old units) — wrong sign.
- DC -200 mV (u=-0.5): output stuck at -131,072 (wrap of +131,072).
- 50 Hz sine, 200 mV amp: peaks railed/wrapped at +/-131,009.
The old tb_soc_cic only counted sample_valid pulses (constant-1
bitstream), so it never saw values — pulses were correct, data
was not.

## Fix (rtl/cic_decimator.v)
- Output scaling >>>4: full scale 131,072 counts = +/-400 mV
  differential at the modulator DAC (1 LSB = 3.05 uV). Downstream
  18-bit interfaces (soc_top, metrology_v4) unchanged; the
  calibration gain absorbs the scale.
- Saturation at the single reachable overflow: for a valid
  bitstream from reset state |comb| <= R^3 = 2^21 (Hogenauer
  bound), so scaled lies in [-131072, +131072] and only
  scaled == +131072 (comb[21:4] == 18'h20000; sustained all-ones
  = modulator overrange) can overflow 18 bits. That one value is
  clamped to 131071. Check uses only comb bits [21:4], keeping
  the comb adders ~22 bits wide.
- Rejected on measured PPA: two 36-bit magnitude comparators
  (1,793 cells) and a 36-bit sign-extension check (1,682 cells) —
  both force full 36-bit comb adders. Final form: 1,129 cells.
  No-clamp variant measured 957 cells; the clamp costs
  +172 cells / +0.0040 mm2 per channel and bounds overrange
  error to full scale instead of wrapping to -FS.

## Verification (adc/run_cic_integration.py, tb/tb_cic_bits.v)
RTL outputs bit-exact vs a Python model of the RTL arithmetic
(36-bit two's-complement Hogenauer wrap, >>>4, clamp) on every
stream. (An initial 1-clock misalignment was a TB reset-release
race, fixed by releasing reset on negedge.)
- Behavioural DC 0/+100/+200/-200/+320/-320 mV: mean counts exact
  (0 / -32768 / -65536 / +65536 / -104858 / +104857 vs expected
  -u*131072), recovered error 0.00 mV at all points. No wrap at
  +/-320 mV.
- Behavioural 50 Hz sine 200 mV amp (40 cycles, 655,360 bits):
  fitted 200.00 mV, error -0.000% (sinc3 droop at 50 Hz x0.99970
  corrected), offset -0.00 mV, residual 1.5 counts rms.
- Transistor mod2 2 kHz sine 200 mV (step-16 raw, 819 bits):
  fitted 198.3 mV = -0.83% after sinc3 droop correction
  (droop x0.6075 at 2 kHz) — matches the step-16 moving-average
  result (-0.9%) independently. Offset -0.4 mV.
- Transistor mod2 DC +200 mV: single partial-window output only
  (350 us raw => 197 usable bits); smoke check, bit-exact vs
  model. DC mean itself proven in step 16 (density 0.252).
- Regression: tb_soc_cic PASS (10 sample_valid pulses / 1400 clks).
- Sign convention: recovered volts = -(mean counts)/131072*400 mV
  (transistor DAC polarity, loop settles at avg DAC = -u).
  Firmware/calibration must apply the same sign (or wire the DAC
  accordingly); flagged here so it is not lost.

## PPA (GF180MCU, yosys + mcu7t5v0 tt liberty, synth/cic_decimator_5p.log)
- cic_decimator: 1,129 cells / 0.0320 mm2 (was 919 / 0.0270 mm2
  buggy >>>3 version; +210 cells / +0.0050 mm2 per channel,
  x3 channels = +630 cells / +0.015 mm2, ~2% of SoC logic area).
- AFE chain now complete at block level: bandgap -> bias ->
  2x ota_fc_v3 SC integrators -> comparator -> SR latch -> DAC,
  bitstream -> sinc3 CIC (this step) -> 6.4 kHz samples ->
  metrology_v4 (5a-5g). Remaining AFE items: transistor SC/DAC
  switches, digital counter enable (~100 uA), bandgap servo
  scaling (~0.4 mW), buffered-Vcm/differential option.

## Known items / next
- sinc3 droop is x0.6075 at 2 kHz (x0.9997 at 50 Hz): fundamental
  metrology unaffected; harmonic power above ~500 Hz needs droop
  compensation in calibration if Class accuracy at harmonics is
  required. Tracked, not yet a blocker.
- Per-channel gain/offset calibration against the 131072-count
  full scale belongs with the PnR/bench phase.
- Next: peripherals RTC/UART/SPI/LCD/relay, buffered-Vcm /
  counter-enable power items, GF180 PnR.

## Files
rtl/cic_decimator.v (fix), tb/tb_cic_bits.v (new),
adc/run_cic_integration.py (new), adc/cic_int_prefix.log (bug
evidence), adc/cic_int_postfix2.log (final PASS run),
synth/cic_decimator_gf180.v (regenerated),
synth/cic_decimator_5p.log. Synced locally to
repo/smart-meter-soc/ only — NO push (awaiting morning approval).
