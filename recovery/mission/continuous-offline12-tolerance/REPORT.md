# Offline12 — tolerance-fence redesign proposal (after R diagnostic G3 FAIL)

**Offline only: 0 simulator/live/push. Proposal only, nothing approved.**
Basis [M]: cap8 spent 7/8, G0 partial/G1/G2 PASS, **G3 FAIL** — tight
tolerance (reltol=1e-5 abstol=1e-12 vntol=1e-7, tran maxstep 0.1n) even
shift 0.626/0.503/0.335/0.119 µV vs 124.6 µV at default tolerance;
numerical/model-region sensitivity declared. **F6 FAIL retained
permanently, Phase B147 HOLD, limits Q/D/tail/budget 500/500/50/50 µV
unchanged, adoption/architecture/freeze HOLD, F5 preferred research,
candB fallback, fnoicor=1/20 mV/tt σ FAILs retained.** PPA unchanged:
die 3.3×3.3 mm, logic 1.037, SRAM 3.109 mm², AFE 4.77 mW, FW 14,718 B,
CPA unknown. Machine form `proposal.json`; synthetic tests
`test_proposal.py`. Labels [M] measured · [D] derived · [E] estimate ·
[U] unknown.

## 1. What G3 does and does not establish

Establishes [M/D]: the 124.6 µV even-step shift on F5_hot is a property
of the extraction measurement chain at default tolerance, not evidence
of a physical threshold in C05; tight deck e_long agrees with the
default-tolerance base+plus line to ≤0.63 µV. Does **not** establish:
(a) that TOL-1 (below) is converged — only one tight point exists, on
one row, one Vinj, compared against a default-tolerance line, with no
TOL-1 base/+ decks; (b) Q/K/m/E_comb values or verdicts at TOL-1 on any
gated/control row; (c) which element of the tight bundle (reltol /
abstol / vntol / maxstep) removed the shift; (d) behaviour inside MC
draws. Adopting tight settings as "truth" without a convergence fence
would repeat, in mirror image, the default-tolerance mistake.

## 2. Mandated tolerance settings (the fence)

**TOL-1, mandated as one tested bundle** for every deck whose
e/Q/K/m/E_comb enters an SC-extraction gate (base, injection, null, MC):

```
.options reltol=1e-5 abstol=1e-12 vntol=1e-7
.tran 0.5n 3.9432e-05 0 0.1n uic
```

Rules: (i) no mixing tolerances within a row/campaign — K, m, E_comb
from mixed-tolerance decks are void; (ii) no decomposition and no
added solver options (trtol/gmin/method/…) — any change is a new
untested bundle needing a fresh proposal; (iii) scope is the SC
extraction chain only — AC/noise/DC/OP campaigns keep their own
settings until separately qualified (blanket re-running would
complicate unrelated evidence at ~5× wall, §5); (iv) provenance:
deck-diff whitelist title/comment/Vinj/Xota/write/.options/.tran only,
ngspice version + model/deck hashes recorded, extraction asserts the
raw column name equals `v(out)` before reading (cap8 column-index
defect lesson; re-extraction of an existing raw costs 0).

**TOL-2 ultra (convergence check only, never a substitute setting):**
reltol=3e-6 abstol=3e-13 vntol=3e-8, maxstep 0.05n. If TOL-1 vs TOL-2
disagree beyond gate T1, the answer is STOP and redesign — not silent
adoption of TOL-2.

## 3. Requalification scope: controls are mandatory, claim stays C05-only

C05-only requalification (offline11 option C shape, cap6 at default
tolerance) is **not sufficient** now: C05 tt/cold showed no shift even
at default tolerance (≤0.31 µV [M]), so C05-only decks cannot prove the
tolerance fence works where it bites; Q verdict invariance at TOL-1
for MUST-PASS/MUST-FAIL controls is unknown; and MC draws may enter
hot-like level regions. Conversely the **claim** if all gates pass
stays narrow: C05 tt/cold gated extraction at TOL-1 only; hot MC and
candB/F5 MC explicitly unclaimed; per-draw abstain-and-report (never
pass) if H/L levels leave the validated envelope.

### Recommended option T19 — exact cap 19, contingency 0

Stage T-A first (convergence + sensitivity control; gates T1/T2 stop
before gated spend), then T-B. Order is the deck order in
`proposal.json` (19 decks, unique names, asserted by tests):

| stage | decks | purpose |
|---|---|---|
| T-A (5) | F5_hot base, +0.5 mV @TOL-1; F5_hot −0.5 mV @TOL-2 (vs cap8 deck7 TOL-1, reused hash-verified, 0 new); C05_cold base @TOL-1 and @TOL-2 | TOL-1-internal shift/m on the only sensitivity-demonstrating row; convergence on that row + gated cold row |
| T-B gated (5) | C05_tt base, ±1.493502 mV; C05_cold ±2.256561 mV (base in T-A), all @TOL-1 | d = Vos_gate: E_comb with **no extrapolation** (stronger than A′ d=0.5) |
| T-B controls (9) | candB_tt base/±0.5; F5_tt base/±1 (never-run holdout); F5_cold, candB_cold, candB_hot base, all @TOL-1 | candB diagnostic fences; holdout; F4 MUST-PASS/MUST-FAIL verdict invariance at TOL-1 |

Alternatives: **T0 stop cap0** (honest default, qualification path
closed); **T10 minimal cap10** (T-A + C05 only — no F4 invariance, no
holdout, no candB; Phase B **not** licensed by it, not recommended);
blanket all-campaign TOL-1 rejected (§2iii).

## 4. Gates and stop (pre-registered, none weaker than A′/offline11)

- **T0 provenance** (§2iv) before any spend; fail = 0 spent.
- **T1 convergence:** max_j |e_TOL2 − e_TOL1| ≤5 µV on F5_hot −0.5 mV
  **and** C05_cold base; |ΔD|, |Δtail| ≤5 µV. (5 µV = 10% of the 50 µV
  extraction budget [D]; observed tight residual ≤0.63 µV [M].)
- **T2 control shift fence:** F5_hot @TOL-1 m_max ≤5 µV (≡ shift
  ≤10 µV, offline11 F6′), and Q >500 µV MUST-FAIL retained — a verdict
  flip here stops everything for reinterpretation.
- **T3 gated C05 tt/cold:** F1 within-parity range ≤5%, F2 ≤50 µV,
  m_max ≤5 µV, F5 shifted-Q ≤50 µV, E_comb ≤50 µV at Vos_gate with no
  extrapolation term, Q/D ≤500, tail ≤50 µV.
- **T4 controls/holdout:** F5_cold/candB_cold Q ≤500, candB_hot
  Q >500; F5_tt holdout F1 ≤5% and m_max ≤5 µV; candB_tt fences
  diagnostic-reported only — its known pooled-parity failure is not
  gated, and improvement at TOL-1 does not retro-pass anything.
- **Stop:** first stopping-gate FAIL stops all remaining decks, spent
  counted, unspent expires, no carry-over, no result retry, no
  tolerance tuning inside the cap, no threshold edits. F6 FAIL and
  Phase B147 HOLD stand whatever the outcome of T19 itself.

Counting: every invocation = 1, pre-incremented, including failures;
contingency 0 (extraction defects are cured by re-reading the raw at
0, as in cap8; an infrastructure failure counts and the campaign
stops for a fresh decision).

## 5. Cost

T19: 19 evals. Wall [E]: tight deck measured 34.748 s vs 6.8–8.1 s
default on F5_hot (~5×) ⇒ ~11 min serial if tt/cold TOL-1 decks are
similar [U — unmeasured]; TOL-2 decks slower [U]. The durable cost is
structural: **every future SC-extraction/MC deck pays ~5× wall**
forever under the fence. Phase B147 at TOL-1 ≈ 147×35 s ≈ **86 min
serial [E]** vs ~17 min default-class; parallelisation not assumed.

## 6. Phase B147 conditions (all required, none automatic)

1. T1–T4 all PASS under a fresh owner approval of T19 exact
   decks/gates/stop.
2. Separate fresh owner approval for B147, deck composition restated
   in that approval and re-priced at TOL-1 wall.
3. Every B147 deck at the mandated TOL-1 bundle; no
   default-tolerance deck enters any gate.
4. Level-envelope abstain rule pre-registered; abstentions reported,
   never counted as pass.
5. σ pass odds (~17% both-σ [E]) and fnoicor=1/20 mV/tt-σ FAILs
   unchanged — T19 buys extraction qualification only, not adoption.
6. Adoption/architecture/freeze HOLD; F5 preferred research, candB
   fallback.

## 7. Risks

- **TOL-1 unconverged** (T1 fails): fence redesign restarts; spent
  T-A decks still bound the sensitivity, but no gated claim survives.
- **Tight ≠ true:** TOL-1 may smooth a genuine BSIM model-region
  discontinuity rather than remove error; foundry/model validation
  (flicker policy C) remains a separate open item — T19 does not
  disposition it.
- **Draw-level sensitivity:** convergence on 2 rows does not prove
  every MC draw; envelope abstention bounds, not eliminates, this.
- **Marginal-verdict flips at TOL-1:** none expected (archived margins
  ≥176 µV hot MUST-FAIL, ~464 µV cold MUST-PASS [M]) but T2/T4 treat
  any flip as a stop, not a pass.
- **Cost creep:** 5× wall on all extraction/MC work; pressure to
  quietly revert to default tolerance must be treated as a fence
  breach, not an optimisation.
- **Post-hoc temptation:** fences above are registered before spend;
  F6 stays FAIL in the record even if T19 passes cleanly.

## 8. Approval wording (verbatim, if owner chooses T19)

> Approve tolerance-fence T19 cap19 contingency0 exact decks/gates/stop
> as continuous-offline12-tolerance REPORT.md; TOL-1 bundle mandated
> for SC extraction, F6 FAIL retained, Phase B147 HOLD pending fresh
> decision, limits 500/500/50 unchanged, unspent expires no carry-over.

Default if no approval: T0 — nothing runs, Phase B147 stays HOLD.
