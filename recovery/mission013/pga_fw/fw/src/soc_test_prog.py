#!/usr/bin/env python3
"""Tiny RV32I assembler for the soc_full integration test program.
Mirrors fw/main.c's flow: enable metrology (CTRL=3), poll STATUS.done,
read P_SUM, store LO/HI + marker to SRAM @0x4000, spin.
Output: tb/soc_test.hex (one 32-bit word per line, $readmemh format).
"""
def lui(rd, imm20):   return (imm20 << 12) | (rd << 7) | 0x37
def addi(rd, rs1, imm): return ((imm & 0xFFF) << 20) | (rs1 << 15) | (0 << 12) | (rd << 7) | 0x13
def andi(rd, rs1, imm): return ((imm & 0xFFF) << 20) | (rs1 << 15) | (7 << 12) | (rd << 7) | 0x13
def lw(rd, rs1, imm):   return ((imm & 0xFFF) << 20) | (rs1 << 15) | (2 << 12) | (rd << 7) | 0x03
def sw(rs2, rs1, imm):  return (((imm >> 5) & 0x7F) << 25) | (rs2 << 20) | (rs1 << 15) | (2 << 12) | ((imm & 0x1F) << 7) | 0x23
def beq(rs1, rs2, off):
    return ((((off >> 12) & 1) << 31) | (((off >> 5) & 0x3F) << 25) | (rs2 << 20) | (rs1 << 15)
            | (0 << 12) | (((off >> 1) & 0xF) << 8) | (((off >> 11) & 1) << 7) | 0x63)
def jal(rd, off):
    return ((((off >> 20) & 1) << 31) | (((off >> 1) & 0x3FF) << 21) | (((off >> 11) & 1) << 20)
            | (((off >> 12) & 0xFF) << 12) | (rd << 7) | 0x6F)

prog = [
    lui(1, 0x40000),          # x1 = 0x40000000 METER_BASE
    addi(2, 0, 3),            # x2 = 3 (enable|hpf_en)
    sw(2, 1, 0),              # CTRL = 3
    lw(3, 1, 4),              # poll: STATUS
    andi(3, 3, 1),            # done bit
    beq(3, 0, -8),            # back to poll
    lw(4, 1, 16),             # P_SUM_LO
    lw(5, 1, 20),             # P_SUM_HI
    lui(6, 4),                # x6 = 0x4000 SRAM base (5an)
    sw(4, 6, 0),              # SRAM[0] = P_SUM_LO
    sw(5, 6, 4),              # SRAM[1] = P_SUM_HI
    addi(7, 0, 1),
    sw(7, 6, 8),              # SRAM[2] = marker 1
    jal(0, 0),                # spin
]
with open("tb/soc_test.hex", "w") as f:
    for w in prog:
        f.write(f"{w:08x}\n")
print(f"wrote {len(prog)} words to tb/soc_test.hex")
for i, w in enumerate(prog):
    print(f"{i*4:3d}: {w:08x}")
