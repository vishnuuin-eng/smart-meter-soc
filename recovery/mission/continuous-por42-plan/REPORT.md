# POR 42-run verification plan + target-MCU build plan — OWNER REVIEW, NO EXECUTION

**Status: proposal only. 0 decks, 0 builds executed. Production NOT approved.**
Heads at preparation: smart-meter `53b60bb`, AEIC `872d879`.
Gates HOLD: screen14, foundry communication, Phase B147, adoption,
architecture, production freeze. Labels: [M] measured/recorded ·
[E] estimate · [P] proposal for owner to freeze/reject · [U] unknown/abstain.
Inputs: `continuous-chv26-exec/REPORT.md`, `continuous-por-biasvalid/REPORT.md`,
`continuous-hostbuild-exec/REPORT.md`. Machine-readable: `plan.json`.
Offline consistency checks: `test_plan.py` (arithmetic/matrix only, no sim).

Owner position recorded: progress, but no production approval. Firmware
authz+audit fit with only 828 B left — target-MCU build incl. excluded
costs required before acceptance. POR gating prevents premature operation
but does not eliminate overshoot. This plan puts explicit limits in front
of the owner **before** any execution authorization.

## 1. Explicit limits for owner review (freeze / amend / reject each row)

Two verdicts are never conflated. **Verdict R (raw node)** is the unchanged
acceptance; on CHV26 evidence it FAILS today. **Verdict G (gated validity)**
is what gating can deliver. Passing G does not pass R. Production needs
owner pick: (a) gating + analog fix so R can pass, or (b) signed spec
re-definition to G. Neither is assumed.

| # | Limit | Proposed value | Basis |
|---|---|---|---|
| L1 | Raw nb overshoot, each of 6 channels, ramps 1 µs/100 µs/10 ms | **≤50 mV** above settled final | Unchanged acceptance [M]; today 332.2/406.7/374.6 mV typ/ss/ff @1 µs = FAIL [M] |
| L2 | Raw nb undershoot / final window | final within **±50 mV** of deck settled value; no latch, no sustained oscillation >50 mV pk-pk after VALID | Unchanged finals-in-window/no-latch [M]; oscillation bound [P] |
| L3 | vref overshoot (raw) | report peak; **no raw pass claimed** — peak 2.32–2.73 V vs final 1.216 V [M]. Owner sets raw vref limit or accepts report-only | [U] owner-fill |
| L4 | Gated validity | `bias_valid` asserts **only if** vref in owner band AND every monitored nb within **50 mV** of settled AND dwell complete; **zero** valid-while-out-of-band samples in any deck | [P], threshold = L1 |
| L5 | vref qualification band | **[P] 1.156–1.276 V** (±60 mV ≈ ±4.9% around 1.216 V final [M]) — owner freeze/amend; comparator reference must NOT derive from vref | [P]/[U] |
| L6 | Dwell | **[P] ≥20 µs** continuous in-band before VALID, reset on any excursion, no partial credit. Rationale: ff 100 µs residue peaks ~42.8 µs at 36.6 mV [M]; dwell must cover tail, tail τ [U] — owner freeze/amend | [P]/[U] |
| L7 | Comparator budget | assert threshold = 50 − \|offset\| − hyst/2 − \|ref err\| mV; plan brackets offset/hyst at **0/5/10 mV** settings [P]; ss ideal-feed margin is only 2.3 mV [M] so naive 50 mV threshold is prohibited | [M]/[P] |
| L8 | Time-to-valid | report per deck; **[P] ≤1 ms** @1 µs & 100 µs ramps, **≤20 ms** @10 ms ramp (2× ramp) — owner freeze/amend; no metrology/relay/DLMS mutation before VALID | [P]/[U] |
| L9 | Brownout | async deassert on excursion; re-qualify via WAIT_VREF+DWELL, never BROWNOUT→VALID; relay freeze + save-once; dip depths **[P] shallow = vref disturbed, por_raw not tripped; deep = por_raw trips** — voltages [U] owner-fill (6E) | [P]/[U] |
| L10 | Hold contract | conversion_valid=0, metrology frozen, relay_coil_en=0, DLMS mutation denied, cal/trim denied, test_en=0 while ¬bias_valid | [P] por-biasvalid §1.3 |
| L11 | Temperature | **not in cap-42**; typ/ss/ff process only, temp axis [U]. Adding temp = separate approval, stated so PASS is never read as PVT-complete | [U] |
| L12 | Anchor | gated decks run only if anchor reproduces CHV26 332.2/406.7/374.6 mV @1 µs within **[P] ±5 mV**; mismatch stops campaign | [M]/[P] |

## 2. The 42 runs (exact matrix, cap 42, 0 contingency, unspent expires)

| Block | Runs | Matrix |
|---|---|---|
| A Anchor replica | 9 | base topology typ/ss/ff × 1 µs/100 µs/10 ms (10 ms = first data) |
| B Gated chV-only feed | 9 | + window cmp (L5/L7 nominal) + FSM, same corners/ramps |
| C Gated all-six real feed | 9 | T1 topology, monitor all six nb; catches replica common-mode + chV-only blindness |
| D Brownout re-entry | 6 | typ/ss/ff × shallow/deep dip (L9) |
| E Comparator offset/hyst | 9 | typ/ss/ff × 0/5/10 mV settings; ff 100 µs residue binding |
| **Total** | **42** | enumerated run-by-run in `plan.json` |

Per-run recorded: nb peak/final/overshoot per channel, vref peak/final,
bias_valid assert/deassert times, valid-while-out-of-band count (must be 0
for G), time-to-valid, latch flag, relay/DLMS/conversion hold violations.
Verdicts R and G reported separately per run and per block.

Stop rules (pre-registered): anchor mismatch (L12) stops before gated
decks; any valid-while-out-of-band = G FAIL verdict, not a tuning prompt
inside this budget; latch in any deck stops, evidence preserved; ngspice
timestep abort recorded, **no retry/tuning** (T19/U18/UG19 precedent);
failed invocations count against cap; no threshold edits after first deck.

Preconditions before execution approval can even be granted: owner freezes
L3/L5/L6/L8/L9 fills, topology T pick (chV-only vs all-six — both are in
matrix, production pick still required), acceptance interpretation
(a)/(b) above, 6E POR thresholds/relay safe-state. Expected PPA [E]:
comparator+ref 2–8 kµm²/monitor (×6 if all-six), FSM/timer 1–5 kµm²,
always-on 1–20 µW, fit ABSTAIN (AFE keepout already overflows).
CPA: +42 evals max; headline CPA UNKNOWN (no valid design yet).

## 3. Target-MCU build plan (excluded costs) — proposal, no build run

Measured [M]: authz 334 + audit 376 + keychange 128 = **838 B imem** vs
1,666 B reserve, **828 B left**, reserve falls to 5.1% (< ≥1,639 B target),
.bss 56 B, max stack frame 32 B. Scope assumption 6A/6B/6C was NOT an
owner pick. Excluded [U]: sec_provision()/crypto pulled in by key-change
SET, DLMS dispatch/SET glue, session FSM+lockout, pf_ops/NOR driver+audit
medium policy, lifecycle/interlock RTL, HW commit sequencer RTL, -flto
delta, integration alignment, commit-callback stack.

Proposed separately-approved build (exact wording in §4): **cap 2 builds**
— B1 full-integration target build (rv32imc_zicsr, production flags + -flto,
all excluded FW items linked, real command table/channel values per owner
6A/6B/6C picks), B2 contingency only for a link-script/flag defect found
in B1, not for size tuning. Acceptance for owner review:
- Total imem ≤16,384 B with reserve **≥1,639 B** (unchanged target) —
  note 838 B alone already breaks this; owner must pick: shrink scope,
  grow imem (die/PPA impact [U]), or sign reserve reduction as spec change.
  Overlay escape remains barred for authz (CRC-only) unless owner re-opens.
- .bss + stack worst-case reported vs RAM budget [U owner-fill]; audit
  medium wear/retention stated; no gc'd-out security path silently absent
  (map file audited symbol-by-symbol).
- PPA impact: FW-only = 0 die change if fits; imem growth = [U] until
  SRAM macro re-sized. CPA: +≤2 builds; headline UNKNOWN.

## 4. Exact approval wordings (owner may approve either, both, or neither)

- POR42: "Approve POR verification cap 42 with limits L1–L12 as frozen
  [owner fills attached], stop rules as written, verdicts R/G separate."
- MCU2: "Approve target-MCU build cap 2 with 6A/6B/6C picks [attached]
  and reserve disposition [attached]."
Silence = HOLD. Screen14/foundry/Phase B/adoption/freeze remain HOLD
regardless of either approval. No production approval is implied by
either campaign passing; that remains a separate owner decision.
