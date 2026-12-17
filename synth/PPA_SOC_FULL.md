# PPA — soc_full (milestone 5d, 2026-12-17)

GF180MCU PDK synthesis (yosys + gf180mcu_fd_sc_mcu7t5v0 tt 1.80V,
`synth_soc_full.sh`). Top: `rtl/soc_full.v` = cpu_rv32i (RV32I
multicycle, from the TT RISC-V+GPU project) + bus bridge + soc_top
metrology MMIO. Memories are `(* blackbox *)` macros (imem_rom 4 KB,
dmem_ram 4 KB) — excluded from logic numbers below.

| Metric | soc_top alone (5c) | soc_full (5d) | CPU+bridge delta |
|---|---|---|---|
| GF180MCU cells | 13,440 | 19,885 | ~6,445 |
| GF180MCU cell area | 0.385 mm2 | 0.573 mm2 | ~0.188 mm2 |
| Generic cells | — | 24,587 | — |

## Verification

- tb_soc_full PASS: CPU boots from ROM (fw/soc_test_prog.py-assembled
  program mirroring fw/main.c), writes CTRL=3 via MMIO, polls
  STATUS.done, reads P_SUM_LO/HI over MMIO, stores to SRAM @0x1000 +
  marker, spins. P_SUM = 460,867,252,858 (0x6B_4DD4327A) for the
  PF0.8 synthetic window — matches the analytic value
  (100000*45000/2)*0.8*256 ≈ 4.608e11.
- Bug found & fixed during bring-up: SRAM decode excluded base
  0x2000 (bit13); SRAM moved to 0x1000-0x1FFF (4 KB), decode
  `addr[31:13]==0 && addr[12]`.

## Honest limitations / next steps

- Core is RV32I (no M multiply, no C compressed, no interrupts/WFI).
  Firmware polls STATUS.done at window rate (2 s) — negligible energy
  at that rate, but IRQ + WFI clock gating is the proper end state.
  RV32IMC: add M (iterative mul/div, PPA-cheap) + C decoder, or swap
  in a NEORV32-class core behind the same bridge.
- Memories are behavioural blackboxes: SRAM macro selection for
  GF180MCU (or register-file ROM for the 4 KB imem in the test chip)
  is still open; area/power of 8 KB total SRAM not yet counted.
- No STA/PnR yet. CPU target 16 MHz (SOC_PLAN.md); metrology needs
  only 38.4 kHz active. Power pending post-PnR analysis.
- MMIO writes are full-word only (soc_top ignores byte enables).

## Power / performance (estimates, unchanged from SOC_PLAN.md)

- Metrology: 38.4k active cycles/s → sub-mW dynamic.
- CPU: bursts at 16 MHz target for DLMS work between 2 s windows;
  poll loop at window rate until WFI lands.
- Sleep (RTC domain): uA class (est).
