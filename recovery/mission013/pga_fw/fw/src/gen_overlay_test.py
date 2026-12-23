#!/usr/bin/env python3
"""Regenerate tb/overlay_test.hex (5bd): assemble overlay payload,
check its words still match the immediates in overlay_test_main.S,
assemble main, emit 16 KB $readmemh image."""
import subprocess, sys
def run(*a): subprocess.run(a, check=True)
run("riscv64-unknown-elf-gcc","-march=rv32imc","-mabi=ilp32","-nostdlib",
    "-nostartfiles","-Ttext=0x4c00","fw/overlay_payload.S","-o","/tmp/ovl.elf")
run("riscv64-unknown-elf-objcopy","-O","binary","/tmp/ovl.elf","/tmp/ovl.bin")
d=open("/tmp/ovl.bin","rb").read(); d+=b"\x01\x00"*2
words=[int.from_bytes(d[i:i+4],"little") for i in range(0,20,4)]
expect=[0x6291051d,0x00a2a223,0x0042a583,0x00158513,0x00018082]
assert words==expect, f"payload changed {words} -- update overlay_test_main.S"
run("riscv64-unknown-elf-gcc","-march=rv32imc","-mabi=ilp32","-nostdlib",
    "-nostartfiles","-Ttext=0","fw/overlay_test_main.S","-o","/tmp/ovm.elf")
run("riscv64-unknown-elf-objcopy","-O","binary","/tmp/ovm.elf","/tmp/ovm.bin")
m=open("/tmp/ovm.bin","rb").read()
m+=b"\x13\x00\x00\x00"*4096
with open("tb/overlay_test.hex","w") as f:
    for i in range(0,16384,4):
        w=int.from_bytes(m[i:i+4],"little")
        f.write(f"{w:08x}\n")
print(f"overlay_test.hex: main image, payload {len(d)} B")
