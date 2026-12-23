# MISSION013 — AEIC + physical + blockers (aeic_physical workstream)

Analytic/code only: **0 sims, no push**, writes only in this directory.
Production NOT approved; reserved gates untouched (POR42, Phase B,
screen14/foundry send, freeze/A0, KLayout install, sensor freeze).
**CPA UNKNOWN, sims-avoided UNKNOWN** (seeded cases are retrospective,
not savings); OOD learning FAIL retained, no learning claim.

**Remote heads verified** via GitHub connector (`list_commits`,
read-only): smart-meter-soc `4495f2f089baa2e14c782cf2d1975bcae64aa43d`,
ai-analog-engineer-research `cd2b23a21e9a715ece992d2d5a90160af579bdcf`,
both "AEIC-GF180-AUTONOMOUS-MISSION-012 conditional pass checkpoint" —
match task. (012 CHECKPOINT.md text still cites pre-012 heads
9630080/8771e6e as its starting point; not a discrepancy.)

## 1. Diagnosis agent extension (`code/agents013.py`)

Three new contracts, abstaining without the named ablation:

- `mos_chop_switch` (ideal control + two MOS sizes + gate): seeded 012
  tt (ideal +187 µV, large −12,435, small +19,759, gate 500) →
  `SWITCH_REALIZATION_FAIL_RON_INJECTION_TRADEOFF` (24.9×/39.5× gate,
  sign flip with size). Ideal-control FAIL instead returns
  `FAIL_PRESENT_WITH_IDEAL_SWITCHES` (ablation confounded).
- `pga_servo_drift` (drift, leakage droop, disturbance budget): seeded
  514 vs 10 µV/µs, budget 100 µV →
  `INTRINSIC_CHOP_DRIFT_DOMINATES_LEAKAGE`, required correction
  interval **0.195 µs** recomputed, drift/leakage 51.4×.
- `mc_margin` (seed, n, margin, shifts): seeded ff−40 margin 66 µV,
  shifts 89–169 µV, n=3 → `YIELD_NOT_QUALIFIED_SHIFT_EXCEEDS_MARGIN`
  (2.56× margin). n<30 alone also blocks yield claims.

## 2. Verification agent (R7 claim–evidence consistency)

`VerificationAgent013` checks a claim against its own evidence fields;
missing evidence = ABSTAIN, never PASS. Seeded 012 over-claims all
**DEFECT 6/6**: chopper PASS on ideal elements, SNDR-qualified on
stationary-PSD estimate with fnoicor=1 FAIL, yield at n=3 with shift >
margin, AFE fit vs reserve-90% (412.886k > 408.375k), FW reserve
(16,016 B → 2.25% < 10%), foundry DRC PASS with deck not completed.
Clean controls **PASS 3/3** (Magic DRC0 cell claim correctly scoped,
FW baseline reserve, synthetic drawn-cells fit). Note: with the real
106.194k unproven geometry (25.7% of total) even the usable-fit claim
trips the >25%-unproven guard — fit language must stay conditional
until bandgap/comp/driver cells are drawn.

**Independent holdout: 47/47** (drift 11/11 vs naive always-leakage
3/11; switch D=a/size+b·size 16/16 vs naive always-monotonic 10/16;
verification 20/20 vs naive always-pass 11/20), parameters disjoint
from seeded cases. Analytic contract check on unseen combinations —
**not** transistor simulation, not GF180 evidence, not learning/OOD.

## 3. AFE fit status (recomputed from 012 ledger)

Roll-up independently consistent (subtotal 317.509k, routing-25%
79.377k). Option C PGA×1 MOS-Cl total 412.886k: usable **+7.864k
(1.9%)**, reserve-90% **−4.511k FAIL** (reduction needed 4.511k =
1.09% of total); MIM-Cl usable −3.136k FAIL; PGA×3 −24.136k FAIL.
Sensitivity (new): growth budget before usable FAIL (7.864k) is
**smaller than half the undesigned switches remainder** (16.194k/2 =
8.097k) — switches remainder +50% alone breaks usable (−0.233k);
chopper core doubling (redesign risk) leaves +4.058k usable but
reserve −8.317k. Unproven geometry 106.194k = 25.7%. **No closure.**

## 4. Blocker register draft (`BLOCKER_REGISTER_DRAFT.json`)

12 parents open, **0 retired**, 3 open children (PSEUDO-RF 009 +
MOS-SWITCH, SERVO-DRIFT new from 012), 2 corrected. Updated measured/
next for ADC-20MV, FLICKER, CHOP-COLD, AFE-AREA, FOUNDRY-DRC, FW-MEM,
SECURITY, OFFSET-MC with 012 numbers. Draft only — parent reconciles
parallel 013 workstreams before promotion; no double-counting.
No parent retired: every 012 result retained a FAIL or scoped its PASS
to cell/estimate level.

## 5. Knowledge registry (`code/knowledge_registry.json`, schema /2)

14 entries (7 carried + 7 new), all with limits/invalidation/evidence,
machine-checked. Lifecycle demonstrated: **KB-CHOP-001 invalidated as
realizable** (its stated invalidation condition — MOS-switch run
violating gate — triggered in 012); KB-PGA-003 estimate superseded.
New: KB-CHOP-003 MOS TG sign-flip tradeoff, KB-CHOP-004 MC shift >
margin / inI1.5 Pareto condition, KB-PGA-004 intrinsic drift dominates
leakage, KB-PGA-005 gain measured + rescale refuted + fnoicor FAIL,
KB-AFE-001 Option-C growth-budget fragility, KB-FW-001 excluded-probe
understatement, KB-LAY-001 cell geometry ≠ chop performance.

## 6. Tests / files / next

`tests/test_aeic013.py`: **11/11 OK** (seeded diagnosis/claims,
abstention, holdout vs naive, AFE recompute vs 012 ledger, register
count arithmetic, registry schema/lifecycle, CPA-UNKNOWN honesty).
`code/run_all.py` regenerates `results.json`,
`BLOCKER_REGISTER_DRAFT.json`, `code/knowledge_registry.json`
deterministically. Files: `report.md`, `results.json`,
`BLOCKER_REGISTER_DRAFT.json`, `code/{agents013,run_all}.py`,
`code/knowledge_registry.json`, `tests/test_aeic013.py`. No push.

Next queue (unchanged from 012, now agent-gated): (1) chopper switch
architecture redesign screen — presim claim must pass R7 block_pass
with MOS realization; (2) PGA drift compensation + cyclostationary
noise; (3) MC n≥30 ff−40/ss−40; (4) drawn AFE cells to cut unproven
fraction below guard; (5) GET overlay FW cap. Prospective CPA/sims-
avoided counting starts only when R7 runs on real presim plans.
