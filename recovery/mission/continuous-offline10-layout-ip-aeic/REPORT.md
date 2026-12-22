# Offline10-C — O1 double-count corrected ledger, O2/reserve, kickback evaluator, AEIC lesson

**Offline only. 0 live/ngspice/MC/builds, no push, no registry/production/
state mutation. NO FIT CLAIM, NO ADOPTION CLAIM, evaluator UNREGISTERED.**
F5 preferred research, candB fallback, adoption/architecture/freeze HOLD;
fnoicor=1, 20 mV, REG C05 MC FAIL retained. Labels [M]/[E]/[P]/[S]/[U].
Deliverables: this report · `analytic.py` → `results.json` ·
`test_offline10.py` **26/26 pass** · `AEIC_LESSON_REGRESSION_SPEC.md` ·
`proposal.json` · `MANIFEST.sha256`. Units kµm² unless stated. Anchors
cited, not re-derived: offline2 R0 rows, offline8 gap, offline9 O1/O2 +
kickback ceiling, GAP-CMP-04, AFE_AREA_REDUCTION O1/O2.

## 0. Findings

1. **O1 double-count is now an identity, not a flag [S arithmetic on E/M].**
   With pair P, REG layout increment R=1.58–2.53 [E from 633 µm² gate M],
   and inclusion flags vs R0: **relief vs R0 = pair_in·P − (1−reg_in)·R**;
   the uncorrected claim P−R overstates by **phantom = (1−pair_in)·P −
   reg_in·R**. Pair-OUT/reg-OUT: relief is **−1.58…−2.53** (REG *costs*
   vs R0) and phantom = the full pair (1k: 4–8; 350: 25–50). Pair-OUT/
   reg-IN: relief 0, phantom = P−R. Pair-IN/reg-IN is a nonphysical
   hybrid (R0 containing both F5 pair and REG increment). Only
   **1k pair-IN/reg-OUT** (relief 1.47–6.42, phantom 0, implied other-bias
   3–7 of the nominal 11 row) is arithmetically bookable vs R0 — and
   still gated on signed D1/D2 + adoption HOLD. Unsigned flags ⇒
   evaluator **ABSTAIN** (tested), so the ledger cannot silently book.
2. **The 350 branch is infeasible vs R0, not merely unbookable [S].**
   Pair 25–50 exceeds the entire bias row at *every* value in its stated
   range 2–20 (child > parent container). It therefore requires a
   restated baseline — under which the REG absolute total is
   **398.86–400.05** (pair-OUT reading, routing scaling), i.e. still
   68.9–70.1 over keepout 330 and 101.9–103.1 over reserve 297. The
   large P−R delta vs a physical F5-350 baseline (restated total bracket
   [421.89…428.14]–[446.89…459.39]) is real, but both endpoints are far
   over keepout; quoting the delta as gap relief was the illusion.
   Corollary: core rows alone routed = **383.14 > 330** — no bias-row
   lever, even deleting the whole row, closes the gap.
3. **Second accounting defect corrected: level mixing.** Offline2
   `baseline_variants` and the offline3 D2 draft added subtotal deltas
   flat to the routed total (350-OUT stated 421.9–446.9). Corrected
   totals are brackets **[fixed-routing … routing-scales]**: 350-OUT
   [421.89…428.14]–[446.89…459.39]; 1k-OUT [400.89…401.89]–
   [404.89…406.89]; REG-OUT [398.47…398.86]–[399.42…400.05]. Likewise
   offline9 quoted relief at ×1.25 only; every relief here is the
   bracket [×1.0, ×1.25] — which end is real is [U] until layout.
   (Prior stack tables also summed subtotal savings O1/O2/O3 with
   routing-point savings O5 at one level; do not reuse them as totals.)
4. **O2 vs reserve, honestly [E/S]:** required subtotal cut is
   53.51–66.89 (keepout) / **79.91–99.89 (reserve)**, bracket = routing
   model. Dummy pool 50.8 < 53.51, so O2 alone closes **neither**
   target at any sharing fraction — including rejected 100% deletion
   (relief bracket 50.8–63.5, residual keepout 3.39–16.09, reserve
   36.39–49.09). Geometry adjacency (11.04): relief 11.04–13.80,
   residual keepout **53.09–55.85**, reserve **86.09–88.85**. Best
   corrected stack (O1-1k bookable branch + O2 geometry): subtotal
   relief 12.51–17.46, total relief bracket 12.51–21.83, residual
   keepout **45.06–54.38**, reserve **78.06–87.38**. [U] rows excluded
   throughout; residuals are pool arithmetic, explicitly not fit.
5. **Kickback ceiling is a contract, now with a fenced evaluator
   [P/M/S].** Qmax = ΔV_allow·Cf2; at [P] 100 µV on Cf2=1 pF [M],
   **Q ≤ 0.1 fC** (~624 electrons; sensitivity 1 mV/fC). Allocation
   sensitivity [S]: 50/100/200/416/500 µV → 0.05/0.1/0.2/0.416/0.5 fC
   (416 µV = full 500 µV residual headroom over Day-2 84 µV max [M] —
   scenario, not an allocation); Cf2 ±20% [S, tolerance U] → 0.08–0.12.
   Measured Qkick remains **[U]** — the tightest unmeasured comparator
   number (offline9). Evaluator (§2) abstains on [U]/dimension/fence/
   definition gaps; a synthetic PASS is declared-input arithmetic only.
6. **AEIC lesson (§3 / spec file):** baseline-identity + level-tagging +
   container-feasibility + absolute-endpoint checks are reusable
   regression classes for every AEIC evaluator/ledger, with mutation
   tests that must fail. This slice is the worked instance.

## 1. Corrected ledger (auditable form)

R0: core subtotal 306.509 (bandgap 75 [U] · decap 24 · Int1 72.072 [M] ·
Int2 27 · OTA×6 73.437 · comparator 15 [U] · switches 20) + bias row
11.0 nominal (2–20, contents [U]) = subtotal 317.509, routed ×1.25 =
**396.89** vs keepout 330 (gap 66.89) / reserve 297 [P] (gap 99.89).
Every entry in code carries level (subtotal|total), label, in-R0 flag
(True/False/None=[U]), source; invalid level/flag/nonfinite raises.

| Branch (pair/reg in R0) | Relief subtotal | Phantom in P−R claim | Status |
|---|---:|---:|---|
| 1k IN/OUT | **+1.47…+6.42** | 0 | only bookable branch; D1/D2+adoption gated |
| 1k OUT/OUT | −2.53…−1.58 | 4–8 | REG costs vs R0 |
| 1k OUT/IN | 0 | 1.47–6.42 | no relief vs R0 |
| 1k IN/IN | +4…+8 | −2.53…−1.58 | hybrid, nonphysical |
| 350 IN/* | +22.47…+50 | — | **infeasible**: pair > row max 20 |
| 350 OUT/OUT | −2.53…−1.58 | **25–50** | phantom = full pair |
| 350 OUT/IN | 0 | 22.47–48.42 | no relief vs R0 |
| unsigned | ABSTAIN | — | no booking possible |

Total-level relief = bracket [subtotal, ×1.25·subtotal] (ordered for
costs). Restated-baseline totals: `results.json:restated_baselines`.
What signing D1/D2 now decides, precisely: whether the 1k IN/OUT row
above may be booked (worth ≤8.02 total relief at the scaling end) —
the 350 question no longer affects R0 relief at all; it only restates
how far over keepout the F5 baseline sits. That is a smaller, honest
decision than offline9's framing.

## 2. Comparator kickback contract evaluator [UNREGISTERED]

Form ΔV_int2 = Qkick/Cf2 (GAP-CMP-04). `kickback_ceiling(dv, cf)` and
`kickback_evaluate(q, cf, dv, q_definition=...)` in `analytic.py`:

- **Dimensional:** inputs are `(value, unit)` tuples only — bare numbers
  rejected (fC↔pC is a 1000× error class); units C/pC/fC, F/pF/fF,
  V/mV/µV with dimension check; wrong dimension ⇒ ABSTAIN.
- **No silent defaults:** ΔV_allow and Cf2 must be declared (the [P]
  100 µV / [M] 1 pF are caller-passed, not baked in); Q=None ([U]
  measured) ⇒ ABSTAIN. Extra kwargs, bool/NaN/inf/str, non-positive
  Cf2/ΔV, outside [P] plausibility fences (Q ≤1 nC, Cf2 10 fF–100 pF,
  ΔV 1 µV–10 mV — wide, owner to freeze, not specs) ⇒ ABSTAIN.
- **Definition fence:** only `single_ended_into_cf2` accepted;
  differential kickback conversion is [U] ⇒ ABSTAIN. Signed Q judged
  by magnitude, sign preserved in output. Boundary inclusive with
  1e-12 relative numerical tolerance only (0.1 fC PASS, 0.100001 FAIL,
  tested). Derivatives: ∂ΔV/∂Q = 1/Cf2 = 1 mV/fC at 1 pF.
- **Scope fence:** PASS = "declared Q satisfies declared budget" —
  never measured kickback or comparator evidence. Context for any
  future measured claim (Vid, clock slope, corner, OTA Zout model,
  precharge state) is [U] and listed in every result. Registration
  still needs owner order pick + separate live budget (C3 ≤30 decks
  cited offline9, not re-proposed); RD-012 HOLD unchanged.

Synthetic evidence: 11 kickback tests (ceiling, boundary±ε, sign, unit
conversions 0.0001 pC=0.1 fC / 1000 fF=1 pF / 0.1 mV=100 µV, dimension
mismatch, adversarial inputs, definition/extra-kw fences, scope label,
sensitivity table). No measured Q exists to evaluate — by design the
headline call returns ABSTAIN.

## 3. AEIC reusable lesson (summary; full spec in spec file)

Five checks, each born from a real defect in this programme, each with
a mutation that must fail: **(L1) baseline identity** — subtract only
content the baseline contains (phantom-credit formula); **(L2) level/
unit tagging** — subtotal vs total, fC vs pC, conversion model explicit
or bracketed; **(L3) container feasibility** — child ≤ parent row;
**(L4) absolute endpoint** — report both endpoints, not only the delta
(REG ≈399 regardless of branch); **(L5) abstain on [U]** — unknown
flag/budget/definition ⇒ typed ABSTAIN, never a default. Regression
spec `AEIC_LESSON_REGRESSION_SPEC.md` gives IDs, fixtures, expected
verdicts and mutants for reuse in future RD slices (paperwork only;
no registry mutation, RD-012 HOLD).

## 4. Owner inputs / proposals (none approved, 0 spent)

See `proposal.json`: O10-D1D2-SIGN (now scoped to the 1k IN/OUT branch
only), O10-KICKBACK-BUDGET (freeze ΔV allocation + Cf2 tolerance +
Q definition before any live deck), O10-AEIC-LESSON (adopt L1–L5 as
regression gate for future evaluators, in a future RD slice).
Unchanged gates: adoption/architecture/freeze HOLD, B-v2/flicker
policy A interim, foundry query unsent, KLayout, RD-012, 3-hourly paused.
