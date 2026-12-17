# PPA — soc_full with RV32IM CPU (milestone 5e, 2026-12-17)

GF180MCU PDK synthesis (yosys + gf180mcu_fd_sc_mcu7t5v0 tt 1.80V,
`synth_soc_full_im.sh`). Top: `rtl/soc_full.v` = cpu_rv32im
(RV32I + iterative M extension + machine-mode IRQ/WFI) + bus bridge +
soc_top metrology MMIO. Memories are `(* blackbox *)` macros
(imem_rom 4 KB, dmem_ram 4 KB) — excluded from logic numbers.

| Metric | soc_full RV32I (5d) | soc_full RV32IM (5e) | Delta |
|---|---|---|---|
| GF180MCU cells | 19,885 | 26,544 | +6,659 |
| GF180MCU cell area | 0.573 mm2 | 0.721 mm2 | +0.148 mm2 |
| Generic cells | 24,587 | 34,316 | +9,729 |
| cpu_rv32im alone (GF180) | — | 12,958 cells | — |

## What the delta buys

- Full M extension (MUL/MULH/MULHSU/MULHU/DIV/DIVU/REM/REMU),
  iterative 32-cycle shift-add multiplier + restoring divider.
  PPA rationale: DLMS/tariff arithmetic runs at window rate (2 s),
  so serial units beat a combinational 32x32 multiplier/divider
  (which would add well over 10k cells for ~0% duty cycle).
  The 64-bit multiplicand register and 33-bit divider
  compare/subtract are the main new datapath cost.
- Machine-mode interrupts: mip[16]=window-done, mip[17]=result-valid,
  mtvec/mepc/mcause/mscratch/mie/mstatus CSRs, MRET, ECALL trap.
- WFI sleep state (`cpu_sleeping`) for SoC clock gating between
  2 s windows — replaces the 5d poll loop (legacy polling still
  works with mie=0; regression test bit-identical).

## Verification

- tb_cpu_m PASS: 24 M-extension cases (signed/unsigned mul/div/rem,
  div-by-zero, INT_MIN/-1 overflow) exact vs Python expected values.
- tb_soc_irq PASS: firmware sets mtvec/mie/mstatus.MIE, enables
  metrology, WFI-sleeps; window IRQ wakes CPU, handler reads P_SUM
  (460,866,858,041 in this run's window phase), runs mul/div/rem
  (83,810,205 / 83,810 / 205 exact), clears STATUS, MRETs.
- tb_soc_full PASS (regression): legacy polling firmware unchanged,
  P_SUM = 460,867,252,858 @PF0.8 identical to 5d.

## Honest limitations / next steps

- No C (compressed) decoder yet — RV32IM, not RV32IMC. Adding C
  costs a decoder front-end; alternatively swap in a NEORV32-class
  core behind the same bridge if PPA wins.
- CPU register file is flip-flops (1,527 FFs in cpu_rv32im) —
  a register-file/SRAM macro port is the biggest remaining
  CPU area lever.
- No STA/PnR yet. CPU target 16 MHz (SOC_PLAN.md); M-extension
  ops take 32 cycles (~2 us at 16 MHz) — irrelevant at DLMS rates.
- Power pending post-PnR analysis; WFI gating now implemented
  in RTL (cpu_sleeping exported from soc_full).

## Power / performance (estimates)

- Metrology: 38.4k active cycles/s → sub-mW dynamic (unchanged).
- CPU: 16 MHz bursts between 2 s windows; WFI-sleeps (clock-gatable)
  between window IRQs instead of polling.
- Sleep (RTC domain): uA class (est).
