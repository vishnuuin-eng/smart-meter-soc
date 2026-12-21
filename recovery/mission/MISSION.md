# AEIC–GF180 Persistent Engineering Mission

Created 2026-12-21 (IST). Durable mission records; manifest added by parent.
No push performed by this work.

## Objective
Build a reusable AI semiconductor (analog) engineering platform (AEIC),
validated on the India smart-meter SoC on GF180MCU. Industry-standard PPA
is the standing priority. Checkpoint-driven execution within approved
scope only; every headline number labelled measured / estimated /
provisional / unverified; measurement chain validated before architecture
conclusions; superseded claims retracted explicitly, never deleted.

## Unchanged foundations
- AEIC Master Plan v1.1, 18 sprints, SMIC180 two-stage op-amp MVP —
  unchanged by this mission.
- Smart meter: GF180MCU, die 3.3×3.3 mm, 16 KB imem + SPI overlay/XIP,
  1-bit 2nd-order sigma-delta ADC, SNDR ≥85 dB/500 Hz provisional
  qualification retained unrelaxed; R-EN and R-SNDR dual-reported.
- RD-012 HOLD (needs independent sign-off after owner Python 3.13 rerun,
  plus separate owner authorization). GF180MCU G0 pending. OP-47 unresolved.
- 3-hourly smart-meter job PAUSED by owner 2026-12-21 — do not resume
  without owner instruction.

## Recorded commits
| Item | Commit | Note |
|---|---|---|
| CP007 (smart meter) | 5500844 | pushed |
| CP008 AEIC research | 632e72f | pushed (local pilot commit 0c0cdd7, snapshot-push equivalence per parent record) |
| CP008 smart-meter docs | bb7b1a5 | pushed |
| CP006 readiness | d2ecd97 | resume point for CP007 |
| RD-011B remote anchor | 286f922 | qualification BLOCKED only on py3.13 rerun |

## Environment (as recorded CP005–CP008, re-checked 2026-12-21)
- Python 3.12.3 supplementary (NOT the AEIC prescribed 3.13 env);
  SciPy 1.11.4 for CP008 LUT evaluator (identity load-bearing).
- ngspice-42 workspace build `~/workspace/tools/ngspice/bin/ngspice`.
- GF180MCU open PDK gf180mcuD, open_pdks rev
  354ca965b3ea7bc881dc849e27f00d1e1d7a2376
  (`~/workspace/pdk/ciel/gf180mcu/versions/354ca965.../gf180mcuD`).
- Magic 8.3.715 workspace-qualified; KLayout installed 0.28.16 deck
  BLOCKED, 0.30.9 package reviewed, privileged install NOT approved.
- apt EDA layer non-persistent across VM restart (D-05); workspace tools
  survive; qualify_env gate before campaigns.

## Budgets (authorized bounds; expansion = owner approval)
- Candidate C FF settling bounded iteration: max 200 solver evaluations
  or 2 hours, whichever first.
- A0 routing experiment (if freeze signed): 240 min cap, DRT iters ≤2,
  early-stop rules in cp006_freeze_a0/A0_ROUTING_EXPERIMENT_PLAN.md;
  A1–A4 need separate authorization.
- CP008 pilot actuals: 8,277 evaluator calls, 154,066 LUT predict calls,
  174,395 equation evals, 668 s generation; LUT characterization
  40,986 points / 95 s. Headline CPA unknown (human time unrecorded).

## Approval boundaries — owner approval required for
Candidate C (or candB) adoption; RTL freeze signing and A0 launch;
KLayout privileged install; foundry/flicker-corner policy; any spec
change (incl. SNDR re-spec, chopping/multibit redesign); standards
procurement/interpretation decisions; production/tapeout/compliance
claims or steps; any expenditure; expanded compute/time budgets;
RD-012 start; GF180MCU G0 execution; resuming the 3-hourly job.
Acknowledgement ("ok") is not approval of the next gate.

## Records in this directory
CURRENT_STATE.json, TASK_QUEUE.json, APPROVAL_LEDGER.json,
EXPERIMENT_LEDGER.jsonl, DEFECT_REGISTER.md, CLAIM_REGISTER.md,
RESEARCH_KNOWLEDGE_INDEX.md, NEXT_ACTION.md, verification-backlog.md,
flicker/FLICKER_FNOICOR1_REPORT.md. Source registers remain at
recovery/DEFECT_REGISTER.md and recovery/CLAIM_REGISTER.md (CP001–CP008);
mission copies carry them forward with mission updates appended.
