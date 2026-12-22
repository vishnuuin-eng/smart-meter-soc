# Decision sheet items 2–4 — exact owner options (offline, 2026-12-22)

**Offline only: 0 simulator/MC/build/layout/install/production/registry/
freeze/route/commit/push/send/scheduler.** Nothing here is approved, sent,
run or pushed. Private foundry draft/annex were **not opened, not copied,
and are excluded from any push** (item 8 exclusion stands). F5 research
reference, candB fallback, REG C05 subject; adoption/freeze HOLD; Master
Plan v1.1 / 18 sprints / SMIC180 MVP preserved. Labels [M] measured/file ·
[D] derived · [E] estimate · [P] provisional/proposal · [U] unknown.
Replay: `python3 analysis.py` · Tests: `python3 -m unittest test_decisions_a`.
Machine form: `results.json`. Sources: `continuous-next-mission/DECISION_SHEET.md`,
task1-2, task3-4, task5-6 reports/results; offline3 CHV proposal; offline10
send-decision sheet (channel/field names only).

## Recommendation summary (one line each)

| Item | Recommended | Cap now | Default if no reply |
|---|---|---:|---|
| 2a 20 mV product | **N1: not mandatory until sensor/current trace supplied**; FAIL retained, no gain design spend | 0 | N1 by default (HOLD) |
| 2b Foundry | **S1 private/NDA** + **OP cap 1** (tt deck); send only signed, zero OWNER_FILL | 1 deck | Do not send (S4) |
| 3 Sigma/balanced | **5% MC-entry margin policy + screen both variants deterministically; no MC now** | 14 det. decks | No screen, no MC |
| 4 CHV/POR | **Confirm T1/T2/T3 topology + ratify ≤50 mV/POR criteria, then re-scoped Phase 0+1** | 0 + 26 decks | No diagnosis decks |

Each approval below is **separate**: approving one approves no other.
Counting rule for every deck cap: every invocation counts 1, pre-incremented,
including failures/probes; contingency is infrastructure/extraction only,
never a result retry; unspent expires, no carry-over; stop on first gate
failure; no retrospective threshold edits.

---

## Item 2a — Noise product: is 85 dB @ 20 mVpk mandatory? Gain-ranging?

### Facts
- 201 mVpk is provisional [P], not a customer/regulatory spec. At 201 mVpk,
  85 dB budget = 7.992471 µV RMS; non-flicker 3.25 µV [E]; flicker allowance
  7.301855 µV [D]. At k=1.52, **5/9 corner rows <85 dB**; closure over the
  3.3 V grid needs **k ≤ 1.319582** (ss/125 °C), conditional on the 3.25 µV
  [E] term (2.75/3.75 µV moves k_min to 1.356/1.276). k≤1.52 closure is
  retired (Q8 regression fails it). Even k≤1.3196 is *eligibility* only —
  owner disposition is separate, never automatic.
- 20 mVpk: 85 dB allows 0.795271 µV; zero flicker with the 3.25 µV floor
  caps SNDR at **72.77 dB FAIL** [D]. f0 tt/27 = 67.7 dB, k=1.52 = 65.0 dB,
  f1 = 58.7 dB — all FAIL, retained. **No flicker fix can close 20 mV**;
  only raising OTA-input amplitude or dispositioning the requirement can.
- Trace gaps [U]: shunt/sensor type+sensitivity, current range mapping of
  201/20 mVpk, pre-OTA gain chain, integrator overload headroom, HPF
  corner/order, phase vs current, billing-interval averaging. Billing
  accuracy (R-EN worst 0.387% vs proposed 0.5% at studied point), SNDR and
  licensed limits are separate quantities — none closes another.

### Gain-ranging arithmetic [D] (low range only, high range G=1)
Required G, zero preamp noise: f0 tt/27 G=7.29; k=1.52 tt/27 G=10.05;
**k=1.52 ss/125 G=11.34 (21.1 dB)**; f1 tt/27 G=20.8 (implausible — f1 still
needs foundry/chop disposition).

| G | Signal at OTA | OTA noise ref. sensor (k=1.52 ss/125) | Preamp allowance |
|---:|---:|---:|---:|
| 10.05 | 201 mVpk | 0.897 µV | none — FAILS grid-worst row |
| 11.34 | 227 mVpk | 0.795 µV | ≈0 µV — no margin |
| 16 | 320 mVpk | 0.564 µV | 0.561 µV RMS in-band |
| 20 | 400 mVpk | 0.451 µV | 0.655 µV RMS in-band |

Costs/risks: integrator overload at 227–400 mVpk [U, likely binding];
preamp flicker ≤0.56–0.66 µV RMS at 25–500 Hz is itself chopping-class [E];
gain-switch transients/charge injection, phase shift vs gain (energy
error), HPF interaction, gain-step calibration, area/power PPA [U].

### Options
- **N1 (recommended) — Not mandatory (yet).** Record 85 dB @ 20 mVpk as
  not-mandatory until owner supplies sensor/shunt + current-range trace;
  20 mV FAIL retained visibly; design point stays 201 mVpk [P]; cap 0.
  Revisit trigger: trace supplied, or a licensed/customer limit cites a
  low-current point. Risk: if low-current accuracy later binds, gain stage
  is a late architecture change (freeze-visible).
- **N2 — Mandatory + gain-ranging.** Stage 0 offline (cap 0): owner supplies
  trace inputs above; price G=16–20 preamp + overload characterisation
  proposal with exact deck cap. No circuit design spend in Stage 0.
  Stage 1 (separate approval, cap priced in Stage 0) would characterise
  overload/headroom before any preamp sizing. Risk: PPA unknown; preamp
  flicker may force chopping (cold chop FAIL retained).
- **N3 — Mandatory amplitude, relaxed SNDR.** Owner sets a 20 mV criterion
  ≤72.77 dB ceiling (e.g. energy-error-based over billing interval) with
  derivation; labelled spec disposition, not a pass at 85 dB. Cap 0 offline
  derivation; any verification decks separate.
- **N4 — Sensor scaling instead of gain.** Larger shunt/sensor sensitivity
  raises both points; 201 mVpk headroom, burden/power, safety/isolation
  [U]. Cap 0 until sensor spec exists; cannot price today.

### Exact approval wording (pick one, verbatim)
> Approve N1: 85 dB at 20 mVpk is not mandatory until I supply the
> sensor/shunt and current-range trace. Keep the 20 mV FAIL retained,
> 201 mVpk provisional, cap 0, no gain-ranging design spend.

> Approve N2 Stage 0 only, cap 0 decks: 85 dB at 20 mVpk is mandatory at
> [owner: current point]. I will supply sensor/shunt, current range,
> overload limit, HPF and phase inputs. Price a G=16–20 low-range preamp
> plus overload characterisation proposal; no circuit design or decks yet.

> Approve N3: at 20 mVpk the criterion is [owner: value + derivation],
> replacing 85 dB at that point as a labelled spec disposition. 85 dB at
> 201 mVpk provisional unchanged. Cap 0 offline derivation.

**Default/recommendation:** N1. It spends nothing on an unanchored point
while keeping the FAIL honest; N2 is correct only with a named current.

---

## Item 2b — Foundry S1 (private draft excluded from push) + OP extraction

### Facts
Flicker disposition is the blocker: f1 ≈78.7 dB FAIL vs 85; f1/f0 mean
3.371 [M]; corrected closure needs multiplier distribution/applicability
checked per condition against the 9-row k_max table (min 1.319582), not a
single 1.52 breakeven. Existing OP logs lack per-device Id/Vgs/Vds for the
exact nominal devices [M]; a mismatch draw or different bias is not a
substitute. Policy A interim (fnoicor=0) with f1 FAIL visible.

### Channel options
- **S1 (recommended) — Private foundry/aggregator channel under NDA.**
  Only route for the full private pack. Cost: possible support/NDA
  overhead [U]. Requires every OWNER_FILL completed + signed sheet.
- **S3 — Staged:** generic public semantics first, private pack via S1 only
  if needed. Slower; two disclosures to control.
- **S5 — Intermediary** (design service/MPW aggregator/academic partner)
  holding the foundry relationship. Fee [U]; two-party confidentiality.
- **S4 — Do not send.** Cap 0; f1 FAIL and Policy-A interim persist;
  fallback ladder (guardband sizing / chop fresh approval / spec
  disposition / test structures) remains unpriced.
- **S2 — Public open-PDK channel:** stripped variant only, **never** the
  private pack. Not recommended as the sole route for this question.

OWNER_FILL fields owner must complete (names only; no values invented):
sender identity; recipient org + named contact/ticket route; customer/NDA
status + confidentiality marking + NDA reference; reply deadline +
escalation contact; volume/timeline disclosure level (none/range/exact);
PDK revision/model/simulator wording approved for disclosure; attachments
approved; who sends + channel; reply handling + disposition owner;
signature + date. **Stop rule: any remaining OWNER_FILL or unsigned sheet
⇒ do not send.** The private draft/annex are excluded from any push
regardless of channel; a push approval (item 8) never includes them.

### OP extraction options (separate from send)
- **OP-0, cap 0:** send with OP gap declared, or owner supplies values.
  Risk: key question partly unanswerable; reply may bounce back.
- **OP-1, cap 1 (recommended):** 1 deck, tt/27 °C/3.3 V, per-device OP
  (Id/Vgs/Vds) for all 19 nominal devices. Counting/stop rules above.
- **OP-2, cap 2:** OP-1 + ss/125 °C/3.3 V (worst-k row) deck. Use if the
  recipient is expected to judge corner applicability from our data.

### Exact approval wording
> Approve S1 private/NDA foundry route. I will complete every OWNER_FILL
> field and sign the send sheet; send only with zero OWNER_FILL remaining.
> Private draft/annex excluded from any push. This approves no simulator
> decks and no other channel.

> Approve OP-1, cap 1 deck: tt/27 °C/3.3 V per-device OP extraction for all
> 19 nominal devices, counting/stop rules as stated, unspent expires.
> (Or: OP-2, cap 2, adding ss/125 °C/3.3 V. Or: OP-0, cap 0, send with
> the OP gap declared.)

**Default/recommendation:** S1 + OP-1, but **default until signed is S4
(do not send)**. No recipient is invented here.

---

## Item 3 — Sigma-margin policy / balanced screen scope (before any MC)

### Facts [M/E]
Limits: tt σ ≤0.70 mV [gate]; cold σ ≤0.93 mV [P, unratified — owner must
ratify or replace]. C05 unchanged: gate 5,337.40 µm², σtt 0.7202,
σcold 0.9543 — **MC FAIL retained**. +5% W and +5% L growth (W/L and
multiplicity preserved), sensitivity estimates [E], not measured:

| Variant | Gate µm² (spare vs 5,400) | σtt est. mV | σcold est. mV | f1 SNDR est. |
|---|---:|---:|---:|---:|
| Balanced input+mirror | 5,397.67 (2.33) | 0.6920–0.6946 | 0.9193–0.9206 | 78.95 dB |
| Input-only | 5,385.37 (14.63) | 0.6982–0.7001 | 0.9267–0.9271 | 78.90 dB |
| Mirror-only | 5,349.70 (50.30) | 0.7141–0.7149 | 0.9470–0.9480 | 78.73 dB |
| C05 unchanged | 5,337.40 (62.60) | 0.7202 [M] | 0.9543 [M] | 78.69 dB |

- Balanced margin is **5.4–8.0 µV of σ (tt)**, 9.4–10.7 µV (cold). If true
  σ equalled the estimate, a fresh n=60 sample passes with only ~56–57%
  (tt) / ~57% (cold) probability — a coin flip, not closure. Share
  jackknife SEs ±4–8 pt (n=60) exceed the margin.
- Robust 90% single-sample pass needs true σ ≤0.628/0.835 mV ⇒ balanced
  +21.2% W/L each, gate **5,612 µm² (+212 over cap)** under same shares —
  or calibration/topology change. Bare-limit minimum is +3.9% each
  (gate 5,384 µm²).
- Realizability: input L 1.8→1.89 µm exact only on ≤0.01 µm grid; rounding
  to 1.90 ⇒ gate **5,400.40 µm², over cap**; W 10→10.5 µm breaks the 10 µm
  unit-finger template; grown mirror (31.5/2.1) no longer matches bias_gen
  replica (30/2); grown input diverges from bandgap servo OTA input;
  model-bin/NOIA geometry dependence [U]. Layout increment 151–241 µm² per
  OTA+bias [E] — 2.33 µm² gate spare is not a layout margin.
- PM: C05 minimum **28.32° vs 28° limit**; grown gate cap +10.25% loads
  nd/no; a >0.32° PM move fails and cannot be excluded offline. Power/
  systematic cold offset unchanged to first order [E]; cold SC 432.5 µV
  (margin 67.5 µV) unmeasured for grown geometry. f1 still **6.05 dB short**
  on every variant — growth does not disposition flicker.

### Margin-policy options
- **M-A Bare-limit:** MC entry if σ_est ≤ limit. Balanced qualifies on
  arithmetic; MC (60 tt + 60 cold) then has ~57% pass odds if estimates
  hold. Cheapest entry, highest repeat-spend risk.
- **M-B 5% entry margin (recommended):** MC entry only if σ_est ≤0.665 mV
  tt and ≤0.8835 mV cold. Balanced shortfall 27.0–29.6 µV (tt) /
  35.8–37.1 µV (cold) ⇒ **balanced alone does not enter MC**; forces
  calibration/topology/robust-growth pricing instead of a coin-flip MC.
- **M-C Robust target:** design to σ ≤0.628/0.835 mV (90% sample pass);
  implies gate-cap raise to ≥5,612 µm² class or calibration/topology.
  Freeze/PPA-visible owner decision.
- **M-D Stop growth:** keep C05 MC FAIL, rely on F5 research / candB
  fallback ordering; REG resistor-class prize stays unadopted. Cap 0.

### Screen scope before MC (recommended, whichever policy)
Stage 0 offline, cap 0: grid/bin/finger-template check, replica-tracking
review, PM sensitivity bound, cold-limit ratification. Stage 1
deterministic screen, **cap 14 decks**: balanced + input-only × 6
conditions (tt/27, typ/125 PM-min, ss/125, ff/−40, cold ss+V3.0+T−40,
hot ff+V3.6+T125) = 12 + 2 infrastructure contingency; gates: PM ≥28°,
SC ≤500 µV class, no systematic-offset regression vs C05 anchors, gate
area ≤5,400 µm² on the *rounded* grid geometry actually decked. **0 MC.**
MC (60+60) is a separate later approval, only for a variant meeting the
chosen margin policy after the screen. Input-only is screened alongside
balanced because its realizability risk is lower (14.63 µm² spare) despite
the σ near-miss (fails one decomposition by 0.00005 mV).

### Exact approval wording
> Approve sigma policy M-B: MC entry requires estimated sigma ≤0.665 mV tt
> and ≤0.8835 mV cold (5% margin); cold limit 0.93 mV [ratified / replaced
> by ___]. Approve balanced + input-only deterministic screen cap 14 decks
> (12 + 2 infra contingency), 0 MC, gates and counting/stop rules as
> stated. MC needs separate approval after the screen.

Alternatives verbatim: replace `M-B … 5% margin` with `M-A bare-limit:
MC entry at sigma_est ≤0.70/0.93 mV, accepting ~57% fresh-sample pass
odds` or `M-C robust: design target sigma ≤0.628/0.835 mV; price gate-cap
raise vs calibration/topology offline cap 0 before any decks` or
`M-D: stop growth, cap 0, C05 MC FAIL retained`.

**Default/recommendation:** M-B + cap-14 screen; **default is no screen
and no MC**. Do not spend MC on bare-limit arithmetic.

---

## Item 4 — CHV production topology / POR criteria, re-scoped diagnosis

### Facts [M]
C05 chV nb overshoot @1 µs ramp: typical 332.2, **ss 406.7**, ff 374.6 mV
vs five-channel max 39.0/49.1/13.0 mV. ff residue persists slow: 36.6 mV
@100 µs, 29.0 mV @10 ms; typ/ss vanish slow (≤3.4 mV). Controls @1 µs ss:
F5 1,375 mV, candB 1,296 mV — REG cuts ~3×, does not close. Steady chV
deviation −33…+58.1 mV (temperature-led). Finals in-window, no latch [M].
chV overshoot is a reported defect, not a gated FAIL and not a PASS;
startup signoff blocked on disposition.
**Topology mismatch:** in the afe3 deck only Int1's bias_gen is fed by the
real bandgap; the other five are ideal 12 µA sources modelling a 6×12 µA
production mirror; comparator bias part-ideal similarly; vref load is
Rref 10 MΩ only; Vcm/DAC divider fed from VDD; VDD/rst ramp together,
**no POR model, no bias_valid, no first-valid-conversion criterion**.
⇒ 406.7 mV is **testbench-asymmetric**; production overshoot (all six
real loads) is [U] — could appear on all six, differ, or shrink. The
prior 24-deck diagnosis is **not returned as-is**. Hypotheses H1–H5 stand,
H2 (loading asymmetry) strengthened: it is in the deck by construction.

### Topology options (owner confirms production intent first)
- **T1 — Single bandgap, real mirror outputs to all 6 bias_gens.**
  Matches the deck's stated modelling intent; diagnosis must model all
  six real loads + comparator + divider/decap. Mirror matching/gradient
  across AFE [U].
- **T2 — Per-channel bias_gen, each real-fed.** Six real loads, replica
  tracking per channel; more bandgap mirror branches, same loading class.
- **T3 — One shared bias_gen distributing nb/pb to all 6.** Deletes five
  bias_gens: gate saving ≈7.86 kµm² [D] (5×1.571 kµm²), helps AFE fit;
  distribution loading, gradient, single-point failure, nb-star routing
  [U]; freeze/PPA-visible.
- **T4 — Feed chV from supply-derived bias like other channels.** Removes
  asymmetry by construction; loses bandgap tracking (steady deviation
  class [U]); architecture decision, not assumed.

### POR / first-valid criteria options
- **P1 (recommended) — Ratify limits + gating:** overshoot ≤50 mV on
  **all six** channels at 1 µs/100 µs/10 ms ramps (same limit the five
  were gated to); `bias_valid` only when all six nb within ±50 mV of
  final **and** vref within owner-set band, held for owner-set dwell;
  first valid conversion only after `por_released ∧ bias_valid`;
  earlier conversions flagged invalid, never billed; relay AND-composition
  unchanged (unknown ⇒ 0).
- **P2 — Time blanking only:** hold conversions a fixed time after POR
  release. Rejected as sole criterion: ff residue (29–36.6 mV) survives
  slow ramps, so time alone does not bound deviation [M/D].
- **P3 — Report-only:** no limit ratified; startup signoff stays blocked.
  Cap 0, explicit acceptance of blocked signoff.
Owner-fill values (not invented): POR rise/fall thresholds + hysteresis +
dwell; brownout behaviour + relay safe state; vref valid band;
bias_valid dwell; maximum startup-time budget.

### Re-scoped diagnosis (only after topology + P-criteria picked)
Phase 0 offline audit, **cap 0**: feed topology, node loading/decap
inventory all six, extraction re-check on existing results. Stop: if
topology differs from record, correct record and re-scope before decks.
Phase 1 diagnosis, **cap 24 tran decks + 2 infra contingency = 26 max**:
3 corners (typ/ss/ff) × 2 ramps (1 µs, 100 µs) × 4 production-faithful
configs — (a) confirmed-topology baseline, all six real loads +
comparator + divider/decap + POR model; (b) ideal feed substitution;
(c) bandgap alone with full production-equivalent load; (d) ideal nb
clamp/decap probe. Acceptance [P]: baseline extraction reproduced and
H1/H2/H3 discriminated by (b)/(d)/slow-ramp deltas; stop if baseline
cannot be reproduced (measurement chain first) or both probes remove
<50% (hypotheses exhausted — report negative, owner re-scopes, no
fishing decks). Phase 2 fix screen (18) + Phase 3 verification (18)
**HOLD**, separate approvals; MC on startup separate future proposal.

### Exact approval wording
> Approve CHV topology T[1/2/3/4] as production intent and POR criteria
> P1: overshoot ≤50 mV all six channels all ramps, bias_valid and
> first-valid-conversion gating as stated; I will supply POR thresholds/
> hysteresis/dwell, brownout/relay safe state, vref band and startup-time
> budget. Approve Phase 0 cap 0 plus re-scoped Phase 1 cap 26 decks
> (24 + 2 infra contingency), counting/stop rules as stated. Phase 2/3
> and any fix/adoption remain HOLD.

**Default/recommendation:** T1 or T3 (T3 only if AFE area prize is worth
distribution risk — decide explicitly) + P1 + cap 26; **default is no
diagnosis decks and startup signoff blocked**.

---

## Defaults if owner decides nothing
All HOLD: FAILs retained (fnoicor=1 ~78.7 dB, 20 mV, C05 MC σtt 0.720 >
0.70, B v2 Phase A), Policy A interim, F5 research reference / candB
fallback / REG C05 subject, adoption/architecture/freeze HOLD, nothing
sent/run/pushed, private foundry draft excluded from any push, unspent
caps from prior approvals do not carry into any option above.
