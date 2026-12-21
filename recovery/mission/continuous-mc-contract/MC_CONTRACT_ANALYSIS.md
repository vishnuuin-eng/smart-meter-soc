# MC contract analysis — REG C05 deterministic PASS / MC FAIL (offline only)

**Verdict: CONDITIONAL analysis; adoption HOLD; OWNER_APPROVAL_REQUIRED.
0 ngspice invocations, 0 live runs, 0 new MC draws in this analysis** —
Python reanalysis of existing `continuous-reg-cold-exec/results.json` only
(`scripts/reanalyze.py` → `analysis.json`). The MC FAIL is retained exactly
as pre-registered. **No acceptance limit is weakened, redefined or
reinterpreted by this document**; every option that changes a limit or an
extraction is labelled as requiring explicit owner amendment before any spend.

Labels: **[M]** measured in existing results · **[D]** derived analytically
from [M] · **[E]** estimate with stated assumptions · **[P]** provisional.

## 0. Evidence restated [M]

- C05 deterministic: cold ss+V3.0+T−40 SC dxmax **432.5 µV** (≤500 PASS),
  power tt **0.4944 mW**, area **5,337 µm²** (cap 5,400). Ledger 235/247.
- MC tt (n=60): offset mean **+0.080 mV**, sample σ **0.720 mV > 0.70 FAIL**.
- MC cold ss+V3.0+T−40 (n=60): SC dxmax mean **592.7 µV**, σ **407.2 µV**,
  max60 **1,640.4 µV**, mean+3σ **1,814.4 µV** (both ≤500 required, FAIL),
  **33/60 > 500 µV**. tt SC (not gated): mean 394.3, σ 278.9, max 1,244.2 µV,
  18/60 > 500 µV.
- Extraction (`cold.py:sc_combined`): `dx_err=(|dx|−0.2)·1e6` over the 8
  alternating steps `dx[3:]`, `dxmax=max|dx_err|`;
  `offset=(vout_follower−1.65)·1e3` mV. Cs=Cd=2 pF, Cf=4 pF (Cs/Cf=0.5).
- Bias is not the driver [M]: nb σ = 1.69 mV (tt) / 1.36 mV (cold);
  corr(nb, dxmax) = −0.09 / −0.17 [D]. Cold na−nd1 σ 0.18 mV [M].

## 1. Offset-removed residual: dxmax is an offset measurement, not a settling measurement [D]

Regression `dxmax = a + k·|offset|` on the existing 60 draws per row:

| row | k (µV/mV) | a (µV) | r | R² | resid RMS | resid max\|·\| | dxmax−k\|off\| mean / σ / max |
|---|---:|---:|---:|---:|---:|---:|---:|
| tt | 671.7 | −1.4 | 0.9995 | 0.9991 | 8.4 µV | 12.2 µV | −1.4 / 8.5 / 10.2 µV |
| cold | 659.7 | +5.1 | 0.9997 | 0.9994 | 10.3 µV | 19.1 µV | +5.1 / 10.4 / 24.2 µV |

Through-origin fits are equivalent (k₀=670.2 tt / 663.5 cold µV/mV, resid RMS
8.5 / 10.7 µV). Signed fit over all 480 step errors per row:
dx_err ≈ ∓(661–668 µV/mV)·offset − 2…−3 µV, resid RMS 8.7 (tt) / 10.4 µV
(cold). Per-draw step asymmetry (even+odd)/2, in which the offset term
cancels, is −1.94±0.03 µV (tt) / −2.90±0.02 µV (cold) — essentially constant
across draws.

**Interpretation.** ≥99.9 % of dxmax variance is the |offset| term. The
offset-removed residual (dynamic settling + finite-gain + model error) is
**~10 µV RMS, ≤24 µV worst draw** — about **20–50× inside** the 500 µV
limit. If the extraction removed offset, both MC rows would pass the
500 µV numeric limit by an order of magnitude (cold residual mean+3σ ≈
5.1+3·10.4 = **36 µV**). Caveats, stated plainly:

1. k is fitted **in-sample** on the same 60 draws; the residual is a proxy
   bound, not a pre-registered extraction. Cross-check out-of-sample:
   deterministic anchors (C05/W135/W150/W180/T1/CLAMP/W120/candB cold and
   ss+V3.0 rows, offset −0.29…−1.19 mV) sit −5…−13 µV from the cold MC model
   — same ~10 µV class, so k is not an artefact of the MC sample [D].
2. The residual does **not** hide true settling failures: candB
   ff+V3.6+T125 (dxmax 2,417 µV, offset +0.415 mV) has residual
   **+2,138 µV** vs the same model [D] — a genuine dynamic failure remains
   fully visible after offset removal. This is the strongest evidence that
   an offset-removed extraction still gates settling.
3. Deterministic cold dx is the same mechanism with systematic offset:
   C05 offset −0.662 mV → 432.5 µV (653 µV/mV); W120 −0.970 → 637.2;
   candB −0.452 → 289.9; F5 −0.010 → 7.3 µV [M]. The deterministic PASS and
   the MC FAIL are one phenomenon at two offset magnitudes.

## 2. Folded-normal expectation and the σ_offset the contract actually demands [D]

With dxmax ≈ a + k|Vos|, Vos ~ N(µ,σ), |Vos| is folded-normal:
E|Vos| and sd|Vos| in closed form; max60 by analytic statistical simulation
(400k groups of 60, fixed seed — arithmetic only, no circuit simulation).

| quantity | cold observed (µ=−0.522, σ=0.954 mV) | tt observed (µ=+0.080, σ=0.720) |
|---|---:|---:|
| predicted dx mean / σ | 580.7 / 428.4 µV | 387.0 / 293.4 µV |
| predicted mean+3σ | **1,865.9 µV** | 1,267.2 µV |
| P(dx>500) / expected count of 60 | 0.497 / 29.8 | 0.303 / 18.2 |
| expected max60 (median; p10–p90) | 1,821 (1,792; 1,485–2,203) µV | 1,254 (1,231; 1,013–1,524) µV |
| P(max60≤500), P(mean+3σ≤500) | **0 / 0** | 0 / 0 |
| observed mean / σ / mean+3σ / max / count | 592.7 / 407.2 / 1,814.4 / 1,640.4 / 33 | 394.3 / 278.9 / 1,231.2 / 1,244.2 / 18 |

Prediction and observation agree within sampling error: the FAIL is the
expected outcome of the distribution, not an unlucky sample.

**σ_offset required for the cold row to pass** (k=659.7, a=5.1 µV):

| criterion | µ = −0.522 mV (as observed) | µ = 0 (systematic removed) |
|---|---:|---:|
| mean+3σ ≤ 500 µV | **σ ≤ 0.076 mV** | **σ ≤ 0.288 mV** |
| mean+3σ ≤ 450 µV (margin target) | σ ≤ 0.051 mV | σ ≤ 0.259 mV |
| max60 ≤ 500, P(all pass)=50 % | σ ≤ 0.100 mV | σ ≤ 0.297 mV |
| max60 ≤ 500, P(all pass)=90 % | σ ≤ 0.078 mV | σ ≤ 0.240 mV |

Mean+3σ is the binding criterion. At σ→0 with µ as observed, dx→349 µV
(headroom 151 µV) — the cold systematic mean alone consumes 70 % of the
budget before any random offset. Via the observed cold/tt σ ratio (1.325),
the tt σ implied by the cold requirement is **0.057 mV** (µ as observed) or
**0.217 mV** (µ=0) — versus the 0.70 mV tt spec and 0.720 mV observed.

**Contract inconsistency, quantified.** 500 µV ≡ |offset| ≤ 0.750 mV
(cold) = 0.79·σ_cold. Even if tt σ met spec exactly (0.70) and cold σ
scaled by the observed ratio (0.928 mV), predicted cold mean+3σ =
**1,824.9 µV**, expected max60 1,779 µV, P(pass)=0 [D]. The two gated rows
demand offset classes differing by ~9× (0.70 spec vs 0.076 required): **no
variant with this OTA offset class can pass the cold MC SC row as written,
including one that passes the tt offset row.** This is a contract defect
(two rows measuring the same quantity at incompatible limits), independent
of C05.

## 3. tt σ = 0.720 vs 0.70 at n=60: marginal row, correctly FAIL as written [D]

- 95 % CI for true σ_tt: **[0.610, 0.878] mV**; 90 % CI [0.627, 0.850] mV
  (χ², 59 dof). Cold σ 95 % CI [0.809, 1.164] mV.
- Test of σ=0.70: χ²=62.45, one-sided p=**0.35** — the data do not reject
  σ_true=0.70; equally they do not establish σ_true≤0.70. Gate as written:
  FAIL, retained.
- Relative 95 % CI half-width at n=60 is ±18 %; resolving the observed
  2.9 % margin (0.720 vs 0.70) needs n≈**2,443**. If σ_true=0.72,
  P(sample σ≤0.70) = 40 % at n=60, 28 % at n=240 — larger n makes a
  marginal true-σ fail *more* likely to be caught, not passed. If
  σ_true=0.65 (margin-target class 0.61–0.65), P(pass at n=60)=81 %.
- Note for scale [M, prior record]: F5 tt offset σ was 0.565 mV in Day-1 MC;
  C05's 0.720 is variant-dependent, not a PDK floor. Cause not established
  by existing data; not asserted here.

## 4. Options

Acceptance is unchanged in A and D. B and C change the contract and are
**owner amendments, not engineering interpretations** — neither may be
applied retroactively to the existing FAIL.

### A. Keep contract, redesign offset — three sub-paths, only AZ/CDS is viable

Required: cold σ 0.954 → ≤0.076 mV (µ as observed, 12.5×) or ≤0.288 mV
with µ also removed (3.3×) [D].

**A1 Input-pair / matched-device area (Pelgrom σ∝1/√area).** Area factor
needed: **×157** (µ as observed) or **×11.0** (µ=0) on the dominant matched
devices [D]. Input pair is 130×1.8 µm ×2 = 468 µm²/OTA [M geometry]; ×2
pair area → 5,805 µm²/OTA+bias (already over the 5,400 cap, headroom is
63 µm²) and σ_cold→0.675 mV, predicted mean+3σ still 1,449 µV; ×4 pair
(6,741 µm²) with µ=0 still predicts 825 µV [D]. This also assumes input
pair dominates offset — unproven; fold/mirror contributions impose a floor
area scaling cannot cross. **PPA: impossible. HOLD, no spend recommended.**
Bounded budget if owner insists on evidence: screen 3 scalings (×2/×4/×8)
× 4 rows (cold/tt/hot SC + AC tt) = 12 + 2 controls + 2 contingency =
**16 max**, stop rule: MC120 only if area ≤5,400 **and** projected
σ_cold ≤0.29 mV (analysis predicts stop at 16); absolute cap 136.

**A2 Auto-zero / CDS (or branch-chopping).** AZ samples total input-referred
offset (pair+fold+mirror) and subtracts it: residual σ target ≤0.288 mV
(µ removed by construction) is undemanding vs finite-gain residual
Vos/A ≈ 0.2 µV class and injection residual 0.25–2.5 µV class [E, Day-2
feasibility record]; the binding risks are dead time (AZ settle est.
150–250 ns vs 534 ns phi2 [E]), kT/C (Caz≥1–2 pF [E]), switch injection
(D-27 switches undesigned [M]), and RTL timing change invalidating the
freeze candidate. PPA [E]: Caz 2 pF ≈1,500 µm²/OTA (750 µm²/pF derived),
×6 OTAs ≈9,000 µm² ≈0.009 mm² vs 0.33 mm² keepout; per-OTA area metric
5,337→~6,900 µm² if caps count in the 5,400 cap — **cap definition is an
owner decision**, not assumed. Power: clocking + possible GBW recovery,
unquantified [E]. AZ/CDS is also the only credible fnoicor=1 closure
(flicker FAIL retained; 20 mV FAIL not closable by AZ [M/E record]) — A2
addresses two retained FAILs, which no other option does.
Budget: existing unapproved AZ/CDS-vs-branch-chop feasibility proposal
**60 evaluations max (40 ngspice + 20 behavioural, contingency inside)**,
then, only on feasibility PASS, qualification under the **unchanged**
contract: 19 deterministic SC + 120 MC (tt60+cold60) + 8 contingency =
**147**; path total **207 evaluations max**, early-stop at each gate.
Architecture/freeze-sequencing approval required before Phase 1.

**A3 Production trim.** Range must cover cold µ±3σ = [−3.38, +2.34] mV [D];
step for residual σ≤0.076 mV is ≤0.264 mV (uniform-residual σ=step/√12),
≥22 codes over the range (≈5 bit) [D]. Fatal flaw: trim at tt does not
remove the tt→cold mean shift of **−0.602 mV** [M/D]; with that shift alone
dx(σ→0)=402 µV and σ_needed falls to **0.050 mV** — trim would need
temperature tracking or cold trim, i.e. test-cost and drift-model burden
per OTA ×6, plus NVM/fuse and production test time [E: DAC+switches
100–300 µm²/OTA gate area, power negligible]. Budget if pursued:
trim-transfer 9 codes × 3 corners = 27 + 19 deterministic + 120 MC
(per-draw code chosen from tt offset, production-realistic) + 8 contingency
= **174 max**, stop after transfer phase if projected cold residual
σ>0.05 mV (analysis predicts stop). **HOLD** unless owner wants trim for
other reasons.

### B. Split the contract: offset spec separate from settling extraction

**Proposal (owner amendment required).** Gate settling with an
offset-removed extraction — preferred: long-settle reference in the same
deck, `resid = out(t_sample) − out(t_long)` per step (Int2-style
`settle_resid` precedent; offset cancels identically, no fitted k).
Keep the **same numeric limits**: offset-removed dxmax max60 ≤500 µV and
mean+3σ ≤500 µV, deterministic rows unchanged, tt offset σ ≤0.70 mV
**retained unchanged**. Report legacy dxmax and full offset statistics
(mean/σ/min/max, tt and cold) in every MC table — dual reporting, nothing
hidden. Cold offset currently has **no spec**; owner must set one from the
ADC/system budget before spend (candidates: σ_cold consistency bound
0.70×1.325=0.93 mV [D], or a residual-after-calibration spec — see below).
Setting it at/above the observed 0.954 mV to guarantee pass would be
weakening-by-construction and is explicitly not recommended.

**Justification.** (i) §1: the current extraction measures offset, with
settling a ~10 µV residual; gating it at 500 µV gates offset at 0.75 mV
while the offset row gates σ at 0.70 mV — the same quantity twice at
incompatible limits (§2). (ii) First-integrator OTA offset is, to first
order, ADC input-referred DC offset: σ_tt 0.72 mV = 0.36 % of the 201 mVpk
test amplitude (−48.9 dBFS), 3σ = 1.07 % [D]. DC offset is measurable at
zero input and digitally calibratable, and for AC energy metering is
largely HPF-rejected [E/record] — **provided the owner confirms the
calibration path and residual budget exist in the meter design**; this
analysis does not assert that they do. (iii) True settling failures remain
gated (candB hot residual +2,138 µV, §1).

**Risks, not minimised.** Offset drift after calibration: tt→cold mean
shift −0.602 mV = 0.30 % of 201 mVpk [D] reappears if calibration is
single-temperature; VDD dependence unmeasured in MC. Offset consumes
integrator swing/headroom (output CM already low-side sensitive [M]).
Int2/comparator offsets are different quantities, not covered by Int1
calibration. Flicker (fnoicor=1) is time-varying offset — **not**
calibratable; B does not close f1 or 20 mV. tt σ row still FAILs as
written (0.720>0.70) — B does not rescue it; that row needs margin
redesign, larger n, or its own amendment. New MC draws are new mismatch
draws (seed_id is an identifier; agauss is parse-time [M]) — results are
not paired per-draw with the existing 120.

**PPA:** zero circuit change; cost is digital cal coefficient storage +
production zero-input measurement [E]. **Budget: 151 max** = 4 controls
(F5/candB cold+hot, long-settle extraction, identical conditions) + 19
deterministic long-settle SC rows + 120 MC (tt60+cold60, dual extraction)
+ 8 contingency (infra/extraction failure only). Stop rules: controls must
reproduce legacy dxmax within ±20 µV and candB-hot residual must remain
>500 µV (extraction sanity), else stop before MC spend.

### C. Relax the spec — quantified, flagged as weakening, not recommended

- Relaxing tt σ 0.70→0.721 mV (+2.9 %) passes the tt row on existing data
  and changes **nothing** for the cold row (predicted mean+3σ 1,825 µV at
  σ_tt=0.70 exactly [D]).
- Passing the cold row as-is requires SC limit ≥**1,814 µV** (mean+3σ) —
  **3.63×** the 500 µV limit (max60 alone: ≥1,640 µV, 3.28×) [D], with no
  margin for the next sample (expected max60 1,821 µV, p90 2,203 µV).
  That redefines the settling budget to fit the offset distribution; the
  gate's meaning as a settling limit is lost (candB-hot 2,417 µV would
  still fail, but with only 1.33× discrimination instead of 4.8×).
- **Budget: 0 live evaluations** (re-gating existing data). **HOLD /
  recommend against.** If owner relaxes anything, it should be via B's
  principled split, not a numeric inflation.

### D. Larger MC n — resolves nothing, makes max harder

Under the observed cold distribution P(pass)=0 at n=60/120/200/500;
expected max grows 1,821→1,978→2,087→2,272 µV [D]. Mean+3σ converges to
~1,866 µV, not 500. For the tt row, n=240 narrows CI half-width ±18 %→
±9 % but P(pass|σ_true=0.72) falls 40 %→28 % (§3); resolving 0.720 vs
0.70 needs n≈2,443 per row. **Budget if insisted:** +180 tt +180 cold
(n=240/row) + 8 contingency = **368 max**, predicted outcome: cold FAIL
with higher confidence. **HOLD.**

## 5. Recommendation

**GO (owner approval) on B as a contract-amendment proposal** — it is the
only option that fixes the demonstrated contract defect (§2) at zero PPA,
with numeric limits unchanged and dual reporting — **conditional on** owner
confirming (a) ADC DC-offset calibration path + residual/drift budget, and
(b) a cold offset spec set from that budget before spend. **In parallel,
GO on A2 feasibility** (existing 60-evaluation AZ/CDS proposal) because
fnoicor=1 remains FAIL under every option except A2, and AZ residual offset
would also satisfy the unamended contract if B is refused.
**HOLD** A1 (PPA-impossible), A3 (cold-shift flaw), C (weakening), D
(futile), and **adoption** in all cases. If owner refuses both B and A2,
the honest state is: deterministic PASS, MC FAIL retained, no path to MC
pass with this OTA offset class — stated, not papered over.

Owner decisions requested, in order:
1. B amendment: split extraction (500/500/0.70 numeric limits retained,
   dual reporting) + cold offset spec value + calibration-path confirmation.
   Budget on approval: **151 max**.
2. A2 architecture/freeze sequencing + 60-evaluation feasibility budget.
3. tt σ margin: accept FAIL-retained, or direct margin redesign toward
   σ≤0.61 mV target (separate bounded proposal; not scoped here).
4. Area-cap definition if AZ caps are adopted (5,400 µm² gate-area cap).

Retained throughout: fnoicor=1 FAIL, 20 mV FAIL, chV/bandgap-startup
separate workstream, F5 preferred research / candB fallback, production
adoption HOLD, no signoff/freeze/tapeout/compliance claim.

## Appendix — method

`scripts/reanalyze.py` reads only `continuous-reg-cold-exec/results.json`
(phase4_mc tt/cold 60+60 draws; phase1/phase2 deterministic anchors),
computes regressions, folded-normal moments (closed form), σ-needed by
root-finding on mean+3σ and on P(all 60 pass), χ² σ CIs, and analytic
max60 simulation (seed 20261222, 400k groups). All numbers above are in
`analysis.json`. Sample σ = `statistics.stdev`, as prior campaigns.
