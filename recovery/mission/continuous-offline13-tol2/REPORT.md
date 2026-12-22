# Offline13 — TOL-2 convergence rescue: NEW bounded proposal U18

**Offline only: 0 simulator/live/push. Proposal only, nothing approved, nothing run.**
Basis [M]: T19 (owner-approved 2026-12-22 09:24 IST) spent **3/19, contingency 0,
16 expired, no carry-over**. Deck 1 `tol_F5_hot_base` TOL-1 rc=0 33.2 s
D=18.58 µV tail=4.94 µV; deck 2 `tol_F5_hot_ip05` TOL-1 rc=0 34.0 s D=17.55 µV
tail=4.96 µV; deck 3 `tol_F5_hot_im05_ultra` TOL-2 **rc=1 56.6 s, ngspice
`TRAN: Timestep too small; time = 3.286e-05, timestep = 2.74955e-23: trouble
with node "pb_fold"`**. T1/T2 never evaluated, T-B decks 4–19 never run.
Diagnostic only (not a gate): F5_hot @TOL-1 m_max=0.344 µV, K_row=986.30 µV/mV,
Q=673.6 µV >500 (MUST-FAIL direction retained).
**F6 FAIL retained permanently, Phase B147 HOLD, adoption/architecture/freeze
HOLD, F5 preferred research, candB fallback, fnoicor=1/20 mV/tt σ FAILs
retained, limits Q/D/tail/budget 500/500/50/50 µV unchanged.** PPA unchanged:
die 3.3×3.3 mm, logic 1.037, SRAM 3.109 mm², AFE 4.77 mW, FW 14,718 B,
CPA unknown. Labels [M] measured · [D] derived · [E] estimate · [U] unknown.
Sources: `continuous-t19-exec/REPORT.md` (+ledger/results/deck/log read
offline), `continuous-offline12-tolerance/REPORT.md` + `proposal.json`.

Bundles referenced:
- **TOL-1 (mandated, unchanged):** `.options reltol=1e-5 abstol=1e-12 vntol=1e-7`,
  `.tran 0.5n 3.9432e-05 0 0.1n uic`.
- **TOL-2 ultra (failed, retired as-is):** `reltol=3e-6 abstol=3e-13 vntol=3e-8`,
  maxstep 0.05n. It must not be silently substituted, retried, or tuned inside
  the old cap; every bundle below is a **new untested bundle** needing this
  fresh approval.

## 1. Failure analysis — what deck 3 does and does not establish

1. **Failure is at a switching event, not in the settle tail [M/D].**
   Abort time 32.86 µs = exactly 10 × 3286 ns SC period: phi1 rising edge and
   the Vin PWL step 1.25→2.05 V at 32860–32861 ns, i.e. start of cycle 11,
   at 83.3% of the 39.432 µs tran. Partial raw ends before the long-settle
   samples; no e/Q was or may be extracted from it. Nine identical earlier
   switching events in the same deck passed, so this is a marginal,
   state-dependent convergence collapse (integrator/bias state drifted into a
   harder region), not a deck that can never run.
2. **Timestep collapse is numerical, not a circuit verdict [D].** Final
   timestep 2.75e-23 s is below the double-precision time resolution at
   32.86 µs (~7e-21 s ulp): the solver repeatedly rejected/halved steps
   (Newton non-convergence and/or LTE rejection at the switch discontinuity)
   until it gave up. This says nothing measured about F5_hot settling, Q, or
   TOL-1 correctness — and it is not a pass of anything either.
3. **`pb_fold` is the reported trouble node, not a proven root cause [M/U].**
   It is the diode-connected NMOS bias node (Xmbnr w=11u l=7.9u m=2, 12 µA
   Inb) gating both fold current sources (Xmnf1/2 m=11); no explicit capacitor,
   coupled to the swinging nd1/nd2 through gate–drain capacitance at every SC
   transition. OP is sane (v(pb_fold)=0.7388 V [M]). SPICE names the node with
   the worst convergence error; that localises the symptom to the bias/fold
   interface under tight tolerance, not to a physical defect.
4. **The failed bundle is confounded [D].** TOL-2 tightened four knobs at once
   vs TOL-1 (reltol/abstol/vntol each 3.33×, maxstep 2×), so the failure
   cannot be attributed to any one of them. Scale check: abstol=3e-13 A is
   2.5e-8 of the 12 µA bias current; vntol=3e-8 V on ~1 V nodes; the switch
   model (`sw vt=0.5 vh=0.05 ron=20 roff=1e10`) has a discontinuous derivative
   that trapezoidal integration can ring on [U]. Which criterion (Newton
   iteration limit vs LTE/trtol rejection vs trap ringing) actually collapsed
   the step is **unknown** — the log does not distinguish them.
5. **TOL-1 itself is neither vindicated nor indicted [M].** Decks 1–2 pass
   rc=0 at TOL-1 and the diagnostic m_max/Q direction is encouraging, but
   with no completed tighter comparison, T1 convergence and T2 formally
   remain unevaluated. Upgrading the diagnostic to a gate would repeat the
   default-tolerance mistake in mirror image (offline12 §1).

Design consequence: the rescue bundle should, in order of preference,
(a) change **no equation, tolerance, or integration method** — only give the
solver more chances to satisfy the *same* tight criteria; failing that,
(b) retreat the tightness ratio monotonically while keeping method and
maxstep, with a proportionally tightened agreement gate; and never
(c) perturb the circuit (gmin/rshunt/added caps) or loosen LTE (trtol↑) to
buy convergence, because then agreement no longer fences TOL-1.

## 2. Candidate convergence-check bundles (each a NEW untested bundle)

| id | bundle (delta vs stated base) | what agreement would prove | verdict |
|---|---|---|---|
| **U-R (primary)** | Exact TOL-2 (`reltol=3e-6 abstol=3e-13 vntol=3e-8`, maxstep 0.05n) **+ `itl4=50`** only | Full original T1 fence: same equations/tolerances/method (trap), only transient Newton iteration cap raised (SPICE3 default itl4=10 [U — verify at U0]). A converged deck satisfies identical tight criteria, so fence strength is undiminished | **RECOMMENDED primary** |
| **U-M (contingency)** | Intermediate tolerance `reltol=5e-6 abstol=5e-13 vntol=5e-8`, maxstep 0.05n, `itl4=50` | Weaker fence: tightness ratio vs TOL-1 is 2× not 3.33×. Compensated by tightening the agreement gate 5→3.5 µV (§4, Richardson p=1 heuristic [D/E], p itself [U]) | **Pre-registered contingency only**, on U-R infrastructure failure (§3) |
| U-X maxstep-only | TOL-1 tolerances + maxstep 0.025n | Timestep-truncation insensitivity only; says nothing about Newton/LTE tolerance convergence, which is the open question | Reject for this cap (insufficient licence) |
| U-T tolerance-only | TOL-2 tolerances + maxstep back to 0.1n | Attribution diagnostic (was maxstep-halving implicated? — implausible, smaller maxstep does not force step collapse) | Reject (likely re-fails, spends cap on attribution, not licence) |
| U-G method=gear | TOL-2 tolerances/maxstep + `method=gear` (+itl4) | Cross-method agreement would be strong, but Gear/BDF numerical damping can bias the ~5 µV settle tail the gate cares about, and disagreement is uninterpretable (which method is wrong?) | Reserve for a fresh proposal if U-R/U-M both fail; **not** in this cap (bounds bundle-shopping to 2) |
| U-gmin | TOL-2 + `gmin` raised (e.g. 1e-11/1e-10) | Convergence bought by perturbing device/junction conductance; floating SC nodes (ns/nb1/n1 behind roff=1e10 switches) make the perturbation bound non-trivial and unproven offline | Reject (circuit perturbation, fence void until bounded) |
| U-trtol | TOL-2 + `trtol` changed (default 7) | trtol↑ loosens LTE acceptance — defeats the tightening being fenced; trtol↓ tightens LTE and predictably worsens step collapse | Reject both directions |
| U-S selective | Loosen only abstol *or* only vntol back toward TOL-1 | Decomposition search over which criterion binds; each variant is another bundle and invites sequential trying-until-pass | Reject in this cap |
| — | rshunt / cap on pb_fold / any netlist edit; loosening TOL-1; adopting TOL-2/U-R/U-M as production setting | Changes the circuit or the mandated setting | Forbidden; deck-diff whitelist (§4 U0) voids it |

Selection-bias bound [D]: exactly **two** bundles are pre-registered, in fixed
order, both reported whatever happens. The contingency may trigger **only** on
infrastructure non-convergence (rc≠0, timestep-too-small), never on a
converged-but-disagreeing result — shopping for agreement after a disagreement
is prohibited and stops the campaign instead.

## 3. Recommended option U18 — exact decks, order, cap, contingency

**Cap 18 = 17 planned + 1 contingency, contingency usable only as specified.**
Reused at 0 spend (hash-verified at U0, §4): T19 decks 1–2
(`tol_F5_hot_base`, `tol_F5_hot_ip05` @TOL-1) and cap8 deck7
(`diag_F5_hot_im05_tight`, F5_hot −0.5 mV @TOL-1) as comparators. All other
decks are new invocations; the expired T19 decks 4–19 are **not** carried
over — their T-B content is re-approved here as decks 4–17 below.
Fail-fast order: the exact known-failing point runs first, before any gated
spend. `<R|M>` = whichever of U-R/U-M passed deck 1/1c; that same bundle is
used for deck 3 (pre-registered branching, no mixing).

| n | deck | row / Vinj | bundle | purpose |
|---|---|---|---|---|
| 1 | `u_F5_hot_im05_ultraR` | F5_hot −0.5 mV | U-R | exact T19 deck-3 point, rescue bundle; vs reused cap8 deck7 @TOL-1 |
| 1c | `u_F5_hot_im05_ultraM` | F5_hot −0.5 mV | U-M | **contingency only** if deck 1 rc≠0 timestep-too-small/non-convergence |
| 2 | `u_C05_cold_base_tol1` | C05_cold base | TOL-1 | gated-row comparator (was T19 deck 4) |
| 3 | `u_C05_cold_base_ultra<R\|M>` | C05_cold base | U-R or U-M | convergence on gated cold row; vs deck 2 |
| 4 | `u_C05_tt_base` | C05_tt base | TOL-1 | T-B gated |
| 5 | `u_C05_tt_ip1494` | C05_tt +1.493502 mV | TOL-1 | T-B gated, d=Vos_gate |
| 6 | `u_C05_tt_im1494` | C05_tt −1.493502 mV | TOL-1 | T-B gated |
| 7 | `u_C05_cold_ip2257` | C05_cold +2.256561 mV | TOL-1 | T-B gated (base = deck 2) |
| 8 | `u_C05_cold_im2257` | C05_cold −2.256561 mV | TOL-1 | T-B gated |
| 9 | `u_candB_tt_base` | candB_tt base | TOL-1 | T-B control (diagnostic fences) |
| 10 | `u_candB_tt_ip05` | candB_tt +0.5 mV | TOL-1 | T-B control |
| 11 | `u_candB_tt_im05` | candB_tt −0.5 mV | TOL-1 | T-B control |
| 12 | `u_F5_tt_base` | F5_tt base | TOL-1 | never-run holdout |
| 13 | `u_F5_tt_ip1` | F5_tt +1 mV | TOL-1 | holdout |
| 14 | `u_F5_tt_im1` | F5_tt −1 mV | TOL-1 | holdout |
| 15 | `u_F5_cold_base` | F5_cold base | TOL-1 | F4 MUST-PASS control |
| 16 | `u_candB_cold_base` | candB_cold base | TOL-1 | F4 MUST-PASS control |
| 17 | `u_candB_hot_base` | candB_hot base | TOL-1 | F4 MUST-FAIL control |

Alternatives: **U0-stop cap0** (honest default; extraction qualification path
closed, Phase B147 never on this path); **U4 convergence-only cap4**
(decks 1/1c/2/3 only — resolves T1/T2 but T-B then needs yet another approval
cycle; not recommended); U-G/U-gmin/U-trtol variants rejected per §2.
Wall [E]: TOL-1 decks ~33–35 s [M]; U-R/U-M decks slower, failed ultra took
56.6 s to abort at 83% [M] ⇒ full U18 ≈ 11–14 min serial [E]; per-deck
timeout 300 s pre-registered (timeout counts as spent and stops; it does
**not** trigger the contingency — only a logged timestep-too-small /
non-convergence abort does).

## 4. Gates, stop, counting (pre-registered, none weaker than offline12)

- **U0 provenance (0 spent):** ngspice version recorded and identical to T19
  run (mismatch = stop at 0 spent, fresh decision; reused comparators void);
  reused deck/raw hashes verified vs T19/cap8 manifests; every new deck diffs
  vs its archived counterpart only in title/comment/Vinj/Xota/write/.options/
  .tran, with .options/.tran exactly the §2/§3 bundle for that deck (itl4=50
  is the sole added option; no gmin/trtol/method/rshunt/netlist change);
  extraction asserts raw column name = `v(out)` before reading. Fail = 0 spent.
- **U1 convergence (= offline12 T1, bundle-aware):** on F5_hot −0.5 mV **and**
  C05_cold base, max_j |e_ultra − e_TOL1| ≤ **5 µV** if U-R was used, ≤ **3.5 µV**
  if U-M contingency was used; |ΔD|, |Δtail| ≤ same bound. (5 µV = 10% of
  50 µV extraction budget; 3.5 µV keeps the Richardson p=1 inferred TOL-1
  error bound ≈7 µV unchanged when the ratio drops 3.33×→2× [D/E].)
  Converged-but-exceeding = STOP, no contingency, no bundle shopping.
- **U2 control shift fence (= T2):** F5_hot @TOL-1 (reused base/+0.5/−0.5)
  m_max ≤5 µV and Q >500 µV MUST-FAIL retained; verdict flip = STOP for
  reinterpretation. (Diagnostic values 0.344 µV / 673.6 µV predict pass [M]
  but do not pre-satisfy the gate; recompute under U0 provenance.)
- **U3 gated C05 (= T3):** C05 tt/cold at d=Vos_gate, no extrapolation:
  F1 parity range ≤5%, F2 ≤50 µV, m_max ≤5 µV, shifted-Q ≤50 µV, E_comb
  ≤50 µV, Q/D ≤500 µV, tail ≤50 µV.
- **U4 controls/holdout (= T4):** F5_cold/candB_cold Q ≤500, candB_hot
  Q >500 (verdict invariance); F5_tt holdout F1 ≤5%, m_max ≤5 µV; candB_tt
  diagnostic-reported only, known pooled-parity failure not gated and not
  retro-passed if it improves.
- **Stop:** first stopping-gate FAIL, or rc≠0 on any deck except deck 1
  triggering 1c, stops all remaining decks. Deck 1c rc≠0 stops everything
  (spent 2, 16 expire). No result retry, no tolerance/bundle tuning inside
  the cap, no threshold edits, no third bundle. F6 FAIL and Phase B147 HOLD
  stand whatever U18's outcome.
- **Counting:** every ngspice invocation = 1, pre-incremented, including
  rc≠0/timeout/contingency; cap 18 hard; re-extraction of an existing raw
  = 0; unspent (including unused contingency) expires, no carry-over to any
  future cap, spent T19 3/19 and cap8 budgets are not revived.

## 5. What U18 licenses — and what it does not

- **If U1–U4 all PASS:** licenses only a **fresh owner decision** on Phase
  B147 — never B147 itself. That decision must restate B147 deck composition,
  re-price at TOL-1 wall (~86 min serial [E]), mandate TOL-1 for every B147
  deck, pre-register the level-envelope abstain-and-report rule (abstentions
  never counted as pass), and state explicitly if the U-M contingency bundle
  was the one that qualified (weaker 2× fence). Claim scope stays narrow:
  C05 tt/cold gated extraction at TOL-1 only; hot MC and candB/F5 MC
  unclaimed. σ pass odds (~17% both-σ [E]) and fnoicor=1/20 mV/tt-σ FAILs
  unchanged — U18 buys extraction qualification only, not adoption.
- **If U1 passes via U-R:** TOL-1 convergence is fenced at the originally
  intended strength on two rows (sensitivity row + gated cold row).
- **If U1 passes via U-M:** convergence is fenced at reduced ratio with a
  tightened gate; the B147 decision inherits that caveat verbatim.
- **If U18 stops/fails:** Phase B147 stays HOLD, extraction qualification
  remains open/closed per owner choice (U0-stop, or a fresh U-G cross-method
  proposal); no partial credit — e.g. U1 pass + U3 fail licenses nothing.
- **Never licensed by U18:** adopting U-R/U-M/TOL-2 as a production setting,
  loosening TOL-1, retro-passing F6, adoption/architecture/freeze, or
  treating tight-tolerance agreement as foundry/model validation.

## 6. Risks

- **itl4 may not help [U]:** if step collapse is LTE/trtol rejection or trap
  ringing rather than Newton iteration exhaustion, U-R fails identically and
  U-M is the only in-cap fallback; both failing costs 2 spent and returns to
  a fresh decision (U-G gear is the reserved next candidate, with its own
  damping-bias caveat).
- **Newton branch-jumping:** more iterations could converge to a different
  solution branch at a switch event; mitigated by U1 agreement vs TOL-1 on
  two rows and U2/U4 verdict-invariance — a branch jump that still agrees
  ≤5/3.5 µV on e/D/tail is, by the gate's definition, immaterial to extraction.
- **Tight ≠ true:** TOL-1/U-R/U-M may jointly smooth a genuine BSIM
  model-region discontinuity; foundry/model validation (flicker policy C)
  remains a separate open item U18 does not disposition.
- **Two-row convergence ≠ every MC draw:** envelope abstention bounds, not
  eliminates, draw-level sensitivity (offline12 §7, unchanged).
- **Reuse risk:** comparators come from two prior campaigns; U0 hash +
  version identity is a hard gate precisely so stale/mismatched reuse stops
  at 0 spent rather than silently contaminating U1/U2.
- **Cost creep / fence erosion:** ~5× wall on all future SC-extraction/MC
  decks under TOL-1 remains the durable cost; any later pressure to revert
  to default tolerance or to treat U-M's weaker ratio as the new normal is a
  fence breach, not an optimisation.
- **Post-hoc temptation:** gates/bundles/order above are registered before
  spend; both bundles' outcomes are reported even if the contingency is used,
  and F6 stays FAIL in the record even if U18 passes cleanly.

## 7. Approval wording (verbatim, if owner chooses U18)

> Approve TOL-2 convergence-rescue U18 cap18 contingency1 exact
> decks/gates/stop as continuous-offline13-tol2 REPORT.md: primary bundle U-R = TOL-2
> tolerances/maxstep + itl4=50, contingency U-M intermediate tolerance only
> on deck-1 timestep-too-small, TOL-1 bundle unchanged and mandated for SC
> extraction, F6 FAIL retained, Phase B147 HOLD pending fresh decision,
> limits 500/500/50 unchanged, unspent expires no carry-over.

Default if no approval: U0-stop — nothing runs, Phase B147 stays HOLD.
