# AEIC reusable lesson + regression spec — baseline identity, level tagging, abstention

**Paperwork only. UNREGISTERED, no registry/production mutation, RD-012
HOLD, 0 live.** Worked instance: offline10-C (`analytic.py`,
`test_offline10.py` 26/26). Purpose: any future AEIC evaluator, ledger,
or sizing claim must pass L1–L5 before its numbers are quoted. Each
lesson names the real defect that created it, the invariant, and a
mutation test that must FAIL (a check that cannot fail is not a check).

## Lessons

- **L1 Baseline identity.** A delta may be subtracted from a baseline
  only for content that baseline contains. Every quantity carries
  inclusion flags vs its named baseline; phantom credit =
  claimed − actual relief must be computed and reported.
  *Defect:* O1 P−R booked vs R0 that may not contain the pair
  (phantom up to 50 kµm², offline9→10). *Invariant:*
  relief = Σ(included deletions) − Σ(excluded additions).
- **L2 Level/unit tagging.** Every quantity declares its level
  (subtotal vs routed total; gate vs layout; fC vs pC) and conversions
  between levels name their model — or report the bracket when the
  model is [U] (routing fixed vs scaling: [×1.0, ×1.25]).
  *Defects:* subtotal deltas added flat to routed totals (offline2/3);
  stack tables summing subtotal + routing-point savings; bare-number
  charge inputs (1000× fC/pC class). *Invariant:* no arithmetic
  between levels without an explicit, labelled conversion.
- **L3 Container feasibility.** A claimed child content must fit its
  parent row/range; child > parent ⇒ branch infeasible, not merely
  unbookable. *Defect:* 350 pair 25–50 inside bias row 2–20.
  *Invariant:* implied remainder (parent − children) ≥ 0 at every
  stated range point, or the branch is rejected with reason.
- **L4 Absolute endpoints.** Report both endpoints of a delta in
  absolute terms vs the governing constraint, not only the delta.
  *Defect:* "REG saves 22–48" hid REG ≈399 vs keepout 330 in every
  branch. *Invariant:* endpoint values + constraint + residual appear
  wherever a saving is quoted.
- **L5 Abstain on [U].** Unknown flag, budget, definition, or context
  ⇒ typed ABSTAIN with named missing item; never a silent default,
  never zero-by-default. *Defects:* unsigned D1/D2 booked by
  assumption; [P] 100 µV kickback budget at risk of hardening into a
  spec; differential-vs-single-ended Q undefined. *Invariant:*
  removing any declared input changes PASS/FAIL to ABSTAIN.

## Regression spec (fixtures from offline10; reuse verbatim)

| ID | Check | Fixture | Expected | Mutant that must fail |
|---|---|---|---|---|
| REG-L1-01 | phantom formula | P=50,R=1.5825,pair OUT,reg OUT | relief −1.583, phantom 50 | flip pair_in ⇒ relief +48.4 (must differ) |
| REG-L1-02 | bookable branch | P=8,R=1.5825,IN/OUT | relief 6.418, phantom 0 | drop R term ⇒ 8.0 |
| REG-L1-03 | hybrid flag | IN/IN | hybrid=True, phantom −R | treat as physical F5 |
| REG-L2-01 | routing bracket | relief 10 | [10.0, 12.5] ordered | quote ×1.25 only |
| REG-L2-02 | dimension fence | Q=(0.1,"pF") | ABSTAIN | accept bare/wrong unit |
| REG-L2-03 | unit conversion | 0.0001 pC, 1000 fF, 0.1 mV | Qmax 0.1 fC PASS boundary | fC/pC factor 1000 error |
| REG-L3-01 | container | P=25 in row [2,20] | infeasible any row | clamp remainder at 0 |
| REG-L4-01 | endpoint | REG pair-OUT total | 398.86–400.05 > 330 stated | quote delta only |
| REG-L5-01 | unknown flag | pair_in=None | ABSTAIN, relief None | default True |
| REG-L5-02 | unknown budget/Q | dv or Q omitted | ABSTAIN | default 100 µV / Q=0 |
| REG-L5-03 | definition | q_definition=differential | ABSTAIN | assume single-ended |
| REG-L5-04 | adversarial | NaN/inf/bool/str/extra-kw | ABSTAIN each | NaN comparison fall-through |
| REG-BND-01 | boundary | Q=0.1 fC / 0.100001 fC @100 µV,1 pF | PASS / FAIL | tolerance ≥1e-5 relative |

## Evaluator template (for future RD slices, owner-gated)

Required fields per evaluator: equation + status (UNREGISTERED until
holdout passes) · inputs as (value, unit, provenance label) with
dimension + plausibility fence [P, owner-frozen] · definition fence
for ambiguous quantities · derivatives · abstain codes (typed, named
missing item) · scope sentence ("declared-input arithmetic only" vs
measured claim + required context list) · synthetic boundary/adversarial
tests incl. one mutant per L1–L5 · holdout plan (fit set vs blind set,
identical conditions, FAIL rows preserved). Registration, live budgets,
and fence values remain owner decisions; this spec authorises none.
