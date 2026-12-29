# Mission134B — PGA + ADC (Int1/Int2/COMP) layout area shrink

GF180MCU 5LM smart-meter, no push, production HOLD. Generators reused
from Mission124 (`mission124_pga_layout/gen124.py`) and Mission128
(`mission128_int_comp/{int1,int2,comp}/gen128.py`) via asserted
transform `make134b.py` → `*/gen134.py`. **No device size/schematic
change**: augmented-netlist device lines (M/R/C) are byte-identical
to 124/128 for all four blocks (checked by diff).

## Compaction applied [all measured on drawn GDS]
- Bus/spine pitch 0.8→0.66 µm, M3/M4 track width 0.44→0.38 µm
  (GF180 M2–M5 min width/space 0.28/0.28; spacing = 0.28, via
  enclosure 0.06/side). This is at the rule limit — no EM/IR
  re-check done, retained below.
- Strip bus tracks reserved = tracks actually used in 124/128
  (x-interval colouring is y-invariant): PGA 110→96 tracks,
  Int1 50→40. Fix found: external spine trunks must explicitly
  reach the top strip bus (`hi=max(TOPY-6,hi)`); over-reserved
  tracks had hidden this — first pass LVS-failed on a split vdd.
- Row level pitch W+6.5→W+6.2 µm (NWELL diff-potential gap
  1.8→1.5 µm, rule NW.2b_LV = 1.4 µm); bus-channel offset
  1.4→1.1 µm.
- Guard ring margins: east +6→+2.2 µm, north +2→+1.0, west/south
  pulled in 0.8 µm.
- Spine pulled west to the MIM rule limit (MIMTM.1: 1.2 µm from
  virtual bottom plate — this, not metal spacing, sets spine x):
  PGA 283→277.5, Int1 218→185, Int2 130→129, COMP 163→161.5.
- Cap overlay moved west over east empties, plate size/value
  unchanged: PGA Cfb column x178→170 (pitch 82→81.5, tab-to-plate
  MIMTM.1), Cnb/Cbnb pitch 66.5→65.4; Int1 cap column x152→132.

## Area before/after [M = measured bbox of drawn GDS]
| block | before µm | before µm²/ch | after µm | after µm²/ch | shrink |
|---|---|---|---|---|---|
| PGA | 310.6×369.8 | 114,860 | 297.5×340.5 | **101,294** | −11.8% |
| Int1 | 240.8×186.3 | 44,861 | 201.1×169.8 | **34,140** | −23.9% |
| Int2 | 153.6×188.4 | 28,938 | 145.1×180.9 | **26,244** | −9.3% |
| COMP | 184.2×197.1 | 36,306 | 175.6×187.3 | **32,879** | −9.4% |
| ADC sum | — | 110,105 | — | **93,263** | −15.3% |
| **PGA+ADC /ch** | — | **224,965** | — | **194,557** | **−13.5%** |
| PGA+ADC ×3 | — | 674,895 | — | **583,671** | save 91,224 µm² |

## ADC channel tile [M]
`tile/make_tile134.py` flattens Int1|Int2|COMP side-by-side in
signal-flow order with coincident (shared) guard-ring strips
(2.0 µm saved per interface vs abutting bboxes), nets prefixed
per block, vss common through the shared guards, vdd commoned by
an added M5 strap + M4 risers/VIA4 to each block's vdd trunk
(without it LVS showed vdd split per block).
Tile bbox **517.7×187.3 µm = 96,945 µm²/ch** (block-sum 93,263;
3,682 µm² bbox overhead from height mismatch 169.8/180.9/187.3).
For scale [E, arithmetic only]: original blocks side-by-side
would bbox ≈578.6×197.1 ≈114,042 µm², so tile bbox −15.0%.
Inter-block signal routing (Int1 out→Int2 in→COMP in) is **not**
drawn; ports remain on each block's east spine — place-near only.

## Verification [M, same flow as 124/128: KLayout GF180 DRC variant D
+ deep LVS 5LM, `run_verify134.sh`]
- PGA134, INT1_134, INT2_134, COMP134, ADC134_TILE: **LVS netlists
  match** (augmented netlists incl. dummies) — all five.
- DRC: **geometry 0** on all five. Retained violations are only
  the density/fill class already present in 124/128
  (DCF.1a/1b, M1.4–M5.4, PL.8, MT.3; counts equal or lower than
  originals). No fill drawn, as before.
- Drawing: `~/workspace/pga_adc134_nofill.png` (PGA + ADC tile,
  no fills), from `draw134.py`.

## Retained limits (honest)
- No PEX re-run: narrower tracks (0.38 µm) and tighter pitch raise
  bus/spine resistance and coupling vs 124/128; PGA PEX gain/asym
  (+1.001%/0.023% at 124) and ADC PEX results are **not** carried
  over as evidence for 134. EM/IR on 0.38 µm spine trunks unchecked.
- Density fill still owed everywhere; lumped-cap PEX, post-layout
  MC/noise still owed as at 124/128.
- East spine + cap column still dominate PGA/Int1 drawings; the
  next lever is re-fingering rows wider/shorter into the east
  empties, blocked today by the VIA2-under-FUSETOP extraction
  constraint under the cap columns — not attempted here.
- Tile is ADC-only; PGA+ADC single-bbox channel packing not
  attempted (PGA 297×340 vs ADC tile 518×187 packs poorly;
  channel area above is the block sum, labelled as such).
- Clockgen/bootstrap/bias sources/Cmid/Cl exclusions unchanged
  from 124/128. Production HOLD, nothing pushed, no ZIP.

## Files
`make134b.py`, `run_verify134.sh`, `draw134.py`;
per block `pga|int1|int2|comp/{gen134.py,*.gds,*_augmented.spice,
info134.json,drc134.lyrdb,lvs134.lvsdb,extracted134.cir,*.log}`;
`tile/{make_tile134.py,adc134_tile.gds,adc134_tile_augmented.spice,
info_tile134.json,drc134.lyrdb,lvs134.lvsdb,extracted134.cir}`.
Rerun: `python3 make134b.py`, then `gen134.py` per block with the
klayout venv python, `tile/make_tile134.py`, `run_verify134.sh`.
