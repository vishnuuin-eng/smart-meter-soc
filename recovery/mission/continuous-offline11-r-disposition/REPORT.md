# Offline11 — R disposition after Phase A′ F6 FAIL (2026-12-22)

**Offline only: 0 simulator/live/push. F6 FAIL retained permanently**
(F5_hot m_max d=0.5 mV 63.065 µV vs predicted 15.655, accept
7.827–31.310); spent 8/12, expired 4, no carry-over; **Phase B147
HOLD**; Q/D 500/500 µV and 50 µV extraction budget unchanged; B v2
Phase A 27/177, fnoicor=1, 20 mV, tt σ 0.720>0.70 FAILs retained;
adoption/architecture/freeze HOLD. `analysis.py` → `results.json`
(replays A′ + bv2 d=1 + triple base results and existing F5_hot raw
waveforms); `test_analysis.py` **17/17 PASS**. Labels: [M] measured
existing · [D] derived · [H] hypothesis · [P] provisional.

## 1. Mechanism: it is a negative-side step, not curvature [M/D]

Reconstructing e_j(v) at v = −1, −0.5, 0, +0.5, +1 mV (bv2 + A′ +
archived base) for F5_hot even steps j=0: e = −1371.9, −860.0,
−472.8, +39.1, +550.8 µV. Interval slopes: **1023.9, 774.4, 1023.6,
1023.5 µV/mV** — the anomaly is confined to the [−0.5, 0] interval.
Odd steps: slopes ≈ −955 in every interval, base included.

Define the line through the base point with slope from the
+0.5→+1 interval. Then [M/D]:

| quantity (F5_hot, even j) | value |
|---|---:|
| +0.5 residual vs line | +0.07…+0.35 µV (base and + side on one line) |
| −0.5 shift vs line | **+124.6…+125.8 µV** |
| −1.0 shift vs line | **+124.4…+124.9 µV** |
| odd-step shifts, both d | ≤1.9 µV |

So e_even(v) ≈ a + b·v + **124.6·1[v<0]** µV for |v|≥0.5 mV, and
the midpoint m = shift/2 ≈ 62.3–63.1 µV at **any** d whose negative
deck is shifted — exactly the d-independence that falsified F6.
Corollaries all match [D]: K_even(d) = b − 124.6/(2d) drops
974.7→911.9 µV/mV from d=1→0.5; K_odd is d-invariant
(936.6→937.2); m_j grows slightly with j (62.32→63.06).

**Onset in cycle domain [M, existing raws].** Level midpoint
deviation ((out(+d)+out(−d))/2 − out_base) at out_long indices
0..11: d=0.5 → 4.1,4.1,4.1,4.1,**66.4**,66.1,128.6,… µV; d=1 →
4.0,4.1,**66.1**,65.9,128.1,… µV. Each **rising** (L→H, even) step
after onset adds ≈62.3 µV of midpoint deviation (=124.6 in the
− deck); each falling step adds ≈0. Onset is at H index 4 for
d=0.5 but H index 2 for d=1 — earlier when |Vinj| (hence downward
level drift in the − deck) is larger. The −0.5 deck's H level is
1.53386 V at H2 (unshifted rising step) and 1.53320 V at H4
(shifted); base/+ H levels (≥1.5357 V, rising) never shift. Shift
is fully present at sample/mid/long times (deviation equal at all
three), and tail ≈5 µV, D≈18 µV ≪124.6 µV.

### Hypothesis ranking

- **H1 level-threshold / operating-region transition [H, leading].**
  As the −Vinj deck's output levels drift down across a threshold
  (H*≈1.5335 V bracket [D], or the correlated L/internal-node
  level), the rising-step charge/asymptote changes by
  ΔQ≈Cf·124.6 µV≈0.50 fC [D]. Explains: step-in-v, parity
  (rising only), d-independence, K_even ∝1/d deficit, onset cycle
  earlier at larger d, slight m_j growth, confinement to the
  hot gain-collapse row (Q 676 µV). Crossing Vinj per H index
  k=4,6,8,10 estimated v*≈−0.42,−0.35,−0.30,−0.27 mV [D, level
  sensitivity grows with drift accumulation] — falsifiable (§2B).
- **H2 base-deck provenance offset δ [H, disfavoured].**
  m(d)=c·d²−δ fits any two d values (F5_hot even δ=−62.8 µV,
  c≈−0.35 [D]) but predicts base off the injection line and both
  ± decks on it. Observed opposite: base/+ on one line
  (≤0.35 µV), − decks shifted, with onset inside the − deck's own
  rising steps. (C05_tt shows the true δ signature at tiny scale:
  δ_even=+0.20 µV, injection points collinear [M/D].) Deck diff
  base vs injection is only title/comment/Vinj/Xota/write [M].
- **H3 smooth quadratic curvature:** falsified by F6; also slopes.
- **H4 |v| cusp / |dx| absolute-value kink:** |dx|≈199.5 mV never
  crosses zero; a cusp gives m∝d and both parities. Ruled out.
- **H5 switch charge injection / feedthrough:** switches are ideal
  `swmod` (ron 20 Ω, roff 1e10 Ω, no charge model) in the deck
  [M]; feedthrough would act every cycle from k=0, both signs of
  Vinj, no onset. roff leakage is a drift contributor in all decks,
  not a −only step. Ruled out as primary.
- **H6 settling tail/asymptote:** shift present at sample time;
  tail/D two orders smaller. Ruled out as primary.
- **H7 numerical/model-region branch [H, live].** 124.6 µV is
  81 ppm of the 1.54 V level, below default reltol; a BSIM region
  boundary or solver path switch at the same level crossing cannot
  be separated from H1 offline. Only a tightened-tolerance deck
  discriminates (§2B deck 7). Either way it is a real property of
  the *extraction measurement chain* at this row, not of C05.
- **H8 internal-node bistability (na/mirror cascode):** na is not
  in existing raws (out/n1/nb_cascn only; nb_cascn constant,
  n1 smooth [M]). Subsumed under H1/H7; node-saving deck in §2B.

**What this does/does not threaten [D].** Gated C05 tt/cold show
no shift (≤0.31 µV at d=0.5 and d=1, both parities [M]) and
E_comb 7.282/5.975 µV ≤50 PASS stands as measured. The threat is
generic: a threshold shift of this size inside an MC draw would
add up to ~125 µV to even-step q — inside the 500 µV Q limit for
C05-class rows (q_even≈+19 µV tt) but outside the 50 µV extraction
budget, and unobservable per-draw without injection decks. F5_hot
itself remains MUST-FAIL (Q 676, margin 176 µV > shift/2); no
verdict anywhere flips.

## 2. Disposition options (exact; no threshold weakening anywhere)

### A. Stop R — cap 0
Phase B147 never runs; B triple stays unqualified; MC σ FAILs
retained; adoption blocked on σ regardless (offline9: ~17% both-σ
pass odds [E]). Cost 0. Risk: extraction qualification path closed
until a new programme is proposed. Proves nothing new; honest
default if B/C spend is not wanted.

### B. Pre-registered diagnostic — cap 8, contingency 0 (recommended first)
Decks verbatim `sc_body` (bv2.py), amp=1, only Vinj/write/options
as stated; ledger pre-increment; order as listed; **any stopping
gate FAIL stops the rest, spent counted, no retry, F6 FAIL and
Phase B147 HOLD unchanged whatever the outcome**:

| # | deck | subject/corner | Vinj | purpose |
|---|---|---|---:|---|
| 1 | diag_F5_hot_i0 | F5, ff 3.6 V 125 °C | 0 | base-provenance control (H2) |
| 2 | diag_F5_hot_im01 | F5 hot | −0.1 mV | below-threshold prediction |
| 3 | diag_F5_hot_im025 | F5 hot | −0.25 mV | below-threshold prediction |
| 4 | diag_F5_hot_ip01 | F5 hot | +0.1 mV | + side line control |
| 5 | diag_F5_hot_im04 | F5 hot | −0.4 mV | onset-pattern (v* bracket) |
| 6 | diag_F5_hot_im05_nodes | F5 hot | −0.5 mV, write +v(xota.na/nd1/nd2/nb/no/nt) | internal node at onset; reproduction |
| 7 | diag_F5_hot_im05_tight | F5 hot | −0.5 mV, `.options reltol=1e-5 abstol=1e-12 vntol=1e-7`, tran maxstep 0.1n | H7 numerical test |
| 8 | diag_C05_tt_i0 | C05, typical 3.3 V | 0 | gated-row provenance control |

Predictions [D, base+plus line; full table in results.json]:
e_even j0 unshifted at v=−0.4/−0.25/−0.1/0/+0.1 =
−882.2/−728.6/−575.1/−472.8/−370.4 µV; shifted = +124.6 µV above
those. Gates (all µV, unchanged 500/500/50 limits also apply):
- **G0 reproduction/provenance:** deck 6 e_long within 1 of archived
  −0.5 deck, all j; deck 1 within 5 of archived base, all j;
  deck 8 within 5 of archived C05_tt base. Fail ⇒ H2/numerical
  sensitivity revived, STOP, reinterpret before any further spend.
- **G1 threshold:** decks 2,3 even-j e within ±10 of unshifted
  prediction **and** ≥50 below shifted prediction; deck 4 within
  ±10 of line. Fail (shift already at −0.1) ⇒ v* bracket wrong,
  STOP.
- **G2 onset pattern:** deck 5 shift_j = e_j−line_j: shift_0 ≤25
  and shift_6 ≥50 (crossing between H4 and H10 as v* moves
  −0.42→−0.27). Fail ⇒ H1 level model wrong in form, STOP.
- **G3 numerical:** deck 7 even shift within ±10 of 124.6 and onset
  at H4. Shift <50 or onset moves ⇒ declare numerical/model-region
  sensitivity; extraction fences must then include a tolerance
  fence; STOP Phase B path pending redesign.
- Deck 6 node voltages at H2 vs H4 rising steps reported, no
  pass/fail (diagnostic identification of the crossing node).
Cost 8 evals (~17 s each archived class; deck 7 slower [P]).
Proves: H1 vs H2 vs H7 and the v*/level bracket. Does **not**
retro-pass A′, qualify fences, or authorise Phase B — it only
licenses writing an A′′ fence set (shift fence replacing the
midpoint-scaling fence, prospectively) for a fresh owner decision.
Risk: post-hoc model temptation — contained by G0–G3 being
registered here before spend and F6 staying FAIL.

### C. C05-only extraction scope + A′′ validation — cap 6, then fresh Phase B decision
Scope claim narrowed to C05 tt/cold only (hot MC, candB/F5 MC
explicitly unclaimed; F5_hot/candB_tt remain controls, their fence
failures retained in record). **Only defensible after B** (or with
B's G0/G1 folded in); without B it is scope-narrowing after a
stopping-gate failure = labelled weakening, not recommended.
A′′ decks (verbatim sc_body, amp=1): F5_tt ±1 mV holdout (2, never
injected), C05_tt ±1.5 mV (2, ≈Vos_gate tt 1.494), C05_cold
±2.257 mV (2, =Vos_gate cold) — removes E_comb extrapolation.
Fences, pre-registered, none weaker than A′: F1 within-parity
≤5%; F2 ≤50 µV; F3 with m(d) at the probed d; F4 controls/D/tail/
null unchanged; F5 shifted-Q ≤50 µV at each probed Vinj;
**F6′ shift fence** |e_j(−d)−line_j(−d)| ≤10 µV and
|e_j(+d)−line_j(+d)| ≤10 µV on gated rows (line = base+plus-slope
as §1; C05 observed ≤0.31 µV at d≤1 [M]); E_comb ≤50 µV at
Vos_gate with no extrapolation term. Any fail ⇒ STOP, no Phase B.
Per-draw MC fences if Phase B later approved: Q/D/tail unchanged
plus abstain-and-report (not pass) any draw whose H/L levels leave
the A′′-validated level envelope. Cost 6 + Phase B147 exposure;
σ odds (~17% [E]) unchanged — this buys extraction qualification
only. Risk: draw-level threshold inside envelope remains unproven
(bounded by F6′ at gate-level Vinj, not eliminated).

### D. Legacy metric, det-only — cap 0
Q_nominal vs Q_direct verdicts identical on all 4 A′ rows [M]
(C05_tt 28.40/28.40, C05_cold 34.86/33.88, candB_tt 118.97/118.96,
F5_hot 675.87/675.96 µV); legacy dxmax_sample base 24.1/416.9/
108.7/696.4 µV. But legacy sample metric carries offset drift
≈|K·Vos|: at cold Vos_gate 2.257 mV it would read ~2.26 mV ≫500
[D], so it **cannot gate MC draws** — det-row dual reporting only,
already in place. Choosing D alone = A with extra reporting.

### E. Null-primary / per-draw injection — cap 279 / ~387, rejected
Offline9 option N (cap 279) or injection pair per MC draw
(147+240). Assumption-light but 35–48× B's cost to answer a
question B+C answer for 14; nulls already agree ≤1.24 µV [M].
Keep null as validation, not primary.

## 3. Recommendation

**B (cap 8) first.** It is the only option that discriminates the
three live mechanisms with pre-registered numeric gates, and its
outcome determines whether C's F6′ shift fence is physics-based or
wishful. If B passes G0–G3, bring C (cap 6) + Phase B147 as a
fresh decision with F6 FAIL retained in the record. If owner will
not spend, choose **A** — not C-without-B and not D-as-qualification.
Approval wording template: *"Approve offline11 diagnostic B cap8
exact decks/gates/stop as REPORT.md §2B; F6 FAIL retained, Phase
B147 HOLD, limits 500/500/50 unchanged, no carry-over."*

PPA unchanged (offline analysis; die 3.3×3.3 mm, logic 1.037,
SRAM 3.109, AFE 4.77 mW, FW 14718 B). Files: `REPORT.md`,
`results.json`, `analysis.py`, `test_analysis.py` (17/17).
