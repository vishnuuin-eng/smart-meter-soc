#!/usr/bin/env python3
"""Extract per-function stack frame sizes + direct call edges from a
linked RISC-V ELF disassembly (llvm-objdump). Frame = largest
negative sp adjustment in the function prologue region (first 12
instructions); functions with dynamic alloca would show sp reg math
and are flagged. Usage: stack_frames.py elf [elf...]"""
import re, subprocess, sys, json
OBJDUMP = "/usr/lib/llvm-23/bin/llvm-objdump"
def analyse(path):
    out = subprocess.run([OBJDUMP, "-d", path], capture_output=True,
                         text=True).stdout
    funcs, cur = {}, None
    for line in out.splitlines():
        m = re.match(r"^[0-9a-f]+ <(.+)>:", line)
        if m:
            cur = m.group(1)
            funcs[cur] = {"frame": 0, "calls": [], "n": 0, "dyn": False}
            continue
        if cur is None:
            continue
        m = re.search(r"\t(\S+)\t(.*)", line)
        if not m:
            continue
        op, args = m.group(1), m.group(2)
        f = funcs[cur]
        f["n"] += 1
        if f["n"] <= 14:
            mm = re.match(r"sp, sp, (-?(?:0x[0-9a-f]+|\d+))", args)
            if op in ("addi", "c.addi16sp", "c.addi") and mm:
                f["frame"] = max(f["frame"], -int(mm.group(1), 0))
            if op in ("sub", "c.sub") and args.startswith("sp"):
                f["dyn"] = True
        if op in ("jal", "c.jal", "call", "tail"):
            mm = re.search(r"<([^>+]+)", args)
            if mm and mm.group(1) != cur:
                f["calls"].append(mm.group(1))
                # outlined prologue (frame alloc + reg saves)
                if f["n"] <= 3 and mm.group(1).startswith("OUTLINED"):
                    f.setdefault("prologue", []).append(mm.group(1))
        if op in ("jalr", "c.jalr") and "ra" in args:
            f["calls"].append("<indirect>")
    return funcs
if __name__ == "__main__":
    for path in sys.argv[1:]:
        funcs = analyse(path)
        print(f"== {path}")
        for name, f in sorted(funcs.items(), key=lambda kv: -kv[1]["frame"]):
            if f["frame"] or f["dyn"]:
                print(f"{f['frame']:5d}  {name}"
                      f"{'  DYNAMIC?' if f['dyn'] else ''}"
                      f"  -> {sorted(set(f['calls']))}")

def longest(funcs, roots):
    memo = {}
    def go(n, seen):
        if n in memo: return memo[n]
        if n not in funcs or n in seen: return (0, [n])
        best = (0, [])
        for c in set(funcs[n]["calls"]):
            if c == "<indirect>": continue
            v, p = go(c, seen | {n})
            if v > best[0]: best = (v, p)
        pro = sum(funcs.get(x, {}).get("frame", 0)
                  for x in funcs[n].get("prologue", []))
        memo[n] = (funcs[n]["frame"] + pro + best[0], [n] + best[1])
        return memo[n]
    return {r: go(r, set()) for r in roots if r in funcs}
