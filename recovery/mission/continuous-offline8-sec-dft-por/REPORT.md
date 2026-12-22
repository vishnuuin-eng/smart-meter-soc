# Offline8-A — SEC/DFT/POR deepening: threat traceability, DFT interlock, POR/RTC/relay sequencing

**Offline only. 0 live/ngspice/MC/synthesis/builds, no push, no adoption, no
freeze signing, CURRENT_STATE/NEXT_ACTION untouched.** Builds on offline7
(anchors carried [M], not re-derived: eFuse 32×8=256 b, B-hybrid 198 b,
scan-5% 51.9 kµm² [E], SRAM 28.6% die, 833 µF effective holdup class,
21 owner inputs pending). Labels: [M] file-verified · [E] estimate ·
[P] proposal/owner-to-freeze · [S] synthetic arithmetic on stated scenarios ·
[U] unknown (=null in `proposal.json`, never filled).
Deliverables: this report · `sec_dft_por_calc.py` · `test_sec_dft_por_calc.py`
(**20/20 pass**) · `proposal.json` (generated, full matrix + tables).

**FAILs retained:** production security FAIL (CRC ≠ authentication),
fnoicor=1, 20 mV, REG C05 MC, DRT 259, AFE fit unproven, coverage null,
die-slack null. Nothing below closes any of them; it makes three of them
decision-ready.

## 0. New findings

1. **The RoT pick closes less than half the threat surface [P ratings].**
   18-row matrix (§1): **11/18 rows stay ≥Medium under every option**
   A/B-ROM/B-hybrid/C-CMAC/D-SE, and **T-07 (unauthenticated DLMS
   relay/tariff/cal commands) is High under all five** — no SEC-T2 pick
   touches it; comms authentication (new input O8-SEC-3) is a separate,
   currently-unscoped production-security blocker. Signing SEC-T without
   O8-SEC-3 leaves production security FAIL in place.
2. **CMAC (C) is the highest-residual authenticated option [P]: 7 High
   rows vs B-hybrid 1, D-SE 1, B-ROM 2, A 10.** Cause is structural, not
   implementation quality: C puts a fleet-cloning secret on-die, so
   scan (T-03), debug (T-04), eFuse readback (T-05), FA reopen (T-15),
   SRAM remanence (T-16) and side-channel (T-13) all become High-
   consequence. B-hybrid's on-die material is a hash (no signing secret
   to extract), D keeps the secret in the SE. This inverts the naive
   "symmetric = simpler = safer" ranking and must be priced into SEC-T2
   alongside offline7's bit arithmetic (C and B-hybrid both 198 b).
   Ratings are likelihood×consequence judgement [P], test-locked as data,
   not measured security levels.
3. **DFT interlock contract proven exhaustively at logic level [S/P]:**
   1,024 input combinations (4 lifecycles × 16 request combos × auth ×
   POR × secrets × zeroized); wired-through baseline violates invariants
   in **976/1,024** combos, contract **0/1,024 under both policies**
   P1 hard-lock and P2 auth+zeroize-unlock (§2). New closure vs offline7:
   the **provisioned-but-not-yet-locked window** (keys in, lock bit not
   set — inherent in offline6's ordering contract) is fenced by denying
   test whenever `secrets_present`, regardless of lifecycle.
4. **Relay must never actuate on holdup energy [S].** A mid-class relay
   pulse scenario 50 mA×30 ms = 1,500 µC is **10.6× the entire charge**
   of a 470 µF/ΔV0.3 V holdup cap (141 µC) and 6× the D-24 save charge
   (250 µC); 100 mA×30 ms is 21.3×. Only the smallest scenario
   (10 mA×10 ms, 100 µC) fits, and it would still consume the save
   budget. Contract (§3): freeze relay drive at `brownout_warn`, latch
   intent in the save record, actuate only after restore. Relay type /
   coil / safe-state are [U] (O8-POR-3) — safe-state (hold-last vs
   disconnect) is a freeze blocker because the two choices fail in
   opposite directions (theft window vs wrongful disconnect).
5. **RTC backup class is decided by required duration, categorically [S].**
   Supercap scenarios top out at **17.4 days** (1 F, ΔV1.5 V, 1 µA;
   0.47 F at 5 µA = 1.09 d; self-discharge excluded, so real supercap
   life is worse [E]); the smallest battery scenario (40 mAh at 20 µA)
   gives 83 d, 220 mAh at 5 µA ≈ 5.0 yr. Any backup-duration requirement
   beyond ~2–3 weeks eliminates the supercap class at ≥1 µA always-on —
   owner states duration + current budget (O8-POR-2) and the class
   follows; no sizing can bridge a 100× gap. Switchover ride-through is
   a non-issue by contrast: 0.02–4 µF decoupling [S].
6. **D-24 save-medium choice can break the POR budget alone [S].**
   Save-record write time spans **0.032–25.6 ms (800×)** across
   32–256 B records × 10 kB/s–1 MB/s bandwidth classes (medium [U]);
   a 64 B record at 10 kB/s takes 6.4 ms > the 5 ms save scenario
   behind the 833 µF headline. Warn–fall separation cannot be sized
   until O8-POR-1 (record + medium) lands — it is upstream of POR-3.
   Cap recharge between repeated dips is 0.7–50 ms [S] at 10–200 mA
   charge classes, so a save-once latch until recharge-complete is
   cheap insurance against dip trains. Sensitivity: C ∝ I·t/ΔV exactly;
   ΔV −10% ⇒ C +11.1%, ΔV −25% ⇒ +33.3%; only **17.4%** of a cap's
   stored energy is usable over 3.3→3.0 V [S].

## 1. Threat-model → countermeasure traceability (18 rows)

Residual H/M/L [P] **assuming the countermeasure is implemented as
contracted** — today essentially none is (evidence column in
`proposal.json` per row; countermeasure text there in full). Options:
A integrity-only · B_rom ROM-pinned hash · B_hyb ROM+eFuse hash128 ·
C CMAC key128 · D external SE (offline7 definitions).

| ID | Threat (asset) | A | B_rom | B_hyb | C | D | Verification method | Gate |
|---|---|---|---|---|---|---|---|---|
| T-01 | Unsigned FW via update port | H | L | L | L | L | negative boot tests, boot-path review | SEC-T1/2/7 |
| T-02 | Rollback to vulnerable FW | H | L | M | M | M | replay N−1 after counter advance | SEC-T3/4 |
| T-03 | Scan extraction of keys/regs | M | M | M | H | L | §2 exhaustive proof → RTL formal | DFT-1, O8-SEC-1 |
| T-04 | Debug halt/SRAM secret read | M | M | M | H | L | per-lifecycle negative test, zeroize readback | DFT-1, O8-SEC-1 |
| T-05 | eFuse secret readback | L | L | M | H | L | readback attempt, all lifecycles | O8-SEC-2 |
| T-06 | Provisioning cloning/fleet compromise | H | H | M | M | M | provisioning audit + rotation drill | SEC-T5/6 |
| T-07 | Unauth. DLMS relay/tariff/cal | H | H | H | H | H | protocol negative tests + audit log | **O8-SEC-3** |
| T-08 | Torn/replayed brownout save | H | M | M | M | M | dip sweep across save window | POR-3, O8-POR-1 |
| T-09 | RTC manipulation/silent wrong time | H | M | M | M | M | backup-exhaustion + set-time refusal | POR-6, O8-POR-2 |
| T-10 | Glitch skips boot verify | H | M | M | M | M | bench fault injection (HW [U]) | O8-SEC-4 |
| T-11 | Cal/trim manipulation | H | M | M | M | M | unauth. cal refusal, mux matrix | DFT-6, O8-SEC-3 |
| T-12 | Neutral/magnetic metrology bypass | M | M | M | M | M | tamper-log test per licensed spec | O8-SEC-5 |
| T-13 | Side-channel key recovery | L | L | L | H | M | TVLA (future lab) | SEC-T1 |
| T-14 | Invasive decap/probing | H | M | M | M | M | none offline; signed acceptance | SEC-T1/5 |
| T-15 | FA/RMA reopens scan/keys | M | M | M | H | M | FA re-entry-to-field drill | O8-SEC-1 |
| T-16 | Warm-reset SRAM remanence | M | M | M | H | L | reset-then-readback negative test | DFT-7, O8-SEC-1 |
| T-17 | Relay chatter on brownout | M | M | M | M | M | dip sweep: zero relay transitions | O8-POR-3 |
| T-18 | Pre-auth parser exploit | H | M | M | M | M | header-parser fuzz vs 1,666 B [M] | SEC-T2/7 |

Counts [P]: A 10H/6M/2L · B_rom 2/12/4 · **B_hyb 1/15/2** · C 7/10/1 ·
D 1/12/5. Rows ≥M under all options: T-06,07,08,09,10,11,12,14,15,17,18.
B_hyb vs D: same High count, D converts 3 more rows to Low (T-03/04/16,
secret off-die) at BOM/bus-snooping cost [U, offline7]. B_rom's extra
High is T-06 (no field rotation, 1 slot/mask [M offline7]).

## 2. DFT test-mode security interlock contract [P]

**Policies (owner picks, O8-SEC-1):** **P1 hard-lock** — no scan/debug/
MBIST/analog-mux after lock, including FA (max security, zero FA
diagnosability). **P2 auth-unlock** — test permitted in locked state
only with auth_ok AND zeroized AND no secrets present (FA diagnosable,
but unlock-auth custody becomes a fleet asset; T-15 stays M/H).

**Deny-by-default rule:** test enable ⇒ `por_released` AND
(lifecycle=VIRGIN AND no secrets) OR (P2 AND auth AND zeroized AND no
secrets). Secret slots write-only in every state. eFuse programming
never concurrent with test, never in LOCKED_FIELD/DECOMMISSIONED.
Relay drive and CPU run mutually exclusive with any test enable.
POR assert kills all enables asynchronously [P form].

| Lifecycle | secrets | auth+zeroized | scan/debug/MBIST/mux (P1) | (P2) | eFuse prog | relay/CPU |
|---|---|---|---|---|---|---|
| VIRGIN | no | — | **allow** | allow | allow if no test req | off |
| VIRGIN | yes | — | deny | deny | allow if no test req | off |
| PROVISIONED_UNLOCKED | yes | no | deny | deny | allow if no test req | CPU only |
| PROVISIONED_UNLOCKED | no | yes | deny | **allow** | deny during test | off in test |
| LOCKED_FIELD | yes/no | no | deny | deny | **never** | on (no test) |
| LOCKED_FIELD | no | yes | deny | **allow** | never | off in test |
| DECOMMISSIONED | any | any | deny | deny | never | off |

**Exit contract:** `TEST_ACTIVE →(exit_req) RESET_REQUIRED →(por_cycle)
BOOT_VERIFY →(verify_ok) FIELD_RUN / (verify_fail) LOCKED_OUT`. No
return to field run in the same boot — scan-then-resume with modified
state is structurally impossible [P]. CPU-March fallback (offline7) is
destructive to SRAM, so it inherits this same gate: virgin or
P2-zeroized only, never field-diagnostic on a live meter.

**Evidence:** exhaustive enumeration 1,024 combos/policy, contract
0 violations, wired-through baseline 976 (definition: requests wired
direct; relay/CPU/eFuse left enabled — the failure mode being fenced,
not a claim about any existing RTL, which is [U]). This proves the
*contract logic*, not an implementation; RTL formal + negative tests
are the verification step (O8-INTERLOCK-SPEC, not approved).

## 3. POR / brownout / RTC / relay sequencing contract [P]

| Phase | por_n | brownout_warn | CPU | Relay drive | RTC | Save state |
|---|---|---|---|---|---|---|
| Cold OFF→ramp | 0 | — | held | off | backup/main [U] | last committed record |
| WAIT_BIAS (offline4) | 0 | 0 | held | off | main | — |
| RELEASED | 1 | 0 | run | per command | main, time_valid=1 | idle |
| WARN (rail falling) | 1 | 1 | save ISR only | **frozen** | main | atomic A/B write: seq+CRC, relay intent latched |
| BROWNOUT assert | 0 | — | held | off (state = relay type [U]) | switchover→backup, **must not assert POR** (offline5) | torn write detectable, older seq replay refused |
| Backup exhausted | 0 | — | held | off | STOPPED, **time_valid=0** | invalid-time interval flagged |
| Restore | 0→1 after bias_valid | 0 | boot-verify first | latched intent executed only now | main; time_valid only if never exhausted or re-set authenticated | newest valid seq wins |

Rules added vs offline4/5/7: (i) no relay actuation between WARN and
restore (finding 4); (ii) save record atomic A/B with monotonic seq —
torn/replayed records rejected (T-08); (iii) save-once latch until
cap recharge-complete (0.7–50 ms [S]) against dip trains; (iv) test
enables (§2) are 0 in every phase except virgin/P2 conditions, and POR
assert is a zeroize trigger for SRAM secrets (T-16); (v) RTC
switchover decoupling 0.02–4 µF [S] is board-trivial — the RTC risk is
backup *duration* (finding 5), not switchover glitch energy.
Threshold values remain null [U]; offline7 window budget unchanged.

## 4. Bounded proposals (all NOT APPROVED, unspent expires)

| ID | Kind/cap | Prereq | Stop/acceptance |
|---|---|---|---|
| O8-THREAT-DECIDE | offline, 0 live; disposition all 18 rows + O8-SEC-1..5 | none | blank row keeps stated residual; every H row owned or signed-accepted |
| O8-INTERLOCK-SPEC | offline, 0 live; FSM→RTL-ready spec + formal property list, no RTL | O8-SEC-1 + DFT-1 | unpicked policy ⇒ P1 spec only |
| O8-POR-SEQ-DECIDE | offline, 0 live; O8-POR-1..3 + POR-1..7, rerun §3 tables | relay class + save medium named | safe-state undefined ⇒ contract stays draft |
| O8-DIP-BENCH | live-bench, max 1 day, existing HW only, 0 ngspice/MC | HW exists [U] + O8-SEC-4=yes + POR numbers | no HW ⇒ BLOCKED, no simulation substitute |

Not additive to O7 caps they refine. No live budget requested here.

## 5. Owner decisions needed

Carried: **21 inputs** (SEC-T1..7, DFT-1..7, POR-1..7, offline7 forms).
New exact inputs (full form in `proposal.json:owner_inputs_new_exact`):
**O8-SEC-1** FA policy P1/P2 + unlock custody · **O8-SEC-2** eFuse
readback fusability (foundry doc) · **O8-SEC-3** DLMS auth scope/roles/
audit (closes the only all-High row) · **O8-SEC-4** glitch in scope? ·
**O8-SEC-5** tamper sensor scope · **O8-POR-1** save record/medium/
bandwidth · **O8-POR-2** RTC backup source/current/duration/invalid-time
policy · **O8-POR-3** relay type/coil/safe-state/restore policy.
Highest leverage first: O8-SEC-3 (production FAIL independent of RoT),
O8-SEC-1 (gates interlock + DFT-1), O8-POR-3 (freeze-visible safe-state).
Unchanged gates: adoption HOLD, freeze unsigned, B177/policyC not
approved, flicker/chop separate, KLayout, RD-012 HOLD, 3-hourly paused.
