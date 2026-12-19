#!/usr/bin/env python3
"""Build tb/cpu_c.hex + tb/cpu_c_expected.vh for tb_cpu_c (cpu_rv32imc,
milestone 5f) by assembling fw/cpu_c_prog.S with the real RISC-V GAS
assembler (-march=rv32imc). Run from repo root. Requires
riscv64-unknown-elf-gcc + objcopy on PATH."""
import subprocess, struct, os

EXP = [
    0xFFFFFFFE,  # 0  c.li -5; c.addi 3
    14,          # 1  c.mv/c.add 7+7
    200,         # 2  (100<<2)>>1
    0xFFFFFFE0,  # 3  -256 >>a 3 = -32
    24,          # 4  60 & 24
    30,          # 5  50-20
    38,          # 6  50^20
    54,          # 7  50|20
    16,          # 8  50&20
    30,          # 9  Q0 c.sub 50-20
    0x5000,      # 10 c.lui 5
    77,          # 11 swsp/lwsp round-trip
    0x1820,      # 12 c.addi4spn sp(0x1800)+32
    99,          # 13 c.sw/c.lw 8(a3)
    55,          # 14 sum 1..10 via c.bnez loop
    1,           # 15 c.beqz taken
    3,           # 16 c.j taken
    42,          # 17 c.jal call, 21 doubled
    22,          # 18 c.jalr call, 11<<1
    0x124,       # 19 spanning 32-bit li at pc[1]=1, +1
    42,          # 20 mul 6*7
]

import shutil
if shutil.which("riscv64-unknown-elf-gcc"):
    cc = ["riscv64-unknown-elf-gcc"]; oc = "riscv64-unknown-elf-objcopy"
    od = "riscv64-unknown-elf-objdump"
else:  # 5an: clang/lld fallback (gcc wiped by VM restart)
    cc = ["clang", "--target=riscv32", "-fuse-ld=lld"]
    oc = shutil.which("llvm-objcopy-23") or "llvm-objcopy"
    od = shutil.which("llvm-objdump-23") or "llvm-objdump"
subprocess.run(cc + ["-march=rv32imc", "-mabi=ilp32",
                "-nostdlib", "-Wl,-Ttext=0", "-Wl,--image-base=0", "-o", "/tmp/cpu_c.elf",
                "fw/cpu_c_prog.S"], check=True)
subprocess.run([oc, "-O", "binary",
                "/tmp/cpu_c.elf", "/tmp/cpu_c.bin"], check=True)
data = open("/tmp/cpu_c.bin", "rb").read()
data += b"\x00" * (-len(data) % 4)
words = struct.unpack("<%dI" % (len(data) // 4), data)

with open("tb/cpu_c.hex", "w") as f:
    for w in words:
        f.write(f"{w:08x}\n")
with open("tb/cpu_c_expected.vh", "w") as f:
    for i, e in enumerate(EXP):
        f.write(f"exp[{i}] = 32'h{e:08x};\n")
print(f"wrote {len(words)} instr words, {len(EXP)} cases")
print(subprocess.run([od, "-d", "/tmp/cpu_c.elf"],
                     capture_output=True, text=True, check=True).stdout)
