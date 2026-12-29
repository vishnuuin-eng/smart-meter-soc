# Mission134C — POR/bias/clockgen compaction + total analog floorplan

No push, no ZIP. Production HOLD, AFE not closed, 0 fully qualified.
[M] = measured (drawn bbox / DRC / LVS), [E] = estimate.
Floorplan is placement + channel/reserve accounting, NOT routed
assembly GDS: no assembly DRC/LVS/PEX claim.

## Verdict in plain words
1. POR/bias/clockgen layouts compacted **93,835 -> 83,263 um2
   (-11.3%)** [M], each DRC geometry 0 (density only) + LVS match.
2. Total analog: the >82% fill target is reachable only by changing
   the channel macro to INT2|COMP side-by-side (**TARGET_B:
   2606.2 x 842.6 um = 2.196 mm2, fill 86.1%** [M sizes]), but that
   is **66.2 um wider than the 2540 um core**. With current block
   sizes nothing honest both fits the core width and exceeds 82%:
   the fits-core option (**FITS_A: 2500.6 x 965.6 = 2.415 mm2,
   fill 78.3%**) still shrinks Mission133 (2.523 mm2, 74.9%) by
   0.109 mm2. TARGET_B becomes the floorplan if Mission134A/B (or a
   BG/channel shrink) removes >=66.2 um of width — sensitivity
   below. Parent adjusts BLOCKS in floorplan134.py and re-runs.

## 1. POR/bias/clockgen compaction [M]
Schematics/devices unchanged (exact sizes, fingering, ABBA pairs,
unit resistors, cap total area). Generators are Mission132 gen132.py
copies with placement-only edits (gen134.py each).

| Block | M132 um / um2 | M134C um / um2 | Delta | DRC geom / density | LVS |
|---|---|---|---|---|---|
| POR134 | 229.6x162.0 / 37,195 | **225.1x141.8 / 31,919** | -14.2% | 0 / 9 | match |
| BIAS134 | 128.4x134.5 / 17,270 | **104.9x143.0 / 15,001** | -13.1% | 0 / 9 | match |
| CLK134 | 96.0x410.1 / 39,370 | **92.5x392.9 / 36,343** | -7.7% | 0 / 12 | match |

Density counts vs M132: POR 9 vs 8 (DCF.1a x2), BIAS 9 vs 7
(DCF.1a/MT.2a x2), CLK 12 vs 14 (DCF.1a x6->x4). Fill still owed
everywhere; smaller bbox = same fill debt in less area.

What changed:
- **POR**: MOS2 hys/inverter band nested into the empty east field
  of the MOS1 band (por inverter rows east of the BO pair/mirror
  level, bo inverter rows on a third level; pair/mirror levels and
  common-centroid sequences unchanged) — one whole band deleted.
  Resistor columns pitch 34->33.8, field shifted west, spine
  214->211, band channel/top overheads trimmed (4.0->2.5,
  2.9->1.9, level pitch W+6.5->W+5.8), guard margin 6->4.5.
  Exact bus tracks 13 (asserted = tracks_used).
- **BIAS**: Cnb reshaped 2x 50x50 -> **4x 40x31.25 um (2.5 pF ea,
  2x2 array, same 5000 um2 plate, bottom plate vss, still north of
  Rnb, not over the ABBA pair)** so width is driven by the MOS/RES
  field, not caps; spine 116->94, pair/dnb rows moved west
  (x48->30, x58->48; ABBA internal order unchanged), overheads
  trimmed. Taller/narrower (AR 0.73) — nests better beside POR.
- **CLK**: bus-channel reservation fixed to exact tracks_used
  (M132 reserved len(terms), over-reserving 3 tracks per unit
  strip = 14.4 um of height); cap column x60->58, spine 74->72,
  guard margin 6->4.5, start y8->6. Delay-unit strips, fingering,
  pb/nb shield order unchanged.

Failures found and fixed en route (kept as evidence): divider
columns 0.5 um too close shorted div1/div2 serpentine bars (LVS
mismatch, restored 8.5 um seg gap); BIAS at y=6 shorted the PMOS
tap strip to the guard ring (vdd-vss) and upper cap drops overlapped
lower cap plates (nb-vss) — y back to 8, cap row pitch 34.5->38.
No sim rerun: device table identical, M132 anchor/PEX-est results
stand as schematic evidence; post-layout MC/noise/PEX still owed.

## 2. Total floorplan (floorplan134.py, 0 overlaps asserted)
Gaps tightened from M133 16/20 to **8 um channel / 10 um zone**
(guard rings are inside each block bbox; 8-10 um = 10-12 trunk
tracks [E]). East stack in both options: LDO rotated SE corner ->
CLK rotated 90 (410.1x96, far-east, spine north to digital, west
void = shield/decap space) -> POR|BIAS top row (POR west near BG
vref). This deletes M133's east top-row void (~92k um2) and BG
reserve strip is cut to the north trunk channel only.
Pads south (PGA, LDO), digital north (COMP, CLK, POR, BIAS),
clockgen far-east shielded, never between quiet blocks (M117),
identical channel macro x3, BG quiet centre.

| Option | Envelope um | mm2 | Drawn mm2 | Fill | Core 2540? | Free um2 |
|---|---|---|---|---|---|---|
| M133 | 2536.6x994.7 | 2.523 | 1.891 | 74.9% | fits | 632,143 |
| **FITS_A** stacked ch | 2500.6x965.6 | **2.415** | 1.891 | **78.3%** | **fits** | 523,567 |
| **TARGET_B** INT2\|COMP ch | 2606.2x842.6 | **2.196** | 1.891 | **86.1%** | **+66.2 over** | 304,974 |
| TARGET_B_134C (compacted POR/BIAS/CLK) | 2606.2x820.1 | 2.137 | 1.880 | 88.0% | +66.2 over | 256,906 |

Why B wins on area: stacked channel macro is 310.6x965.6 with
~67k um2/ch of ADC side voids; INT2|COMP side-by-side macro is
345.8x769.2 (voids ~41k/ch, mostly INT1 side reserve). Height then
set by east stack 842.6 / BG 813, not channels. Width is the sum
of three zone widths (channels 1053.4 + BG 1025.9 + east 506.9 +
gaps 20) — no nesting of current rectangles removes the 66.2 um
without staggering channels (breaks matching, area-neutral) or
scattering blocks (optimizer packs 90% only by destroying channel
matching/signal flow — rejected).
Sensitivity to fit core at TARGET_B height [E arithmetic]:
LDO rotated width 506.9->440.7 (-13.1%) alone, or BG width
1025.9->959.7 (-6.5%), or channel macro -22.1 um/ch, or any
combination summing 66.2 um; further gap tightening 8/10->4/6
saves only ~24 um width and leaves 4 um routing channels.
East pad-ring overhang of 66 um is unverified [E] (pad keepout /
east IO conflict unknown) — owner/foundry check, not assumed.
If width fits, north digital region grows to 2540x1697.4 =
4.311 mm2 (M133: 3.925); SRAM+logic 2.902 mm2 [M133] = 67.3%
north fill. FITS_A north: 2540x1574.4 = 3.999 mm2, 72.6%.

Reserve honesty: TARGET_B free 305k um2 is fragmented — north
trunk strip above COMP 77k, BG top strip 30k (29.6 um tall),
east-top void 23k, INT1 side voids 9.8k/ch, CLK west shield 9.3k,
rest gaps. Undrawn trim registers, bootstrap/Cmid, Vcm, decap
must fit inside that; a contiguous need >77k breaks B. FITS_A
keeps a 157k contiguous BG-top reserve. Reserve adequacy is
unproven either way [E] until those blocks are drawn.
Routing estimates [E, Manhattan]: CLK far-east to far PGA
2296 um (B) / 2190 (A); BIAS to far channel 2174/2068; VREF BG
west to far COMP 879/774. Shielded clock/bias in north channel,
no clock over PGA inputs/BG core; clock skew/buffering over
~2.3 mm still owed. CLK rotation direction (IN end east vs west)
to fix at assembly pin-map export.

## Recommendation
Adopt FITS_A as the fits-core-now floorplan (restate analog
keepout 2.42 mm2); hold TARGET_B as the target conditional on
>=66.2 um width shrink from 134A/B — re-run floorplan134.py with
new BLOCKS, it asserts 0 overlaps and reports overhang. Do not
claim >82% at current sizes within the core.

## Retained / owed
Assembly routing GDS + top pin map, assembly DRC/LVS/PEX, density
fill, guard-ring drawing between zones, EM/IR, clock skew,
bootstrap/Cmid/trim/Vcm blocks (reserve only), thermal LDO->BG,
post-layout MC/noise, north SRAM/logic fit, owner craft verdict
on drawings (analog134_nofill.png = TARGET_B with core line,
analog134_fitscore_nofill.png = FITS_A; por/bias/clock
*_nofill.png). AFE not closed, 0 fully qualified, production HOLD.

## Files
floorplan134.py/.json, analog134_nofill.png (also
~/workspace/analog134_nofill.png), analog134_fitscore_nofill.png,
probe134.py (PASS), por|bias|clock/{gen134.py,draw134.py,
run_verify134.sh,info134.json,*134.gds,*134_augmented.spice,
drc134.log/.lyrdb,lvs134.log/.lvsdb,extracted134.cir,
*_nofill.png/.svg}, MANIFEST.sha256.
Rerun: python3 floorplan134.py; per block klayout030-venv python
gen134.py && ./run_verify134.sh && python draw134.py.
