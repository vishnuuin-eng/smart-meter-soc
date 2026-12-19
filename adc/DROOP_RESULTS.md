# Sinc3 droop compensation (milestone 5au, 2026-12-19)

Queued at 5as: harmonic energy error -0.366% with a
frequency-dependent sinc3 droop component. Implemented
`rtl/droop_comp.v` between the CIC decimators and the CDC
hold registers in `chip_top` (mclk domain), verified by
`adc/run_droop.py` (logs droop_5au_p13.log, droop_5au_p2.log)
and `tb/tb_droop_comp.v`.

## Design

2nd-order IIR approximating inverse sinc3 droop to 2.5 kHz,
identical on V / I-phase / I-neutral (common phase, so
per-harmonic active power is preserved). Q12 coefficients,
weighted least-squares fit on log magnitude, b0 adjusted for
exactly unity DC gain:

    b = [5993, 3979, -92] / 4096
    a = [4096, 4491, 1293] / 4096

Combined CIC+comp magnitude error: <=0.031% to 500 Hz,
<=0.14% to 1.5 kHz, <=1.6% to 2.45 kHz (49th harmonic),
-2.5% at 2.5 kHz. Poles |z| = 0.562. Group delay -0.33
samples at 50 Hz (52 us lead, common to all channels; net of
the 232 us CIC delay the chain still lags). Gain 2.14 at
3.2 kHz Nyquist: white-noise RMS gain 1.61, i.e. shaped
quantisation noise near Nyquist is amplified and averaged
by the metrology accumulators; in-band gain is ~1.

## Harmonic energy (behavioural, run_dither part 2 setup)

PF 0.8, harmonics to 49th, dither on, 2 seeds:

| | P err | Vrms err | Irms err |
|---|---|---|---|
| raw | -0.366% | -0.175% | -0.217% |
| compensated | -0.285% | -0.142% | -0.143% |

Decomposition (important): droop alone accounts for only
-0.083% of the raw P error, and compensation removes it
(residual droop contribution -0.001%). The remaining
-0.28% is flat modulator gain error (finite OTA gain /
coefficient error), which factory gain calibration removes;
it is not frequency-dependent and this block correctly does
not touch it. The 5as statement "error is sinc3 droop" was
therefore only partly right.

## PPA (gf180mcu_as_sc_mcu7t3v3 tt, synth/synth_droop.sh)

Measured alternatives, same library:

| variant | area |
|---|---|
| 4th-order, parallel MAC, async-reset FFs | 0.143 mm2 |
| 4th-order, parallel MAC, no-reset datapath | 0.115 mm2 |
| 2nd-order, parallel MAC, no-reset datapath | 0.091 mm2 |
| **2nd-order, bit-serial MAC (built)** | **0.060 mm2** |

One bit-serial MAC time-multiplexed over 3 ch x 5 terms x
13 coefficient bits = 195 mclk cycles per sample triple
(budget 2048). Latency 211 mclk cycles (16 us) vs 156 us
sample period. Internal y: 4 fractional bits (integer-y
feedback limit-cycled +/-6 counts at DC in the fixed-point
model; 4 frac bits settle exactly), clamped ~4x FS
(sum|h| = 2.53 bounds y for bounded input), 18b output
saturates with a sat pulse, never wraps. Datapath registers
have no reset (81 vs 44 um2/FF); the FSM flushes histories
with 2 dummy zero-input samples after reset (~32 us, before
the first real sample). Dynamic power: ~210 mclk cycles of
38b add/shift activity per 156 us sample -- negligible
against the 4.77 mW AFE; no separate estimate claimed.

Logic total becomes ~0.97 + 0.06 = ~1.03 mm2; die
3.3x3.3 mm, SRAM 3.109 mm2, AFE keepout 0.33 mm2 and AFE
4.77 mW tt unchanged. droop_comp is in pnr/make_config.py
for the next PnR rerun; it is NOT in the currently running
DRT netlist (RUN_2026-12-19_10-58-05).

## Verification

- tb_droop_comp PASS: 256 triples bit-exact vs the Python
  fixed-point model (tb/droop_in.hex, tb/droop_expected.hex;
  50/550/2450 Hz droop-scaled sines, full-scale step, random
  neutral), 101 saturated outputs, DC settles exactly
  (65536 / -40000 / 1), latency 211 cycles, 1-cycle pulse.
- tb_chip_top PASS with droop_comp in the path (4 samples,
  held values within sinc3 settling tolerance).
- Limits: soc_top USE_CIC path (test/alternative top, clk=fs)
  does not include compensation; chip_top is the product
  path. Noise amplification near Nyquist is characterised
  (RMS gain 1.61 white) but its effect on long-window energy
  noise is not separately simulated. Analog layout, Monte
  Carlo and DRT convergence remain open.
