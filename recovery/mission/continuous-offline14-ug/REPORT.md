# Offline14 — U-G gear cross-method: NEW bounded proposal UG19

**Offline only: 0 simulator/live runs in this proposal. Proposal only, nothing
approved, nothing run.** Basis [M]: U18 (owner-approved 2026-12-22 09:35 IST)
spent **2/18, contingency 1/1 used, 16 expired, no carry-over**; pushed
smart-meter `6178dce`, AEIC `f560c9a` (heads re-read this checkpoint).
Deck 1 U-R (TOL-2 + `itl4=50`) rc=1 56.2 s, timestep-too-small at
32.86 µs, node `pb_fold`, identical abort to T19 deck 3; contingency U-M
(intermediate tolerance + `itl4=50`) rc=1 54.8 s, same 32.86 µs switching
event, node `xota.no`. U1–U4 never evaluated; no e/Q extracted from partial
raws; no circuit verdict. **F6 FAIL retained permanently, Phase B147 HOLD,
adoption/architecture/freeze HOLD, F5 preferred research, candB fallback,
fnoicor=1/20 mV/tt σ FAILs retained, limits Q/D/tail/budget 500/500/50/50 µV
unchanged.** PPA unchanged: die 3.3×3.3 mm, logic 1.037, SRAM 3.109 mm²,
AFE 4.77 mW, FW 14,718 B, CPA unknown.
Labels [M] measured · [D] derived · [E] estimate · [U] unknown.
Sources: `continuous-u18-exec/REPORT.md`, `continuous-offline13-tol2/REPORT.md`,
`continuous-t19-exec/REPORT.md`, `continuous-offline12-tolerance/REPORT.md`.

Bundles referenced:
- **TOL-1 trap (mandated, unchanged):** `.options reltol=1e-5 abstol=1e-12
  vntol=1e-7`, `.tran 0.5n 3.9432e-05 0 0.1n uic`, default trapezoidal method.
- **TOL-2 trap (failed 3×, retired):** `reltol=3e-6 abstol=3e-13 vntol=3e-8`,
  maxstep 0.05n — aborted at 32.86 µs as plain (T19), +`itl4=50` (U-R), and
  at intermediate tolerance +`itl4=50` (U-M). It must not be retried, tuned,
  or silently substituted; every bundle below is a **new untested bundle**
  needing this fresh approval.

## 1. What U18 changed — and what it did not

1. **Newton iteration cap is not the rescue [M/D].** U-R raised only `itl4`
   and reproduced the T19 abort at the identical time/timestep/node. Either
   collapse is LTE/trtol step rejection or trapezoidal ringing on the switch
   discontinuity (offline13 §1.4), or Newton fails in a way more iterations
   cannot fix. The log still does not distinguish these [U].
2. **Tolerance retreat within trap also fails [M].** U-M (2× tighter than
   TOL-1 instead of 3.33×) aborted at the same event. The trap failure
   boundary lies somewhere between TOL-1 (converges, decks 1–2 T19 rc=0) and
   2× tightening — its exact location is unknown and mapping it would be
   bundle-shopping, not fencing [D].
3. **TOL-1 trap remains unfenced [M].** No tighter or cross-method comparison
   has ever completed. The TOL-1 diagnostic (F5_hot m_max=0.344 µV,
   Q=673.6 µV MUST-FAIL direction) is encouraging but is not a gate.
4. **The remaining untried axis is integration method [D].** Gear/BDF is
   L-stable and dissipative where trapezoidal is A-stable and oscillatory;
   if collapse is trap ringing on the `sw` discontinuity, gear should step
   through the same event at the same tight tolerances. If gear also
   collapses, the discontinuity/model-region hypothesis strengthens and the
   extraction-qualification path on this deck family should close (UG0-stop)
   rather than escalate to circuit-perturbing bundles.

## 2. Candidate bundles (each a NEW untested bundle)

| id | bundle (delta vs stated base) | what agreement would prove | verdict |
|---|---|---|---|
| **UG-T2 (primary)** | TOL-2 tolerances/maxstep 0.05n + `method=gear` only (no itl4 — U18 showed it irrelevant; isolating method keeps attribution clean) | Tightened-tolerance fence via cross-method: gear at 3.33× tighter tolerances agreeing with trap TOL-1 bounds combined tolerance+method error on e/D/tail | **RECOMMENDED, fail-fast deck 1** |
| **UG-T1 (paired)** | TOL-1 tolerances/maxstep 0.1n + `method=gear` only | Pure method fence at mandated tolerances: isolates trap-ringing/method error with zero tolerance change | **RECOMMENDED, deck 2** |
| UG-G2 | UG-T2 + `maxord` pinned (e.g. 2) | Removes order-selection variability [U: ngspice default maxord] | Reject for this cap: pinning an unrecorded default is a second knob; G0 records the default instead, any pin is a future bundle |
| UG-GI | UG-T2 + `itl4=50` | Nothing extra: itl4 already shown non-rescuing in trap | Reject (confounds attribution) |
| U-gmin / rshunt / cap on pb_fold | Circuit perturbation | Convergence bought by changing the circuit; perturbation bound on floating SC nodes unproven | Reject (fence void) — unchanged from offline13 |
| U-trtol either direction | LTE acceptance change | trtol↑ loosens what is being fenced; trtol↓ worsens collapse | Reject — unchanged |
| Selective abstol/vntol loosening | Decomposition search | Sequential trying-until-pass | Reject — unchanged |
| Maxstep-only trap | TOL-1 tol + maxstep 0.025n | Timestep-truncation only; silent on tolerance/method | Reject (insufficient licence) — unchanged |
| — | Loosening TOL-1; adopting gear/TOL-2 as production setting; netlist edits | Changes mandated setting or circuit | Forbidden; G0 diff whitelist voids it |

**Damping-bias caveat, stated before spend [D/U]:** Gear/BDF numerical
damping can bias the ~5 µV settle tail the extraction gate cares about, in
the dissipative direction, where trap error is oscillatory. Agreement
≤5 µV between methods with opposite error character is therefore meaningful
evidence — but it bounds only the *difference*; a bias shared by both
(same BSIM model region, same switch model, same tolerances in UG-T1) is
not fenced by agreement. UG-T2's tightened tolerances cover the tolerance
axis; the model axis remains foundry/model validation (flicker policy C),
which this proposal does not disposition. **Disagreement is uninterpretable
by construction** (which method is wrong is unknown) and therefore stops
the campaign — it never licenses picking the preferred answer, averaging,
or trying a third bundle inside the cap.

Selection-bias bound [D]: exactly **two** new bundles, pre-registered, fixed
order, both reported whatever happens. **Contingency 0** — U18 consumed the
contingency idea; there is no fallback bundle in this cap. Any rc≠0 or
converged-but-disagreeing result stops everything.

## 3. Recommended option UG19 — exact decks, order, cap

**Cap 19 = 19 planned + 0 contingency.** Reused at 0 spend (hash-verified at
G0): T19 decks 1–2 (`tol_F5_hot_base`, `tol_F5_hot_ip05` @TOL-1 trap) and
cap8 deck7 (`diag_F5_hot_im05_tight`, F5_hot −0.5 mV @TOL-1 trap) as
comparators. Expired U18 decks 2–17 do **not** carry over; their T-B content
is re-approved here as decks 6–19. Fail-fast: the exact known-failing point
runs first under gear, before any gated spend.

| n | deck | row / Vinj | bundle | purpose |
|---|---|---|---|---|
| 1 | `ug_F5_hot_im05_gearT2` | F5_hot −0.5 mV | UG-T2 | exact T19/U18 failing point, gear; vs reused cap8 deck7 trap TOL-1 |
| 2 | `ug_F5_hot_im05_gearT1` | F5_hot −0.5 mV | UG-T1 | pure method fence, same row/comparator |
| 3 | `ug_C05_cold_base_tol1` | C05_cold base | TOL-1 trap | gated-row comparator (never run; was U18 deck 2) |
| 4 | `ug_C05_cold_base_gearT2` | C05_cold base | UG-T2 | tightened cross-method on gated cold row; vs deck 3 |
| 5 | `ug_C05_cold_base_gearT1` | C05_cold base | UG-T1 | method fence on gated cold row; vs deck 3 |
| 6 | `ug_C05_tt_base` | C05_tt base | TOL-1 trap | T-B gated |
| 7 | `ug_C05_tt_ip1494` | C05_tt +1.493502 mV | TOL-1 trap | T-B gated, d=Vos_gate |
| 8 | `ug_C05_tt_im1494` | C05_tt −1.493502 mV | TOL-1 trap | T-B gated |
| 9 | `ug_C05_cold_ip2257` | C05_cold +2.256561 mV | TOL-1 trap | T-B gated (base = deck 3) |
| 10 | `ug_C05_cold_im2257` | C05_cold −2.256561 mV | TOL-1 trap | T-B gated |
| 11 | `ug_candB_tt_base` | candB_tt base | TOL-1 trap | T-B control (diagnostic fences) |
| 12 | `ug_candB_tt_ip05` | candB_tt +0.5 mV | TOL-1 trap | T-B control |
| 13 | `ug_candB_tt_im05` | candB_tt −0.5 mV | TOL-1 trap | T-B control |
| 14 | `ug_F5_tt_base` | F5_tt base | TOL-1 trap | never-run holdout |
| 15 | `ug_F5_tt_ip1` | F5_tt +1 mV | TOL-1 trap | holdout |
| 16 | `ug_F5_tt_im1` | F5_tt −1 mV | TOL-1 trap | holdout |
| 17 | `ug_F5_cold_base` | F5_cold base | TOL-1 trap | F4 MUST-PASS control |
| 18 | `ug_candB_cold_base` | candB_cold base | TOL-1 trap | F4 MUST-PASS control |
| 19 | `ug_candB_hot_base` | candB_hot base | TOL-1 trap | F4 MUST-FAIL control |

Alternatives: **UG0-stop cap0** (honest default; extraction qualification on
this path closed, Phase B147 never on this path); **UG5 convergence-only
cap5** (decks 1–5 only — resolves cross-method fence but T-B then needs yet
another approval cycle; not recommended, same reasoning as offline13 U4);
all §2 rejected bundles stay rejected.
Wall [E/U]: trap TOL-1 decks ~33–35 s [M] ×15 ≈ 8–9 min; gear deck wall
unknown [U] (failed trap ultra took ~55 s to abort at 83% [M]); per-deck
timeout 300 s pre-registered (timeout counts as spent and stops; no
contingency exists to trigger).

## 4. Gates, stop, counting (pre-registered, none weaker than offline12/13)

- **G0 provenance (0 spent):** ngspice version recorded and identical to
  T19/U18 runs (mismatch = stop at 0 spent; reused comparators void);
  reused deck/raw hashes verified vs T19/cap8 manifests; every new deck
  diffs vs its archived counterpart only in title/comment/Vinj/Xota/write/
  .options/.tran, with .options/.tran exactly the §2/§3 bundle for that deck
  (`method=gear` is the sole added option on gear decks; no itl4/gmin/trtol/
  maxord/rshunt/netlist change); gear default order (`maxord`) recorded from
  the run log/options echo, not assumed; extraction asserts raw column
  name = `v(out)` before reading. Fail = 0 spent.
- **UG1 cross-method fence (replaces offline13 U1, same strength):** on
  F5_hot −0.5 mV **and** C05_cold base, for **both** UG-T2 and UG-T1 vs trap
  TOL-1 comparator: max_j |e_gear − e_trapTOL1| ≤ **5 µV**; |ΔD|, |Δtail|
  ≤ 5 µV. (5 µV = 10% of 50 µV extraction budget, unchanged. No Richardson
  tightening: method change confounds the p=1 extrapolation, so the gate
  stays at the original U-R strength rather than pretending to U-M's 3.5 µV
  arithmetic.) Any exceedance = STOP, uninterpretable, no averaging, no
  third bundle. rc≠0 on any gear deck = STOP (spent so far expires rest).
- **UG2 control shift fence (= offline13 U2):** F5_hot @trap TOL-1 (reused
  base/+0.5/−0.5) m_max ≤5 µV and Q >500 µV MUST-FAIL retained; verdict
  flip = STOP for reinterpretation. Diagnostic 0.344/673.6 µV predicts pass
  [M] but does not pre-satisfy; recompute under G0 provenance.
- **UG3 gated C05 (= offline13 U3):** C05 tt/cold at d=Vos_gate, no
  extrapolation: F1 parity range ≤5%, F2 ≤50 µV, m_max ≤5 µV, shifted-Q
  ≤50 µV, E_comb ≤50 µV, Q/D ≤500 µV, tail ≤50 µV.
- **UG4 controls/holdout (= offline13 U4):** F5_cold/candB_cold Q ≤500,
  candB_hot Q >500 (verdict invariance); F5_tt holdout F1 ≤5%, m_max ≤5 µV;
  candB_tt diagnostic-reported only, known pooled-parity failure not gated
  and not retro-passed if it improves.
- **Stop:** first stopping-gate FAIL or any rc≠0/timeout stops all remaining
  decks. No result retry, no bundle/tolerance/method tuning inside the cap,
  no threshold edits, no contingency. F6 FAIL and Phase B147 HOLD stand
  whatever UG19's outcome.
- **Counting:** every ngspice invocation = 1, pre-incremented, including
  rc≠0/timeout; cap 19 hard; re-extraction of an existing raw = 0; unspent
  expires, no carry-over; spent T19 3/19, cap8, and U18 2/18 budgets are
  not revived.

## 5. What UG19 licenses — and what it does not

- **If UG1–UG4 all PASS:** licenses only a **fresh owner decision** on Phase
  B147 — never B147 itself. That decision must restate B147 composition,
  re-price at trap TOL-1 wall (~86 min serial [E]), mandate trap TOL-1 for
  every B147 deck, pre-register the level-envelope abstain-and-report rule
  (abstentions never counted as pass), and state verbatim that the fence is
  **cross-method (gear tightened + gear at mandated tolerances vs trap
  TOL-1) and that trap TOL-2 never converged** — a different, explicitly
  weaker-in-one-axis fence than the originally intended trap-tightening.
  Claim scope stays narrow: C05 tt/cold gated extraction at trap TOL-1 only;
  hot MC and candB/F5 MC unclaimed. σ pass odds (~17% both-σ [E]) and
  fnoicor=1/20 mV/tt-σ FAILs unchanged — UG19 buys extraction qualification
  only, not adoption.
- **If UG19 stops/fails:** Phase B147 stays HOLD. Recommended then is
  **UG0-stop**: three trap bundles and (in that branch) gear will have failed
  to fence TOL-1, and the remaining bundles are circuit-perturbing or
  fence-voiding (§2). Extraction qualification would need a different deck
  family or measurement definition under a fresh proposal — not a fourth
  bundle on this one. No partial credit: e.g. UG1 pass + UG3 fail licenses
  nothing; UG-T1 pass + UG-T2 abort licenses nothing (pre-registered, deck 1
  runs first precisely so this branch costs 1 spent).
- **Never licensed by UG19:** adopting gear/TOL-2 as production setting,
  loosening TOL-1, retro-passing F6, adoption/architecture/freeze, treating
  cross-method agreement as foundry/model validation, or quoting gear tail
  values as circuit truth where they differ from trap within gate.

## 6. Risks

- **Gear may also collapse [U]:** if the 32.86 µs event is a genuine
  model-region discontinuity rather than trap ringing, UG-T2 aborts like
  its predecessors; cost is 1 spent and a clean UG0-stop decision.
- **Damping bias inside gate [D/U]:** gear tail bias up to the 5 µV gate
  could hide inside agreement; bounded by gate = 10% of extraction budget
  and by UG-T2 tightening, not eliminated. B147 decision inherits this.
- **Shared-bias blindness [D]:** both methods share BSIM/switch models;
  agreement cannot fence model error (policy C remains open).
- **Order variability [U]:** variable-order gear may take different orders
  across rows/draws; G0 records defaults, UG1's two-row agreement bounds
  its extraction impact on those rows only. B147 draws remain trap TOL-1,
  so gear order never enters production extraction.
- **Two-row fence ≠ every MC draw:** envelope abstention bounds, not
  eliminates, draw-level sensitivity (offline12 §7, unchanged).
- **Reuse risk:** comparators from two prior campaigns; G0 hash + version
  identity is a hard gate so stale reuse stops at 0 spent.
- **Cost creep / fence erosion:** trap TOL-1 wall (~5× default) on all
  future SC-extraction/MC decks remains the durable cost; reverting to
  default tolerance or to gear for speed is a fence breach, not optimisation.
- **Post-hoc temptation:** bundles/gates/order registered before spend;
  both gear bundles reported whatever happens; F6 stays FAIL in the record
  even if UG19 passes cleanly.

## 7. Approval wording (verbatim, if owner chooses UG19)

> Approve U-G gear cross-method UG19 cap19 contingency0 exact decks/gates/stop
> as continuous-offline14-ug REPORT.md: bundles UG-T2 = TOL-2 tolerances/
> maxstep + method=gear and UG-T1 = TOL-1 tolerances/maxstep + method=gear,
> trap TOL-1 unchanged and mandated for SC extraction, F6 FAIL retained,
> Phase B147 HOLD pending fresh decision, limits 500/500/50 unchanged,
> unspent expires no carry-over.

Default if no approval: UG0-stop — nothing runs, Phase B147 stays HOLD.

## 8. Consolidated owner next (unchanged, each separate)

UG19 cap19 or UG0-stop; OP-1 cap1 / screen14 / CHV26 / host-build cap1
(offline11–13, separately approvable); foundry S1/OP + OWNER_FILL/send;
AFE 1650×266 planning frame (no fit claim); SEC/DFT/POR fail-closed picks;
AEIC fixtures/kickback ABSTAIN; noise N1 cap0. Defaults HOLD/no-send.
Gates freeze/KLayout/RD-012/3-hourly unchanged.
