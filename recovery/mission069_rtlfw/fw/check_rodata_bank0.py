#!/usr/bin/env python3
"""Mission072 .rodata bank0 audit for 5+3 overlay resident.

Call-graph guard covers code only. Constants read during an
overlay load must also not live in bank1 (>=0x1000, assist-owned
during load; resident cold region is 0x1000..0x13FF). This audit
fails if any .rodata*/.srodata* section or R-type symbol intersects
[bank1, resident_end). resident.ld (Mission073) places .rodata
in its own section between .text.hot and .text with
ASSERT(__rodata_end <= 0x1000) -- before that, .rodata merged
into .text hid bank1 constants from this audit entirely.
.rodata.hot is placed in .text.hot, so tagged constants pass
by address. This audit is the second line of defence (e.g. a
linker-script regression); the ASSERT is the first.
Limits: address audit only -- it cannot prove a constant is/isn't
read during a load; anything in bank1 is treated as unsafe.
Usage: check_rodata_bank0.py <elf> [--bank1 0x1000] [--end 0x1400]
"""
import argparse, re, subprocess, sys
OBJDUMP = "/usr/lib/llvm-23/bin/llvm-objdump"
NM = "/usr/lib/llvm-23/bin/llvm-nm"

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"CHECKER ERROR: {' '.join(cmd)} rc={r.returncode}\n{r.stderr}")
        sys.exit(2)
    return r.stdout

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("elf")
    ap.add_argument("--bank1", type=lambda s: int(s, 0), default=0x1000)
    ap.add_argument("--end", type=lambda s: int(s, 0), default=0x1400)
    a = ap.parse_args()
    bad, seen = [], []
    for line in run([OBJDUMP, "-h", a.elf]).splitlines():
        m = re.match(r"\s*\d+\s+(\S+)\s+([0-9a-f]+)\s+([0-9a-f]+)\s+\S+", line)
        if not m or not (m.group(1).startswith(".rodata") or m.group(1).startswith(".srodata")):
            continue
        name, size, vma = m.group(1), int(m.group(2), 16), int(m.group(3), 16)
        seen.append(f"{name}@{vma:#x}+{size:#x}")
        if size and vma < a.end and vma + size > a.bank1:
            bad.append(f"section {name} {vma:#x}..{vma+size:#x} intersects bank1 [{a.bank1:#x},{a.end:#x})")
    for line in run([NM, "-S", "--defined-only", a.elf]).splitlines():
        p = line.split()
        if len(p) == 4:
            addr, size, typ, name = int(p[0], 16), int(p[1], 16), p[2], p[3]
        elif len(p) == 3:
            addr, typ, name, size = int(p[0], 16), p[1], p[2], 0
        else:
            continue
        if typ in "Rr" and a.bank1 <= addr < a.end:
            bad.append(f"rodata symbol {name} at {addr:#x} in bank1")
    print(f"rodata sections: {seen or 'none'}")
    for b in bad:
        print("FAIL:", b)
    if bad:
        print("RODATA BANK0 CHECK FAIL")
        return 1
    print("RODATA BANK0 CHECK PASS (no .rodata in bank1 resident region)")
    return 0

if __name__ == "__main__":
    sys.exit(main())
