# POR / bias_valid gating investigation — offline only

**0 live/ngspice/MC/build/synthesis, no RTL/FW/production mutation, no push/zip
(parent does).** Baseline/thresholds/negatives preserved; Phase B147 /
adoption / architecture / freeze / foundry / host-build / screen14 HOLD.
Labels: [M] measured/recorded · [E] estimate · [P] proposal (owner-to-freeze) ·
[S] scenario arithmetic · [U] unknown (=null, abstain). Inputs:
`continuous-chv26-exec/REPORT.md` (24/26 spent, anchor reproduced),
`continuous-offline10-sec-dft-por/REPORT.md` §3 + `spec_checker.py` POR
functions, `continuous-offline11-decisions-b/REPORT.md` item 6E.
Deliverables: this report · `results.json` · `test_por.py` (offline checks,
reference FSM + dependency-graph + CHV arithmetic).

## 0. Headline — gating contains, it does not cure

CHV26 root cause [M]: bandgap startup/servo transient on fast ramp, coupled
via ibp/ibn into the chV bias_gen only. nb overshoot @1 µs ramp
332.2/406.7/374.6 mV (typ/ss/ff), ideal-feed substitution removes 88–97%
(to 38.3/47.7/10.2 mV), bandgap-alone reproduces 371–403 mV, vref itself
peaks 2.32–2.73 V (final 1.216 V). Acceptance unchanged: **overshoot
≤50 mV all six channels @1 µs/100 µs/10 ms, finals in-window, no latch.**

`bias_valid` gating (CHV26 corrective action 1) holds conversions/relay/DLMS
invalid until the bias has settled. It does **not** reduce the node
overshoot by one millivolt. Therefore, stated plainly so the two verdicts
are never conflated:

| Verdict | Gating-only outcome |
|---|---|
| Raw-node acceptance (≤50 mV, unchanged) | **FAIL** — 332–407 mV @1 µs remains [M] |
| Gated-validity (no valid output while out-of-band) | Achievable [P], unproven until §6 campaign |

Owner must pick, explicitly: (a) gating + an analog fix (clamp/soft-start/
feed filtering, CHV26 actions 2–3) so raw acceptance can pass, or
(b) re-define acceptance as validity-gated, signed as a spec change.
This report assumes neither; §6 measures both verdicts separately.

## 1. Gating architecture [P]

### 1.1 Two qualification conditions, both required

1. **vref in-band window comparator.** vref final is corner-stable
   (1.2162–1.2164 V [M]) while its 1 µs peak is >1 V out of any plausible
   band [M/S], so a window comparator discriminates cleanly. Band limits
   are P1 owner-fill [U] — not invented here. **The comparator reference
   must not be derived from vref**: thresholds that track vref track its
   own overshoot and the window never trips (circular qualification, §3.1).
   Reference source (crude Vth/diode reference, divider from a regulated
   rail, trimmed reference) is an open design pick [U]; it must live in the
   always-on POR domain and be valid before the bandgap is.
2. **nb within ±50 mV, with dwell.** The ±50 mV is relative to the *settled*
   nb, and settled nb is **not** a fixed voltage: chv_base finals are
   1.459/1.683/1.235 V (typ/ss/ff) [M] — a 448 mV spread [S], 4.5× the
   ±100 mV window. A fixed absolute nb window therefore cannot pass all
   corners (proven in `test_por.py`). Options, none yet designed:
   - **Tracking replica**: dummy bias_gen generating nb_ref that tracks
     corner/temperature; compare |nb − nb_ref| ≤ threshold. Trap: if the
     replica is fed by the same ibp/ibn transient it overshoots in
     common mode and the difference stays small while both are wrong
     (§3.3). Replica feed must be independently filtered/slow, which
     reintroduces a settling question for the replica itself.
   - **Settle detection**: |d(nb)/dt| small **and** vref in-band **and**
     minimum elapsed dwell from power-good. Slope alone false-validates
     at the overshoot peak (slope ≈ 0 at 332–407 mV, t_peak ≈0.76–0.90 µs
     @1 µs ramp [M]); the vref-in-band + dwell terms are what fence it.
   - **Feed-current window**: ibp/ibn within a band vs replica current.
     ibp/ibn overshoots @1 µs are 88–287/219–268 mV [M]; current-domain
     thresholds are [U].
   Recommendation [P]: vref window (primary, corner-stable) + dwell timer
   (reset on any excursion) + one nb settle/tracking term as secondary.
   Dwell duration is P1 owner-fill [U].

### 1.2 bias_valid FSM [P, aligns offline10 POR_FSM]

```
OFF --por_raw release--> WAIT_VREF --vref_in_band & nb_ok--> DWELL
DWELL --excursion--> WAIT_VREF        (dwell resets, no partial credit)
DWELL --dwell_done, still in-band--> VALID
VALID --excursion--> WAIT_VREF        (async deassert of bias_valid)
VALID/DWELL/WAIT_VREF --brownout_warn--> BROWNOUT_HOLD
BROWNOUT_HOLD --rail recover--> WAIT_VREF   (full re-qualification;
                                             never BROWNOUT->VALID shortcut)
any state --por_raw--> OFF            (async, no clock required)
```

This is the `WAIT_BIAS` state of offline10 §3.1 made concrete:
`WAIT_BIAS --bias_valid_and_power_good--> BOOT_VERIFY`. Assert is
synchronous-after-dwell; deassert is asynchronous (POR assert kills enables
without clock, per offline10 DFT §2.1 async requirement). Reference model +
exhaustive no-VALID-while-out-of-band check in `test_por.py`.

### 1.3 Hold contract while ¬bias_valid [P]

| Consumer | Held behaviour |
|---|---|
| ADC conversions | `conversion_valid=0`; results discarded, pipeline flushed on entry to VALID (pre-valid samples never averaged in) |
| Metrology accumulation | Frozen/reset — no energy accumulation on unsettled bias; first valid interval starts at VALID |
| Relay | `relay_coil_en=0`, CMD rejected (pend-reject, same shape as offline10 §3.4 `relay_freeze`); ARM window cannot open; latched intent executes only after VALID + BOOT_VERIFY (offline10 §3.1) |
| DLMS mutation | Denied — add `bias_valid` as a deny term alongside offline10 brownout deny (mutations only; reads return last-valid data flagged stale, never fabricated fresh values) |
| Cal/trim writes | Denied (writing trim against a moving reference corrupts calibration) |
| DFT/test | `test_en=0` (unchanged offline10 invariant; bias_valid never enables test) |
| CPU | May boot/run housekeeping in WAIT_VREF only if owner signs the exception; default [P] follows offline10 `cpu_run` only in FIELD_RUN, with the save-engine question (decisions-b 6C) still open |

## 2. Startup dependencies graph [P]

Edge A → B: A must be settled/trusted before B may assert or be used.
Design rule: **acyclic, and `bias_valid` is a sink** — nothing it gates may
feed back into its own qualification path (checked in `test_por.py`).

```
vdd_ramp ──> por_raw (crude supply supervisor, NOT bandgap-derived)
vdd_ramp ──> bandgap_vref ──> ibp/ibn feed ──> nb (bias_gen x6) ──┐
por_raw ───> indep_ref ──> window_cmp ────────────────────────────┤
por_raw ───> dwell_timer (independent clock [U]) ─────────────────┤
                                                                  v
                                                            bias_valid
                                              ┌───────────────┼───────────────┐
                                              v               v               v
                                      ADC conversion       relay      DLMS mutation
```

Critical non-edges (the deadlock fences): bandgap startup circuit is **not**
gated by bias_valid; window comparator is self-biased from the POR domain,
**not** from nb/ibp/ibn; dwell timer clock is **not** derived from a block
that bias_valid holds in reset.

## 3. Deadlock and failure risks

1. **Self-gating bandgap.** If bandgap startup enable ← bias_valid and
   bias_valid ← vref-in-band, the loop never starts (cycle proven in
   `test_por.py`: `DEPS_CYCLIC`). Same failure in softer form if the
   window comparator's bias current comes from the bias_gen it monitors:
   comparator dead exactly when needed, output state [U] (could float to
   "valid"). Fence: §2 non-edges, reviewed at schematic level, not assumed.
2. **Circular reference.** vref-derived window thresholds track the
   2.32–2.73 V peak [M]; window never trips, bias_valid asserts during
   overshoot. Fence: independent reference (§1.1), its own accuracy over
   PVT is [U] and enters the threshold budget (§3.4).
3. **Replica common-mode blindness.** Tracking-replica nb_ref fed from the
   same ibp/ibn overshoots with nb; |nb − nb_ref| ≈ 0 at 400 mV error.
   Fence: replica on filtered/independent feed + vref window as primary;
   §6 campaign must include a deck that would catch this (all-six feed).
4. **Comparator offset/hysteresis vs margin.** Effective assert threshold
   = 50 − |offset| − hyst/2 − |ref error| mV [S]. Margins are already
   thin: ideal-feed ss @1 µs leaves 2.3 mV (47.7 vs 50 [M/S]); ff @100 µs
   residue 36.6 mV leaves 13.4 mV [M/S]. A 10 mV-offset/10 mV-hysteresis
   comparator needs a 35 mV assert threshold [S] — i.e. it must correctly
   *refuse* to assert on the ff residue until further settling, extending
   time-to-valid; if thresholds are set at a naive 50 mV, offset can
   assert bias_valid with true error up to 50+|offset|+hyst/2. Comparator
   offset/hysteresis over PVT: [U], no silicon/deck data in record.
5. **Brownout re-entry.** Rail dip after VALID: bias_valid must deassert
   async, relay freeze + save-once latch (offline10 §3.1) engage, and
   re-entry re-qualifies through WAIT_VREF+DWELL — a shallow dip that
   disturbs bandgap servo without tripping por_raw is the dangerous case:
   vref/nb excursion detection (§1.2 VALID→WAIT_VREF) is the only fence,
   and its sensitivity is bounded by §3.4. Interaction with WARN_SAVE
   timing, holdup (833 µF anchor [M], derating [U] 6E), recharge dwell
   0.7–50 ms [S offline8]: all thresholds [U] per 6E, `por_window()`
   abstains. Relay safe-state (hold-last vs disconnect) [U] 6E.
6. **Slow ramp 10 ms.** No CHV26 data at 10 ms [U] — acceptance includes
   it, evidence does not. Quasi-static tracking may reduce overshoot [E],
   but slow ramps stress the opposite corner: por_raw release, comparator
   operation and bandgap startup at marginal supply for a long dwell,
   possible multiple por_raw crossings / chatter without hysteresis
   (hysteresis value [U] 6E), and dwell-timer behaviour if its clock
   starts late. Must be measured (§6), not extrapolated from 100 µs.
7. **ff 100 µs residue 36.6 mV.** Within limit but same feed mechanism
   (ideal-feed → 0.0 [M]), peak at ~42.8 µs, vref still 127.6 mV over
   final [M]. It is the binding case for threshold setting (§3.4): any
   nb threshold ≥36.6 mV asserts during a still-moving transient at ff;
   dwell must cover the tail, whose time constant is [U] beyond the
   recorded peak.
8. **chV-only vs all-six feed (topology T [U]).** CHV26 diagnosis used
   existing deck topology: chV real-fed, five channels ideal 12 µA [M].
   Monitoring chV nb only is sufficient **only** under that topology.
   If production feeds all six bias_gens from the real mirror (T1), the
   overshoot spreads to all channels (CHV26 action 3) and a chV-only
   monitor leaves five channels unqualified — each channel's nb may peak
   differently (loading/position [U]). Options [P]: monitor all six nb
   (6× comparator cost, §5), monitor the common feed + vref and prove
   channel-to-channel tracking by deck, or keep single-feed topology and
   sign it. Topology pick gates the monitor count; do not design the
   monitor before T is picked.

## 4. PVT robustness — CHV26 measured corners only

nb overshoot (max−final, mV) [M]; 10 ms row and temperature axis [U]
(CHV26 corners are process typ/ss/ff; no temperature data in record).

| Corner/ramp | base | ideal-feed | bg-alone | decap 100 pF (probe) | Raw ≤50? (base) |
|---|---|---|---|---|---|
| typ 1 µs | 332.2 | 38.3 | 403.3 | 0.0 | FAIL |
| ss 1 µs | 406.7 | 47.7 | 395.0 | 0.0 | FAIL |
| ff 1 µs | 374.6 | 10.2 | 371.1 | 0.0 | FAIL |
| typ 100 µs | 3.4 | 0.0 | 2.0 | 0.0 | pass |
| ss 100 µs | 0.0 | 0.0 | 0.0 | 0.0 | pass |
| ff 100 µs | 36.6 | 0.0 | 35.7 | 0.0 | pass (13.4 mV margin [S]) |
| any 10 ms | [U] | [U] | [U] | [U] | ABSTAIN |
| temp extremes | [U] | [U] | [U] | [U] | ABSTAIN |

Anchors [M]: vref final 1.216 V all corners; vref peak 2.32–2.73 V @1 µs;
nb finals 1.459/1.683/1.235 V typ/ss/ff (448 mV spread [S] — §1.1);
100 pF decap suppresses overshoot but delays nb peak to ~87–200 µs and is
area-unrealistic (probe only, not a fix). Gating robustness claim is
therefore limited to: *if* thresholds/dwell are set per §3.4 and the
reference is independent, the FSM logic holds validity at every measured
corner [P logic, `test_por.py`]; analog comparator behaviour at those
corners is [U] until §6.

## 5. Expected PPA impact [E — planning ranges only]

No synthesis/layout/deck behind these numbers; fit verdict **ABSTAIN**
(AFE keepout already overflows, die slack null — offline10 §4).

| Item | Range [E] | Basis / caveat |
|---|---|---|
| Window comparator + indep. reference, per monitor | 2–8 kµm² | GF180 analog block guess; ×6 if all-six monitoring (§3.8) |
| bias_valid FSM + dwell timer logic | 1–5 kµm² | Small FSM/counter vs logic 1.037 mm² [M]; clock source [U] |
| Static power, always-on POR domain | 1–20 µW | vs AFE 4.77 mW [M]; always-on budget itself [U] |
| Time-to-valid added | dwell [U] + cmp/FSM delay [U] | No number claimed; dwell is owner-fill |
| FW (hold/deny handling) | [U] bytes | vs reserve 1,666 B [M]; no build authorised |
| Die / logic / AFE power baseline | unchanged claim: none | 3.3×3.3 mm, logic 1.037 mm², AFE 4.77 mW [M] until measured |

## 6. Verification contract — future separately-approved campaign [P]

Nothing here is approved or spent. Exact budget proposal, cap **42 decks**,
0 contingency, unspent expires, no carry-over:

| Block | Decks | Content |
|---|---|---|
| Anchor replica | 9 | base topology, typ/ss/ff × 1 µs/100 µs/10 ms (10 ms = first data) |
| Gated, chV-only feed | 9 | + window cmp (behavioural thresholds swept per §3.4) + FSM model, same corners/ramps |
| Gated, all-six real feed | 9 | T1 topology, monitor all six nb; catches §3.3/§3.8 |
| Brownout re-entry | 6 | typ/ss/ff × 2 dip depths [P: shallow servo-disturbing, deep por-tripping]; check async deassert, save-once, re-qualification |
| Comparator offset/hyst corners | 9 | typ/ss/ff × 3 offset/hyst settings bracketing [U] design target; ff 100 µs residue is binding case |
| **Total** | **42** | |

Acceptance (unchanged + gated-validity, reported as two verdicts):
raw overshoot ≤50 mV all six @1 µs/100 µs/10 ms, finals in-window, no
latch; **and** bias_valid never asserts while vref out of owner band or any
monitored nb >50 mV from settled value; relay/DLMS/conversion hold per
§1.3 in every non-VALID interval. Stop rules: anchor mismatch vs CHV26
(332.2/406.7/374.6 @1 µs) stops the campaign before gated decks; any
valid-while-out-of-band is a FAIL verdict, not a tuning prompt within the
same budget; ngspice timestep abort = recorded, no retry (T19/U18/UG19
precedent); latch in any deck stops and preserves evidence. Preconditions:
owner fills vref band + dwell (P1), topology T pick, 6E POR thresholds +
relay safe-state, acceptance-interpretation pick (§0). Temperature corners
are **not** in this budget — adding them is a separate approval.

## 7. Owner decisions needed (default: HOLD/ABSTAIN, 0 spend)

1. Acceptance interpretation §0: gating+analog-fix vs signed re-definition.
2. Topology T: chV-only real feed vs all-six (gates monitor count §3.8).
3. P1 fills: vref band, dwell duration, nb qualification method (§1.1).
4. 6E fills: POR/brownout thresholds, hysteresis, holdup derating, save
   medium, recharge dwell, relay safe-state.
5. Independent-reference + comparator design ownership (new analog block,
   §3.1–3.4) and always-on power budget.
6. §6 campaign cap-42 approval — separate, after 1–5.

Replay: `python3 -m unittest test_por -v` in this directory.
