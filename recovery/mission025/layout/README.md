# Mission025 part3 — layout reconciliation (offline, 0 sims, no push)

Labels [M] measured/file · [E] estimate · [P] proposal · [U] unknown.
Source: `mission024/circuit_layout/layout_ledger.md` + candidate A/B files.
**No fit claim. Every case below FAILs Option C usable and reserve-90%.**
Checker: `python3 check_layout.py` (geometry + ledger, stdlib only);
`--json` for machine-readable. Inputs `ledger_inputs.json`,
`placement_geometry.json`; output `checker_output.txt`/`checker_summary.json`.

## 1. Frame and given totals reconciled [M arithmetic]

Option C 1650×275 µm: gross 453,750; **usable 420,750** = 1650×(275−20)
(20 µm exclusion strip, reason [U]); **reserve-90% 408,375** = 0.9×gross.
Parity gross height H = total/1650 + 20.

| Case (old booking) | Total µm² | Usable margin | Reserve margin | Parity H µm |
|---|---:|---:|---:|---:|
| Headline | 428,967 | **−8,217** | −20,592 | 279.98 |
| +A×3+B | 431,017 | **−10,267** | −22,642 | 281.22 |
| +A×3+core125×3 (no B) | 443,475 | **−22,725** | −35,100 | 288.77 |
| +A×3+B+core125×3 | 443,875 | **−23,125** | −35,500 | 289.02 |
| +A×6+B as printed mission024 | 432,867 | −12,117 | −24,492 | 282.34 |
| +A×6+B arithmetic (corrected) | **432,897** | **−12,147** | −24,522 | 282.36 |

Bridges: headline = subtotal 317,509 (bandgap 75,000 [U] + bias 11,000 +
decap 24,000 + Int1 cap×3 72,072 [M drawn] + Int2 cap×3 27,000 + OTA×6
73,437 + comparator×3 15,000 [U] + switches×3 20,000) + routing/guard
25% 79,377 + PGA 16,000 + chopper Δ×3 14,316 + clamp 244 + PGA WL 1,521.
431,017 = 428,967+3×550+400. 443,475 = 428,967+1,650+12,858 (core125×3).
443,875 = 443,475+400 (B). **×6 discrepancy: printed 432,867 implies
B×6 = 600, but stated B basis is 150+6×80 = 630; arithmetic total is
432,897, i.e. printed value underbooks by 30 µm²** (unexplained rounding).
432,897 used hereafter. Core125 delta check [M scenario]: gate
1,055/OTA ×3.25 layout ×1.25 routing = 4,286/OTA ⇒ ×3 12,858, ×6 25,716.
Note booking-convention inconsistency: core125 delta includes 25%
routing; old A/B bookings include **zero** routing increment.

## 2. Candidate A area rebuilt from device count [E]

Per-OTA gate area Σw·l·m from mission024 connection table:

| Devices | Count | Gate µm² |
|---|---:|---:|
| Units Xtr_u w0.6/l6 | 31 | 111.6 |
| Steering swL+swR w0.6/l0.5 | 62 | 18.6 |
| Mirror inputs m16 w0.6/l6 | 2 | 115.2 |
| Mirror outputs w0.6/l12 | 2 | 14.4 |
| Clamps | 2 | 0.6 |
| **Table subtotal** | 99 inst | **260.4** |
| Dummy diode bus m16 (text only, not in table) | 1 | 57.6 |
| Dummy steering swD (required 3rd path per unit) | 31 | 9.3 |
| Dummy clamp | 1 | 0.3 |
| **Corrected gate, before decoder/register** | 132 inst | **327.6** |

Old ledger claimed gate ≈200 µm² and booked 550/OTA at factor 2.75 —
**both understated**: table alone is 260.4 (→716 at 2.75, 846 at OTA
factor 3.25); corrected 327.6 → 901 at 2.75, **1,065 at 3.25**, before
decoder/register/routing. Corrected model [E, allowances labelled]:
per-OTA analog 327.6×3.25=1,065 + register allowance 100; shared ×1:
Xtr_ref gate 57.6×3.25=187 + Rset allowance 200 [U] + shared thermometer
decoder allowance 600 [E/U]; +25% routing/guard (same convention as
core125). Shared-vs-per-OTA split is explicit: decoder/reference are
×1, array/register are ×3 or ×6.

| A corrected [E] | ×3 total | ×6 total | Amortised/OTA ×3 / ×6 |
|---|---:|---:|---:|
| Low (factor 2.75, no routing increment) | 3,511 | 6,364 | 1,170 / 1,061 |
| **Nominal (3.25, +25% routing)** | **5,602** | **9,969** | **1,867 / 1,662** |
| High (local decoder 950/OTA, +25%) | 8,289 | 15,844 | 2,763 / 2,641 |
| Old booking | 1,650 | 3,300 | 550 / 550 |

**Trim-zone discrepancy:** placed zone 30×88 = **2,640 µm²/OTA vs old
booked 550 (4.8×)** — old booking implicitly claimed 2,090/OTA (79%) of
the reserved zone reusable by other blocks, unproven. Vs corrected
nominal amortised 1,867 (×3) the zone spare is 773/OTA; high case
2,763/OTA exceeds the zone. Until a drawn trim cell proves zone sharing,
gross-zone charging (checker congestion, §4) is the conservative bound.

Candidate B likewise underbooked: guard gate 49.97/OTA ×3.25 = 162
alone vs 80 booked, before Rguard poly [U]. Corrected nominal [E]:
shared CTAT/generator 600 + per-OTA guard/Rguard 350, +25% routing ⇒
×3 2,063, ×6 3,375 (old 400 / 630). B old kept as lower-bound case.

## 3. Hierarchy / versioned variants (Int1 vs Int2 counts)

Int1 = chopped OTA ×3 (chopper Δ booked ×3); Int2 = OTA ×3, chopping
status [U] — that unknown is exactly the ×3-vs-×6 fork. Deck `ota_chop`
27 X + 2 R [M mission024]; `ota_static` 11 X defined, not instantiated,
so Int2 internal count is [U]. **Version mismatch flagged: A/B efficacy
evidence is on the core125 deck, but headline ledger OTA is pre-core125;
+A+B without core125 is area-cheaper but efficacy-unproven on that OTA.**

| Variant | Int1 OTA | Int2 OTA | Trim arrays | B guard+Rguard | Shared ×1 | Δ area ×3 / ×6 [E] |
|---|---|---|---|---|---|---:|
| Original (headline) | 3 chopped | 3 [U chop] | 0 | 0 | bandgap/bias | 0 / 0 |
| core125 | 3 scaled | 3 orig (×3 case) or 3 scaled (×6) | 0 | 0 | — | +12,858 / +25,716 [M scen.] |
| +A corrected | 3 | 3 | 3 (Int1) / 6 (+Int2) | 0 | trim ref+decoder | +5,602 / +9,969 |
| +A+B corrected | 3 | 3 | 3 / 6 | 3 / 6 | +CTAT gen | +7,665 / +13,344 |

Corrected totals (checker): Acorr×3+B-old 434,969 (usable −14,219);
**Acorr+Bcorr×3 436,631 (usable −15,881, reserve −28,256)**;
Acorr+Bcorr×6 442,311 (−21,561 / −33,936); +core125×3 449,489
(−28,739 / −41,114); +core125×6 468,027 (−47,277 / −59,652);
core125-only ×3 441,825, ×6 454,683. All FAIL.

## 4. Dimensioned placement geometry + checker

Coordinates in `placement_geometry.json` (origin SW, µm, 3 channel
columns ×550). Per-channel zones [P]: Int1 cap 154×156 [M drawn],
Int2 cap 100×90, comparator 70×71, switches 100×67, Int1/Int2 OTA
140×87, trim 30×88, decap 120×67; zone sum 79,734/ch, 239,202 total.

**Stack failure (v1, mission024 intent): 156 (cap) + 87 (OTA) + 45
(shared strip) = 288 > 275 gross, excess 13 µm** (trim 88 ⇒ 289),
before any gap. Checker v1 literal reconstruction: containment
violations 3 (Int1 caps y132..288), overlaps 6 totalling 6,522 µm²
(switches∩Int2 OTA 2,160/ch + trim∩cap 14/ch), geometry FAIL.
Also v1 shared strip zone 1650×45=74,250 < bandgap+bias rows 86,000 —
under-allocated by 11,750 before B/trim-reference.

**One concrete change (v2) [P]:** remove the 45 µm full-width shared
strip from the Int1 stack; Int1 OTA y20..107, 12 µm gap, Int1 cap
y119..275 (stack 20+87+12+156 = 275 exact); trim zone x150..180
y20..108 flush east of Int1 OTA (gap 0); Int2 OTA x190..330 y20..107,
decap x340..460, switches x180..280 y108..175, Int2 cap x180..280
y185..275, comparator x290..360 y185..256 (per channel, +550 offsets);
south nb trunk 1650×20 in the exclusion strip [U whether routing is
allowed there]; bandgap/bias/PGA/chopper/routing become explicit
unplaced demand on spare instead of hidden in the strip.

| Metric | v1 | v2 |
|---|---:|---:|
| Int1 stack vs 275 | 288, excess 13 | **275, excess 0** |
| Containment violations | 3 | **0** |
| Overlap area | 6,522 µm² | **0** |
| Placed channel zones | 239,202 | 239,202 |
| Spare in usable | 181,548 | 181,548 |
| Unplaced demand (bandgap 75k+bias 11k+PGA 16k+chopper 14,316+clamp 244+PGA WL 1,521+routing 79,377) | 197,458 | 197,458 |
| **Congestion margin** | **−15,910 FAIL** | **−15,910 FAIL** |

V2 is geometry-feasible only; it recovers **zero area** — congestion
deficit is unchanged, and if the exclusion strip cannot host the trunk,
the trunk must come out of routing allowance/spare and the stack fails
again. Congestion total (placed+demand 436,660) vs corrected ledger
436,631 closeness (29 µm²) is arithmetic coincidence, not validation
(bridge in checker JSON). East spare strip 90 µm/ch and north spare are
routing/guard/PGA candidates, not free area; PGA 16k could area-fit one
east strip (22,950) shape [U], bandgap 75k fits no single spare fragment.

## 5. Bandgap / routing pricing [E sensitivities, no credit booked]

Reference deficit: Acorr+Bcorr×3 usable **15,881**, reserve 28,256.
Bandgap booked 75,000 [U], verified ref cells subsumed 19,548 [M],
remainder 55,452 unproven — largest single uncertainty. Break-even
bandgap for usable parity: 59,119 (routing fixed) or 62,295 (routing
recomputed at 25% of smaller subtotal); i.e. 17–21% repricing down
closes usable deficit, reserve needs ≤46,744–52,395. No evidence either
way; drawn-cell repricing is the priced experiment. Routing booked
79,377 = 25% of subtotal; 1 point = 3,175 µm²; break-even routing
63,496 = 20.0% of subtotal for usable parity. Routing-vs-OTA-multiplier
(3.25) overlap credit [U] — none booked. Keepout pricing (owner-gated):
+5 µm height ⇒ usable +8,250, reserve +7,425; parity H for corrected
×3 case = 436,631/1650+20 = 284.6 µm.

## 6. Residual deficit statement

With corrected A+B (×3, nominal allowances) and no unproven recovery,
**Option C usable deficit is 15,881 µm², reserve-90% deficit 28,256
µm²; ×6: 21,561 / 33,936; evidence-matched +core125×3: 28,739 /
41,114.** Closing it needs drawn bandgap repricing, cap-dummy sharing
(O2 12.7–25.4k [E unproven]), guard/routing evidence, or owner keepout
renegotiation — none booked here. **No fit claim.** Production not
approved; DRT/freeze/POR42/foundry gates unchanged [M].
