# continuous_offline3 — UNREGISTERED dxmax SC-offset evaluator (offline only)

**Status: UNREGISTERED. No registry mutation, no registration claim, no
live/ngspice/MC simulation, RD-012 HOLD, production repo untouched,
adoption HOLD.** Spec: `mission/continuous-mc-contract/AEIC_SMART_NEXT.md`
§2–3 (2026-12-22). Evidence: [M] existing REG C05 MC draws / [E] model
form; CPA **unknown** (human time unrecorded — no CPA number stated).

## What this is

REG C05 MC failed offset-dominated: `dxmax ≈ 666 µV/mV · |Vos|`
(corr ≈1.00), true dynamic residual ≲15 µV — a contract-composition
defect, not a settling result. This slice implements, offline:

- `dxmax_sc_offset.py` — unregistered evaluator
  `dx_j = s_j·K(r,A)·(Vos,sys+Vos,rand) + c_j`,
  `K = [1/(1+r)]·[A/(A+1+r)]`, returning the composed estimate **and**
  separated systematic / random / dynamic terms. Fences abstain with
  typed reasons (`NONFINITE|MISSING|DIMENSION|OUT_OF_FENCE|REGIME`),
  never extrapolate: r≠0.5±0.01, gain outside 60–80 dB or not explicit
  dB, |Vos,total|>2.5 mV, |c_j|>50 µV, mV-as-volts / bare numbers,
  chopping/AZ/CDS/multibit regime or non-legacy extraction.
- `check_reachability()` — publish-before-spending MC-contract checker:
  `budget ≥ K·(|Vos,sys| + k·σ_rand) + |dyn|`, else `UNREACHABLE`
  (contract defect, fix contract before spending — owner decision).
- `sigma_report()` — σ with n, sample (ddof=1) vs population (ddof=0)
  basis, and χ² confidence interval emitted alongside any gate verdict.
- `test_dxmax_sc_offset.py` — the 8 failing-first tests of §3, pure
  Python against the pinned fixture
  (`../continuous-reg-cold-exec/results.json`, sha256
  `ee3de9d4…ecec8`, tt+cold n=60+60). Missing/mutated fixture fails,
  never skips. Naive `K=r` and `K=1+r` are asserted to fail the same
  slope/prediction thresholds.
- `run_fixture_check.py` → `fixture_check_results.json` — measured
  prediction errors incl. naive-model failures.

## Results [M fixture / D recomputation]

8/8 tests pass. Evaluator dxmax error: tt mean 0.22 / max 0.62 µV,
cold mean 0.41 / max 1.22 µV (spec thresholds mean ≤15 / max ≤25 µV).
Naive K=r: mean 98.1/148.4 µV; naive K=1+r: mean 490.9/742.3 µV —
both fail decisively. Signed slopes ±666.60…666.66 µV/mV, intercepts
within 0.05 µV of §1 table, OLS residual max ≤0.98 µV. Historical cold
gate: budget 500 µV vs required 2364.1 µV → **UNREACHABLE** (systematic
441.3 + random 3σ 1907.8 + dynamic 15 µV). Deterministic separation
check reproduces 432.5 µV anchor within ±25 µV. σ honesty: tt sample
σ 0.720 mV, 95% CI [0.610, 0.878] at n=60 (FAIL as written vs 0.70,
retained); cold σ 0.954 mV, CI [0.809, 1.164].

## Honest limits

One validated point only (r=0.5, gain ~69–70 dB, unchopped SC,
legacy extraction). The `1/(1+r)` and finite-gain dependences are
candidate forms [E], unidentified by this fixture — written to be
falsified by a future approved sweep, not because they are known.
Registration would additionally require a blind holdout under a
separately approved budget (none approved here). Historical FAILs
(MC, fnoicor=1, 20 mV) retained verbatim; nothing here redefines a gate.

## Run

```
python3 -m unittest test_dxmax_sc_offset -v   # 8 tests
python3 run_fixture_check.py
```

Fixture override: `DXMAX_FIXTURE=/path/to/results.json` (hash still
pinned — an override with different content fails identity by design).
Mirror copy: AEIC research repo `prototypes/continuous_offline3/`
(plain files; parent handles any commit/push).
