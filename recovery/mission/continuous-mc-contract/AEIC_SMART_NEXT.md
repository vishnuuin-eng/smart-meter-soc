# AEIC lesson + smart-meter next — MC contract must separate offset from settling (2026-12-22, offline only)

**Status: CONDITIONAL / OWNER_APPROVAL_REQUIRED. No live simulation run for this
note, no new decks, no budget spent, no registration claim.** Evidence is an
offline Python recomputation over the already-executed REG C05 MC draws in
`../continuous-reg-cold-exec/results.json`
(sha256 `ee3de9d42001481f0259ce60b5aa4e8886cfebc94cddd19f4eae6c3f607ecec8`;
tt seeds 20261222001–060, cold ss+V3.0+T−40 seeds 20261222101–160, n=60 each).
Adoption HOLD, F5 preferred research, candB fallback, CPA **unknown**
(human time unrecorded — do not state a CPA number).

## 1. The reusable AEIC lesson

> **An MC acceptance metric that mixes a quasi-static offset term with a
> dynamic settling term will fail (or pass) for the wrong reason, and a solver
> optimising it will chase the wrong knob.** Every AEIC MC contract must
> pre-register three separately-gated quantities — (a) systematic
> (deterministic, corner-driven) offset, (b) random (mismatch) offset
> distribution, (c) dynamic settling residual with offset removed — plus the
> composed end metric only as a derived, labelled quantity. If the composed
> metric is gated, its budget must be shown arithmetically reachable from
> (a)+(b)+(c) *before* any deck is spent.

REG C05 is the worked counterexample [M, recomputed offline]:

| Quantity | tt | cold ss+V3.0+T−40 |
|---|---:|---:|
| Offset mean / sample σ (mV) | +0.080 / 0.720 | −0.522 / 0.954 |
| Deterministic (no-mismatch) offset (mV) | ≈0.000 | −0.662 |
| dxmax mean / max60 (µV) | 394.3 / 1244.2 | 592.7 / 1640.4 |
| Draws dxmax > 500 µV | 18/60 | 33/60 |
| corr(\|offset\|, dxmax) | 0.9995 | 0.9997 |
| Signed slope dx₀ vs offset (µV/mV) | +666.6 | +666.7 |
| Signed slope dx₁ vs offset (µV/mV) | −666.6 | −666.6 |
| Intercepts dx₀/dx₁ at zero offset (µV) | +6.8 / −10.7 | +9.0 / −14.8 |
| Residual after offset-term removal, max (µV) | 0.38 | 0.98 |

Reading: dxmax ≈ 666 µV per mV of |offset| (corr 1.00) and the true dynamic
residual is ≲15 µV. The pre-registered gate "cold MC dxmax max60 and
mean+3σ ≤ 500 µV" was therefore arithmetically unpassable for *any* variant
in this offset class before a single MC deck ran: random σ alone
(0.954 mV cold × 666 ≈ 636 µV, 1σ) exceeds the whole 500 µV budget, and the
systematic cold offset (−0.662 mV → 432 µV deterministic) consumes most of it
before mismatch is added. Bias mismatch was not the driver (nb σ 1.4–1.7 mV).
The FAIL is retained exactly as pre-registered; what was wrong was the
contract's composition, discovered only after 120 decks. That is the defect
class AEIC must prevent at contract-writing time, in any topology/PDK.

Corollaries for AEIC generally:
1. **Reachability check first.** For any composed MC gate, publish
   `budget ≥ K·(|Vos,sys| + k·σVos,rand) + |dyn|` with K, k, σ sourced or
   labelled [E]; if it does not close on paper, the gate is a contract defect,
   not a circuit result — fix the contract (owner decision) before spending.
2. **Never let one number carry two mechanisms.** Offset (systematic vs
   random), finite-gain error, dynamic settling, charge injection, and noise
   get separate rows, separate limits, separate owners. A composed row may be
   reported, never silently substituted for the rows.
3. **Systematic ≠ MC mean.** Deterministic offset and MC mean differ by
   sampling error (here cold −0.662 vs −0.522 mV, ≈1.1 SE at n=60) and by
   extraction definition. Record both; gate each against its own limit;
   state n and σ uncertainty (tt σ 0.720 vs 0.70 mV limit is marginal at
   n=60 — FAIL as written, but the contract should pre-state whether the
   gate is on sample σ or on a confidence bound).
4. **Extraction is part of the contract.** "Settling error" must say whether
   offset is included, removed per-draw, or removed as ensemble mean — the
   three differ here by ~600 µV. Changing extraction after seeing data is a
   new contract, owner-approved, with the old FAIL retained.

## 2. Equation / evaluator spec — `dxmax(offset, gain, Cs/Cf)` [UNREGISTERED]

Spec only. **Not registered** in the AEIC equation registry, no registry
mutation, no claim of validity beyond the fixture below. Registration would
require the failing-first tests of §3 to pass in code *and* a blind holdout
under a separately approved budget (none approved; MC203 not approved/run).

### 2.1 Model form [E — empirical, one validated point]

Signed per-step error for step parity j ∈ {0,1}:

```
dx_j  =  s_j · K(r, A) · Vos,total  +  c_j        s_0 = +1, s_1 = −1
dxmax =  max( |K·Vos + c_0|, |−K·Vos + c_1| )
K(r, A) = [1/(1+r)] · [A / (A + 1 + r)] ,  r = Cs/Cf ,  A = DC gain (linear)
Vos,total = Vos,sys(corner) + Vos,rand(draw)      (never collapse the two in reporting)
c_j = dynamic/asymmetry intercept per parity, caller-supplied per corner
```

At the single validated point r = 0.5, A ≈ 69–70 dB: K = 0.666·0.9995 ≈
0.666, matching the measured 666.6 µV/mV; c₀/c₁ = +6.8/−10.7 µV (tt),
+9.0/−14.8 µV (cold). Honest limits: the `1/(1+r)` dependence and the
finite-gain factor are *candidate forms*, not measured — the fixture varies
neither r nor A enough to identify them (A term < 0.4 µV/mV across all rows).
They are written so a future approved sweep can falsify them, not because
they are known.

### 2.2 Evaluator contract (AEIC house style, cf. `prototypes/continuous_offline2/unregistered_evaluators.py`)

```
dxmax_sc_offset(vos_sys: Q[V], vos_rand: Q[V], gain_db: Q[dB],
                r: Q[1], c0: Q[V], c1: Q[V]) -> Result | Abstain
Result = {dxmax_uv, dx_signed_uv[2], k_uv_per_mv, vos_total_mv,
          label: "UNREGISTERED", fixture: "REG-C05-MC120"}
```

Fences — abstain (typed reason, never extrapolate, never return a number):
- `NONFINITE`/`MISSING`/`DIMENSION`: NaN/inf, absent input, wrong dimension
  (offset/intercepts must be volts; r dimensionless; gain explicitly dB —
  a bare linear gain abstains rather than guessing).
- `OUT_OF_FENCE`: r ≠ 0.5 (±0.01) — unvalidated; gain < 60 dB or > 80 dB —
  gain dependence unidentified; |Vos,total| > 2.5 mV (fixture max ≈2.46 mV
  implied by dxmax 1640 µV); |c_j| > 50 µV (outside observed dynamic class).
- `REGIME`: caller asserts chopping/AZ/CDS active, multibit DAC, or a
  different extraction definition — offset term is then not this equation;
  abstain and route to the (future) chopped-offset evaluator.
- Output is an *estimate of the composed metric*, labelled as such; it must
  also return the three separated components (systematic term, random term,
  dynamic intercepts) so a router cannot optimise the sum blind.

## 3. Failing-first regression spec (existing draws as fixture, no new sim)

Fixture: `../continuous-reg-cold-exec/results.json` `phase4_mc.{tt,cold}`
(120 draws; per-draw `offset_mv`, `dx_err_uv[8]`, `dx_err_absmax_uv`,
`seed_id`), pinned by the sha256 above. Tests are pure offline Python
(json + statistics); any test needing ngspice is out of scope and must fail
collection, not silently skip.

Write these tests first; each must FAIL against a stub/absent evaluator and
against the naive models named, then pass against §2:

1. `test_fixture_identity` — sha256, n=60+60, seed ranges exact; a mutated
   fixture fails (guards against silent fixture drift).
2. `test_signed_slope` — per condition/parity OLS slope within
   666.6 ± 3 µV/mV, intercept within ±2 µV of §1 table, residual max ≤ 1.5 µV.
   Fails for K = r (=0.5) and K = 1+r (=1.5) naive forms.
3. `test_dxmax_prediction` — evaluator dxmax vs fixture dxmax: max abs error
   ≤ 25 µV, mean abs error ≤ 15 µV, both conditions, using per-draw offset
   and condition intercepts. (Offline check of the closed form gave
   mean err ≈9–15 µV for K·|Vos| alone; the parity-intercept form must do
   at least as well; offline closed-form check: parity form max err
   0.42 µV tt / 0.99 µV cold, mean 0.15/0.31 µV — thresholds above are
   deliberately loose, tighten only with the test in code.)
4. `test_separation` — evaluator returns systematic/random/dynamic terms
   separately; composed value equals their stated composition; feeding
   Vos,sys=−0.662 mV, Vos,rand=0, cold intercepts reproduces deterministic
   432.5 µV within ±25 µV.
5. `test_reachability_gate` — contract checker flags the historical gate
   (500 µV vs K·(|−0.662|+3·0.954)+15 ≈ 2360 µV) as UNREACHABLE, and passes a
   synthetic reachable gate; this is the regression for the actual defect.
6. `test_fences_abstain` — r=1.0, gain=40 dB, |Vos|=5 mV, NaN, offset passed
   in mV-as-volts dimension error, chopped-regime flag: each abstains with
   the §2.2 reason code and returns no numeric dxmax.
7. `test_no_registration_claim` — result label is `UNREGISTERED`; importing
   the evaluator does not mutate any registry file (hash before/after).
8. `test_statistics_honesty` — reported σ states sample-vs-population and n;
   σ confidence interval at n=60 is emitted alongside any σ gate verdict.

Pass criteria to *propose* registration later (not claimed here): 1–8 green
in the research repo, plus blind holdout on draws not used to fit K/c
(owner-approved budget; currently none). Until then: UNREGISTERED.

## 4. Smart-meter backlog — critical-path update (delta, no gate changes)

Nothing below changes a gate status; it re-orders by dependency. Adoption
HOLD, F5 preferred research, candB fallback, 3-hourly job paused,
RD-012 HOLD, MC203/AZ60/blind-18 unapproved.

| # | Item | State [M] | Blocks | Next step / owner |
|---|---|---|---|---|
| 1 | **MC contract disposition** | C05 deterministic PASS (cold 432.5 ≤450 µV, PM ≥28.3°, SNDR f0 87.45–88.33 dB, 0.4944 mW, 5337 µm²); MC FAIL offset-dominated (§1) | Adoption (A1), any further MC spend | **Owner decision**: split gate per §1 (sys / rand-σ / offset-removed settling) or accept composed FAIL; no new MC budget until decided. Offline §3 tests can proceed without approval. |
| 2 | **Flicker fnoicor=1** | FAIL retained, 78.26–79.40 dB (C05); sizing-only closure PPA-implausible, chopping the only credible f1 closure | SNDR signoff, freeze confidence | Owner: foundry fnoicor semantics/silicon-correlation policy vs chopping/AZ campaign (AZ60 unapproved). Do not re-litigate per-variant. |
| 3 | **20 mV input** | FAIL retained, 67.40–68.28 dB every variant | Spec compliance claim | Owner: is 20 mV a customer/regulatory spec or a provisional test amplitude? Transistor-level spec first; no re-spec by assertion. |
| 4 | **RTL freeze unsigned** (D-32) | Candidate verified 33/33 hashes; form UNSIGNED, owner-only | A0 routing, resynthesis, D-25 netlist staleness | Owner signs or defers; DFT/SEC/POR scope decisions are freeze-visible — decide before signing or pay re-freeze (see `continuous-offline2-smart/04`). |
| 5 | **Routing 259** (D-02) | 259 violations @iter4 preserved [M]; 231 UNVERIFIED — do not cite; convergence to zero unproven | Digital signoff, die/PPA closure | Only after freeze + resynth (A0, 240 min cap, separately authorised). No routing launch from this note. |
| 6 | **chV startup** | Overshoot 332–407 mV @1 µs ramp reported under G0(i), five supply-fed channels gated PASS (≤49.1 mV); bandgap-fed chV root cause separate; no latch, finals in-window | Startup signoff, bandgap/bias adoption | Bounded bandgap-startup/chV-feed proposal (offline prep OK); execution needs its own approval. Not fixable by nb-arm choice. |

Critical path in one line: **owner MC-contract disposition (1) and flicker
policy (2) gate analog adoption; freeze signature (4) gates routing (5);
(3) gates any compliance claim; (6) gates startup signoff** — all six are
decision- or approval-bound, none is compute-bound, so offline prep (§3
tests, proposals, layout planning) is the only authorised motion until the
owner dispositions land. PPA context unchanged: die 3.3×3.3 mm, AFE ≈4.77 mW
class, CPA unknown.

## 5. What this note does not do

No simulation, no deck, no registry edit, no repo push, no gate redefinition,
no adoption, no CPA figure, no claim that §2 generalises beyond r=0.5 /
high-gain / unchopped SC integrators. Historical FAILs (MC, fnoicor=1,
20 mV) retained verbatim.
