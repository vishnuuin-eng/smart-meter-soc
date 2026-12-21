# REG-cold mismatch Monte Carlo proposal — contingent on deterministic G2 PASS

**Status: PROPOSAL ONLY, OFFLINE. No ngspice run under this document, no
candidate adopted, nothing pushed. Execution needs a new owner approval
naming the exact cap (203) and the G2-pass candidate hash. Adoption HOLD,
F5 preferred research, candB fallback — unchanged. fnoicor=1 (≈78.8 dB)
and 20 mV (≈67.9 dB) FAIL retained for every variant; MC closes neither.
No yield, signoff, freeze, tapeout or compliance claim at any outcome.**

Source evidence: `../CONTINUOUS_REG_G2_REPORT_2026-12-21.md` (REG W120
G1 clarified PASS, **G2 FAIL**: SC ss+V3.0+T−40 = 637.2 µV > 500 µV,
nb 1.897 V cold ss over-tracking; ledger 116/248, Phase-4 MC 120 NOT
spent per G2 stop rule, remaining budget expires pending owner
disposition) and `../continuous-next/REG_RECENTRING_PROPOSAL.md`
(Phase-4 design this proposal extends: individual-deck MC, N=60/corner,
offset σ / SC max / mean+3σ acceptance). The unspent 120 from the 248
campaign does **not** fund this proposal; it expired. This is a new,
separately approved budget.

## Contingency trigger — read first

This MC may start **only** for a candidate that has already passed
deterministic G2 in a separately approved campaign: every Phase-2
must-acceptance row PASS, including SC ss+V3.0 ≤ 500 µV and
**SC ss+V3.0+T−40 ≤ 500 µV** (the row W120 failed at 637.2 µV), with
acceptance thresholds unchanged. The candidate's bias/OTA subcircuit
files, sizing and deck-template hashes from that G2 report are inserted
into the approval record verbatim; **any sizing, topology or template
change after approval voids this proposal**. Running this MC on W120
as-is, or on any deterministically failing sizing, is explicitly out of
scope — that is what the G2 stop rule already decided.

Arithmetic the owner approves into: mean+3σ ≤ 500 µV requires
SC σ ≲ (500 − mean)/3, e.g. σ ≤ 33.3 µV at mean 400 µV, ≤ 16.7 µV at
mean 450 µV. A G2 pass with binding nominal near 500 µV is therefore
predicted to fail MC grading; that is a result, not a reason to add
draws inside this cap.

## The single exact cap

### **203 ngspice invocations, maximum, contingency included.**

Counting rule (unchanged): **every ngspice process invocation = 1**,
including controls, failed/non-converged decks, repeats, replacements,
and any preflight/version invocation if one is run (it then eats
contingency). Deck generation, hashing, par=m audit and Python
statistics count 0. Invocation 204 does not exist without new owner
approval. Wall-clock stop: **2 h** from first deck [E: prior SC decks
median ≈32 s wall in `reg-recentring/ledger.json`; 185 planned decks at
≤4 workers ≈ 25 min, so the invocation cap should bind first].
Unspent invocations expire with the campaign; no carry-over to AZ/CDS
(60, unapproved), blind holdout (18, unapproved) or any other work.

| Phase | Work | Invocations |
|---|---|---:|
| 0 | Offline preflight: hash freeze, par=m audit, seed list, extraction/statistics scripts frozen (below) | 0 |
| 1 | Deterministic controls, mismatch OFF, exact MC deck template: candidate tt / ss+V3.0 / ss+V3.0+T−40 (3) + F5 ss+V3.0+T−40 (1) + candB ss+V3.0+T−40 (1) | **5** |
| 2 | Candidate mismatch MC, ss+V3.0+T−40 (binding cold row), N=60 individual decks | **60** |
| 3 | Candidate mismatch MC, ss+V3.0 (binding row), N=60 individual decks | **60** |
| 4 | Candidate mismatch MC, tt, N=60 individual decks | **60** |
| 5 | Contingency replacements, inside the cap (rule below) | **18** |
| | **Total maximum** | **203** |

5 + 60 + 60 + 60 + 18 = **203**. Order is binding-first (cold →
ss+V3.0 → tt) so a must-failure stops spend early (stop rule 3).
Expected spend on a cold-failure path is 65 + replacements, not 203.

**Contingency rule (18 = 10% of 180, inside the cap).** May be spent
only to replace a deck whose log proves infrastructure/extraction
failure (host crash, deck-syntax error, missing log/raw — no valid
simulation result produced). A non-converged simulation, a timeout
whose log shows convergence struggle, an out-of-spec result or an
outlier is **data, counts, and is not replaceable**. Contingency cannot
create a new corner, candidate, threshold or extra draws to dilute a σ.
Every spend is logged with failed deck name, seed_id and reason;
replacement draws take the next contingency seed_id (below), never a
reused one. If contingency is exhausted with a required draw still
invalid, that set is BLOCKED, the campaign stops and reports; it does
not borrow from another phase.

## Deck definition (one invocation per draw)

P1 proved agauss does not resample per `.op` inside one deck, so
**one fresh ngspice process per draw**, exactly as prior Phase 4.
Each deck is the G2 SC template (Int1 SC settling, `.op`+`.tran`
combined, Fs = 819.2 kHz, Cs/Cd 2 pF, Cf 4 pF, Cl 1 pF, Vcm = Vdac =
1.65 V, corrected rst) with only these pre-registered deltas:

1. `.param sw_stat_mismatch=1` **and** `.param sw_stat_global=0`
   written explicitly (mismatch-only; process variation is covered by
   the deterministic corners, not double-counted here). Preflight
   verifies both lines in every generated deck — the PDK
   `design.ngspice` defaults are not relied on.
2. A second, follower OTA instance (`Xota_fol inp=1.65, out tied to
   inn, Cl 1 pF`, same bias generator) for offset extraction. The SC
   deck's own OP `v(out)` is **not** a valid offset measurement (inn
   is a floating cap node in OP; deterministic values ≈0.000 mV at
   tt/ss/ff prove nothing about mismatch), so offset σ comes from the
   follower instance, matching the dedicated follower decks behind the
   prior F5/candB σ. Disclosure: follower and SC instances are
   **distinct mismatch draws sharing one bias-generator draw**;
   per-draw offset-vs-SC correlation is bias-mediated only and must
   not be reported as same-device correlation. Gate-only loading of
   the bias nodes is checked by the Phase-1 anchors (below).
3. Seed_id in the deck title/comment (below).

**par=m rule:** every MOS instance in OTA + candidate bias subcircuits
carries `par=m` with the same finger width as the G2 candidate
(10u fingers, 11u fold-reference fingers as existing). Phase-0 offline
audit parses every `X…fet_03v3` line and fails preflight if any `par`
is missing or `par≠m`, including any new cold-compensation devices.
If the candidate adds resistors/caps, the report must state whether
the PDK statistical models cover those device classes under
`sw_stat_mismatch=1`; unmodelled classes are flagged as a limitation,
not assumed covered.

Corners are exact: **tt** = typical, VDD 3.3 V, T 27 °C;
**ss+V3.0** = ss, VDD 3.0 V, T 27 °C; **ss+V3.0+T−40** = ss, VDD 3.0 V,
T −40 °C (binding). Temperature is set explicitly in every deck
(`.options temp=…`), removing default-temperature ambiguity.

Extracted per draw: follower offset (v(out_fol) − 1.65 V, mV), SC
dx_err_absmax (µV) + signed dx_err list, nb_cascn/pb_fold/pb_tail/
pb_cascp, na−nd1 (SC instance), worst-device sat margin separately for
SC instance, follower instance and bias, idd/power, rc, wall time,
deck SHA-256, seed_id. Statistics per set, pre-registered: n, mean,
**sample σ (n−1 denominator)**, min, p5, median, p95, max (percentiles
by linear interpolation), mean+3σ. No draw discarded for being an
outlier; no trimming or winsorizing; no pooling across corners
(different distributions).

## Seeds — honest provenance (D-08)

agauss is evaluated at parse time and ngspice seed commands do not
reproduce an individual trial (prior measured; defect D-08 open).
The IDs below are therefore **pre-registered draw identifiers, not
reproducible RNG seeds**: the distribution is reproducible, individual
draws are not, and the report must say so. No seed-mechanism experiment
is bought inside this cap.

| Set | seed_id range | N |
|---|---|---:|
| ss+V3.0+T−40 | 20261221501 … 20261221560 | 60 |
| ss+V3.0 | 20261221401 … 20261221460 | 60 |
| tt | 20261221301 … 20261221360 | 60 |
| Contingency replacements (sequential, only if spent) | 20261221701 … 20261221718 | ≤18 |
| Phase-1 deterministic controls | seed_id = null (mismatch off) | 5 |

Prior Phase-4 IDs (20261221001–060 / …101–160) expired unspent and are
not reused, so no draw can be confused with the W120 campaign.

## Controls

1. **Deterministic anchors (Phase 1, 5 decks, mismatch off, exact MC
   template incl. follower instance).** Candidate anchors must
   reproduce the G2 rows: SC within ±20 µV and nb within ±5 mV of the
   G2 deterministic value at the same corner, else stop (measurement
   chain first — template/follower-loading delta, not a circuit
   conclusion). F5 and candB at ss+V3.0+T−40 fill the identical-
   condition control row the G2 report explicitly lacked (candB
   ss+V3.0 223.4 µV and ss+T−40 142.1 µV, F5 ss+T−40 11.0 µV exist;
   neither has the cold+low-VDD cross). These two are new evidence
   rows, reported as such.
2. **Retained prior MC (0 decks, asymmetry disclosed).** F5 offset σ
   tt/ss/ff = 0.565/0.623/0.585 mV (N=200/100/100, par=m), candB
   0.569/0.548/0.556 mV — retained, not re-measured, same method
   (individual decks, mismatch-only, follower offset). No prior
   ss+V3.0 or cold SC MC exists for any variant; candidate SC σ at
   the binding corners is first measurement, with no control σ to
   attribute against — stated in the report, not papered over.
3. **Mismatch-active sanity gate (inside the 180, 0 extra decks).**
   After the first 10 cold draws: follower-offset σ₁₀ > 0.05 mV,
   nb σ₁₀ > 0, and draws not identical. If identical/zero-spread,
   mismatch is not active (switch/template defect): stop, spent
   decks count, no replacement, report BLOCKED. This gate checks
   the measurement chain only; it is not an acceptance peek and
   cannot stop, extend or truncate a set on SC/offset values.
4. **Hash freeze (Phase 0, 0 decks).** Candidate + OTA subcircuit
   hashes vs G2 report, deck-template and extraction-script hashes,
   PDK identity (GF180MCU gf180mcuD, open_pdks
   354ca965b3ea7bc881dc849e27f00d1e1d7a2376 per CURRENT_STATE),
   par=m audit, seed list. Any mismatch stops before deck 1.

## Acceptance (must limits unchanged from prior Phase 4; targets stated)

| Metric | Must (per set unless noted) | Margin target |
|---|---|---|
| SC dx_err_absmax, each corner N=60 | **max of 60 ≤ 500 µV and mean+3σ ≤ 500 µV** | mean+3σ ≤ 450 µV at ss+V3.0 and ss+V3.0+T−40; ≤ 250 µV at tt |
| Offset σ (follower), each corner | **σ ≤ 0.70 mV** | σ ≤ 0.61 mV at tt (no worse than F5-class) |
| Offset mean, frac \|offset\| ≤ 5 mV | report only (no prior limit; 60 draws cannot prove a 5 mV tail) | — |
| nb_cascn tt | mean ± 3σ inside [1.40, 1.85] V (prior Phase-4 window) | — |
| nb_cascn ss+V3.0 / cold | report mean/σ/min/max (consequence gated via SC) | — |
| na−nd1 (SC instance) | min over 60 > 0 mV, each corner | mean ≥ 150 mV at ss corners |
| Worst sat margin | report per instance class; follower sat at VDD 3.0 V reported not gated (out 1.65 V > VDD/2, G1-clarified scope) | tt SC-instance min > 0 mV |
| Power tt | mean ≤ 0.5323 mW (F5 + 20 µW, prior limit) | mean ≤ 0.52 mW |
| Non-converged draws | count as failure draws (below) | zero |

**Grading.** FAIL: any must missed (any SC draw > 500 µV,
mean+3σ > 500 µV, σ > 0.70 mV, na−nd1 min ≤ 0, anchor stop).
CONDITIONAL_PASS at best: musts pass but any target missed, **or**
precision bounds cross a must limit (next section), **or** any
non-converged draw, **or** tt SC-instance sat min ≤ 0.
PASS (bounded research): musts + targets + precision bounds all pass.
Even then: not adopted — adoption remains the separate A1 decision
(atomic 6×OTA + 6×bias swap, replica layout matching/PEX or the σ
estimate is void, AFE floorplan fit vs 0.33 mm² keepout unproven,
silicon correlation), with fnoicor=1/20 mV FAIL retained.

Non-converged/missing-extraction draws count in N, enter the max as
FAIL, and statistics are computed on converged draws with n stated and
mean+3σ labelled incomplete; >3 such draws in one set (>5%) stops the
campaign and reports. Replacement only under the contingency rule.

## Statistical confidence / yield honesty (N=60 per corner)

- σ estimate relative standard error ≈ 1/√(2(N−1)) = **9.2%** at
  N=60; 95% CI for true σ is **[0.848·σ̂, 1.220·σ̂]**. E.g. σ̂ =
  0.57 mV ⇒ CI [0.48, 0.70] mV — a point pass at the 0.70 mV limit
  with CI crossing it is CONDITIONAL, not clean.
- mean+3σ estimator SE ≈ σ·√(1/N + 9/(2(N−1))) = **0.305σ** at
  N=60; one-sided 95% upper bound ≈ mean + 3.50σ. Clean PASS
  requires that bound ≤ 500 µV too; point-estimate pass with bound
  > 500 µV is CONDITIONAL (tail unproven). SC dx_err_absmax is
  non-negative and skewed, so mean+3σ is a convention, not a normal
  tail probability — reported with median/p95/max alongside.
- **Yield cannot be claimed.** Zero failures in 60 draws bounds the
  per-corner failure probability only to ≤ **4.87%** at 95%
  confidence (1 − 0.05^(1/60)). Proving a 3σ one-sided tail
  (p ≤ 0.135%) by counting with zero failures would need ≈2,218
  draws per corner — not proposed, not implied. Under normality,
  P(at least one of 60 beyond mean+3σ) ≈ 7.8%, so max-of-60 and
  mean+3σ are complementary checks, neither is a ppm statement.
- Three corners are three separate distributions: no pooling, and
  per-corner bounds above are not family-wise across corners.
- Mismatch-only (sw_stat_global=0) at fixed corners: this MC says
  nothing about global process spread beyond the deterministic
  tt/ss/ff corners, nothing about layout-dependent mismatch
  (gradient, proximity, PEX), and nothing about silicon until
  correlated. Finger width/orientation/dummies in layout must match
  the par=m schematic assumption or σ is void.

## Stop rules (any one stops; report, don't improvise)

1. Invocation count reaches 203, or wall clock 2 h.
2. Trigger not met: no deterministic G2 PASS report for this exact
   candidate hash, or candidate/template hash mismatch at Phase 0.
3. A completed set (full 60, no within-set optional stopping)
   must-fails ⇒ do not start the next set; report with FAIL retained.
   (Sanity gate at draw 10 and infra failures are the only
   within-set stops.)
4. Phase-1 anchor outside ±20 µV SC / ±5 mV nb vs G2 row, or
   mismatch-active sanity gate fails.
5. par=m audit failure, sw_stat lines missing/wrong in any deck, or
   PDK identity mismatch.
6. Contingency exhausted with a required draw still invalid, or
   >3 non-converged draws in one set.
7. Any need for a new corner, larger N, sizing/topology/template/
   threshold change, or control MC — new proposal, new approval,
   never a contingency spend. A σ/3σ failure is a campaign result,
   not a reason to buy more draws inside this cap.

## Failure disposition

| Outcome | Disposition |
|---|---|
| Cold or ss+V3.0 SC must-fail | FAIL retained; REG-cold not adoptable as-is; remaining sets unspent and expired. Owner options, each separately approved: cold-compensation iteration, larger-N MC only after a deterministic fix, F5 resistor-risk acceptance, candB fallback. |
| tt offset σ > 0.70 mV | FAIL retained; matching/layout mitigation (finger/dummy/common-centroid) or sizing iteration, separately approved. |
| CONDITIONAL_PASS | Adoption blocked pending owner risk decision or separately approved larger-N campaign; precision/target gap named numerically. |
| PASS (bounded) | Candidate eligible for the separate A1 adoption decision only; all retained FAILs and layout/PEX/silicon gates unchanged. |

## Deliverable if approved and executed

Report in prior format: verdict PASS/CONDITIONAL_PASS/FAIL/BLOCKED
with FAILs retained, ledger.json proving count ≤ 203 with every
invocation named (contingency itemised), results.json with per-draw
metrics + seed_ids + deck hashes, per-set statistics with CIs,
candidate vs F5/candB identical-row table (deterministic anchors +
retained σ, asymmetry disclosed), decks/logs, MANIFEST.sha256, and
the adoption decision returned to the owner as a separate question.
Nothing pushed by the executing agent; parent pushes.

**Approval wording that authorises exactly this:** “Approve REG-cold
MC proposal, max 203 ngspice invocations, candidate \<G2 hash\>,
contingent on deterministic G2 pass, acceptance and stop rules as
written, adoption HOLD.”
