#!/usr/bin/env python3
"""Assert load-time execution set is in bank0 (<0x1000).
Usage: check_bank0.py <elf> [--require-main-cold]
Uses llvm-nm; fails (exit 1) on any violation."""
import subprocess, sys
elf = sys.argv[1]
require_cold = "--require-main-cold" in sys.argv
out = subprocess.run(["/usr/lib/llvm-23/bin/llvm-nm", elf],
                     capture_output=True, text=True, check=True).stdout
sym = {}
for line in out.splitlines():
    parts = line.split()
    if len(parts) == 3:
        try: sym[parts[2]] = int(parts[0], 16)
        except ValueError: pass
hot = ["_start", "trap_entry", "fault_spin", "overlay2_call",
       "overlay2_loaded", "metrology_window_isr", "__hot_start", "__hot_end"]
bad = []
for name in hot:
    if name not in sym:
        bad.append(f"{name} MISSING")
    elif name == "__hot_end":
        if sym[name] > 0x1000: bad.append(f"__hot_end={sym[name]:#x} > 0x1000")
    elif sym[name] >= 0x1000:
        bad.append(f"{name}={sym[name]:#x} >= 0x1000")
for name in ("memcpy", "memset"):
    if name in sym and sym[name] >= 0x1000:
        bad.append(f"{name}={sym[name]:#x} >= 0x1000")
print(" ".join(f"{n}={sym.get(n, -1):#x}" if n in sym else f"{n}=MISSING"
               for n in hot + ["main"]))
if require_cold:
    if sym.get("main", 0) < 0x1000:
        bad.append(f"main={sym.get('main',0):#x} not cold (>=0x1000) - filler test invalid")
if bad:
    print("BANK0 CHECK FAIL:", "; ".join(bad)); sys.exit(1)
print(f"BANK0 CHECK PASS hot_end={sym['__hot_end']:#x} main={sym.get('main',0):#x}")
