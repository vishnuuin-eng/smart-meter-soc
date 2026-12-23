# Mission 024 part C — smallest decisive trim-vs-temperature experiment (design only, 0 sims)

Status: OFFLINE DESIGN. No simulation, mount, push, or owner request sent.
Production HOLD, 12 blockers open / 0 retired, circuit FAIL retained.

## Question and why it is decisive

Frozen paired MC (autonomy016, core1.25x, seeds 101–111, SUMMARY_REPLAY):
ff125 mean −437.44 µV, σ 92.45, |mean|+3σ 714.79, max|D| 572.86 — FAIL both
gates (≤500 µV). ff−40 mean +192.49, σ 96.48, 481.93/330.96 — thin screen
pass, subset-fragile. Paired hot−cold span −629.93 ± 7.48 µV, corr 0.9978;
nominal core1.25x span is −424.40 − (+207.78) = −632.18 µV (autonomy015
PRIOR), i.e. the span is already systematic/temperature, not mismatch.
Uniform-shift infeasibility gap 196.73 µV (mission020 feasibility):
no single correction applied equally at both temperatures can pass both
corners. Equivalently a fix needs hot correction ≥ +214.79 µV while cold
correction ≤ +18.06 µV, or a hot-vs-cold differential ≥ 196.73 µV
(ideally ≈630 µV to centre both, leaving only σ/quantisation).

Two rival mechanisms must be separated before any MC spend:

- H_FIXED (one-time/per-die trim, same code at all temperatures): trim is
  a uniform shift. It can remove the per-seed common component but cannot
  shrink the −630 µV span. Predicted interaction ≈ 0. FAIL by arithmetic
  (autonomy014 §2 ESTIMATE: 27 °C trim leaves ≈+239/−350 µV systematic).
- H_TRACK (temperature-tracking / periodically recalibrated trim, code or
  actuator gain varies with temperature): differential correction can
  shrink the span. Predicted interaction ≥ +196.73 µV over the intended
  hot-vs-cold code excursion, with correct sign at both corners.

No chopper-D trim actuator deck exists yet (autonomy014: "ESTIMATE, no
actuator deck"; mission014/015 PGA packet trim is analogy only). Therefore
the experiment is conditional on a pre-registered actuator definition:
one named trim parameter/code in the deck, single-variable diff vs the
frozen core1.25x deck, with range/resolution/area/power ledgered offline
first. Inventing the actuator inside the launch budget is prohibited.

## Smallest decisive design: 2×2 factorial, nominal, 4 launches

Factors: temperature {ff−40, ff125} × trim {code 0, code = intended
full differential excursion}. Mismatch OFF (nominal), all else byte-frozen
(clamp, off50 timing, extraction, PDK includes). Nominal is deliberate:
the span is systematic, so mismatch seeds only add noise to a mechanism
question; per-seed/common-mode behaviour is a later validation question.

| # | Corner | Trim | Role |
|---|---|---|---|
| 1 | ff−40 | 0 | cold anchor (expect D ≈ +207.78 µV PRIOR nominal) |
| 2 | ff125 | 0 | hot anchor (expect D ≈ −424.40 µV PRIOR nominal) |
| 3 | ff−40 | excursion code | cold trim effect |
| 4 | ff125 | excursion code | hot trim effect |

Estimand (pre-registered, only primary outcome):
interaction I = (D4 − D2) − (D3 − D1) µV.
I is exactly the span shrink the trim mechanism delivers; common-mode
shift, per-seed offset and anchor error cancel in the difference.

Decision rules (fixed before any launch, no post-hoc re-thresholding):
- I ≥ +196.73 µV and hot effect sign positive, cold effect ≤ +18.06 µV
  equivalent: H_TRACK mechanism PASS (screen only). Justifies designing
  the recal/temp-sensor loop and a separate validation MC request.
- |I| < 20 µV: H_FIXED confirmed — trim actuator is a uniform shift
  (20 µV null criterion precedent: mission017/018 H2). Fixed trim alone
  is falsified as span closure; do not spend MC launches on it.
- 20 ≤ I < 196.73 µV: partial tracking, insufficient alone. Report as
  FAIL for closure; combination with σ reduction would need its own
  pre-registration with the residual gap stated.
- Wrong sign at either corner, fold-plateau/settling collapse, excursion
  regression, or invalid trace: FAIL/stop, evidence preserved.

Limits stated now: one excursion code cannot prove monotonicity,
linearity, resolution, drift between recalibrations, ss-corner behaviour,
or per-die σ after trim. A PASS here is mechanism discrimination only —
not qualification, adoption, or blocker retirement.

## Baselines, seeds, stop, cost (hard cap 8, staged)

Gate 0 — isolation proof, 0 sims (see APPROVAL_REQUEST.md). No launch of
any kind until it passes; frozen decks write raw to absolute paths inside
autonomy016 and must never overwrite frozen evidence.

Gate 1 — 4 frozen baseline reproductions (mission020/023 terms, HOLD):
seeds 105/109 × ff125/ff−40, byte-identical decks (sha256 pinned in
BASELINE_REQUEST020), one attempt each, extracted D within ±5 µV of
−572.86 / −548.0125 / +38.09 / +86.835 µV, both hot |D| > 500 µV.
These are seen, selection-biased seeds: diagnostic only, never a
qualification sample. Any mismatch/invalidity stops everything; the
4 factorial launches are not spent on an unreproduced baseline.

Gate 2 — 4 factorial launches above, nominal, no seeds.
Total cap: 8 launches. Every launch counts (anchor, failure, interruption);
no retries, no contingency, no substitution into unused slots, no
carryover of autonomy016/mission018/019 budgets. First invalidity stops
the sequence. Deck diffs hashed before launch; any diff beyond the single
trim parameter (Gate 2) or any byte diff (Gate 1) voids the comparison.

## Validation set (separate future approval, NOT in this cap)

Only if Gate 2 PASSes: freeze trim algorithm (code-vs-temperature law,
recal interval, drift budget ≤18.06 µV cold margin equivalent) before
seeing validation data, then fresh unseen seeds (pre-register a verified
unused range, e.g. 201–230, n≥30) × ff125/ff−40 paired, criteria
unchanged (|mean|+3σ ≤500 AND max|D| ≤500 per corner), plus ss125/ss−40
nominal + MC screen, multi-code monotonicity/resolution sweep, and
startup-before-first-cal behaviour. Tuning on seeds 101–111/105/109 and
re-passing them proves nothing. Estimated ≥60 launches + ss set; costed
and approved separately.

## PPA unknowns, ranked (ledger before Gate 2, measure during it)

1. Area: trim DAC/actuator + temp sensor/recal logic vs existing AFE
   Option-C shortfall 8,217 µm² (428.967k µm² headline, undrawn). Any
   added area deepens a FAIL; ×3 channels if per-channel.
2. Actuator authority/sign at ff125, ff−40 and ss: does gain collapse or
   flip at a corner (PGA fixed-trim sign-flip precedent, mission014)?
3. Settling/fold excursion: added loading vs 1.22 µs half-cycle; excursion
   rating still UNKNOWN (≤1.87 V provisional screen, mission015/016).
4. Power: actuator + sensor + recal energy vs OTA ~0.78–0.97 mW screen.
5. Range/resolution/drift: ≈838 µV width, ~27 µV step / ≤13.5 µV
   quantisation (ESTIMATE); drift between recalibrations unmeasured.
6. Noise/SNDR and offset interaction: chopped-noise BLOCKED, flicker
   fnoicor=1 FAIL retained — trim must not be credited against them.
7. Calibration time/test cost, startup/relay state before first cal,
   layout/DRC/LVS/PEX (foundry DRC TOOL_BLOCKED), PDK rating disposition.
