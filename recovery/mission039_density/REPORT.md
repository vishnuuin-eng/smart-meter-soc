# Mission039 — Poly/diffusion max-density check F1/F2, density-aware F3

Owner: "consider max density of poly and diffusion if we place very tight it
will fail." Floorplan only, no dummy fill, production HOLD, schematic gates
(ss tail triode) unchanged. Estimate from floorplan blocks, NOT GDS/DRC.

## GF180MCU rules (open PDK, gf180mcuD klayout density.rb — read directly)
- DCF.1d: COMP (diffusion/active) + dummy COMP **<=70% global** (max)
- DCF.1b: COMP + dummy COMP >=25% global (min)
- PL.8: poly2 >=14% global (min); **no poly maximum in the open deck**
- M1.4–M5.4/MT.3: metal >30% global each (min, dummy metal fill); no max
- DCF.1a: empty COMP gaps >20 um must be dummy-filled
- DPF.5 dummy-poly to poly >=5 um; DCF.4 dummy-COMP to COMP >=3.5 um:
  **fill cannot be inserted into F2's 2 um / F1's 3 um row gaps at all**
- No local/window density max in the open deck. Window numbers below are an
  internal CMP-uniformity guardband, not a foundry rule — do not cite as DRC.

## Estimate model
FC-mid fingers Wunit10 (034 geometry): poly=nf*L*11.2, comp=nf*(L+2)*10+tap
strip. Aux CHOP/TRIM/BIAS poly25/comp35% of seg area; CAP=MIM 0/0.
Dummy fingers are NOT in F1/F2 segment widths (w=nf*(L+2.6)+3.4).

## Results (nominal)
| Variant | WxH um | Area | Empty | Poly global | COMP global | Win30 poly/comp max | Win50 poly/comp max |
|---|---:|---:|---:|---:|---:|---:|---:|
| F1 strict3um | 154x87 | 13,398 | 23.6% | 27.0% | 43.4% | 36.7 / 55.4% | 35.9 / 48.3% |
| F2 target20 | 154x82 | 12,628 | 19.0% | 28.7% | 46.1% | 40.2 / 59.0% | 36.8 / 52.6% |
| F3a sy4 | 154x92 | 14,168 | 27.8% | 25.6% | 41.1% | 37.3 / 55.4% | 33.9 / 46.1% |
| **F3 density sy5** | **154x97** | **14,938** | **31.5%** | **24.3%** | **39.0%** | **37.3 / 55.4%** | **33.0 / 44.8%** |

Worst block-local: FOLD (L6) COMP 73.1% / poly 54.4% inside its own
20.6x12 um segment — above the 70% global cap locally; inherent to L6
finger pitch (comp gap 0.6 um), diluted only by surrounding channels.

## Verdict — owner is right in the way that matters
1. Global deck max: F1/F2 PASS (COMP 43/46% <=70, poly min met). Tight
   placement does not fail DCF.1d at block-global level.
2. Local: F2 is hot — 30 um window COMP 59.0/poly 40.2%, FOLD block 73.1%.
   Density gradient vs CAP holes is large; CMP uniformity risk, unproven.
3. Dummy fingers/taps/guards are not in the footprint. Forcing +1 dummy
   finger/segment into the same footprint pushes window COMP to ~81%
   (F2 upper bound in density039.json) — physically it cannot fit; the
   footprint must grow by ~1,963 um2 seg area (+1 dummy/segment) or
   ~3,926 um2 (+2). F2's 19% empty is therefore overstated.
4. Fill insertion: 2–3 um gaps admit no dummy poly/COMP (5/3.5 um
   keepouts), so density cannot be repaired later inside F2/F1 gaps;
   metal-fill for M*.4 must go over arrays (upper metal) or in streets.

## Adjustment — F3 density-aware (supersedes F2 pick)
F3 = F2 placement, row spacing sy2 -> sy5 (same x, mirror, INP ABBA,
overlap-checked 0): 154x97 um, 14,938 um2 (+18% vs F2, still -24% vs D3
19,541), empty 31.5% on seg basis — that empty is the density/dummy/
routing headroom, not waste. Global poly 24.3 / COMP 39.0%, win50
33.0/44.8%. Win30 unchanged (37.3/55.4, window fits inside two rows;
FOLD-centre hot spot remains — detailed layout must interleave/spread
FOLD segments or accept with PEX/CMP evidence).
F1 remains fallback; F2 only if detailed layout with real dummy fingers,
taps and fill proves density + nd shielding — do not weaken budgets.

Next: schematic precision gates first, then detailed F3 layout ->
foundry DRC (density deck on real GDS) / LVS / PEX / post-layout.
Files: density039.py, density039.json, floorplan039_F3_density.svg.
