# 5 — Bounded future proposals (exact budgets, NOT executed)

Each proposal needs its own owner approval before execution. Budgets are
caps, not targets; unspent units expire and do not carry over (same
discipline as prior campaigns). None of these consumes or presumes the
pending REG cold (max257/247), REG MC (max203), AZ/CDS (max60) or
blind-holdout (18) budgets. No proposal relaxes any threshold, FAIL
row, or gate. PPA reported for every executed proposal; negative
results retained.

## M1 — Pad/IO electrical completion (doc 3 §5)
- Budget: **max 36 ngspice decks** = 3 cell types (bi_t/in_c/in_s) ×
  3 corners (tt/ss/ff) × 4 conditions (drive source, drive sink,
  input threshold/hysteresis, PU/PD + leakage) at 3.3 V, loads stated
  per deck; plus asig_3p3 leakage/cap decks counted inside the 36 by
  dropping bi_t sink at ff if needed — substitution recorded, cap hard.
- Acceptance: per-group IO table filled [M] with tt regression vs
  5ag numbers; ss/ff spread reported, no limit invented.
- Stop: pad model missing/broken at a corner ⇒ report BLOCKED, no
  model editing. Owner gate: live-budget approval.

## M2 — DFT insertion feasibility, synthesis-only (doc 1 §3)
- Budget: **max 4 synthesis runs** (baseline, +scan, +MBIST-wrapper
  estimate, +both) and **max 120 min compute**; no PnR, no ATPG tool
  install, no RTL commit — trial branch/files only, discarded or
  archived as evidence per owner instruction at approval time.
- Acceptance: area/timing delta per option [M from runs], coverage
  method stated (ATPG tool availability [U] reported, not assumed),
  freeze-impact statement. Coverage % claimed only if a tool
  actually computes it.
- Stop: SRAM macro test interface undocumented ⇒ MBIST row BLOCKED
  with PDK evidence, other rows continue. Owner gate: DFT decision
  is separate from approving this study.

## M3 — Trim/cal factory-flow model (doc 1 §2/§4)
- Budget: **max 18 behavioural runs** (trim-search algorithm ×
  distribution width × station-time scenarios), **0 ngspice decks**;
  inputs labelled [E/P/U] — σ_Vref remains [U] until C3 MC, so runs
  sweep σ as a parameter, never assert it.
- Acceptance: trim bits/step vs σ curve, expected sort/cal seconds
  formula with [U] inputs named, cal-record integrity checklist.
- Stop: if curve shows trim infeasible at plausible σ, report as
  finding, do not redesign bandgap. Owner gate: live-budget approval.

## S1 — Verify-only crypto fit measurement (C6 step F, doc 2 §6)
- Budget: **max 6 target builds** (Ed25519 verify-only, AES-CMAC,
  SHA-256-class hash, each × 2 optimisation levels) + **max 3 host
  test suites** (known-answer vectors); 0 RTL change, 0 key material.
- Acceptance: code size, stack high-water, cycles/verify at 10 MHz
  [M from builds] vs reserve 1 666 B / margin 212 B [M]; fit verdict
  per algorithm, no architecture selection implied.
- Stop: toolchain/library unavailable ⇒ BLOCKED report, no install
  without approval. Owner gate: live-budget approval.

## S2 — ROM/eFuse feasibility paper study (doc 2 §3)
- Budget: **max 8 PDK inventory checks** (cell/macro existence, area,
  voltage, program conditions) + area arithmetic; **0 decks, 0 layout**.
- Acceptance: option B/C area/power [E] with sources, 5 V eFuse
  program-supply question answered from PDK docs or marked [U/X]
  foundry query, bit-budget table vs 256 bit [M].
- Stop: PDK silent on programming/reliability ⇒ foundry-query list,
  no inference. Owner gate: paper-study approval (no spend).

## S3 — Security negative-test design (doc 2 §6)
- Budget: **max 24 host test cases designed** (tamper image/overlay/
  cal/key/counter, rollback, torn provision, lock bypass attempts),
  execution counted inside the 24; existing sec_store tests [M]
  regressed once, not rewritten.
- Acceptance: each case fail-closed or FAIL reported; no production
  claim from host tests alone.
- Stop: case needs RTL change ⇒ recorded as requirement, not
  implemented. Owner gate: live-budget approval.

## E1 — ESD/latch-up evidence extraction (doc 3 §3)
- Budget: **max 12 PDK rule/doc checks** (ESD device presence per pad
  cell, guard/latch-up rules, antenna/density rules for ring,
  brk5 domain rules); **0 decks, 0 TLP/HBM test, no purchase**.
- Acceptance: evidence table per pad group labelled foundry-doc /
  extracted-netlist / [U]; foundry-query list for missing qual data.
- Stop: open PDK lacks qual data ⇒ [X] query list is the deliverable.
  Owner gate: paper-study approval.

## E2 — Package/pinout variant costing pack (doc 3 §4)
- Budget: **max 4 paper variants** (69 vs 61 signal × LCD full vs
  reduced-glass), **0 PnR runs**; vendor engagement/quotes are A7/A8
  expenditure decisions, **not** part of this proposal.
- Acceptance: pin/bond count, ring-slot, die-window arithmetic per
  variant [E]; quote-request specification ready to send if owner
  approves engagement.
- Stop: variant needs RTL/analog change ⇒ flagged freeze-visible,
  not designed. Owner gate: paper-study approval.

## Explicitly not proposed here
REG cold/MC execution, AZ/CDS, blind holdout, A0 routing, KLayout
install, standards purchase, foundry/assembly/test engagement, any
tapeout/compliance step — all remain under their existing gates.
