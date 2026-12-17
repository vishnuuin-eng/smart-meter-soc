# GF180MCU PDK Synthesis — SoC Top PPA (2026-12-17, milestone 5c)

Flow: yosys `synth` + `dfflibmap` + `abc -liberty` on
`gf180mcu_fd_sc_mcu7t5v0` (tt 025C 1.80V), all rtl/*.v read together,
`hierarchy -top soc_top`. Reproduce with `synth_soc.sh` in this folder.
Mapped netlist: `soc_top_gf180.v` (local; not pushed — see PPA_GF180MCU.md
convention of pushing only the per-block netlists).

## Results (USE_CIC=0, decimated-sample inputs)

| Configuration | Generic cells | GF180MCU cells | Cell area |
|---------------|--------------|----------------|-----------|
| soc_top (metrology_v4 + meter_post_serial + MMIO + clock gating) | 15,784 | 13,440 | 384,614 um2 = 0.385 mm2 |

Per-module GF180MCU cell area inside the top: metrology_v4
275,961 um2, meter_post_serial 76,865 um2, soc_top glue (register
file, read mux, status/flags, clock gating) 31,789 um2.

## PPA reading

- The MMIO/clock-gating glue costs ~0.006 mm2 over the bare metrology
  chain (0.379 mm2 in PPA_GF180MCU.md) — the register interface is
  essentially free; PPA stays dominated by metrology_v4's accumulator
  flops and Q delay line.
- Clock requirement unchanged: metrology active cycles are
  6.4 kHz x 6 = 38.4 kHz; the SoC clock budget is set by the future
  RV32IMC core (~16 MHz target), not by this block. No STA/PnR yet.
- With USE_CIC=1 (3x cic_decimator for sigma-delta bitstreams) add the
  measured 5b CIC numbers: +2,757 cells / +0.081 mm2 (derived sum of
  measured blocks; a paramod-variant top synthesis is still TODO).
- Verification: tb_soc_top.v PASS (20 checks: reset defaults, first-
  window STATUS.first + Q_COUNT=225 warm-up gating, P_CAL==P_SUM at
  gain 1.0, steady-state Q_COUNT=256, creep zeroing via bus-written
  threshold); tb_soc_cic.v PASS (10 CIC sample_valid pulses / 1400
  clocks at R=128).
