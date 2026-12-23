# MISSION016 workstream C — area ledger + MC gate prep + AEIC R10

**Verdict: chopper area delta now ledgered — it consumes OptionC's
usable margin even booked x3-only at nominal multiplier. MC n=30
correctly NOT run (0 sims): D precondition now met (worst 295.05 µV
≤350) but excursion disposition (workstream A, unknown here) +
candidate freeze gate it. AEIC R10 added, seeded 13/13, tests 12/12.
Blockers 12 parents open / 0 retired, production NOT approved,
reserved gates untouched, no push / no zip. CPA UNKNOWN.**
Labels [M] measured/file · [E] estimate · [U] unknown.

Candidate = Mission015: Rnb 45k + branch w3 + pcas m24/m6 + branch
chop +300 ns; D tt−233.92 / ff125−295.05 / ss125−183.36 / ss−40−91.71 /
ff−40+291.23 µV, fold ≥0.316 V, excursion 3.44–3.49 V ff.

## 1. Area ledger (`area_ledger.json`, `code/area_mc016.py`)

**OTA count:** ledger OTA ×6 = Int1+Int2 × 3ch (009). Chopper deck is
one SC integrator (Cs2p/Cf4p, Int1-like); no prior file states Int2 is
chopped ⇒ **primary booking ×3 (Int1/ch), ×6 upper bound** if Int2 also
chopped. Architecture confirmation still required [U].

Gate delta per OTA vs 014 best [M sizes from 015 deck]:

| item | delta gate µm²/OTA |
|---|---:|
| mpc1/2 w10 l4 m12→24 (W120→240) ×2 | +960.0 |
| mpref/mpout w10 l2 m3→6 (W30→60) ×2 | +60.0 |
| branch chop NMOS ×4 w0.6→3.0 l0.5 | +4.8 |
| input TG2/2 ×8 (unchanged; full gate 8.0) | 0 |
| **total** | **+1,084.8 (+28.8% of 3,766 µm² ledger OTA gate)** |

Layout delta/OTA at 009 multiplier: ×1 floor 1,084.8 / ×2.5 2,712 /
**×3.25 nominal 3,525.6** / ×4.0 4,339.2 µm². If chop switches were
absent from the F5 ledger gate [U], full switch gate 14.0 µm²/OTA —
negligible vs mirror delta. Switch footprint/driver growth likewise
small; 1.6 V rail generator undesigned [U], switches-row allowance
(20k/3ch) cannot be claimed as absorbing it.

**Rnb 21k→45k (Δ24k):** local PDK sheet (gf180mcuD typical):
ppolyf_u 350, high-R 1k/2k/3k Ω/sq. Footprint/resistor at serpentine
pitch 2W [E]: W1/W2/W4 µm = 137/549/2,194 (350) · 48/**192**/768 (1k) ·
24/96/384 (2k) · 16/64/256 (3k) µm². Nominal planning 1k/W2 =
192 µm²; count [U] 1 shared / 3 per-ch / 6 per-OTA ⇒ 0.19/0.58/1.15k
µm² subtotal. The 009 bandgap convention 4.0 µm²/Ω (⇒96k µm² here) is
**rejected**: inconsistent with PDK sheet at any sane width
(W²/Rsh=4 ⇒ W=37 µm at 350 Ω/sq); baseline resistor inclusion stays
ambiguous [U] as flagged in 009. Cnb 10 pF in deck vs 2 pF decap row
also unledgered [U].

**+300 ns sequencer:** 0.05–0.5k µm² shared ×1 [E/U] assuming
counter/phase derivation from existing phi/chop clocks (300 ns is too
long for an inverter chain), excl. per-OTA drivers + 1.6 V rail [U].

**AFE impact, nominal multiplier, incl. Rnb nominal + sequencer
0.3k, routing +25% on delta:**

| booking | total Δ kµm² | AFE nominal (was 396.886) | gap vs keepout 330 | OptionC+PGA (was 412.886) | OptionC usable margin (was +7.864) | reserve-90% margin (was −4.511) |
|---|---:|---:|---:|---:|---:|---:|
| ×3 Int1 | **+14.316** | 411.202 | +81.202 | 427.202 | **−6.452 FAIL** | −18.827 |
| ×6 all OTA | **+28.257** | 425.143 | +95.143 | 441.143 | **−20.393 FAIL** | −32.768 |

Sensitivities (excl. Rnb/sequencer): ×3 low-mult ×2.5 Δ10.170k ⇒
usable −2.306 FAIL; ×3 gate-only floor Δ4.068k ⇒ usable +3.796 (only
surviving case, multiplier <1.933 needed); ×6 gate-only Δ8.136k ⇒
usable −0.272 FAIL (ceiling multiplier 0.967 <1, impossible). OTA rect
in OptionC is 100×122.4 µm; +3.53k µm²/OTA is +28.8% of rect — no
absorption without growth unless rect slack exists [U]. OptionC
keepout margin stays positive (+26.5k ×3) but usable/reserve FAIL.
**No fit claim; AFE area FAIL retained, now with candidate delta
booked.** ss power +17% (restored bias) is PPA, not area.

## 2. MC gate prep (`protocol.json`) — NOT run

D precondition **met**: worst |D| 295.05 µV ff125, margin 54.95 µV to
350 limit. σ budgets (500−|D|)/3: tt 88.7 / **ff125 68.3** / ss125
105.6 / ss−40 136.1 / **ff−40 69.6 µV** — advisory |D|≤200 fails at
tt/ff125/ff−40; 014 smoke shifts −101/−388 µV warn σ may exceed
budget. Gate = D precondition **AND** excursion disposition with
numeric limit **AND** frozen candidate; latter two unknown here ⇒
`mc_gate()` blocks, `--run-mc` refuses exit 2. Any clamp/offset
mitigation changes base decks ⇒ nominal all-5-corner re-verify +
re-audit before seq 1.

Exact plan: **stage 1 ff−40 n=30** (`MC016-FFM40-000…029`, seq 1–30;
D +291.23, excursion 3.491 V worst), **stage 2 ss−40 n=30**
(`MC016-SSM40-000…029`, seq 31–60; fold 0.316 V closest to target),
base decks = 015 `cand_*_r45w3pcas_broff300.spice` (SHA-256 audited,
sw_stat off), transform/extraction fixed per deck in `protocol.json`
(pair-mean D as 012–015 **plus** fold min, excursion max, asym,
ripple, power per draw). ff125 σ budget is tightest (68.3 µV) but
warm — ff125 MC is a follow-on decision if cold pair passes, not
auto-spent. Acceptance/corner, no pooling: n≥30, max|D|≤500,
|mean|+3σ≤500, fold ≥0.30 V every draw, excursion ≤ dispositioned
limit every draw. **Early futility:** first-10 max|D|>500, any
excursion/fold violation, σ₁₀>2×budget (ff−40 >139.2, ss−40
>272.2 µV) or |mean₁₀|>350, or >3 invalid in first 10 ⇒ stop corner,
rest unspent; stage 2 needs explicit budget note if stage 1 fails.
Draw IDs are identifiers, not seeds (agauss parse-time); never rerun
an ID to resample. Unmodelled: ideal switches/caps/Rnb/bias/clocks
(jitter/skew separate R10b gate), 1.6 V rail PVT, layout parasitics.

## 3. AEIC rule R10 (`code/r10_gate.py`) + knowledge

R10 = excursion/rating + timing-cancellation + area-ledger gate.
Qualified claim **DEFECT** if (a) terminal excursion > known rating,
or > nominal supply with rating unknown/undispositioned (rating
unknown within supply = ABSTAIN, margin unverifiable); (b) pass
relies on relative-timing cancellation (unshifted |err|>gate,
shifted pass; 015 +4,651→−92 µV) without **all** of jitter, skew,
MC n≥30 evidence; (c) area delta unledgered / fit impact unknown.
Missing evidence = ABSTAIN; screen/fail-retained scoping PASSes.

Seeded **13/13** (`results.json`): 015 qualified → DEFECT (excursion+
timing; +area as of 015 = 3 defects); 015 screen/fail-retained →
PASS; synthetic mitigated (2.90 V in 3.63 V rating + jitter/skew/
MC30 + ledgered) → PASS; over-rating → DEFECT; within-supply
rating-unknown → ABSTAIN; MC n=12 → DEFECT; inferred cancellation →
DEFECT; no-reliance clean → PASS; area-only → DEFECT; missing
evidence → ABSTAIN ×2. Synthetic PASS proves gate logic only.
Knowledge **KB-CHOP-007**, registry 16→17; prior files unmodified.

## 4. Tests / next

`tests/test_mc_aeic_area016.py`: **12/12 OK** (gate arithmetic,
scenarios, multiplier ceilings, resistor table, D-met-but-blocked
gate, σ budgets, exact 60-deck list, base audits, runner refusal,
R10 seeded/boundary). `code/run_all.py` regenerates JSONs (0 sims).
`ledger.json`: cap 0 / used 0.

Next, in order: (1) workstream-A excursion disposition (numeric
limit) + candidate freeze; (2) nominal re-verify on frozen decks,
then MC ff−40 n=30 per `protocol.json`; (3) jitter/skew sweep
(R10b); (4) AFE fit decision — OptionC usable now FAIL ×3 nominal,
keepout renegotiation / OTA-rect growth / mirror-area recovery is an
owner/architecture call; confirm Int2 chopping (×3 vs ×6). No blocker
retired.
