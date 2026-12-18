# Digital ADC timing / counter enable — milestone 5v (2026-12-18)

Replaces the analogue RC timing chains in the modulator tops with a
digital phase counter. This was the top tracked power item since
step 13: the 4-stage RC latch-enable chain alone measured ~100 uA of
weak-inverter crowbar (slow RC edges), plus ~20 uA clkgen_no RC
dead-time networks and the clk2 RC delay — ~120 uA / ~0.40 mW total,
with PVT-sensitive enable timing and ~0.010 mm2 of poly-R/MIM-C.

## Design: rtl/adc_timing.v

4-bit counter + registered decode, mclk = 16 x fs (13.1072 MHz for
fs = 819.2 kHz; = 32.768 kHz RTC crystal x 400). Slot = 76.29 ns.

| slot | 0-6 | 7 | 8 | 9-12 | 13 | 14 | 15 |
|---|---|---|---|---|---|---|---|
| phi1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| phi2 | 0 | 0 | 1 | 1 | 1 | 1 | 0 |
| comp_clk2 | 0 | 0 | 0 | 1 | 1 | 1 | 0 |
| latch_en | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| bit_valid | 0 | 0 | 0 | 0 | 0 | 0 | 1 |

- phi1/phi2 width 534 ns, dead time 76 ns each side (was ~570/40 ns).
  Registered decode of one counter: overlap impossible by construction.
- comp_clk1n = ~phi2; clk2 rises 76 ns after phi2 (was ~20 ns RC —
  more stage-1 differential development) and falls a slot before
  phi2, after en capture (comparator precharges in the last phi2
  slot; stage-2 tail off early).
- latch_en rises 381 ns after phi2 — 155 ns after the worst-case ss
  comparator decision (226 ns, step 11) — width 76 ns, falls a full
  slot before phi2, so it cannot race comparator precharge under any
  level-shifter skew. (First cut had en+clk2+phi2 falling together;
  ngspice timestep collapsed at that edge in sd_mod2, and staggered
  edges are the right silicon choice anyway.)
- bit_valid (slot 15) is the CIC decimator sample strobe; fs_tick
  (slot 0) for cycle counting.
- enable=0 / rst_n=0 parks all outputs inactive and resets the
  counter; re-enable restarts deterministically at slot 0 (no partial
  first phase, no en pulse without a decision).

sd_mod1.spice / sd_mod2.spice now take phi1/phi2/clk2/en as pins
(clkgen_no.spice still included only for the inv_g/nor2_g gate
subckts; clk1n = INV(phi2) remains local). Run scripts drive the
exact adc_timing phase map as ideal 3.3 V pulses (2 ns edges) — i.e.
the measured currents below exclude the digital block itself and its
1.8 V->3.3 V level shifters / phi drivers, estimated separately.

## Verification

- tb/tb_adc_timing.v PASS (353 checks): exact phase map over 4
  cycles, non-overlap, en/clk2 inside phi2, measured en delay
  381.5 ns / width 76.3 ns / clk2 delay 76.3 ns / fs period
  1220.70 ns, park + deterministic restart on enable drop and reset.
- Transistor sd_mod2 (run_mod2_sims.py, digital timing):
  - DC +200 mV tt: density 0.252 (expect 0.250), Idd 664 uA /
    2.19 mW — was 799-804 uA / 2.65 mW with RC timing (step 16).
    Saving 135 uA / 0.46 mW (-17%).
  - DC +200 mV ss: density 0.260, Idd 609 uA / 2.01 mW
    (was 2.20 mW). En timing is now corner-exact; the ss decision
    still completes 155 ns before en rises.
  - DC +200 mV ff: density 0.252, Idd 773 uA / 2.55 mW
    (was 3.24 mW; RC crowbar grows at ff, digital timing does not).
  - Sine 2 kHz 200 mV tt: fitted 167.3 mV raw (128-sample MA),
    197.7 mV after sinc droop correction (-1.1%, step 16: -0.9%),
    offset +0.2 mV, resid 3.0 mV rms, Idd 684 uA / 2.26 mW.
    No clipping (out2 1.42-1.81 V, out1 1.03-1.94 V).

## PPA

- adc_timing GF180MCU (mcu7t5v0 tt): 33 cells / 0.0011 mm2
  (synth/adc_timing_gf180.log). Replaces ~0.010 mm2 RC poly/MIM.
- Digital dynamic power (estimate, not measured): 33 cells at
  13.1 MHz, ~5 fF/cell, activity ~0.3 -> ~2 uW at 1.8 V core;
  level shifters + phi/en drivers into switch-gate loads dominate,
  still order 10 uW — vs 0.46 mW measured analogue saving.
- Modulator total now 2.19 mW tt (DC) vs 2.65 mW. Remaining big
  items: bandgap servo OTA scaling (~0.4 mW, step 12), Vcm/DAC
  divider 50 uA + buffered-Vcm option, second bias_gen replica.

## Limits / next

- Level shifters (1.8 V digital -> 3.3 V phi/en/clk2) and phi driver
  sizing not yet designed; skew budget is generous (76 ns stagger).
- mclk source: 13.1072 MHz crystal or PLL x400 from 32.768 kHz —
  jitter/PLL power not yet budgeted. Alternative: derive from SoC
  sysclk if it moves to a 819.2 kHz multiple.
- sd_mod1 not re-run with digital timing (same pins/phase map;
  mod2 is the production loop). Full mod2 DC offset suite not
  re-run; tt/ss/ff +200 mV + sine cover the timing change.
- Next: buffered Vcm, bandgap servo scaling, DLMS hardening, PnR.
