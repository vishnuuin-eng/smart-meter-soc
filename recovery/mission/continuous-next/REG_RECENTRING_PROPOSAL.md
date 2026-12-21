# REG recentring proposal — replica cascode W90–120 + full re-verify

**Status: PROPOSAL ONLY. No ngspice run under this document, no sizing
adopted, nothing pushed. Execution needs a new owner approval naming
the cap below; adoption remains a separate decision (A1, atomic
6×OTA + 6×bias swap) even if every row passes. F5 = preferred
research candidate, candB = fallback, production HOLD — all unchanged
by this proposal. SNDR 85 dB retained; fnoicor=1 (≈78.8 dB) and
20 mV (≈67.9 dB) FAIL retained for every variant — bias recentring
closes neither.**

Source evidence: `../regulated-bias-p1/REPORT.md` (83/84 evals),
`../continuous-c7c8/P1…P5`, `SMART_METER_DEPENDENCY_GRAPH.md`
(chain: A1 adoption → C1 regulated bias → AFE bias freeze; this is
the C1 follow-up, it does not move A1).

## Why, in one paragraph

P1 replica bias (W60 cascode replica, `10u×m=6, L=4`) deleted the
resistor-tolerance and supply-tracking failure classes (mirror ±10%
SC 11 µV vs F5/candB R−20% 1992/2856 µV FAIL at ff+V3.6;
Δnb/ΔVDD 0.989→0.00148; ff+V3.6 SC 210→11 µV) but over-tracks Vgs
at ss: nb 1.859 V, na−nd1 135 mV, and the single binding row
**ss+V3.0 SC = 503.6 µV FAIL** vs the unchanged 500 µV limit
(F5 same row 7.1 µV). A 2-deck probe at **W120 (m=12)** lowered ss
nb to 1.811 V, na−nd1 to 181 mV, and ss+V3.0 SC to **412 µV PASS**.
That probe is not a re-verify: no other corner, no AC/noise/PSRR/
startup/tolerance, no all-six-OTA row, and REG mismatch σ was never
measured (agauss does not resample inside one deck; P1 MC evidence
is one draw). This proposal recentres on a fixed W grid and then
re-verifies the selected W* completely, including individual-deck
Monte Carlo.

## The single exact cap

### **248 ngspice invocations, maximum, contingency included.**

Counting rule (same conservative rule as P1): **every ngspice
process invocation = 1**, including selection, failed/non-converged
decks, repeats, controls, and every individual MC deck. A deck that
runs `.op` + `.tran` (or `.op` + `.ac`) in one process counts 1 and
must extract both metric sets — that combination is pre-registered
below, not improvised. Deck generation, Python analytics (SNDR ND
estimate, area, statistics), and hashing count 0 and are listed as
such. No solver/router evaluations are in scope: the W grid is
manual and fixed. Invocation 249 does not exist without a new
owner approval. Wall-clock stop: 4 h [P, as P1]; the invocation cap
binds first if reached sooner.

| Phase | Work | Invocations |
|---|---|---:|
| 0 | Offline preflight: freeze deck templates + hashes vs P1 manifest, pre-register W grid, row list, MC seed list, extraction scripts, acceptance table (this doc) | 0 |
| 1 | Selection grid W ∈ {90, 100, 110, 120} (finger 10u/4u, m = 9/10/11/12; finger width unchanged for matching) | **32** |
| 2 | Full re-verify of selected W* only | **64** |
| 3 | F5/candB identical-condition control gap-fill | **14** |
| 4 | Individual-deck mismatch MC, N=60 + N=60 | **120** |
| 5 | Contingency, inside the cap (rule below) | **18** |
| | **Total maximum** | **248** |

32 + 64 + 14 + 120 + 18 = **248**. Phase gates (below) mean the
expected spend on a failure path is far less: a Phase-1 failure
stops at ≤32 + repeats; a Phase-2 failure stops before the 120 MC
decks. Unspent evaluations expire with the campaign; they do not
carry over to AZ/CDS, layout, or any other work.

**Contingency rule (18, inside the cap, not on top of it).**
Contingency may be spent only to replace a deck whose log proves an
infrastructure/extraction failure (host crash, deck-syntax error,
missing output file) — i.e. no valid simulation result was produced
— or an MC draw invalid for the same proven reason. Allocation:
≤6 replacements across Phases 1–3, ≤12 MC replacements (10% of
120). A non-converged simulation, an out-of-spec result, or a
result the team dislikes is **data, counts, and is not replaceable**.
Contingency cannot create a new W point, a new PVT row, a topology
change, a threshold change, or extra MC draws to dilute a σ. Every
contingency spend is logged with the failed deck name and reason.
If contingency is exhausted and a required row is still invalid,
that row is BLOCKED, the campaign stops and reports; it does not
borrow from another phase.

## Phase 1 — selection grid (32)

One knob only: NMOS cascode-replica width in `bias_gen_reg_p1_exp`
(`Xmbncs`, currently 10u×6). Everything else — F5 OTA, fold replica
22/7.9, PMOS pb replica 120/4 + 30/2, mirror sources — is frozen
byte-identical except the m multiplier.

| Deck set | Rows per W | × 4 W |
|---|---|---:|
| Int1 SC settling, `.op`+`.tran` combined (extracts nb/pb, na−nd1, worst sat margin, power, offset, SC dx err): tt, ss, ff, ss+V3.0, ff+V3.6 | 5 | 20 |
| AC stability, `.op`+`.ac` combined (gain/GBW/PM): tt, ss, ff | 3 | 12 |
| **Phase 1 subtotal** | | **32** |

The W120 ss+V3.0 SC probe from P1 (412 µV) sits inside this grid;
if its deck/script hash matches the Phase-0 freeze it may be reused
and actual spend drops by 1 — the cap does not change.

**Gate G1 — selection rule, pre-registered, no post-hoc choice.**
A W is eligible only if all of: SC ≤ **450 µV** on both binding
rows (ss+V3.0, ff+V3.6 — the margin target, see Acceptance), SC
≤500 µV on tt/ss/ff, PM ≥28° at tt/ss/ff, worst-device sat margin
>0 mV in every OP extraction. Among eligible W, select the one
maximising the worst binding-row SC margin (500 − max SC over the
two binding rows); tie-break on larger minimum PM margin, then
smaller W (area). **If no W is eligible, stop.** Report the full
grid, retain the W60 503.6 µV FAIL, and return to the owner with
the disposition options below. No W>120, no second knob, no servo
(R3) inside this budget.

## Phase 2 — full re-verify of W* (64 fresh; Phase-1 rows reused)

Reuse rule: the 5 SC + 3 AC rows already run for W* in Phase 1 are
evidence rows of this matrix and are not re-run. Everything below
is fresh. PVT means GF180MCU corners tt/ss/ff, VDD 3.0/3.3/3.6 V,
T −40/27/125 °C as itemised — the matrix is enumerated, not
"full cross" by implication; V×T crosses are included only where
listed (the four binding crosses).

| # | Deck set | Rows | Count |
|---|---|---|---:|
| 2a | Int1 SC settling PVT, additional rows: tt+V3.0, tt+V3.6, tt+T−40, tt+T125, ss+V3.6, ss+T−40, ss+T125, ff+V3.0, ff+T−40, ff+T125, ss+V3.0+T−40, ss+V3.0+T125, ff+V3.6+T125, ff+V3.6+T−40 (with Phase-1 reuse: 19 SC evidence rows total) | 14 | 14 |
| 2b | Int2 single-transfer residual: tt, ss, ff, ss+V3.0, ff+V3.6 | 5 | 5 |
| 2c | AC stability additional rows: ss+V3.0, ff+V3.6, ss+T−40, tt+T−40, tt+T125, ff+T125 (with reuse: 9 AC evidence rows) | 6 | 6 |
| 2d | Noise ND: fnoicor=0 tt/ss/ff + fnoicor=1 tt/ss/ff (20 mV SNDR derived analytically from the same ND, 0 decks, dual-reported FAIL) | 6 | 6 |
| 2e | PSRR, output + Δnb/ΔVDD in one deck: tt, ss, ff | 3 | 3 |
| 2f | Bias noise nb/pb onoise_total (Cnb 2 pF as P1): tt, ss, ff | 3 | 3 |
| 2g | Startup, afe3 transient (all six OTAs + comparator + bandgap in one deck): ramps 1 µs/100 µs/10 ms × tt/ss/ff | 9 | 9 |
| 2h | Tolerance: mirror-source ±10% SC at ff+V3.6 and ss+V3.0 (4); pb sink ±10% OP at tt (2) | 6 | 6 |
| 2i | All-six-OTA OP, afe3 (3 ch × Int1/Int2 + comparator bias + vcm/vref per deck): tt, ss, ff, ss+V3.0, ff+V3.6, ss+T−40, ff+T125, tt+T−40, tt+T125 | 9 | 9 |
| 2j | Comparator decision transient: tt, ss, ff | 3 | 3 |
| | **Phase 2 subtotal** | | **64** |

14+5+6+6+3+3+9+6+9+3 = 64. Notes: 2g/2i are how "all six OTAs"
is covered — one afe3 invocation exercises all six OTAs (including
bandgap-fed ch-V Int1, whose nb differed under F5) plus comparator
bias pb_t1/pb_t2; per-OTA metrics are extracted per instance, so
six-OTA coverage does not multiply the invocation count. Cell-level
SC/AC/noise rows (2a–2f) use the Int1 OTA cell, as in P1/Day-2,
because the six instances share one cell and one bias generator;
instance spread is covered by 2g/2i OP margins + Phase-4 mismatch.

**Gate G2.** If any Phase-2 acceptance row fails (table below),
stop before Phase 4 MC, report PASS/FAIL/BLOCKED with the FAIL
retained, and do not spend the 120 MC decks on a deterministically
failing sizing. Phase-3 controls may still be completed first if
needed to attribute the failure (they are already counted).

## Phase 3 — F5/candB identical-condition controls (14)

Identical conditions means: same harness, deck templates, row
definitions, extraction, and thresholds as P1/Day-2, with only the
bias variant differing (REG W* vs F5 R140k vs candB R111k). P1
already measured most control rows under those conditions; they are
reused **only if** Phase-0 hash check confirms deck/script identity
with the P1 manifest. If hashes differ, stop and escalate — the
contingency is not sized for a full control re-run, and silently
comparing across harnesses is exactly the measurement-credibility
failure this mission exists to prevent. The 14 fresh decks fill the
rows P1 did not run:

| Control gap-fill | Count |
|---|---:|
| F5 afe3 all-six OP: ss, ff (tt exists) | 2 |
| candB afe3 all-six OP: tt, ss, ff (none run in P1) | 3 |
| candB Int1 SC: ss+V3.0, ss+T−40 | 2 |
| F5 Int1 SC: ss+T−40 | 1 |
| candB AC ff+V3.6 (F5 exists; REG W* in 2c) | 1 |
| Noise fnoicor=1: F5 ss/ff, candB ss/ff (tt exists; REG in 2d) | 4 |
| candB tolerance R+20% SC ff+V3.6 (R−20% exists) | 1 |
| **Phase 3 subtotal** | **14** |

The final report table is REG W* vs F5 vs candB on identical rows:
nb tt/ss/ff, SC tt/ss/ff + ff+T125/ff+V3.6/ss+T−40/ss+V3.0,
tolerance SC, gain/GBW/PM, ND f0/f1, SNDR f0/f1/20 mV, na−nd1,
power, gate area (resistor area explicitly excluded for F5/candB,
fully accounted for REG — as P1), nb PSRR, output PSRR, nb/pb
noise, Int2 residual, startup, all-six worst sat margin. Known
asymmetry, disclosed in the report: F5/candB offset σ (0.61/0.57 mV,
prior individual-deck MC) is retained, not re-measured; REG σ is
measured fresh in Phase 4. No fresh control MC is in this budget.

## Phase 4 — individual-deck mismatch MC (120)

P1 proved the method constraint: agauss does not resample per `.op`
inside one deck (60 unrolled ops = 1 draw). Therefore **one ngspice
invocation per draw**, seeds pre-registered in Phase 0, mismatch
only (process variation is covered by the deterministic corners;
if the PDK MC models bundle process+mismatch, that is stated in
the report and σ is labelled accordingly, not silently compared to
the prior mismatch-only σ).

| Set | Deck | N | Extracted per draw |
|---|---|---:|---|
| 4a | tt, `.op`+SC `.tran` combined | 60 | offset, nb/pb, na−nd1, worst sat margin, power, nominal SC err |
| 4b | ss+V3.0, `.op`+SC `.tran` combined (binding row) | 60 | nb, na−nd1, worst sat margin, SC err distribution on the row that failed at W60 |
| | **Phase 4 subtotal** | **120** | |

No draw is discarded for being an outlier. Non-converged draws
count, are reported as failures, and enter the statistics as
failures (not deletions). Replacement only under the contingency
rule for proven infrastructure failure.

**Gate G3.** MC acceptance below. A σ or 3σ failure is a campaign
result, not a reason to buy more draws inside this cap.

## Acceptance thresholds (unchanged limits; margin targets stated)

Limits are the P1/Day-2 limits, not relaxed. Two margin targets are
made explicit because the probe evidence forces honesty about them:
P1's aspirational SC target ≤250 µV is **not** met on ss+V3.0 by
the W120 probe (412 µV) and is not credible anywhere in W90–120;
this proposal therefore sets the binding-row margin target at
**≤450 µV (≥10% margin)** and keeps ≤250 µV as the target for
non-binding rows (W60 non-binding max was 139.6 µV). If the owner
requires ≤250 µV on ss+V3.0, this campaign as scoped is predicted
to fail and should not be approved — that requirement implies
W>120, a servo (R3), or a topology change, each a new proposal.

| Metric | Acceptance (must) | Margin target |
|---|---|---|
| Int1 SC dx err, every deterministic row (19 rows) | ≤500 µV | ≤450 µV binding rows (ss+V3.0, ff+V3.6, V×T crosses); ≤250 µV all other rows |
| Int2 single-transfer residual (5 rows) | ≤500 µV magnitude | ≤250 µV |
| PM, every AC row (9 rows) | ≥28° | ≥30° tt |
| Gain/GBW tt | report; GBW within ±10% of F5 tt 24.97 MHz | — |
| SNDR est. 201 mV, fnoicor=0, tt/ss/ff (analytic ND, Day-2 formula) | ≥85 dB each | ≥87 dB tt |
| SNDR fnoicor=1 and 20 mV | dual-report, FAIL retained, not closable here | — |
| Power tt, OTA+bias | ≤ F5 + 20 µW = ≤0.5323 mW (P1 acceptance) | ≤0.52 mW |
| Gate area OTA+bias, fully accounted, no excluded resistor | ≤5,400 µm² and ≤ candB 6,240 µm². By construction: 5,107 + 40·(m−6) µm² ⇒ W90 5,227 / W100 5,267 / W110 5,307 / W120 5,347 µm² [E arithmetic, 0 decks]. Layout area vs 0.33 mm² keepout is P4, no fit claim here | — |
| Worst-device sat margin, all six OTAs, every afe3 row (2i) | >0 mV | ≥+100 mV (P1 W60: +367/+229/+505 tt/ss/ff) |
| na−nd1 ss | >0 mV, report | ≥150 mV (W60 135, W120 probe 181) |
| nb across all six OTAs incl. ch-V, per afe3 row | spread ≤5 mV (replica regulates out bandgap-current difference, as P1) | — |
| vcm/vref per afe3 row | within ±5 mV of 1.650/1.216 V | — |
| Comparator pb_t1/pb_t2 + decision (2i/2j) | decision behaviour unchanged tt/ss/ff; pb_t1/t2 within ±10 mV of P1 REG values (comparator is not fed by bias_gen) | — |
| Tolerance SC, mirror ±10% (2h) | ≤500 µV | ≤450 µV |
| nb PSRR Δnb/ΔVDD @100 Hz | ≤0.01 (P1 REG 0.00148; F5/candB ≈0.99) | — |
| Output PSRR tt @100 Hz/10 kHz/1 MHz | ≥ F5 − 3 dB per frequency | — |
| Bias noise nb/pb onoise_total tt | ≤ F5 tt (209.3/116.7 µV); ss/ff reported | — |
| Startup (2g, 9 decks) | no latch; final nb/pb within ±50 mV of same-corner OP value; nb overshoot ≤ final +50 mV; all six OTAs in-window at end of ramp | — |
| MC 4a offset σ tt (N=60) | σ ≤0.70 mV (F5 0.61, candB 0.57 prior) | σ ≤0.61 mV (no worse than F5) |
| MC 4a nb tt | mean ±3σ inside Phase-0 window [1.40, 1.85] V | — |
| MC 4b SC ss+V3.0 (N=60) | max of 60 ≤500 µV **and** mean+3σ ≤500 µV | mean+3σ ≤450 µV |

MC verdict grading: max ≤500 but mean+3σ >500 ⇒ CONDITIONAL_PASS
at best, adoption blocked pending an owner risk decision or a
separately approved larger-N campaign — the tail is unproven, and
60 draws cannot prove a 3σ tail by counting. Note the arithmetic
the owner is approving into: at W120 nominal 412 µV, mean+3σ ≤500
requires SC σ ≲29 µV at ss+V3.0; that σ is currently unmeasured,
which is precisely what 4b buys.

Also flagged for the bias IP contract (P5): nb tracks Vgs across
corners (P1: 1.399 ff / 1.629 tt / 1.859 ss at W60), so P5's
"nb/pb window ±50 mV" can only mean tt-equivalent or per-corner
replica tracking — the report must state which, and amend the
contract wording; recentring shifts all three values down by the
W-dependent amount Phase 1 measures.

## Stop rules (any one stops the campaign; report, don't improvise)

1. Invocation count reaches 248, or wall clock 4 h.
2. Gate G1: no eligible W in {90,100,110,120}.
3. Gate G2: any Phase-2 acceptance failure (MC not started).
4. Phase-0/3 hash mismatch vs P1 harness (identical-condition
   comparison void).
5. Any contradiction of P1 F5/candB headline numbers on reused or
   gap-fill rows beyond extraction tolerance — measurement chain
   first, conclusions after.
6. Contingency exhausted with a required row still invalid.
7. Any need for a second sizing knob, W outside 90–120, servo,
   topology, RTL, or threshold change — that is a new proposal and
   a new approval, never a contingency spend.

## Failure disposition

| Outcome | Disposition |
|---|---|
| No eligible W (G1) | W60 FAIL and grid results retained; REG not adoptable as-is. Owner options, each separately approved: (a) widen grid W>120, (b) servo bias R3, (c) accept F5 resistor-tolerance risk explicitly, (d) candB fallback with its stress FAILs retained. F5 preferred-research status unchanged. |
| W* selected, Phase-2 row fails | FAIL retained with row-level evidence; no MC spend; same owner options as above. A single-row marginal failure is reported as FAIL, not rounded into a pass. |
| Deterministic pass, MC σ/3σ fails | CONDITIONAL_PASS bounded research at best; adoption blocked; options: larger-N MC campaign, matching/layout mitigation (finger/dummy/common-centroid per P4/P5), or owner risk acceptance — all separate decisions. |
| All gates pass | CONDITIONAL_PASS (bounded research) for REG W* as production-direction bias. Still **not adopted**: adoption = A1 decision, atomic 6×OTA+6×bias swap, pb_cascp 1.837→~1.38 V legacy-consumer disposition, replica layout matching/PEX (same finger width/orientation/dummies or the MC σ estimate is void), AFE floorplan fit (P4, currently unproven 0.31–0.42 vs 0.33 mm²), silicon correlation. No signoff/freeze/tapeout/compliance claim at any outcome. |

## Deliverable if approved and executed

Report in the P1 format: verdict PASS/CONDITIONAL_PASS/FAIL/
BLOCKED with FAILs retained, ledger.json proving count ≤248 with
every invocation named (contingency spends itemised), results.json,
selected-W bias subcircuit as experimental file, decks/logs,
MANIFEST.sha256, REG W* vs F5 vs candB identical-row table, MC
statistics with seed list, and the adoption decision returned to
the owner as a separate question. Nothing pushed by the executing
agent; parent pushes.
