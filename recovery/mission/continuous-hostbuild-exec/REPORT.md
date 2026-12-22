# Host-build cap1 — authz + audit + key-change footprint (EXECUTED, 1/1)

Heads: smart `e4aff76`, AEIC `8e9d531`. Auth: `continuous-offline16-auth/AUTH_HOSTBUILD.md`.
Spec: `continuous-offline10-sec-dft-por/spec_checker.py` + REPORT §1.2–1.5.
No production `fw/` edits, no push, no zip (parent packages). Freeze/A0 NOT licensed.

## Scope assumption — NOT an owner pick ⚠️
Owner approved **host-build cap1 only**. 6A/6B/6C were **not explicitly
approved**; this build measures the recommended defaults as an assumption:
6A DLMS channels declared explicitly in the command table (placeholder
channel values, sizing only), 6B FW-only / no MMIO, 6C HW commit sequencer
(audit commit = transport-callback trigger; sequencer RTL not in FW bytes).
If the owner picks differently, this number measures the wrong scope and a
second build needs re-approval.

## What was built (exactly ONE invocation)
`build_once.sh` run once: 3 separate objects `authz.c` / `audit.c` /
`keychange.c` (+ `sec_t07.h`), faithful translation of `COMMANDS` (10),
`DENY` mask, `authz_decide`, `MUTATION_ORDER` trace check, audit
reserve/commit over a 32 B record with ring index + CRC16 anti-tear, and
`counter_fresh_check` + seq+1 ping-pong key-change. Production flags
(clang 23.1.8, `--target=riscv32 -march=rv32imc_zicsr -mabi=ilp32 -Oz
-fno-jump-tables -ffunction-sections -fdata-sections -ffreestanding
-nostdlib`) with `-fstack-usage`; per-object `-c` **without `-flto`**
(LTO merges objects — per-object sizes would be meaningless), then one
link `--gc-sections` + `--undefined` roots + `hostbuild.map`.
Result: **PASS**, all compiles/link rc=0 (only `-nostartfiles` unused warnings).

## Numbers [M, this build]
| object | .text | .rodata | .data | .bss | imem (.text+.rodata+.data) |
|---|---|---|---|---|---|
| authz.o | 294 | 40 (cmd table) | 0 | 0 | **334** |
| audit.o | 376 | 0 | 0 | 56 | **376** |
| keychange.o | 128 | 0 | 0 | 0 | **128** |
| **sum** | **798** | **40** | **0** | **56** | **838** |

Linked ELF (gc-sections, all roots retained): .text 792 + .rodata 40 =
**832 B imem**, .bss 56 (6 B under per-object sum; headline uses 838).

**Headroom line: 838 B vs 1,666 B reserve → FITS, 828 B headroom left**
(linked: 834 B). FW 14,718 + 838 = 15,556 / 16,384 imem; reserve falls to
828 B = **5.1% of imem, below the CP002-06 ≥1,639 B reserve target** — fits,
but consumes half the reserve; overlay escape remains barred, no imem
growth needed for this scope alone. RAM cost: 56 B .bss (audit state +
pending 32 B record). Stack (-fstack-usage): max frame **32 B**
(`audit_reserve`), `audit_commit` 16 B, all others 0 B; commit callback
frame excluded [U].

Per-function .text: authz_decide 126, mutation_trace_ok 106,
channel_allowed 34, is_mutating 28; audit_commit 146, audit_reserve 134,
audit_ready 34, audit_init 26, note_denied 16, denied_count 10, head_slot
10; counter_fresh_check 36, keychange_begin 38, keychange_commit 36,
keychange_init 18.

## Exclusions — real integration cost is higher [U]
Not in these bytes: `sec_provision()`/crypto (existing, currently gc'd
out — key-change SET handler pulls it in), DLMS dispatch/SET glue, session
FSM + lockout, pf_ops/NOR driver + audit medium policy, lifecycle/interlock
RTL, HW commit sequencer RTL (6C), production `-flto` shrink (unmeasured,
likely small gain), integration alignment. Audit CRC16 is anti-tear only,
not tamper-evident (MAC custody [U]).

## Ledger / verify
Cap 1, spent 1, remaining 0 (`ledger.json`); no second build without
re-approval. `verify.py` re-parses `build.log` and checks all arithmetic
(no rebuild): PASS. Artifacts: sources, `build_once.sh`, `build.log`,
`hostbuild.map`, `hostbuild.elf`, `*.o`, `*.su`, `results.json`.
