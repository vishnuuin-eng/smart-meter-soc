# 2 — chV bandgap-startup: evidence, root-cause hypotheses, bounded proposal

Offline prep only. No deck run, no circuit change, execution
owner-gated. Labels [M]/[E]/[P]/[U] as doc 1. Extraction definition
[M cold.py]: overshoot = max(nb node over tran) − final(nb), per
channel; chV is channel 0, the bandgap-fed channel; other five are
supply-fed. G0(i) gated the five (spread ≤5 mV, overshoot ≤50 mV)
and reported chV; bandgap-startup/chV-feed fix is a separate
workstream [M]. **chV overshoot is therefore a reported defect, not
a gated FAIL — and not a PASS.** Startup signoff remains blocked on
its disposition (MC-contract §4 row 6).

## 1. Evidence [M, continuous-reg-cold-exec/results.json]

C05 (REG selected arm) chV nb overshoot vs five-channel max:

| corner | ramp 1 µs chV / five-max | 100 µs chV / five-max | 10 ms chV / five-max |
|---|---|---|---|
| typical | 332.2 / 39.0 mV | 3.4 / 0.02 mV | 0.3 / 0.03 mV |
| ss | 406.7 / 49.1 mV | 0.04 / 0.03 mV | 0.3 / 0.04 mV |
| ff | 374.6 / 13.0 mV | 36.6 / 0.01 mV | 29.0 / 0.04 mV |

Controls at 1 µs, same extraction: F5 chV 1103/1375/765 mV
(typ/ss/ff), candB 1016/1296/712 mV; five-max ≤40.1 mV both [M].
REG (C05) cuts chV overshoot ~3× vs F5/candB but does not close it
[E reading of M]. Finals in-window, no latch, all six, every ramp
[M]. Steady-state chV nb deviation vs five-mean (C05 afe3):
typical +0.4 mV, ss −0.8, ff +1.6, ss+V3.0 −3.0, ff+V3.6 +6.4,
ss+T−40 −31.8, ff+T125 +58.1, ss+V3.0+T−40 −33.0 mV [M]; F5
ss+T−40 deviation was +401.4 mV, candB +318.9 mV [M]. Bandgap
standalone: startup <30 µs, Vref 1.2162 V tt [M offline2-01] —
standalone startup PASS does not cover the loaded chV feed [E].

Three facts any root cause must explain:
(F1) chV-only: five supply-fed channels ≤49.1 mV in every row [M].
(F2) Strong ramp-rate dependence at typical/ss (332–407 mV @1 µs →
≤3.4 mV @100 µs) but a persistent ff residue (36.6 mV @100 µs,
29.0 mV @10 ms) [M] — at least two mechanisms, or one mechanism
with a corner-dependent static term [E].
(F3) nb-arm choice modulates but does not fix it (F5/candB ~0.7–1.4 V
→ C05 0.33–0.41 V) [M]; steady-state deviation is temperature-led
(−33…+58 mV) even where overshoot vanishes [M].

## 2. Root-cause hypotheses (ranked, falsifiable, none asserted)

- **H1 — Bandgap servo/startup transient feeds chV nb generator.**
  The only bandgap-fed channel overshoots; fast ramp ⇒ bandgap loop
  (servo opamp + startup escape) transient couples through the feed
  into nb before settling [E]. Predicts: ideal-Vref substitution
  removes ≥90 % of 1 µs overshoot; bandgap-alone-loaded deck shows
  Vref/feed-node overshoot time-aligned with nb peak. F2 ff residue
  not explained by H1 alone.
- **H2 — Feed-node impedance/loading asymmetry.** chV nb generator
  sees different source impedance/decap than supply-fed five; nb
  node capacitance or feed resistance differs by construction [U —
  schematic/layout loading not audited offline]. Predicts: ideal
  nb clamp / added decap sensitivity; overshoot scales with feed
  impedance, five channels unaffected.
- **H3 — Static tempco mismatch of bandgap-fed bias (ff residue +
  steady deviation).** Bandgap-fed nb tracks Vref TC (±29 ppm/K
  [M]) / diode-stack tempco class (nb diode-stack −1.29 mV/K
  recorded for REG arm [M memory of REG G2]) vs supply-fed five;
  explains F3 steady −33…+58 mV and ff slow-ramp residue as
  quasi-static deviation during ramp, not ringing [E]. Predicts:
  slow-ramp overshoot ≈ steady deviation sign/magnitude per corner;
  ff +29 mV slow vs +58 mV @T125 steady is consistent in sign [E],
  ss slow ≈0 vs −31.8 mV @T−40 needs temperature-row ramps to test.
- **H4 — Extraction/window artefact.** Overshoot = max−final over
  fixed window; 10 ms ramp finals at typical/ss sit at 1.636 V out
  (not 1.650) in record [M], so window/final definition can move
  numbers by mV-class — but not by 332–407 mV [E]. Retain as
  measurement-chain check (house rule: validate extraction first),
  expected to explain ≪10 % [E].
- **H5 — Startup-circuit interaction / degenerate-point escape
  overshoot** in bandgap or chV bias generator, corner-dependent
  escape strength [U]. Predicts: sensitivity to startup-device
  strength/initial conditions; possible bimodality under mismatch
  (MC not proposed until deterministic cause identified).

Explicitly not hypotheses: nb-arm sizing (F3, already modulated
without closing), OTA candidate choice (all three arms show it [M]).

## 3. Bounded proposal CHV-1 (NOT approved, owner-gated execution)

Phase-gated; each phase stops the campaign on its stop rule.
Budgets are caps; unspent units expire, no carry-over; consumes no
B151/A2-207/prior budget (B151 and A2-207 are NOT approved).

- **Phase 0 — offline audit, 0 decks:** schematic feed topology,
  node loading/decap inventory chV vs five, extraction re-check
  (H4) on existing results.json. Deliverable: H2 loading table
  [M/E/U labelled]. Stop: if feed topology differs from "bandgap-fed
  chV" record, correct record first, re-scope before any deck.
- **Phase 1 — diagnosis, max 24 tran decks:** 3 corners
  (typical/ss/ff) × 2 ramps (1 µs, 100 µs) × 4 configurations:
  (a) C05 baseline replica, (b) ideal Vref feed substitution,
  (c) bandgap alone with chV-equivalent load, (d) ideal nb clamp
  on chV (loading probe). Acceptance [P]: baseline reproduces
  §1 chV overshoot within ±20 mV per row (identical conditions);
  H1 confirmed/refuted by (b) delta; H2 by (d); H3 by slow-ramp
  rows vs steady deviation. Stop: baseline not reproduced ⇒
  extraction/deck defect, fix measurement chain, no Phase 2.
  Stop: (b) removes <50 % and (d) removes <50 % ⇒ hypotheses
  exhausted, report negative, owner re-scopes — no fishing decks.
- **Phase 2 — fix screen, max 18 tran decks:** ≤3 candidate fixes
  (from Phase-1 cause only; e.g. feed filtering/decap, startup
  strength, feed topology — selection recorded before decks) ×
  3 corners × 2 ramps. Acceptance [P]: chV overshoot ≤50 mV
  (same limit the five are gated to [M G0(i)] — proposed for chV,
  owner ratifies) at 1 µs all corners, five-max still ≤50 mV,
  finals ±50 mV in-window, no latch. Stop: no candidate ≤50 mV ⇒
  report best + PPA, architecture decision to owner (e.g. feed
  chV from supply like the five — freeze/PPA-visible, not assumed).
- **Phase 3 — verification of selected fix, max 18 decks:**
  startup 3 corners × 3 ramps (1 µs/100 µs/10 ms) = 9; afe3 OP
  rows typical/ss/ff/ss+T−40/ff+T125/ss+V3.0+T−40 = 6 (nb deviation
  + saturation margins, identical conditions vs §1); SC rows
  tt/cold/hot = 3 (deterministic limits unchanged, ≤500 µV class).
  Acceptance [P]: Phase-2 limits at all ramps; steady chV deviation
  reported vs §1 (no invented limit — owner sets from bias budget);
  SC rows no regression beyond ±20 µV vs C05 anchors; PPA delta
  table (area µm², power mW, startup time) vs C05 5,337 µm² /
  0.4944 mW [M].
- **Contingency: max 6 decks**, infra/extraction failure only.
- **Total: max 66 decks** (24+18+18+6), 4 h wall stop per phase
  [P, house precedent], adoption HOLD throughout — a Phase-3 PASS
  makes the fix eligible for the A1 adoption decision, it does not
  adopt it. MC on startup (H5 bimodality) is a separate future
  proposal, not inside 66.

## 4. Risks / interactions
Feed-topology fix touches AFE floorplan vs 0.33 mm² keepout
(unproven fit [M]) and shared-bias consumer registry (all six OTAs);
any fix re-opens identical-condition verification for Int2/comparator
OP rows. ff slow-ramp residue (H3) may survive a transient fix —
Phase-3 all-ramp acceptance exists for exactly that. No freeze,
routing, or spec change is proposed or implied.
