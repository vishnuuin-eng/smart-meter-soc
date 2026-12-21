# Offline5 layout — keepout height-vs-width trade, shelf packing, overhead sensitivity, adder placement

**Offline only. 0 live/ngspice/MC, no layout drawn, no DRC/LVS/PEX,
no install, no push, NO FIT CLAIM.** F5 preferred research, candB
fallback, REG C05 deterministic pass / MC FAIL retained, adoption
HOLD; B177 and branch-chop 170+32 **NOT approved** (0 spent);
fnoicor=1 + 20 mV + AZ FAILs retained; flicker/freeze/KLayout/
RD-012/3-hourly gates untouched. Inputs read first:
`../CONTINUOUS_B_REDESIGN_OFFLINE4_REPORT_2026-12-22.md`,
`../continuous-offline4/` (area levers), `../continuous-offline2-layout/`
(R0, shelf, O7), `../continuous-offline3-layout/` (PDK guard rules),
`../continuous-next-physical/PHYSICAL_CONSTRAINTS_AEIC.md`,
`../continuous-branch-chop/` (switch/clock adders).
Labels [M] measured/file-verified · [E] estimate · [P] proposal/
sensitivity · [U] unknown. Units kµm² unless stated.
Deliverables: this report · `shelf_model.py` · `test_shelf_model.py`
(**17/17 pass**, plain python3) · `run_offline5_layout.py` →
`results.json` + `physical_constraints_v1p1.example.json` (generated)
· `MANIFEST.sha256`.

Baseline carried, unchanged: R0 **396.89** vs keepout **330**
(gap +66.89) / reserve **297** (gap +99.89) [M arithmetic];
frame 1650×200 µm, usable height Hu=180 [M/E]; Int1 drawn
154×156 µm/ch [M] is the only drawn block; bandgap 75.0 and
comparator rows [U], rest [E]. PPA frame: die 3.3×3.3 mm,
AFE 4.77 mW [M/E offline4]; R0 area frame = 3.64% of die.

## 1. Height vs width — area frame, then why the shelf disagrees

Area frame (iso-area hyperbola, reconciles offline2 O7 exactly):

| Named total | Width route @Hu180 | Height route @W1650 | Gross keepout W-route / H-route | Reserve-frame keepout |
|---|---:|---:|---:|---:|
| R0 396.89 | 2204.9 (**+554.9 µm**) | Hu 240.5 (**+60.5 µm**) | 441.0 / 429.9 | 441.0 |
| R0+AZ hi 411.89 [E adder] | +638.3 µm | +69.6 µm | 457.7 / 444.9 | 457.7 |
| R0+ping-pong hi 446.89 [E] | +832.7 µm | +90.8 µm | 496.5 / 479.9 | 496.5 |
| R0+moderate-stack hi 361.89 [E] | +360.5 µm | +39.3 µm | 402.1 / 394.9 | 402.1 |

Marginal rates at R0/Hu180 [M arithmetic]: **−12.25 µm width per
+1 µm usable height**; −0.146 µm height per +1 µm width. Height
route is gross-area cheaper by 11.1 (R0) because width growth also
extends the 20 µm guard band — but it eats digital/SRAM to the
north (thermal-gradient source [E]) and changes every slice aspect
ratio, while width growth preserves slice geometry (offline2 §5).

**New in this slice — the shelf correction.** Area arithmetic
assumes blocks reshape freely to fill a taller strip. They do not:
Int1 is fixed 156 µm tall [M], and small blocks (comparator
5/ch, switches 6.67/ch, bias 11 [E/U]) cannot stretch arbitrarily
tall. Model: single shelf, each reshapeable block aspect ratio
≤ r_max [P sensitivity, **not a PDK rule**], routing in-strip
fraction f declared. Bracket: r=∞ perfect-reshape bound ↔
aspect-capped no-stack shelf; column stacking/splitting lands
between, where exactly is [U] until blocks are drawn (O6).

Shelf width @Hu180, f=1 (routing wholly in-strip):

| r_max [P] | Shelf width µm | Overflow vs 1650 | Packing waste | Efficiency |
|---|---:|---:|---:|---:|
| 2 | infeasible single-shelf (bandgap 75 [U] too wide: needs Hu≥194) | — | — | — |
| 3 | 2350.3 | +700.3 | 26.16 | 93.8% |
| 4 | 2300.7 | +650.7 | 17.24 | 95.8% |
| 6 | 2269.8 | +619.8 | 11.67 | 97.1% |
| ∞ bound | 2266.5 | +616.5 (= offline2 exactly) | 11.08 | 97.3% |

Routing placement is first-order: f=0/0.5/1 at r=4 ⇒ shelf
1859.7/2080.2/2300.7 µm (overflow +209.7/+430.2/+650.7). Routing
over-block (f→0) avoids shelf width but buys coupling/shielding
risk [U]; the ledger cannot have both for free (offline2 §4).

**Height growth is ~half as effective as area arithmetic claims
in a single shelf.** Hu 180→240.5 (the area-frame height that
"houses" R0) at r=4: shelf 2300.7→1932.5 µm, i.e. **6.09 µm
width saved per µm height vs 12.25 area-frame marginal**, still
**+282.5 µm overflow**; packing waste grows 17.24→67.87 as fixed
Int1 and capped small blocks strand strip height. Even r=∞
overflows +162.8 at Hu240.5 (Int1 waste alone 39.08). Required
Hu for single-shelf width ≤1650: **274 µm (r=∞) / 299 (r=6) /
342 (r=4) / 456 (r=3)** vs 240.5 area frame. Conversely width
route needs shelf 2300.7 µm at r=4, not 2204.9 — waste adds
95.8 µm. **Consequence for O7:** sizing a renegotiation from area
alone under-sizes it by 96 µm width or ≥34 µm height (r=∞) to
≥102 µm height (r=4), unless the floorplan commits to column
stacking/split blocks to recover stranded height — a layout
commitment with matching consequences (§3), not arithmetic.
Int1 thresholds [M]: Hu<154 infeasible even rotated; 154–156
rotated only (156 wide, gradient/matching impact [U]); ≥156 normal.

## 2. Matching / guard-ring / routing overhead sensitivity

Derivatives around R0 nominal [M arithmetic on E inputs]:
routing fraction **+3.175 kµm² per point** of subtotal; OTA
multiplier **+7.06 per +0.25×** at f=25% (coupled:
total=(317.51−73.44+22.596·m)(1+f)). Joint grid (sensitivity [P],
not savings — offline4 double-count discipline applies): even the
m=2.5×/f=15% corner totals **345.64**, still over keepout 330 and
reserve 297; m=4.0/f=35% = 451.51. Overhead discipline alone
cannot close the gap; it can only lose it.

Guard/interface costs [M open-deck separations, offline3; LV/MV
applicability + foundry latch-up manual [U]] at Hu180:
per interface equipotential merge 0.6 µm ⇒ 0.108; diff-potential
1.4/1.7 ⇒ 0.252/0.306; DNWELL equipotential 2.5 ⇒ 0.45;
DNWELL diff-potential 5.42 ⇒ 0.976. Instance-row (17 interfaces)
vs super-block shelf (3): 1.84 vs 0.32 (equipotential) up to
**16.59 vs 2.93** (split DNWELL) — one shared equipotential
well/guard system is rule-cheap, split-potential/DNWELL islands
in-strip are not; this bounds O5 (8–30 [E]) from below by physics
and it remains unbooked. Whole-strip perimeter ring [P width]:
t=1/2/3/5 µm ⇒ 3.66/7.34/11.02/18.40. Tap density DF.13/14
(15 MV/20 LV µm [M deck]): 110/83 taps along 1650 µm; area
1.10/0.83 per 10 µm²/tap [P] — tap area itself [U], inside OTA
multiplier allowance (50.84 ceiling, offline2).

Dummy fingers [P count; required number [U]]: 1 dummy each end
widens device rows by input pair (13f) +15.4%, fold (11f) +18.2%,
mirror cascode (12f) +16.7%, n-cascode (4f) +50.0%, mirror source
(3f) +66.7% (2 each end: double). Small-finger-count groups pay
matching overhead disproportionately — the mirror-source group
that offline3 priced as cheapest σ lever (16% variance) is the
most dummy-expensive per row. Gate-share of OTA row is [U], so
these are row sensitivities, not OTA-area adders; cap dummy ring
already inside drawn Int1 [M], sharing = O2, default off.

## 3. Ping-pong / AZ / branch-chop adder placement (all unapproved)

Adders [E]: AZ/CDS 9–15, ping-pong 30–50 (mutually exclusive),
branch-chop switches 1–3 Int1×3 / 2–6 all-6. Placement cannot
change total area; it chooses which dimension grows and what
matching/star price is paid:

| Option | AZ/CDS | Ping-pong | Branch-chop all-6 | Price |
|---|---:|---:|---:|---|
| A in-slice per channel: width growth @Hu180 (per ch) | 50.0–83.3 (16.7–27.8/ch) | 166.7–277.8 (55.6–92.6/ch) | 11.1–33.3 (3.7–11.1/ch) | 0 interfaces; identical channels, adjacent OTA [P best matching]; Caz/switch parasitics on high-Z [U] |
| B shared annex E/W: width growth | same µm | same µm | same µm | +1 interface (0.11–0.98 by sep. class); channel distance/environment asymmetry [E worse], phi/star skew [U] |
| C north annex full-width: height growth @W1650 | **5.5–9.1 µm** | **18.2–30.3 µm** | 1.2–3.6 µm | +1 interface; per-channel columns preserved if segmented [P]; eats north digital/SRAM, thermal gradient [E]; fragmentation if not full-width usable [U] |
| D over-block/under-routing | 0 frame growth | 0 | 0 | MIM/MOS stack + coupling + ratio PEX [U]; overlaps O3/O5 pool — count once |

Totals on R0: AZ 405.89–411.89 (gap +75.89…+81.89), ping-pong
426.89–446.89 (+96.89…+116.89), branch-chop all-6 398.89–402.89
(+68.89…+72.89) — reconciles offline4. Note the 9.17× frame
asymmetry: 1 µm of north-annex height houses as much as 9.17 µm
of width at Hu180, which is why option C looks cheap in µm and
expensive in floorplan disruption. Recommendation [P, owner
decision with flicker policy]: if an adder is ever approved,
default A (matching/star symmetry, no new interface) for
branch-chop/AZ switch-class area; ping-pong at 55.6–92.6 µm/ch
in-slice (+13.7–22.9% slice width) vs C-annex 18.2–30.3 µm
height is a genuine floorplan fork to decide with the freeze,
not after layout. Power: branch-chop clock 1.8–7.1 µW/OTA [E]
⇒ all-6 10.8–42.6 µW = 0.23–0.89% of AFE 4.77 mW; ping-pong
duplicate-bias power [U] (OTA bias share not in sources — do not
assume both OTAs biased); AZ clock power [U] in these sources.
Performance (settling/noise/ripple) not re-stated here: branch-
chop/CDS acceptance and AZ FAIL live in `../continuous-branch-chop/`,
unchanged, unapproved.

## 4. Reusable physical constraints v1.1

Extends `aeic.physical_constraints/1.0` with `frame_trade`
(w/Hu/guard band/**r_max [P] and routing-instrip-frac declared —
never defaulted silently**/Int1 fixed dims), `overhead_budget`
(routing fraction, OTA multiplier, interface separations [M deck],
tap pitch, latch-up manual [U]=null), `adders` (area [E],
approved flag mandatory, placement options A–D), and abstain
rules. Validator in `shelf_model.validate_constraints` (tested):
fit_claim must be false; [U] numeric must be null; AZ+ping-pong
together forbidden; selected-but-unapproved adder forbidden;
undeclared r_max/routing-frac forbidden. Example instance
`physical_constraints_v1p1.example.json` validates clean (0
violations) with all adders unapproved/unselected. Reuse rule:
every future floorplan study declares (Hu, W, r_max, f, adder+
placement) or abstains; a shelf number without those five is not
comparable to any number in this report.

## 5. What this settles / does not settle

Settled (arithmetic/paperwork): H-vs-W marginal rates and gross
keepout both routes for R0 and adder/stack totals; shelf-packing
bracket with aspect caps — height growth ~half as effective as
area frame in single shelf, O7 area-only sizing under-sizes by
≥96 µm width / ≥34–102 µm height; routing-fraction and multiplier
derivatives + joint grid (overhead discipline cannot close gap);
guard interface/perimeter/tap and dummy-finger sensitivities
bounding O5/matching overhead; adder placement options quantified
per frame dimension with matching/interface/power prices;
constraints schema v1.1 + validator. Not settled: signed baseline
D1–D4 (no saving bookable until then, offline4); any [U] block
area (bandgap/comparator/switches — O6 draw-first); true r_max /
stacking recovery [U until drawn]; LV/MV + latch-up manual rules;
extracted star R/C; flicker architecture; fit — **not claimed at
any Hu/W/r/f combination above**, including shelf widths that
cross 1650 at Hu≥274 (that is a bigger keepout, i.e. O7, an owner/
freeze decision, not fit in the current frame). Owner queue
unchanged: B177 and/or branch-chop 170+32 + flicker policy, cold
offset/cal pick, baseline record, freeze/KLayout/RD-012.
