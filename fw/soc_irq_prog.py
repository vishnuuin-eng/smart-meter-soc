#!/usr/bin/env python3
"""Assembler for the soc_full IRQ/WFI+M integration test (milestone 5e).
Program: mtvec=handler(0x60), mie.mip16=1, mstatus.MIE=1, CTRL=3,
clear STATUS, loop { WFI }. Handler: read P_SUM -> SRAM[0..1],
counter SRAM[2]++, mul/div/rem check -> SRAM[3..5], clear STATUS, mret.
Output: tb/soc_irq_test.hex (compile TB with -DSOC_TEST_HEX=...)."""
def lui(rd, imm20):   return ((imm20 & 0xFFFFF) << 12) | (rd << 7) | 0x37
def addi(rd, rs1, imm): return ((imm & 0xFFF) << 20) | (rs1 << 15) | (0 << 12) | (rd << 7) | 0x13
def lw(rd, rs1, imm):   return ((imm & 0xFFF) << 20) | (rs1 << 15) | (2 << 12) | (rd << 7) | 0x03
def sw(rs2, rs1, imm):  return (((imm >> 5) & 0x7F) << 25) | (rs2 << 20) | (rs1 << 15) | (2 << 12) | ((imm & 0x1F) << 7) | 0x23
def jal(rd, off):
    return ((((off >> 20) & 1) << 31) | (((off >> 1) & 0x3FF) << 21) | (((off >> 11) & 1) << 20)
            | (((off >> 12) & 0xFF) << 12) | (rd << 7) | 0x6F)
def csr(rd, csr_addr, rs1, funct3):
    return (csr_addr << 20) | (rs1 << 15) | (funct3 << 12) | (rd << 7) | 0x73
def op(rd, rs1, rs2, funct3): return (1 << 25) | (rs2 << 20) | (rs1 << 15) | (funct3 << 12) | (rd << 7) | 0x33

HANDLER = 0x60
prog = []
def emit(w): prog.append(w); return (len(prog) - 1) * 4

emit(lui(1, 0x40000))            # x1 = METER_BASE 0x40000000
emit(addi(3, 0, HANDLER))
emit(csr(0, 0x305, 3, 1))        # csrrw mtvec, x3
emit(lui(3, 0x10))               # x3 = 1<<16 (mie mip16 window irq)
emit(csr(0, 0x304, 3, 1))        # csrrw mie, x3
emit(addi(3, 0, 8))              # mstatus.MIE
emit(csr(0, 0x300, 3, 2))        # csrrs mstatus, x3
emit(addi(2, 0, 3))
emit(sw(2, 1, 0))                # CTRL = enable|hpf_en
emit(sw(0, 1, 4))                # clear STATUS
loop_addr = emit(0x10500073)     # wfi
emit(jal(0, loop_addr - (len(prog)) * 4 + 4 - 4))  # placeholder fixed below
prog[-1] = jal(0, loop_addr - ((len(prog) - 1) * 4))
# pad to handler
while len(prog) * 4 < HANDLER:
    prog.append(0x00000013)      # nop
assert len(prog) * 4 == HANDLER, len(prog) * 4
# ---- handler @0x60 ----
emit(lui(1, 0x40000))            # x1 = METER_BASE
emit(lui(6, 4))                  # x6 = 0x4000 SRAM (5an)
emit(lw(10, 1, 16))              # P_SUM_LO
emit(lw(11, 1, 20))              # P_SUM_HI
emit(sw(10, 6, 0))
emit(sw(11, 6, 4))
emit(lw(12, 6, 8))               # counter++
emit(addi(12, 12, 1))
emit(sw(12, 6, 8))
emit(lui(13, 3)); emit(addi(13, 13, 57))       # x13 = 12345
emit(lui(14, 2)); emit(addi(14, 14, -1403))    # x14 = 6789
emit(op(15, 13, 14, 0))          # mul  -> SRAM[3]
emit(sw(15, 6, 12))
emit(addi(16, 0, 1000))
emit(op(17, 15, 16, 4))          # div  -> SRAM[4]
emit(sw(17, 6, 16))
emit(op(18, 15, 16, 6))          # rem  -> SRAM[5]
emit(sw(18, 6, 20))
emit(sw(0, 1, 4))                # clear STATUS (deasserts irq)
emit(0x30200073)                 # mret

with open("tb/soc_irq_test.hex", "w") as f:
    for w in prog: f.write(f"{w:08x}\n")
print(f"wrote {len(prog)} words, handler @0x{HANDLER:x}, loop @0x{loop_addr:x}")
print(f"mul exp = {12345*6789}, div = {(12345*6789)//1000}, rem = {(12345*6789)%1000}")
