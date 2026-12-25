#!/usr/bin/env python3
"""Call-graph bank0 guard for the 5+3 overlay resident (Mission071).

Owner gap2: resident.ld ASSERTs + check_bank0.py only cover code
TAGGED HOT and a fixed name list. An ISR callee someone forgets to
tag falls into cold .text, can land >=0x1000, __hot_end does not
move, and it still links -- then faults mid-overlay-load when the
assist owns bank1 (soc_full8 fetch gate).

This checker works on the LINKED ELF, not on tags or name lists:
  * roots: trap_entry (ISR path) and overlay2_call (poll loop);
  * edges: every direct control transfer in llvm-objdump output
    (jal/j/branches, auipc/lui+jalr resolved to a constant target),
    followed transitively through containing function symbols;
  * FAIL if any reachable instruction address or direct target is
    >= 0x1000 (bank1), regardless of HOT tagging;
  * FAIL on any indirect jump/call (jalr/jr through a register
    whose value is not a resolved constant) reachable from the
    roots, UNLESS the site is listed in the allowlist JSON with a
    justification. Returns (ret / jr ra / jalr zero,0(ra)) are not
    indirect calls.
The one intended indirect site is overlay2_call's tail jump to the
verified overlay entry: it executes only AFTER the load completes
and the entry range is checked in C (0x1400..0x1FFF); it is listed
in bank0_indirect_allow.json. Any new indirect site on the ISR or
poll path must be added there explicitly with its target set, or
the build fails -- static analysis cannot follow it, so silence is
treated as unsafe, not as safe.

Limits (honest): code only -- .rodata constants are audited
separately by check_rodata_bank0.py (Mission072); self-modifying/overlay-resident
code is out of scope; a reachable function that is only entered
via a listed indirect site is not traversed (its target set is the
allowlist justification's responsibility).

Usage: check_callgraph_bank0.py <elf> [--allow bank0_indirect_allow.json]
       [--root SYM ...] [--bank1 0x1000]
Exit 0 = PASS, 1 = FAIL, 2 = checker error (missing root/tool).
"""
import argparse, bisect, json, re, subprocess, sys

NM = "/usr/lib/llvm-23/bin/llvm-nm"
OBJDUMP = "/usr/lib/llvm-23/bin/llvm-objdump"
BRANCHES = {"beq", "bne", "blt", "bge", "bltu", "bgeu",
            "beqz", "bnez", "bltz", "bgez", "blez", "bgtz",
            "bgt", "ble", "bgtu", "bleu"}
# jalr/jr through these with rd=zero is a return, not a call.
RET_REGS = {"ra", "x1"}


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"CHECKER ERROR: {' '.join(cmd)} rc={r.returncode}\n{r.stderr}")
        sys.exit(2)
    return r.stdout


def parse_symbols(elf):
    """addr -> (name, size) for defined text symbols; name -> addr."""
    funcs, by_name = [], {}
    for line in run([NM, "-S", "--defined-only", elf]).splitlines():
        p = line.split()
        if len(p) == 4:
            addr, size, typ, name = p
        elif len(p) == 3:
            addr, typ, name, size = p[0], p[1], p[2], "0"
        else:
            continue
        try:
            addr, size = int(addr, 16), int(size, 16)
        except ValueError:
            continue
        by_name.setdefault(name, addr)
        if typ in "Tt" and not name.startswith("__hot_"):
            funcs.append((addr, size, name))
    funcs.sort()
    return funcs, by_name


def parse_insns(elf):
    """[(addr, mnemonic, operands)] from llvm-objdump -d."""
    insns = []
    pat = re.compile(r"^\s*([0-9a-f]+):\s+(?:[0-9a-f]{4,8}\s+)+"
                     r"([a-z][a-z0-9.]*)\s*(.*?)\s*$")
    for line in run([OBJDUMP, "-d", elf]).splitlines():
        m = pat.match(line)
        if m:
            insns.append((int(m.group(1), 16), m.group(2),
                          m.group(3).strip()))
    if not insns:
        print("CHECKER ERROR: no instructions parsed from objdump")
        sys.exit(2)
    return insns


def containing(funcs, starts, addr):
    """Function symbol containing addr (size-aware, else nearest below)."""
    i = bisect.bisect_right(starts, addr) - 1
    if i < 0:
        return None
    a, size, name = funcs[i]
    if size and addr >= a + size:
        # Past sized symbol: may be an unsized asm label's body; only
        # attribute if no other symbol starts between.
        return (a, size, name)
    return (a, size, name)


def const_reg_value(insns_by_addr, addr, reg):
    """Resolve reg at jalr site addr via preceding auipc/lui(+addi).

    Scans backwards within a small window in the same straight-line
    run; returns int or None. Deliberately conservative: any other
    write to reg, or a control transfer in between, gives None
    (=> indirect, must be allowlisted)."""
    addrs = sorted(insns_by_addr)
    i = bisect.bisect_left(addrs, addr)
    addi_imm = 0
    for j in range(i - 1, max(-1, i - 8), -1):
        a, mn, ops = insns_by_addr[addrs[j]]
        parts = [s.strip() for s in ops.split(",")]
        if mn in BRANCHES or mn in ("jal", "jalr", "j", "jr", "ret"):
            return None
        if not parts or parts[0] != reg:
            continue
        if mn == "auipc" and len(parts) == 2:
            return a + (int(parts[1], 0) << 12) + addi_imm
        if mn == "lui" and len(parts) == 2:
            v = (int(parts[1], 0) << 12) & 0xFFFFFFFF
            return (v + addi_imm) & 0xFFFFFFFF
        if mn == "addi" and len(parts) == 3 and parts[1] == reg:
            addi_imm += int(parts[2], 0)
            continue
        if mn == "mv" and len(parts) == 2:
            return None  # copied from unknown source
        return None  # any other write to reg
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("elf")
    ap.add_argument("--allow", default=None,
                    help="JSON list of {caller, reason} indirect sites")
    ap.add_argument("--root", action="append",
                    default=["trap_entry", "overlay2_call"])
    ap.add_argument("--bank1", type=lambda s: int(s, 0), default=0x1000)
    args = ap.parse_args()

    allow = {}
    if args.allow:
        with open(args.allow) as f:
            for e in json.load(f):
                allow[e["caller"]] = e.get("reason", "")

    funcs, by_name = parse_symbols(args.elf)
    starts = [f[0] for f in funcs]
    insns = parse_insns(args.elf)
    insns_by_addr = {a: (a, m, o) for a, m, o in insns}

    for r in args.root:
        if r not in by_name:
            print(f"CHECKER ERROR: root symbol {r} missing in {args.elf}")
            sys.exit(2)

    # Build edges per instruction.
    direct = {}    # addr -> [target addr]
    indirect = []  # (addr, caller_name, text)
    for addr, mn, ops in insns:
        caller = containing(funcs, starts, addr)
        cname = caller[2] if caller else f"<{addr:#x}>"
        target = None
        m = re.search(r"\b0x([0-9a-f]+)\s*<", ops)
        if mn in BRANCHES or mn in ("jal", "j", "call", "tail"):
            if m:
                target = int(m.group(1), 16)
            elif mn in ("jal", "j"):
                indirect.append((addr, cname, f"{mn} {ops}"))
        elif mn in ("jalr", "jr"):
            # forms: jalr rd, imm(rs) | jalr imm(rs) | jr rs | ret
            mm = re.match(r"(?:(\w+),\s*)?(-?0x[0-9a-f]+|-?\d+)?\(?(\w+)\)?$",
                          ops)
            rd, imm, rs = (mm.group(1), mm.group(2), mm.group(3)) \
                if mm else (None, None, None)
            if mn == "jr":
                rd, imm, rs = "zero", "0", ops.strip()
            if rs in RET_REGS and rd == "zero" \
                    and int(imm or "0", 0) == 0:
                pass  # return
            else:
                base = const_reg_value(insns_by_addr, addr, rs) \
                    if rs else None
                if base is not None:
                    target = (base + int(imm or "0", 0)) & 0xFFFFFFFF
                else:
                    indirect.append((addr, cname, f"{mn} {ops}"))
        if target is not None:
            direct.setdefault(addr, []).append(target)

    # BFS over instructions from roots, following fallthrough within
    # a function plus direct targets. Function granularity for
    # fallthrough: once a function is reached, all its instructions
    # are reachable (conservative; branches inside it included).
    reached_funcs, queue = {}, []
    for r in args.root:
        queue.append((by_name[r], r, "root"))
    bad, indirect_hits, allowed_hits = [], [], []
    visited_addr = set()
    while queue:
        addr, via, how = queue.pop()
        if addr in visited_addr:
            continue
        visited_addr.add(addr)
        fn = containing(funcs, starts, addr)
        fname = fn[2] if fn else f"<{addr:#x}>"
        if addr >= args.bank1:
            bad.append(f"reachable {fname} at {addr:#x} >= "
                       f"{args.bank1:#x} (via {via} {how})")
            continue
        if fname in reached_funcs:
            continue
        reached_funcs[fname] = fn[0] if fn else addr
        # All instructions of this function.
        fstart = fn[0] if fn else addr
        fend = fstart + fn[1] if fn and fn[1] else None
        for a, mn, ops in insns:
            if a < fstart:
                continue
            if fend is not None and a >= fend:
                break
            if fend is None and a > fstart:
                nxt = containing(funcs, starts, a)
                if nxt and nxt[2] != fname:
                    break
            if a >= args.bank1:
                bad.append(f"reachable instruction {a:#x} in {fname} "
                           f">= {args.bank1:#x} (via {via} {how})")
            for t in direct.get(a, []):
                if t >= args.bank1:
                    tf = containing(funcs, starts, t)
                    bad.append(
                        f"{fname} {a:#x} -> "
                        f"{tf[2] if tf else '?'} {t:#x} >= "
                        f"{args.bank1:#x} (untagged/cold callee on "
                        f"load-time path)")
                else:
                    queue.append((t, fname, f"{a:#x}"))
        body = [(a, m, o) for a, m, o in insns if a >= fstart
                and containing(funcs, starts, a)[2] == fname]
        if body and body[-1][1] not in ("ret", "j", "jr", "mret", "tail",
                                        "unimp"):
            nxt = [a for a, _, _ in insns if a > body[-1][0]]
            if nxt:
                queue.append((nxt[0], fname, "fall-through"))
        for a, cname, text in indirect:
            if cname == fname:
                sites = [x for x in indirect if x[1] == cname]
                if cname in allow and len(sites) == 1 \
                        and text.startswith("jr "):
                    allowed_hits.append(f"{cname} {a:#x}: {text} "
                                        f"[allowlisted: {allow[cname]}]")
                else:
                    indirect_hits.append(
                        f"{cname} {a:#x}: {text} indirect call/jump "
                        f"on load-time path, targets not listed")

    print(f"roots={','.join(args.root)} bank1={args.bank1:#x} "
          f"reached={sorted(reached_funcs)}")
    for h in sorted(set(allowed_hits)):
        print("ALLOWED INDIRECT:", h)
    for b in sorted(set(bad)):
        print("FAIL:", b)
    for h in sorted(set(indirect_hits)):
        print("FAIL:", h)
    if bad or indirect_hits:
        print("CALLGRAPH BANK0 CHECK FAIL")
        return 1
    print("CALLGRAPH BANK0 CHECK PASS "
          f"({len(reached_funcs)} functions reachable, all < "
          f"{args.bank1:#x}, indirect sites allowlisted="
          f"{len(set(allowed_hits))})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
