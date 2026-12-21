# AZ/CDS vs branch-chopping — bounded study proposal (architecture gated)

**Status: PROPOSAL ONLY. No architecture approved, no evaluation run
under this document, no RTL change, nothing pushed. Execution needs
three owner gates first, in order: A4 flicker policy (is fnoicor=1
required to be met by design, and what does the foundry say about
the fnoicor=1 model semantics?), A5 architecture/spec decision, and
explicit freeze sequencing — either technique changes SC/RTL timing
and invalidates the current freeze candidate, so its position
relative to A2 (RTL freeze signing) must be decided before, not
after, the study. F5 preferred research / candB fallback /
production HOLD unchanged; 85 dB retained.**

**Retained FAILs, stated before any budget:** fnoicor=1 SNDR
≈78.8 dB at 201 mV is the failure this study addresses. The 20 mV
FAIL (≈67.9 dB) is **not closable by either technique** — its total
ND budget is 0.80 µVrms against 3.25 µVrms of non-flicker noise
alone (P3) — and remains a separate spec/amplitude disposition
(A5/D-17) whatever this study finds. Both are dual-reported in
every result table; a technique that "passes" by dropping a row
has failed the study.

Source: `../continuous-c7c8/P3_AZ_CDS_CHOPPING_CONTRACTS.md`
(contracts, budgets [E], proposed cap ≤60 evals), P4 floorplan
(area), P5 IP contracts (D-27 switches), dependency graph chain
A4 → C4 chop/AZ architecture → ADC SNDR claim (D-30). This proposal
turns the P3 contracts into one exact, countable head-to-head.

## The single exact cap

### **60 evaluations maximum: 40 ngspice invocations + 20 behavioural-model runs, contingency included.**

This matches the P3 proposed cap (≤60 evals, ≤3 h) and defines what
an "evaluation" is, which P3 left ambiguous: **every ngspice
process invocation = 1** (including failed/non-converged/repeats;
combined `.op`+`.tran`/`.ac` in one process = 1, pre-registered
below) and **every behavioural residual-model or CIC-rejection
simulation run = 1** in its own ledger. The two ledgers do not
trade against each other. Deck generation, analytic arithmetic,
and hashing count 0. Evaluation 61 does not exist without new
owner approval. Wall-clock stop: 3 h [P3]; caps bind first.

| Phase | Work | ngspice | behavioural |
|---|---|---:|---:|
| 0 | Offline preflight: freeze baseline (F5 cell + P1 harness hashes), pre-register switch-parameter values, phi-timing delta, fchop, grids, seeds, acceptance table | 0 | 0 |
| 1 | Baseline gap-fill (identical conditions) | 2 | 0 |
| 2 | AZ/CDS transistor decks | 10 | 0 |
| 3 | Branch-chop transistor decks | 8 | 0 |
| 4 | Shared sensitivity sweeps (injection, parasitic cap) | 8 | 0 |
| 5 | Behavioural residual + CIC rejection model | 0 | 20 |
| 6 | Winner confirmation rows | 5 | 0 |
| 7 | Contingency, inside the cap (rule below) | 7 | 0 |
| | **Total maximum** | **40** | **20** |

2+10+8+8+5+7 = 40 ngspice; 20 behavioural; **60 total**.
Gate failures stop early and unspent evaluations expire — they do
not carry over to REG recentring, switch design (D-27), or
implementation.

**Contingency rule (7 ngspice, inside the cap).** Only to replace a
deck whose log proves infrastructure/extraction failure (no valid
result produced). A non-converged or out-of-spec result is data,
counts, and is not replaceable. Contingency cannot add a variant,
a Caz value, an fchop, a PVT row, or a switch design. Behavioural
runs have no contingency: the grid is fixed in Phase 0, and a
behavioural run that crashes on a code bug before producing output
may be re-run once after the fix, logged, still counting against
the 20 — if that exhausts the grid, the missing grid points are
reported BLOCKED, not silently dropped.

**The D-27 constraint, honestly scoped.** Sampling switches are
undesigned (ideal ron=20 Ω in all sims to date; P5 priority #1).
This study therefore uses a **parameterised switch model**
(Ron, charge injection ΔQ, parasitic cap Cpar swept at
pre-registered values), not a designed switch. Every conclusion is
conditional: "AZ/CDS closes fnoicor=1 **iff** a switch with
ΔQ ≤ X and Cpar ≤ Y exists" — which then becomes the D-27 design
contract. If sensitivity (Phase 4) shows the answer flips inside
the plausible switch-parameter range, the study stops and reports
that D-27 must be designed first; it does not spend the remaining
budget refining a conditional answer. Ping-pong AZ is excluded
(area +0.03–0.05 mm² [E] breaks the P4 low-end fit) and full
differential redesign is excluded (PPA) — both would need their
own proposal. Input-gate chopping is excluded by topology
(single-ended OTA, P3); branch-chop means nd1↔nd2 swap only.

## Phase detail

Baseline OTA = F5 cell (preferred research candidate) under the
P1/Day-2 harness. If REG recentring is adopted before this study
executes, substituting the adopted bias is a Phase-0 amendment
requiring owner confirmation, not a silent swap — identical-
condition comparison is against the F5 baseline numbers either way.

**Phase 1 — baseline gap-fill (2).** Noise fnoicor=1 at ss, ff
(tt exists from P1: ND 15.92 µV, SNDR 78.83 dB; fnoicor=0
tt/ss/ff exists). Per-device flicker contribution is extracted
from the f1 decks' noise print in the same invocations. Hash
mismatch vs P1 harness ⇒ stop/escalate (same rule as REG proposal).

**Phase 2 — AZ/CDS (10).** Two variants, Caz = 2 pF primary
(P3: Caz ≥1–2 pF; Int2 0.25 pF caps are too small), bottom-plate/
dummy switching, AZ phase inserted in phi timing at a
pre-registered dead-time budget:
- SC settling with AZ phase, `.op`+`.tran`: 2 variants
  (CDS-in-integrator; dedicated AZ phase + Caz) × tt/ss/ff = 6.
  Extracts SC dx err (dead-time settling at ff is the binding
  risk, P3 est. 150–250 ns AZ settle vs phi2 window), residual
  offset after AZ, injection step.
- AC stability with Caz + switch Cpar loading: 2 variants × tt/ff
  = 4. Extracts gain/GBW/PM, headroom margins.

**Phase 3 — branch-chopping (8).** nd1↔nd2 swap switches,
fchop = fs/4 = 204.8 kHz primary, demod sign in RTL/CIC path:
- SC settling with chop active: tt/ss/ff at fs/4 + ff at
  fs/8 = 102.4 kHz (sensitivity) = 4.
- AC stability/headroom with switch Cpar on nd nodes: tt/ff = 2.
- Output ripple transient (long deck covering chop periods,
  ripple spectrum extracted): tt/ff = 2. P3 estimate: ripple
  0.3–1.1 mVpk 1σ at output before demod/CIC rejection.

**Phase 4 — shared sensitivity (8).** The conditional-conclusion
phase; identical treatment for both techniques:
- Charge-injection sweep: 2 techniques × ΔQ ∈ {low, mid, high}
  pre-registered levels × ff SC deck = 6. (P3 budget: injection
  0.25–2.5 µV static-equivalent.)
- Parasitic-cap sensitivity: 2 techniques × Cpar = +100 fF on the
  sensitive node (n1 Cp baseline 733 fF [M] for AZ; nd nodes for
  chop) × ff AC deck = 2.

**Phase 5 — behavioural residual model (20 runs).** Flicker
residual under switching cannot be read from a plain ngspice
`.noise` deck (no PSS/Pnoise in this flow), so residual ND is
computed by a behavioural model fed with Phase 2–4 measured
injection/settling/ripple and the Phase-1 per-device flicker —
the model, its equations, and its grid are frozen in Phase 0 and
reported with the results, labelled [E] derived, never [M].
- AZ/CDS grid: 2 variants × ΔQ {low, high} × corner {tt, ff} = 8.
  Terms: residual flicker, injection, kT/C (~1.6 µVrms [E]),
  aliasing/folding (+0.2–0.8 [E]).
- Branch-chop grid: fchop {fs/8, fs/4} × CIC/demod rejection
  {40, 55, 70 dB} × ΔQ {low, high} = 12, of which the CIC
  rejection at each fchop is computed from the actual decimation
  filter response inside the same runs (not assumed): if the
  computed rejection at the chosen fchop is <55 dB, the 55/70 dB
  rows are labelled hypothetical and the technique is judged on
  the computed row. Terms: residual flicker, ripple leakage,
  injection ΔQ/Cf, white folding (+0.3–1.3 [E]).
- Baseline/sensitivity is inside the grids above (ΔQ low/high
  brackets it); no separate runs. 8 + 12 = 20.

**Phase 6 — winner confirmation (5), only if a technique passes
Gates G1–G2 below.** Winner SC rows ss+V3.0, ff+V3.6, ff+T125 (3);
winner noise fnoicor=0 tt regression check (1); winner startup
with AZ/chop clocks running, tt (1). If neither technique passes,
Phase 6 is not spent on the lesser failure.

## Gates and stop rules

- **G0 (before any spend):** A4 + A5 + freeze-sequencing decisions
  recorded. Without them this document authorises nothing.
- **G1 (after Phases 2–4):** a technique is eliminated if its ff SC
  err >500 µV with the technique active (AZ dead time / chop
  disturbance), or PM <28° at tt/ff, or worst sat margin ≤0.
  Eliminated techniques get no Phase-5 grid refinement beyond the
  pre-registered runs already counted, and no Phase 6.
- **G2 (after Phase 5):** winner = technique meeting all acceptance
  rows below; if both meet them, winner is the one with larger
  ND margin to the 4.8 µVrms design target, tie-break smaller
  area delta. If neither meets them, stop: no Phase 6, report
  both as FAIL with the binding term identified.
- **Stop immediately on:** cap reached (40/20/60) or 3 h; hash
  mismatch; sensitivity showing the verdict flips within plausible
  switch parameters (→ D-27 first); CIC rejection at both fchop
  candidates unboundable/<40 dB computed (chop eliminated, AZ may
  continue within its counted decks); any need for a designed
  switch, ping-pong, differential redesign, RTL implementation, or
  threshold change — new proposal, new approval.

## Acceptance thresholds

Goal numbers from P3, unchanged: at fnoicor=1, 201 mVpk, total
residual ND **≤7.99 µVrms bare pass** (SNDR ≥85 dB), **design
target ≤4.8 µVrms**; technique residual (flicker + injection +
folding + ripple leakage) **≤3.5 µVrms**. A result between 4.8 and
7.99 is a bare pass reported as CONDITIONAL — it consumes the
entire SNDR margin and adoption would need explicit owner risk
acceptance; it is not rounded up to a clean pass.

| Metric | Acceptance (must) | Target |
|---|---|---|
| Residual total ND, fnoicor=1, 201 mV [E behavioural, inputs measured] | ≤7.99 µVrms (SNDR ≥85 dB derived) | ≤4.8 µVrms |
| Technique residual term alone | ≤3.5 µVrms | ≤2.5 µVrms |
| SNDR fnoicor=0 regression | ≥85 dB and within 0.2 dB of F5 baseline tt | no regression |
| SNDR 20 mV | dual-report FAIL retained (not closable, see header) | — |
| SC dx err with technique active, every row run | ≤500 µV | ≤450 µV at ff rows |
| PM tt/ff with technique loading | ≥28° | ≥30° tt |
| Worst-device sat margin | >0 mV | ≥+100 mV |
| AZ: dead-time settling | AZ phase settles inside pre-registered phi window with SC row passing at ff | ≥20% window margin |
| Chop: demod+CIC rejection at fchop | computed (not assumed) rejection sufficient for ripple leakage ≤1 µVrms in-band; P3 arithmetic says this needs ≳55 dB | ≥55 dB computed |
| Injection residual at ΔQ mid | inside technique-residual budget above; ΔQ ceiling for pass stated as D-27 contract value | — |
| Power delta (switch drive + clocking estimate [E], 0 decks) | ≤+20 µW/OTA-equivalent | ≤+10 µW |
| Area delta [E] vs P4 roll-up | AZ caps ~9–15 kµm²/6 OTAs; chop switches 2–6 kµm²; stated against 0.31–0.42 vs 0.33 mm² keepout, **no fit claim** | — |
| RTL timing delta | specified exactly (phase widths, demod sign path, CIC notch) as a deliverable spec, not implemented | — |

## Failure disposition

| Outcome | Disposition |
|---|---|
| AZ/CDS passes, chop fails/eliminated | AZ/CDS recommended to A5 architecture decision with D-27 switch contract values (ΔQ/Cpar ceilings) and RTL timing delta spec. Not implemented, not adopted by this study. |
| Chop passes, AZ fails | Same, mirrored; ripple-rejection evidence (computed CIC response) is part of the deliverable, since it was the binding [U]. |
| Both pass | Winner per G2 rule; loser retained as documented alternative with its numbers. |
| Neither passes | fnoicor=1 FAIL retained. Owner options, separately approved: D-27 switch design then re-study, ping-pong AZ (area), differential redesign (PPA), foundry query / fnoicor policy revisit under A4, or explicit spec disposition under A5. No threshold relaxation inside this study. |
| Sensitivity-bound (verdict flips on switch params) | Study stops early; deliverable is the D-27 contract requirement, not a technique verdict. Remaining evaluations unspent. |

## Deliverable if approved and executed

Go/no-go per technique against the table above; measured injection
+ dead-time/ripple tables; behavioural model + frozen grid +
per-term ND budget (flicker/injection/kT/C/aliasing or
flicker/ripple/injection/folding) with [M]/[E]/[U] labels; computed
CIC rejection at fs/8 and fs/4; D-27 switch contract values implied
by the result; RTL timing delta spec; area/power deltas vs P4;
ledger proving ≤40 ngspice + ≤20 behavioural with every evaluation
named; dual-report fnoicor=0/1 and 20 mV FAIL. Architecture
adoption, RTL implementation, switch design, and any freeze
consequence remain separate owner decisions. Nothing pushed by the
executing agent; parent pushes.
