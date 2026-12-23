# AUTONOMY-013 Task D — Next task manifest (resumable queue)

State at handoff: blockers 12 parents open / 0 retired, production NOT
approved, CPA UNKNOWN. This task: offline only, 0 sims, no push, no
KLayout install, no routing launch. Resume by reading
`AFE_AREA_LEDGER.md`, `LAYOUT_PILOT_FEASIBILITY.md`,
`SYSTEM_INTEGRATION_BUDGETS.md`, `METRICS.json`, `results.json`
(regenerate/verify: `python3 validate.py`, tests:
`python3 -m pytest tests/ -q` or `python3 -m unittest discover tests`).

## A. Autonomous queue (Master Directive — no fresh approval needed)

| # | Task | Acceptance / stop |
|---|---|---|
| A1 | Confirm Int2 chopping architecture input from design files (×3 vs ×6 booking); if files silent, keep both, flag [U] | written citation or explicit [U]; update ledger via validate.py inputs |
| A2 | Book clamp + PGA WL×2 deltas properly (resolve 468 µm² gate-vs-footprint basis from 016 decks) | sourced basis; margins recomputed; no verdict sign change expected |
| A3 | Single-condition power restatement table (candidate decks, same corner/supply; reconcile 4.77 mW AFE vs chopper OTA ×3/×6) | overlap map explicit; total labelled [E] until frozen candidate |
| A4 | PDK guard/well/latch-up/resistor/decap rule extraction bounding O3/O4/O5 savings | checklist with rule citations; savings re-bounded or withdrawn |
| A5 | Chopper σ-reduction design screen (input/fold upsizing Pelgrom, offset trim/cal architecture) + nominal recentre; pre-register fresh MC protocol (futility rules as 016) | nominal all-5-corner D + excursion first; MC only if precondition met; FAILs retained |
| A6 | PGA fchop 204.8 kHz packet-timing re-layout screen + ss−40/ff−40 lever-A confirmation decks; fallback WL×2+fold WL×4 confirmation if fchop frozen by owner | bounded cap recorded before run; CHOPPED_NOISE_BLOCKED retained until cyclostationary evidence |
| A7 | Layout pilot cells in O6 order (bandgap → comparator → OTA+clamp → switch/driver/1.6 V rail) at owner-chosen frame; if no frame chosen, cell-only (frame-independent) scope | per-cell Magic DRC0/LVS PASS/cap+R PEX/mutations/post-layout sim; area vs ledger row either direction; labelled foundry NOT_RUN |
| A8 | ALIGN/Glayout offline spike ONLY if A7 cell work shows generator bottleneck (see feasibility §3 acceptance) | equivalence vs two-row cascode or reject; no install beyond owner gate |
| A9 | FW glue-cost quantification (dispatch/session/NOR/bias_valid) in isolated copy; overlay signing design within reserve | measured sizes; +37 B margin honestly re-stated; CRC-only FAIL retained until signed |
| A10 | Prospective agent accounting: run R7/R10 on real presim/layout plans, count outcomes | first CPA/sims-avoided data; until then CPA UNKNOWN |
| A11 | A0 preflight/evidence template kept current (paperwork only) | dry-run current; launch remains owner-reserved |

## B. Owner decisions (separated — do not execute without Vishnuu)

| # | Decision | Options / evidence |
|---|---|---|
| B1 | **AFE keepout renegotiation** | C+ 290–300 µm (usable+reserve nominal ×3 at 290) vs D2 two-region vs O2/O5 evidence path at C 275 vs re-scope; ledger §3–4. Coupled to freeze/DRT geography |
| B2 | Sensor scaling freeze (20 mVpk = 28.28 Arms conflict; PGA count 1 vs 3) | PGA3 needs ~300 µm usable / 309 µm reserve parity |
| B3 | fchop free to move to 204.8 kHz? | packet timing + ADC sync consequences, SYSTEM §4 |
| B4 | RTL freeze signing + A0 routing launch | candidate CP005-FREEZE-CANDIDATE-1 unsigned; 259 iter4 tail |
| B5 | POR42 execution (incl. owner fills L3/L9/topology/acceptance) | raw overshoot 332–407 mV vs 50 FAIL |
| B6 | KLayout ≥0.30.x install (privileged) | foundry DRC BLOCKED; 995-item spacing precedent |
| B7 | Foundry send (rating abs-max, fnoicor) via S1 + OWNER_FILL | excursion rating UNKNOWN; flicker model query |
| B8 | Overlay slot allocation in production flash + production FW integration | isolated 14,708 B PASS only |
| B9 | Phase B / screen14 / F5-or-candidate production adoption / tapeout | all HOLD; preference ≠ adoption |
| B10 | Licensed standards procurement (IS 16444/15959 numeric limits) | metrology criterion TBD |

## C. Explicitly not authorized by this manifest

Push, ZIP-as-checkpoint claim, KLayout install, routing launch, POR42
execution, foundry send, spec relaxation (SNDR≥85 dB provisional target,
SC ≤500 µV, raw overshoot ≤50 mV all retained), citing 231 violations,
fit/convergence/signoff language. Expired sim caps do not carry over;
each new batch records benefit/cost/stop criteria before running.
