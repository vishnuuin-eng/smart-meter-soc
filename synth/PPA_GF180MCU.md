# GF180MCU PDK Synthesis — Metrology Core PPA (2026-12-17)

Flow: yosys `synth` + `dfflibmap` + `abc -liberty` against the open
PDK cell library `gf180mcu_fd_sc_mcu7t5v0` (tt 025C 1.80V liberty,
~/workspace/pdk/gf180mcuD). Reproduce with `synth_gf180.sh` in this
folder. Mapped netlists: `*_gf180.v`. RTL re-verified before
synthesis (tb_v4, tb_post_serial pass).

## Results (real PDK numbers, cell area before routing/utilisation)

| Block | Generic cells (prev) | GF180MCU cells | Cell area | mm2 |
|-------|---------------------|----------------|-----------|-----|
| metrology_v4 | 11,349 | 9,602 | 275,089 um2 | 0.275 |
| meter_post_serial | 3,088 | 2,939 | 76,757 um2 | 0.077 |
| cic_decimator | 1,092 | 919 | 26,972 um2 | 0.027 |
| **Metrology chain total** | 15,529 | **13,460** | **378,818 um2** | **0.379** |

At a realistic 55-65% placement utilisation the metrology chain
occupies roughly 0.6 mm2 of die (est). This replaces the earlier
generic-cell estimates in SOC_PLAN.md.

## Performance / power (honest status)

- No STA/PnR yet: ABC mapping ran without a timing constraint, so no
  Fmax claim. The metrology clock requirement is tiny: 6.4 kHz
  sampling x 6 FSM phases = 38.4 kHz of active cycles. Even a 1 MHz
  clock gives >25x margin; the shared-multiplier FSM is not the
  timing bottleneck of the SoC (the RV32IMC core at ~16 MHz is).
- Power: no power-analysis run yet (needs activity/PnR). Dynamic
  power scales with the 38.4k active cycles/s — sub-mW class
  expected; leakage for ~13.5k 180nm cells is tens-of-uW class
  (both estimates, to be replaced by post-PnR power analysis).

## PPA notes

- FFs are the area driver in metrology_v4 (1,592 flops: 64-bit
  accumulators x5 + 32-deep Q delay line). If area pressure grows,
  the Q delay line is the first candidate for a small SRAM/macro.
- meter_post_serial at 0.077 mm2 confirms the bit-serial decision:
  the combinational v1 (8,276 generic cells) would have been
  ~0.2 mm2 class. Serialisation costs 17 cycles at window rate —
  free at 2 s windows.
- Next PPA step: PnR of metrology_v4 + meter_post_serial with
  utilisation/clock constraints for post-layout area, slack and
  power numbers.
