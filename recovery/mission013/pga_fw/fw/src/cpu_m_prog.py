#!/usr/bin/env python3
"""Assembler for tb_cpu_m: M-extension battery for cpu_rv32im.
Each case: li a,b; op; sw result to SRAM @0x4000+4*i; ends in ebreak.
Also emits tb/cpu_m_expected.vh (expected words, Verilog assign list)
and tb/cpu_m.hex ($readmemh image). Run from repo root."""
import struct

def lui(rd, imm20):   return ((imm20 & 0xFFFFF) << 12) | (rd << 7) | 0x37
def addi(rd, rs1, imm): return ((imm & 0xFFF) << 20) | (rs1 << 15) | (0 << 12) | (rd << 7) | 0x13
def sw(rs2, rs1, imm):  return (((imm >> 5) & 0x7F) << 25) | (rs2 << 20) | (rs1 << 15) | (2 << 12) | ((imm & 0x1F) << 7) | 0x23
def op(rd, rs1, rs2, funct3): return (1 << 25) | (rs2 << 20) | (rs1 << 15) | (funct3 << 12) | (rd << 7) | 0x33

def li(prog, rd, val):
    val &= 0xFFFFFFFF
    sval = val - 0x100000000 if val & 0x80000000 else val
    if -2048 <= sval < 2048:
        prog.append(addi(rd, 0, sval))
    else:
        hi = ((val + 0x800) >> 12) & 0xFFFFF
        lo = val & 0xFFF
        if lo >= 0x800: lo -= 0x1000
        prog.append(lui(rd, hi))
        if lo != 0: prog.append(addi(rd, rd, lo))

def s32(v):
    v &= 0xFFFFFFFF
    return v - 0x100000000 if v & 0x80000000 else v
def u32(v): return v & 0xFFFFFFFF
def tdiv(a, b):  # truncating division (RISC-V)
    q = abs(a) // abs(b)
    return -q if (a < 0) != (b < 0) else q

MUL, MULH, MULHSU, MULHU, DIV, DIVU, REM, REMU = range(8)
cases = [
    (MUL,    12345,      6789),
    (MUL,    -12345,     6789),
    (MUL,    0x12345678, 0x0F0F0F0F),
    (MULH,   0x7FFFFFFF, 2),
    (MULH,   -5,         7),
    (MULH,   -1,         -1),
    (MULHSU, -5,         7),
    (MULHSU, 5,          0xFFFFFFFF),
    (MULHU,  0xFFFFFFFF, 0xFFFFFFFF),
    (MULHU,  0x80000000, 2),
    (DIV,    -100,       7),
    (DIV,    100,        -7),
    (DIVU,   0xFFFFFFF0, 16),
    (REM,    -100,       7),
    (REM,    100,        -7),
    (REMU,   100,        7),
    (DIV,    55,         0),
    (DIVU,   55,         0),
    (REM,    55,         0),
    (REMU,   55,         0),
    (DIV,    0x80000000, 0xFFFFFFFF),   # INT_MIN / -1 overflow
    (REM,    0x80000000, 0xFFFFFFFF),
    (MUL,    0xFFFFFFFF, 0xFFFFFFFF),
    (DIVU,   0xFFFFFFFF, 1),
]
def expected(op, a, b):
    a_u, b_u = u32(a), u32(b)
    a_s, b_s = s32(a), s32(b)
    if op == MUL:    return u32(a_s * b_s)
    if op == MULH:   return u32((a_s * b_s) >> 32)
    if op == MULHSU: return u32((a_s * b_u) >> 32)
    if op == MULHU:  return u32((a_u * b_u) >> 32)
    if op == DIV:    return u32(-1) if b_s == 0 else u32(tdiv(a_s, b_s))
    if op == DIVU:   return u32(0xFFFFFFFF) if b_u == 0 else a_u // b_u
    if op == REM:    return u32(0) if b_s == 0 else u32(a_s - tdiv(a_s, b_s) * b_s)
    if op == REMU:   return u32(0) if b_u == 0 else a_u % b_u

prog = [lui(31, 4)]  # x31 = 0x4000 SRAM base (5an)
exp = []
for i, (op_, a, b) in enumerate(cases):
    li(prog, 10, a); li(prog, 11, b)
    prog.append(op(12, 10, 11, op_))
    prog.append(sw(12, 31, 4 * i))
    exp.append(expected(op_, a, b))
prog.append(0x00100073)  # ebreak -> halted

with open("tb/cpu_m.hex", "w") as f:
    for w in prog: f.write(f"{w:08x}\n")
with open("tb/cpu_m_expected.vh", "w") as f:
    for i, e in enumerate(exp):
        f.write(f"exp[{i}] = 32'h{e:08x};\n")
print(f"wrote {len(prog)} instr words, {len(exp)} cases")
for (op_, a, b), e in zip(cases, exp):
    print(f"op={op_} a={a:#x} b={b:#x} -> {e:08x}")
