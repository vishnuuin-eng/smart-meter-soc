# PPA — soc_full with RV32IMC CPU (milestone 5f, 2026-12-17)

GF180MCU PDK synthesis (yosys + gf180mcu_fd_sc_mcu7t5v0 tt 1.80V,
`synth_soc_full_imc.sh`). Top: `rtl/soc_full.v` = cpu_rv32imc
(RV32IM + C compressed-instruction expansion front-end) + bus bridge +
soc_top metrology MMIO. Memories are `(* blackbox *)` macros
(imem_rom 4 KB, dmem_ram 4 KB) — excluded from logic numbers.

| Metric | soc_full RV32IM (5e) | soc_full RV32IMC (5f) | Delta |
|---|---|---|---|
| GF180MCU cells | 26,544 | 27,025 | +481 (+1.8%) |
| GF180MCU cell area | 0.721 mm2 | 0.730 mm2 | +0.009 mm2 (+1.3%) |
| Generic cells | 34,316 | 35,358 | +1,042 |

## What the delta buys

- Full RV32IMC: 16-bit compressed instructions expanded at fetch
  (all quadrants incl. C.LW/C.SW, C.LWSP/C.SWSP, C.ADDI4SPN,
  C.ADDI16SP, shifts, branches, C.JAL/C.JALR/C.JR, C.EBREAK).
  A 32-bit instruction at pc[1]=1 spans two ROM words (S_FETCH2).
- Firmware can now be built with the real toolchain
  (`-march=rv32imc -Os`): DLMS/COSEM code typically shrinks
  ~25-30% vs RV32IM, so the 4 KB ROM holds roughly a third more
  program — at +1.3% logic area. Code density is the cheapest
  "memory" in this SoC.
- Reserved/FP compressed encodings expand to illegal and fault,
  matching base-ISA behaviour.

## Bug found and fixed in the inherited core (5f)

The SRAI/SRLI select in cpu_rv32i/cpu_rv32im used a ternary mixing
signed/unsigned operands, which makes iverilog evaluate `>>>` as a
logical shift — arithmetic right shift never actually worked
(never exercised by the 5d/5e tests). Fixed in both cpu_rv32im.v
and cpu_rv32imc.v with an if/else; verified by a standalone
32-bit srai test (-256 >>> 3 = -32) and CPU_C case 3.

## Verification

- tb_cpu_c PASS: 21 cases from GAS-assembled fw/cpu_c_prog.S
  (-march=rv32imc): c.li/addi/mv/add, slli/srli/srai, andi,
  sub/xor/or/and (Q1 prime + hand-encoded Q0 c.sub 0x810C),
  c.lui, addi16sp+swsp/lwsp, addi4spn, c.sw/c.lw, c.bnez loop,
  c.beqz, c.j, c.jal call, c.jalr call, 32-bit li at pc[1]=1
  (spanning fetch), 32-bit mul, c.ebreak halt. No fault.
- tb_soc_full PASS (regression on IMC core): P_SUM =
  460,867,252,858 @PF0.8 bit-identical to 5d/5e.
- tb_soc_irq PASS (regression): WFI wake -> handler, mul/div/rem
  exact, MRET.
- tb_cpu_m PASS (cpu_rv32im with the srai fix).

## Honest limitations / next steps

- PnR still pending (no OpenROAD/LibreLane in this VM; synthesis
  numbers only). CPU target 16 MHz (SOC_PLAN.md); compressed
  fetch adds one expansion level on the fetch path — STA will
  tell whether 16 MHz holds.
- gcc-compiled DLMS firmware (fw/main.c) not yet run on the
  core; next firmware step is to build it -march=rv32imc -Os
  and boot it on soc_full.
- Power pending post-PnR analysis; WFI gating unchanged from 5e.
