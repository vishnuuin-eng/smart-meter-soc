# Offline slice 5 — AEIC sensitivity-guided sizing [S] + CPA telemetry schema + smart critical-path backlog update

**Offline only. 0 live/ngspice/MC, no layout, no install, no freeze
signing, no push, no registration claim, no adoption/fit claim.**
dxmax triple-gate evaluator remains **UNREGISTERED synthetic**
(offline3/4, untouched here). CPA remains **unknown**. B177 and
branch-chop/CDS 170+32 remain **NOT approved, 0 live**. AEIC repo
read-only reference (`prototypes/cpa_model.py` CPA definition);
not modified. Labels: [M] file-verified · [E] estimate · [P]
proposal · [U] unknown · [S] synthetic arithmetic.
Deliverables: this report · `sensitivity_sizing.py` ·
`cpa_telemetry.py` · `backlog.py` · `test_offline5.py`
(**11/11 pass**, plain python3 3.12, stdlib only) ·
`run_offline5.py` → `results.json` + `telemetry_sample.jsonl`
(generated) · `MANIFEST.sha256`.

**FAILs retained, unchanged:** REG C05 MC FAIL (tt σ 0.720 > 0.70 mV,
cold composed max60 1640 µV); fnoicor=1 SNDR ≈78.8 dB FAIL; 20 mV
FAIL; AZ FAIL; chV overshoot; DRT not converged (259 @iter4 [M],
231 unverified not cited); AFE fit unproven (R0 396.89 vs 330/297,
offline4); F5 preferred research, candB fallback, adoption HOLD;
flicker / freeze / KLayout / RD-012 / 3-hourly gates untouched.
PPA anchors unchanged: die 3.3×3.3, logic 1.037 mm², SRAM 3.109,
AFE 4.77 mW tt, FW 14,718 B / 1,666 B reserve [M, CURRENT_STATE].

## 1. Sensitivity-guided sizing prototype — synthetic method plumbing

Surrogate invented for this slice (log-vars W_in/W_fold/Cc/Itail;
margins gain/gbw/pm/sigma/power/area; quadratic+cubic saturation so
FD convergence is a real check). **Not a device model, not GF180,
not dxmax; no sensitivity value transfers to any real circuit.**
What is qualified is the plumbing a future approved live campaign
would need, failing-first:

- Normalised sensitivities S_ij = dm_i/dln x_j, central FD, exactly
  2·n = 8 counted evals per Jacobian — FD calls are not free and
  are charged to the same budget as line search (init 1 + fd 32 +
  line 4 = 37 total in the demo run [S]).
- Step-size convergence: |S(h=0.04) − S(h=0.02)| max = 4.8e-5
  against |S| ~0.5 [S] — nonzero (curvature present) and small;
  a live evaluator would need this check per operating point,
  since ngspice noise floors, not truncation, would dominate [P].
- Abstention fences (tested): non-synthetic provenance, zero
  budget, out-of-fence/nonfinite x, absurd FD step, and FD probe
  leaving the fence (refuses one-sided FD rather than silently
  biasing S — the fence-edge failure mode noted for the router in
  verification-backlog).
- Guided step = softmax-weighted worst-margin gradient, trust
  region 0.35 ln-units, backtracking acceptance on the true
  objective. From infeasible start (worst margin −0.557 [S]) it
  reached feasibility (worst +0.123) in **37 evals**; same-budget
  random baseline, 5 seeds, reached feasibility **0/5** (worst
  margins −0.156…−0.284) [S]. This is evidence the loop works on
  a smooth invented surface — **not** evidence about OTA sizing
  efficiency, and no eval-saving claim is made for live work.
- Ranking trap, quantified [S]: plain L2 sensitivity ranking puts
  Itail (1.14) and Cc (1.12) first — driven by unit slopes on
  non-binding power/gbw margins — while the binding margins
  (gain, sigma) are moved by W_in/W_fold. Unweighted sensitivity
  ranking is not attribution; the softmax binding-weighting is
  load-bearing. (Same lesson class as branch-chop flicker
  attribution: W-only scalings were degenerate, not causal.)

Next step if owner ever approves live use [P, not proposed as a
budget here]: register the evaluator form + fences first (dxmax
registration precedent), blind holdout, FD-noise-floor study on
decks. None approved; RD-012 HOLD unchanged.

## 2. CPA telemetry schema v0.1 — making "CPA unknown" machine-enforced

CPA = (C_char/N_reuse + C_opt + C_verify + C_human + C_fail) /
N_verified_valid [M definition, AEIC `cpa_model.py`]. Headline CPA
is unknown because human time is unrecorded; this slice turns that
from a reporting convention into a validator fence
(`cpa_telemetry.py`, stdlib, JSONL emit/read round-trip tested):

- Required per record: schema id, run/task, provenance
  (measured/estimated/synthetic/unknown), verdict, evals_by_kind,
  budget cap/used, n_candidates / n_verified_valid /
  n_false_accept, human_time_s (nullable), n_reuse, cost
  components each {value, provenance}, cpa.
- **Numeric CPA is rejected** unless every cost component is
  present with non-unknown provenance, human_time_s is recorded,
  and n_verified_valid > 0; claimed CPA must equal recomputed CPA.
  Synthetic records with numeric CPA must declare
  `cpa_basis=synthetic_illustrative`. n_verified_valid >
  n_candidates, eval-accounting leaks (Σ evals_by_kind ≠
  budget_used), and cap breach without declaration are all
  invalid (each fence has a failing-first test).
- Demo record (`telemetry_sample.jsonl`): this slice's synthetic
  run, 37 evals accounted by kind, n_verified_valid = 0
  (synthetic feasibility is **not** verified validity),
  human_time_s = null → `cpa: null` with 7 named unknown-reasons.
  That is the honest current state of every historical campaign
  too: spend is reportable, CPA is not.
- What would make CPA statable [P]: emit one record per approved
  run from now on (proposal O5-CPA-EMIT, §3) **and** an owner
  decision on human-time capture (who logs, granularity, agent vs
  owner time split). Retro-fitting human time to past campaigns
  would be fabrication; schema forbids it by provenance.

## 3. Smart-meter critical-path backlog update (security / manufacturing / DFT / calibration)

Delta over offline2-smart contracts, offline3-smart (D-31/chV/cal),
offline4 (area levers, POR v0.2). Graph encoded in `backlog.py`
(26 nodes, 32 edges, cycle-checked; durations [U] so chains are
ordinal, never calendar forecasts):

- **Freeze blockers computed, not asserted:** ancestors of FREEZE =
  {SEC-T, SEC-FIT, SEC-BOOT, SEC-PROV, DFT-SCOPE, CHOP, POR}.
  Two corrections vs intuition, both from the graph: (i) B177 →
  CAL-COLD blocks the **calibration flow**, not freeze signing
  (candB fallback exists; adoption ≠ freeze); (ii) SEC-NEG host
  tests can post-date freeze. Signing before SEC-T/DFT-SCOPE/
  CHOP/POR settle = paid re-freeze (offline2 coupling matrix,
  unchanged).
- **Longest ordinal chain** to tapeout-readiness:
  SEC-T → SEC-PROV → DFT-SCOPE → DFT-FEAS → MFG-SORT →
  TAPEOUT-READY (6 nodes). Security scope is on the critical path
  through provisioning/lock ordering into DFT test access — the
  DFT-lock ordering dependency is the coupling most likely to be
  discovered late [E]. Calibration chain (B177 → CAL-COLD →
  CAL-FLOW; SEC-CAL → CAL-FLOW; trim-store → CAL-TRIM → sort)
  and manufacturing chain (IO-PAD → MFG-PKG; ESD-EVID; BASELINE;
  FREEZE → DRT) are shorter ordinally but carry the [U] durations
  (foundry engagement A7/A8, DRT convergence) — ordinal length is
  not schedule risk, stated plainly.
- **Calibration dependencies sharpened since offline2:** cal flow
  now needs three independent inputs — cold pick (B177-gated),
  owner DC-drift gate value, and authenticated cal storage
  (SEC-CAL) — plus trim range from bandgap σ MC (CAL-TRIM,
  blocked; σ_Vref still [U]). Offline3 finding stands: HPF
  absorbs energy-path drift, digital cal absorbs static offset
  within ±3.5 mV class range, neither absorbs drift-over-temp —
  so CAL-DRIFT is a genuine owner gate, not paperwork.
- **Manufacturing/DFT unchanged in substance, re-sequenced:**
  DFT scope remains the cheapest freeze-visible decision with the
  most expensive late cost; trim storage pick couples security
  (OTP/eFuse = SEC node) to sort program; package/ESD/pad items
  (M1/E1/E2) remain paper-closable without live decks.
- **Bounded proposals, all NOT APPROVED** (caps copied from
  origin slices; unspent expires): B177 (177), CHOP170 (170+32),
  D31-1 (22), CHV-1 (66), M1 (36), M2 (4 synth/120 min), M3 (18
  behavioural), S1 (6 builds+3 suites), S3 (24 host cases),
  E1 (12 doc checks). New paperwork-only [P]: O5-SEC-TRACE
  (asset→control→test matrix, skeleton until SEC-T), O5-CAL-BUDGET
  (cal error-budget sheet, MC rows stay [U]), O5-DFT-COV
  (coverage-method memo, no % without a tool), O5-CPA-EMIT (wire
  §2 emit into next approved run; human-time capture is owner
  workflow decision). Each has cap + stop rule in `backlog.py`,
  validated by test (any `approved: true` fails the suite).

## 4. What this slice does / does not settle

Settled (offline): sensitivity-guided loop plumbing with counted
FD evals, convergence check and abstention fences, synthetic-only;
CPA schema/validator that refuses numeric CPA without recorded
human time + verified-valid denominator (CPA still unknown);
backlog graph with computed freeze blockers and ordinal critical
chain across security/manufacturing/DFT/calibration. Not settled:
any live sizing efficiency, dxmax registration, CPA value, SEC-T/
DFT/cal-drift picks, baseline D1–D4, fit — none claimed. Owner
queue unchanged: B177 and/or branch-chop 170+32 + flicker policy,
cold offset/cal pick, baseline record, D31-1/CHV-1, plus the
freeze-visible SEC-T/DFT-SCOPE/POR-numbers decisions §3 surfaces.
No live budget spent or proposed as approved in this slice.
