# MISSION012 — AEIC learning workstream

Analytic/code only: **0 sims, no push**, writes only in this directory.
Context (011): R1–R5 gate retrospective 6/6 known defects, 7/7 negative
controls, 0/9 false positives; learning interpolation significant,
**OOD FAIL retained** — no new learning claim this mission.
Production NOT approved; reserved gates untouched.

## 1. Prospective gate protocol — applied (`code/prospective_gate.py`)

No mission012 plan/artifact existed in the tree at task start (checked),
so the protocol was applied to (a) the real available artifact
(011 `BLOCKER_REGISTER.json`, precommit dispatch: R5 PASS, 12 parents
open) and (b) six mission012 candidate presim plans built from the 011
next queue (chopper MC/MOS/poly-R, PGA servo/reset, AFE ledger), each
clean + a **seeded-defect draft (synthetic, labelled)**. New R6
claim-discipline checks: ideal-element/estimate claims must disclose
limits; `SNDR_QUALIFIED` without PSS/PNoise/tran-noise basis = DEFECT;
MC without recorded seed or n<30 = DEFECT.

Result: seeded defects **5/5 checks DEFECT** (production claim on ideal
basis, MC seed/n, 100 GΩ pseudo-Rf 1.228 µV > 0.683679 µV budget,
SNDR-qualified-on-estimate, ledger roll-up +55.0 kµm² with false fit
claim); false positives on clean+real **0/6**.

Honest metrics: late same-class defects **UNKNOWN** (mission012 sims
not run), sims avoided **UNKNOWN** (no real batch stopped; seeded
drafts are not savings), **CPA UNKNOWN** (no cost-per-accepted-outcome
baseline; unchanged from 011). Protocol for the real batches: run
`gate.py --presim` before every sim batch and `--precommit` on every
staged artifact, count pre-caught / late same-class (target 0) / FP
blocking clean work / sims in stopped batches — only then estimate
sims avoided / CPA.

## 2. Agent contracts, executable + independently varied (`code/agent_contracts.py`)

- **FailureDiagnosisAgent**: typed evidence → label/confidence/missing
  ablations/next experiment. Abstains without ablation (never diagnoses
  from base alone). Covers chop offset (bias-node tracking vs
  charge-settling vs signal-dependent), servo gain (positive loop sign;
  Ldc peaking = measurement artifact), startup rail (undefined reset
  state vs quantified leakage droop), bias-corner Vth-tracking failure.
  Reproduces 011 diagnoses from evidence values, not hard-coded labels.
- **ArchitectureAgent**: spec → choice + quantified rejections.
  PGA: re-derives ×8 forced (×4 rejected: downstream 0.8125 µV > total
  even noiseless; pga_nd_max 0.683679 µV, crest headroom 1.18×);
  impossible spec → abstain. nb: constant-nb only if corner pass-window
  intersection ≥50 mV, else partial-Vth tracking stack (011 windows
  1.163–1.168 V → tracking).
- **SizingAgent**: square-law mirror/diffpair sizing (W, Rout, Pelgrom
  σI/σVos, gm, thermal en) with applicability abstention (Vov ∉
  [0.08,0.40] V, L<0.35 µm, Vds<Vov+50 mV → refuse, not extrapolate).
  **Independent holdout**: 576-case grid (Iout/ratio/Vov/L/µCox combos
  disjoint from examples), forward-model inversion spec-meet
  **576/576** (worst err 0.03%, W rounding) vs naive fixed-W baseline
  **12/576**; abstention probes refused **4/4**. This is an analytic
  inversion/contract check — **not** transistor simulation, not GF180
  evidence, and not learning/OOD evidence.

## 3. Knowledge registry (`code/knowledge_registry.json`)

7 entries, each with statement, evidence pointer, status,
**applicability limits**, invalidation condition, reuse scope:
KB-CHOP-001 diode-nb tracking (measured schematic; ideal switches/R,
no MC), KB-CHOP-002 constant-nb window negative, KB-PGA-001 gain
accounting Cs/Cf (Csv shunt), KB-PGA-002 servo sign / digital servo,
KB-PGA-003 pseudo-Rf noise R2 (chopped noise BLOCKED, SNDR not
qualified), KB-SYS-001 sensor scaling ×8-forced + scaling conflict
open, KB-GATE-001 R1–R5 gate (sims avoided/CPA UNKNOWN). Schema
machine-checked by tests (limits+invalidation+evidence mandatory).

## 4. Tests / files

`tests/test_aeic012.py`: **13/13 OK** (diagnosis abstention/labels,
architecture gain/nb/abstain, sizing holdout inversion + abstention +
monotonicity, gate clean-no-FP/seeded-caught/CPA-UNKNOWN, registry
schema). `code/run_all.py` regenerates `results.json` deterministically.
Files: `report.md`, `results.json`, `code/{agent_contracts,
prospective_gate,run_all}.py`, `code/knowledge_registry.json`,
`tests/test_aeic012.py`. No push.
