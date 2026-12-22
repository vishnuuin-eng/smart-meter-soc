# Offline10-B — SEC T-07 / DFT / POR implementation-ready specs

**Offline only, LOCAL. 0 live/ngspice/MC/builds/synthesis, no push, no
RTL/FW/production/state mutation, no signing.** Adoption/architecture/freeze
HOLD; F5 preferred research, candB fallback; fnoicor=1, 20 mV, REG C05 MC,
production-security FAIL retained. Labels [M] recorded · [E] estimate ·
[P] proposal (owner-to-freeze) · [S] scenario arithmetic · [U] unknown
(=null, checker abstains). Inputs: offline9 §3–4, offline8 §1–3, offline7
§1–3, plus file-verified interfaces in `rtl/soc_full.v`, `rtl/relay.v`,
`fw/sec_store.h`, `fw/dlms_model.h` (read-only inspection).
Deliverables: this spec · `spec_checker.py` (reference model + trace/vector
checker) → `results.json`, `vectors.json` · `test_spec_checker.py`
**26/26 pass** · `proposal.json` · `MANIFEST.sha256`.
**Nothing here is implemented.** The checker proves [P] contract logic;
RTL formal, FW negative tests and bench evidence remain the verification.

## 0. New implementation-level findings

1. **There is no free MMIO window [M].** `soc_full` decode is
   `bus_addr[10:8]` with all 8 windows occupied (0x000 metrology, 0x100 RTC,
   0x200 UART, 0x300 SPI, 0x400 LCD, 0x500 relay, 0x600 AES, 0x700 TRNG),
   and 0x4000_0800 therefore *aliases* metrology. Any SEC/DFT/POR register
   block needs a decode change (widen to [11:8] = 16 windows, breaking
   aliases — FW alias use is [U], must be grepped before freeze) or must
   squat in an existing window's unused words (per-window usage [U]).
   T-07 itself needs **no MMIO** if implemented FW-only (§1.5) — that is
   the recommended split, and it keeps this blocker off the T-07 path.
2. **Authz code must not live in the SPI overlay [P].** Overlay images are
   CRC-validated only [M, OVERLAY_RESULTS] — CRC ≠ authentication, the same
   retained production FAIL. The authorization gate, audit and key-change
   code are imem/ROM-resident or they are attacker-replaceable; only
   non-security payload (e.g. CPU-March in virgin state, §2.4) may overlay.
   Consequence: authz+audit+key-change compete for the 1,666 B imem
   reserve [M] with no overlay escape (§4).
3. **Brownout is a missing authz input [P].** Offline9's 1,600-combo policy
   would allow a relay/tariff mutation during WARN/BROWNOUT; offline8
   forbids relay actuation on holdup energy. Spec adds `brownout` denying
   mutations (reads unaffected): exhaustive space 3,200 combos, **0
   violations**, 217 allowed (checker). Existing `relay.v` has no brownout
   input [M] — FW gate now, RTL `relay_freeze` input at freeze (§3.4).
4. **Counter freshness should reuse sec_store, not add a counter [P].**
   Existing [M]: 32-bit suite-0 ICs, TX reserve-ahead (1,024), RX
   persist-before-reply, provisioning-seq-scoped restart, wrap refusal.
   A second persistent mutation counter would double NOR wear and create
   two freshness truths. `counter_fresh` := tag-valid ∧ IC > persisted
   last ∧ seq match ∧ not near 2³² (checker `counter_fresh_check`).
   Open: non-DLMS mutation channels (local port? factory fixture?) have no
   IC — channel inventory is [U] and gates whether this reuse is complete.
5. **Audit-ready must mean space reserved before execute [P].** Checking
   "log not full" then executing then appending races power-fail: mutation
   lands, audit record tears. Ordering contract §1.3 reserves the slot
   first; audit-full default = deny mutation (owner may pick
   overwrite-oldest, but then retention is a signed policy, not an accident).

## 1. SEC T-07 — deny-by-default dispatch authorization [P]

### 1.1 Scope and non-scope
In scope: role authorization at DLMS command dispatch, key-change SET
wiring plan, counter/audit enforcement, deny semantics. Out of scope
(separate gates): RoT pick SEC-T2 (T-07 is High under every RoT, offline8),
key hierarchy/wrapping (keys in NOR plaintext today [M, sec_store.h]),
licensed DLMS profile D-06 [U] which may override roles — role table is
data, not code structure, so a profile change is a table edit + retest.

### 1.2 Reference decision (normative for implementation)
`authz_decide(cmd, role, auth_ok, counter_fresh, lifecycle, audit_ready,
brownout) -> (allow, deny_mask)` in `spec_checker.py`. Command/role table
unchanged from offline9 (read_energy 1; read_log/set_time/tariff/relay 2;
cal/key-change/fw-update 3; factory/trim 4, factory closed in
LOCKED_FIELD; DECOMMISSIONED denies all; mutations need auth ∧ role ∧
fresh ∧ audit-ready ∧ ¬brownout; reads need auth ∧ role only).
Deny mask bits are **internal diagnostics only**; the wire response is one
generic refusal (reason must not be an oracle). Unknown command class
denies (fail-closed on future opcodes). Encodings [P]: cmd 4 b, role 3 b,
lifecycle 2 b — table-driven FW, no RTL needed for dispatch.

### 1.3 Mutation transaction FSM [P]
`RECEIVED → AUTHZ_OK → AUDIT_RESERVED → COUNTER_PERSISTED → EXECUTED →
AUDIT_COMMITTED → REPLIED`; any gate failure → `DENIED` with **no side
effect** (checker `check_mutation_trace`: execute-before-persist and
reply-before-audit traces are rejected; denied-after-execute rejected).
This mirrors the existing persist-before-reply pattern [M]. Relay
execution additionally passes the existing ARM magic window (0xA55A,
100 ms default [M, relay.v]) — authz is *before* ARM, never instead of it.
Session FSM [P]: `IDLE → AUTH_PENDING → AUTHENTICATED → IDLE` on
association release/timeout; failed-auth lockout threshold/duration [U]
(owner + licensed profile), state exists, parameters null.

### 1.4 Audit record [P format; medium/retention U]
32 B record (aligns with existing IC record geometry: 128/sector [M]):
`seq u32 · cmd u8 · role u8 · result u8 · lifecycle u8 · counter u32 ·
rtc_time u32 · flags u8 (incl. time_valid) · reserved · crc16 · commit`.
CRC is anti-tear only; tamper-evidence needs a MAC key whose custody is
[U] — do not claim a tamper-evident log. Sizing [S, offline9]: 1,024×32 B
= 32 KB, retention 102 d @10/day, 10.2 d @100/day; NOR capacity/event
rate [U]. Denied mutations are audited if a slot can be reserved, else
counted in RAM + flagged (flood-wear: unauthenticated denies must not
wear NOR — same rule as existing IC log [M]).

### 1.5 FW/RTL split and interfaces [P]
FW (imem-resident, §0.2): `authz_decide()` pure function + dispatch table;
`audit_reserve()/audit_commit()` over `pf_ops_t` (existing transport
vtable [M]); key-change SET handler calling existing `sec_provision()`
(currently gc'd out until a SET handler calls it [M]) with seq+1
ping-pong, old record erased only after new verifies, torn newest fails
closed [M pattern]; counter reset only via seq change. RTL (freeze-gated):
lifecycle register + test interlock (§2), `relay_freeze` (§3), secret
zeroize on POR/test entry. No new MMIO for FW part; RTL part hits §0.1.

### 1.6 Test vectors
`vectors.json:sec` 13 directed rows (each gate denied singly, brownout
mutation vs read, factory-in-field, decommissioned, unknown cmd) +
exhaustive 3,200-combo invariant proof + 4 mutation traces. FW testbench
acceptance [P]: all directed rows, replay-after-reboot, audit-full deny,
key-change torn-write fail-closed, counter near-wrap refusal. None run
against real FW here (no build authorised).

## 2. DFT — interlock, pins, SRAM test [P]

### 2.1 Interlock reference (normative)
`dft_outputs(lifecycle, secrets, auth_ok, zeroized, por_released, policy,
test_req, efuse_prog_req)`; policy P1 hard-lock / P2 auth+zeroize is
O8-SEC-1 [U] — checker abstains on any other value, spec carries both.
Invariants proven exhaustively (256 combos/policy, **0 violations**):
test ⇒ por_released ∧ ¬secrets ∧ (VIRGIN ∨ (P2 ∧ auth ∧ zeroized));
provisioned-but-unlocked window fenced by `secrets_present` (offline8);
eFuse program never concurrent with test, never LOCKED_FIELD/
DECOMMISSIONED; CPU/relay mutually exclusive with test; secret slots
write-only in every state (`secret_read_en` ≡ 0); scan/debug/MBIST/
analog-mux share one enable (no partial test mode). Async requirement
[P form]: POR assert kills all enables without clock — RTL formal +
gate-level check at implementation, not proven here.

### 2.2 Test-mode FSM [P]
`FIELD_RUN → TEST_REQ → ZEROIZE → TEST_ACTIVE → RESET_REQUIRED →
BOOT_VERIFY → FIELD_RUN|LOCKED_OUT`; POR from any test state →
`POR_HELD → BOOT_VERIFY`. **No TEST_ACTIVE→FIELD_RUN edge**
(scan-then-resume structurally impossible; checker rejects that trace).
Zeroize completion is a sensed condition (readback-zero or counter),
not a timer [P]; zeroize scope (which SRAM/regs) [U] until secret
inventory exists.

### 2.3 Pins / area / time (recorded numbers only)
Chains 1/4/8 → pins 4/10/18 [P model], shift 1.85/0.46/0.23 s/die [S],
scan area 51.9 kµm² [E] = 5.0% of logic 1.037 mm², 0.48% of die
10.89 mm² [S]; band 31–124 kµm² (3–12% logic) until synthesis [U].
Pad budget [U] (DFT-3): pin verdict ABSTAIN — an 8-chain pick may be
pin-infeasible regardless of area. Pin sharing/muxing with functional
pins is not specified: shared pins in LOCKED_FIELD are an attack surface
decision for O8-SEC-1, not a floorplan convenience. Coverage null (no
ATPG) — DFT-4 target/waiver still owner-signed.

### 2.4 SRAM test
MBIST existence is DFT-5 document [U]; fallback CPU-March via functional
port 0.82–3.28 s/die [S] vs MBIST 164 ms [S], destructive, therefore
virgin or P2-zeroized only, inherits §2.1 gate, never live-meter
diagnostic. March element sequence/retention-pause requirement DFT-7
[U]. CPU-March code size [U]; overlay residence acceptable only because
it runs pre-provisioning/zeroized (§0.2 exception) — if P2 field FA use
is wanted, it becomes security-relevant and the exception closes.

### 2.5 Provisioning order (unchanged contract)
trim/cal → final test → key provisioning → one-way DFT/provisioning
lock; lock-before-trim and keys-before-final-test forbidden; FA path
must not reopen fleet keys (offline6/7). Analog mux observable list +
leakage limit DFT-6 [U]; mux enable is in §2.1, observables are not
invented here.

## 3. POR / brownout / RTC / relay sequencing [P]

### 3.1 FSM (normative states; thresholds all [U])
`OFF → WAIT_BIAS → BOOT_VERIFY → FIELD_RUN ⇄ WARN_SAVE → WARN_SAVED →
BROWNOUT → BACKUP → BACKUP_EXHAUSTED`, restore via `WAIT_BIAS →
BOOT_VERIFY` (boot-verify before any relay intent executes; latched
intent from save record executed only in FIELD_RUN). Checker
`check_por_trace` rejects: relay pulse outside FIELD_RUN, save outside
WARN_SAVE, >1 save per WARN entry (save-once latch until
recharge-complete; recharge signal/threshold [U], recharge time
0.7–50 ms [S offline8]), BROWNOUT→FIELD_RUN shortcut. Per-state outputs
in `POR_OUTPUTS`: cpu_run/relay_coil_en only FIELD_RUN, test_en never,
time_valid forced 0 after BACKUP_EXHAUSTED until authenticated re-set.
RTC switchover must not assert POR (offline5); backup class/duration
O8-POR-2 [U] (supercap ≤17.4 d vs battery 83 d+ [S offline8]).

### 3.2 Save record
Reuse persisted meter-state block 72 B [M, dlms_model.h] + relay intent +
seq + CRC + commit-last, atomic A/B; `save_record_pick`: newest
committed CRC-ok wins, torn newest falls back, none valid → fail closed
(defaults policy [U]). Medium/bandwidth O8-POR-1 [U] — write time spans
0.032–25.6 ms [S offline8], upstream of warn separation and holdup.
CRC ≠ authentication: a forged save record is T-08 residual until RoT/
MAC decision; stated, not solved.

### 3.3 Window / holdup arithmetic (inequality, not thresholds)
`por_window()` abstains on any [U] input (POR-1/2/5 values owner);
illustrations only: slack +0.15 V roomy / −0.05 V tight [S]. Holdup
833 µF effective [M anchor] → 1,190/1,666 µF nominal at 0.7/0.5
derating [S]; derating POR-4 [U]. Divider Iq vs tap-leakage error
(60 mV @1 µA/100 nA [S offline7]) — leakage bound [U], err term fiction
until bounded.

### 3.4 Relay interface delta [P]
Existing relay.v [M]: latching, ARM magic, zc-sync, cooldown, fb fault,
async-reset exception. Delta at freeze: `relay_freeze` input (from
brownout_warn) gating coil outputs and rejecting CMD (pend reject),
state/intent latched for restore; safe-state on power loss is relay-type
dependent — latching relay holds last state [M design intent], owner
confirm O8-POR-3 (hold-last vs disconnect fails opposite ways).

## 4. Budget ledger (recorded numbers only; abstain, never fit-claim)

| Item | Number | Label |
|---|---|---|
| Die 3.3×3.3 = 10.89 mm²; logic 1.037; SRAM 3.109 (28.5% die) | [M]/[S] |
| Die remainder 6.744 mm² | [S] — AFE keepout/pads/routing/[U] live here; **die slack null, this is not slack** |
| Scan 51.9 kµm² (band 31–124) = 5.0% logic, 0.48% die | [E]/[S] |
| Interlock FSM / MBIST controller / POR analog area | [U] — no synthesis; area verdict ABSTAIN |
| DFT pins 4/10/18 vs pad budget | [P]/[U] — pin verdict ABSTAIN (DFT-3) |
| FW 14,718 B, imem 16,384 B, reserve 1,666 B (10.2%) | [M]/[S] |
| authz+audit+key-change+CPU-March code | each [U] — no build; FW verdict ABSTAIN until measured, sum ≤1,666 B or imem/ROM decision (overlay barred §0.2) |
| Audit log 32 KB scenario; NOR capacity | [S]/[U] |

Checker `budget_ledger` enforces the abstention: any null addition →
ABSTAIN; measured sums are compared to reserve but area sums never
become a fit claim while die slack is null.

## 5. Owner decisions / proposals (none approved, 0 spent)
Unchanged sheets offline9 §4 (DFT-1..7, POR-1..7, O8-SEC-1..5,
O8-POR-1..3) plus new exact inputs: **O10-SEC-1** mutation-channel
inventory (is DLMS the only mutation path? §0.4) · **O10-SEC-2**
audit-full policy + MAC custody or signed CRC-only acceptance ·
**O10-SEC-3** lockout parameters · **O10-MMIO-1** decode widen vs squat
(§0.1, grep alias use first) · **O10-POR-1** save-record defaults when
none valid. Proposals in `proposal.json` (all offline, 0 live):
O10-AUTHZ-FW-SPEC→host-test, O10-INTERLOCK-FORMAL-PREP, O10-POR-TRACE-TB,
each gated on the owner inputs above; implementation itself needs
separate approval + freeze disposition. Gates unchanged: adoption/
architecture/freeze HOLD, B-v2 Phase B not authorised, policy A interim,
foundry unsent, KLayout, RD-012, 3-hourly paused, push staged local.
