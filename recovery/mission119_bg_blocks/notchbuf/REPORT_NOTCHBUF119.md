# Mission119 block 3/3 — NOTCHBUF layout compaction (BG119_NOTCHBUF)

Status: drawn, foundry DRC geometry-clean (density only), LVS PASS
(augmented as-laid), Magic PEX caps extracted, post-layout DC/AC sim
run. NO push, production HOLD. GF180MCU, MIM option B / 4LM as 118.

## Headline (before -> after)
| | Mission118 | Mission119 | delta |
|---|---|---|---|
| BBox | 447.8 x 329.0 um | **386.5 x 296.7 um** | -61.3 x -32.3 |
| Area | 147,326 um2 | **114,676 um2** | **-32,650 (-22.2%)** |
| Aspect ratio | 1.361 | 1.303 | closer to square |
| DRC (foundry, variant B) | 9 density | **8 density, 0 geometry** | DCF.1a x4, DCF.1b, M1.4, M2.4, PL.8 |
| LVS (4LM/MIM-B/mim_cap=2/poly_res=3k) | PASS | **PASS** "Netlists match" | |
| Routing self-check overlaps | 0 | 0 | |
| COMP/POLY/M1/M2/M3/M4 coverage | 10.1/8.1/3.7/2.4/44.1/39.5 % | 13.0/10.1/4.4/2.9/54.4/50.2 % | denser, intentional |

Drawing (no-fill, actual GDS): `bg119_notchbuf_nofill.png/.svg`,
copied to `~/workspace/bg119_notchbuf_nofill.png` (verified on disk).

## Layout-agent plan

### Sizing table (all device sizes preserved from 118)
| Block | Devices (total W/L or value) | Layout form |
|---|---|---|
| Input pair mp1/mp2 | 240/4 each | 12+12 fingers W20, ABBA, 2 mirrored rows, dummy ends |
| Tail mtail / mpref / mpout / mbpr | 160/4, 20/4, 20/4, 20/4 | W20 fingers, tail split around mirror |
| Fold mnf1/mnf2, mbnr, mbnref | 100/4, 100/4, 20/4, 20/4 | ABBA interleave + bias centre |
| Cascode mnc1/mnc2, mbncs | 20/8, 80/8 | split CASCA/CASCB, mbncs half each |
| Mirror load mpc1/mpc2 | 60/8 each | split wells nb/no, dummy ends |
| Chop swap cb1-4/co1-4 + dummies | 10/0.5, 5/0.5 | branch+output swap, side-by-side N/P post TG |
| Notch TG A/B (sample/share/dummy) | N 2/0.5, P 4/0.5, dum 1-2/0.5 | TG_A/TG_B bands, dummy fingers at row ends |
| Post TG (sample/share/dummy) | N 1/0.5, P 2/0.5, dum 0.5-1/0.5 | in SWAP_POST band |
| CsA1-3/CsB1-3 | 5 pF each, 50x50 | checkerboard 3 rows x 2 cols (below) |
| Chold / Chold2 | 20 pF, 100x100 | left column top / right column bottom |
| Cq1/Cq2 | 10 pF, 50x100 | matched pair, right column centre |
| Cdec | 20 pF -> **20.004 pF** | **6 unit caps 100x16.67 over MOS rows** |
| Rnb / Rpb / Rnb2 | 1.33M / 2.55M / 2.55M ppolyf_u_3k W1 | L443 (6 seg) / L850 (10 seg x 85) x2 |
| Riso | 3k ppolyf_u W2 L17.1 | vertical in nwell, dummy seg, bulk vdd |

### Matching / cap-array / dummy / guard plan
- Input pair: ABBA x3 per row, second row mirrored (common centroid
  between rows), dummy W20 fingers both ends of every W20 row; fold
  ABBA interleave; cascode/mirror split with dummies at well edges.
- Cs checkerboard A B / B A / A B (50x50 units, pitch 58x54): A/B
  centroids y-coincident (113.0), x offset 19.3 um — same residual
  gradient exposure as 118, not worsened; no dummy edge caps (area),
  caps neighbour caps/guard as in 118 (retained, see below).
- Cq1/Cq2 identical 50x100 side by side, same orientation, tabs west,
  centroids (302.7,174.5)/(360.7,174.5).
- Cdec is a decoupling/hold cap on vbuf (not a matched pair): split
  into 6 identical units, one centred over each W20 MOS row
  (FOLD/CASCA/CASCB/PAIR2/PAIR1/TAILMIR), each spanning dummy-to-dummy
  symmetrically about the band centre (x 122-222, centre 172 = band
  centre). Bottom plate (M3, vss) is a shield between MOS and the
  vbuf top plate; gradient is averaged over 6 bands instead of one
  100x100 site. Perimeter rises (1400 vs 400 um): fringe share up,
  total 20.004 pF (+0.02%), extracted A=10002 um2 P=1400.04 um.
- Resistors: Rpb/Rnb2 identical 10-seg serpentines stacked with dummy
  segs below/between/above (all tied vss to the west ptap column);
  Rnb dummy segs below/above; Riso dummy seg + ntap. Substrate tap
  array east of Rpb and tap row below the right cap column fill the
  two remaining pockets (latchup, not floating fill).
- Guard ring frame tied vss around the cell (as 118); antenna diodes
  diode_nd2ps_03v3 2x2 on ckq1/ckq2 in the TG east pocket with local
  ptap + LVPWELL, M3 strap east to the ckq trunk tracks.

### Signal-flow floorplan sketch (x zones, um) + AR justification
```
x: 4        118 128          242        268.7 277.7        385.7
   | left cap |ch| MOS bands  | M4 trunk | ch  | right column |
   | Rnb      |  | FOLD       | sens.    |     | Chold2 20pF  |
   | Cs A/B   |  | CASCA/B    | tracks   |     | Cq1|Cq2 10pF |
   | checker- |  | SWAP_POST  | 0-12     |     | resistor bank|
   | board    |  | TG_A/TG_B  | clock    |     | Rpb/Rnb2/Riso|
   | Chold    |  | PAIR2/PAIR1| tracks   |     | + tap array  |
   | 20pF     |  | TAILMIR/MPC| 13-28    |     |              |
   vrefA/B -> SC notch -> vnotch -> chopped buffer -> vbuf -> post SC -> vout
   Cdec units lie OVER the MOS rows (not a separate column).
```
Heights are balanced by construction: left column 292 (Rnb+Cs+Chold),
MOS stack 276 + pin/label headroom, right column 284 (caps+bank) —
no column dictates a tall empty band in another. Width is set by
cap column (108) + MOS (114) + trunk (27) + right column (108) +
channels (19). AR 1.30 vs 1.36: the block stays a wide rectangle
because signal flow is left-to-right and both cap columns are
100-um-class plates; forcing AR~1.0 would need caps stacked above
MOS (taller, same area, longer vnotch/vbuf routes) — rejected below.

### Density check
Coverage above (COMP 13.0%, POLY 10.1%, M3 54.4%, M4 50.2% — M3/M4
high because MIM plates are M3/M4). Foundry density DRC: 8
violations, all density (DCF.1a x4, DCF.1b, M1.4, M2.4, PL.8), zero
geometry — same class as 118 (9), fill still not drawn in-cell
(retained; fill at integration). Max poly/diffusion density: MOS
rows are W20-finger bands with dummy ends, no solid diffusion field;
resistor bank pitch 2.6 (SAB gap 1.04) passed HRES/LRES/SB rules.

### Routing / clock-shielding plan
- Band channel buses M3 pitch 0.72 (w0.44, spacing 0.28 = M3 min),
  bus order per band: sensitive nets, then vss shield bus, then
  clocks, then supplies — clocks never bus-adjacent to cs/cq/vnotch.
- M4 trunk 29 tracks pitch 0.92 (w0.44, spacing 0.48 > MT.2a 11K
  0.46): interval colouring + track-order permutation minimising
  adjacency penalty (clock-sensitive 10/um, clock-clock 3/um,
  shield adjacency rewarded). Result: **clock-sensitive trunk
  adjacency 0.0 um**; sensitive/internal tracks 0-12 (vss track 6,
  vdd track 4 inside the sensitive zone), clock tracks 13-28.
  Trade retained: clock-clock adjacency 2290 um (clocks cluster) —
  clock load up (PEX below), sensitive coupling down. That is the
  right trade for a metering AFE; clock drivers are external.
- M2 straps w0.6 in left/right channels (pitch 0.95, width-aware
  crossing-free assignment search, 0 overlaps); Cdec top plates join
  a common M2 track east of the MOS bands to the vbuf trunk track;
  vnotch joins its PAIR1 bus west extension (no crossing of the
  Cdec track); resistor-bank ends strap west on M2 under the trunk.
- Cap bottom plates: M3 vss straps to the vss trunk track, routed
  to avoid merging >10000 um2 of MIM on one plate (MIMTM.11) and
  >=1.2 um from other M3 (MIMTM.1) — both rules bit during bring-up
  and are now clean.

### Why this shape beats the alternatives
1. **118 shape, only pitch-compressed** (channels/trunk/tabs):
   ~132k um2. Leaves the resistor strip (33x260) and Cdec column
   slot as dedicated area. Rejected: owner said lots of room.
2. **Caps over MOS for all large caps** (Chold/Chold2/Cq unitised
   over rows): could approach ~100k, but unit height is capped at
   ~17 um by MIMTM.1/MIMTM.10 (bottom plate must clear M3 buses and
   VIA2s in the channel), so matched/sensitive caps become long
   thin units over switching MOS with big perimeter/fringe and
   gradient exposure. Rejected for matched/sensitive caps; accepted
   only for Cdec (decoupling, vss-shielded, gradient-averaged).
3. **Square floorplan** (caps above MOS, MOS in 2 columns): same
   content area, AR~1.0 at ~340x340, but vnotch/vbuf routes lengthen
   across the block and the pair/fold matching rows split. Rejected.
4. **Chosen**: Cdec over MOS rows + resistor bank into the right
   column pocket (above Cq) + channel/trunk/tab compression
   (bus pitch 0.9->0.72, trunk 1.0->0.92 at MT limit, strap pitch
   1.4->0.95, cap gaps 8->4.5, band gap 4.5->4.0). Every pocket is
   assigned: resistor bank + tap array top-right, tap row
   bottom-right, diodes + Cdec track in the MOS east pocket,
   Rnb under the Cs checkerboard. No empty bands in the drawing.

## PEX (Magic extract, .ext parse; ext2spice segfaults on both
118 and 119 with this Magic build — retained, see magic_pex/)
Per pin-net parasitic (substrate + coupling, fF; MIM device caps
excluded), full table in `pex_caps119.json`:
- vnotch 256.1 -> **165.0 fF** (-91), vout 104.0 -> 79.0 (-25),
  vrefA 74.7 -> 57.5 (-17): shorter routes win on sensitive nets.
- vbuf 196.8 -> 213.0 (+16): Cdec unit perimeter/fringe + common
  track, partly offset by shorter trunk route.
- Clocks +22..+81 fF each (cks/cksb/cksh ~88-110 fF): clock-clock
  trunk/bus adjacency from shielding order + tighter pitch.
  Retained trade (above); verify clock driver edge rate at system
  level. bch/bchb/ckq1 improved (-7/-10/-16).
- Totals: substrate 5560 -> 5731 fF, coupling 1503 -> 1626 fF.

## Post-layout sim (feasibility, tt27, clocks static, bch=1)
Augmented as-laid netlist -> ngspice X-instances + PEX pin caps
(`sim119.py`, `sim_119.log`/`sim_118.log`): vnotch DC 1.216 ->
**vbuf = 1.216001 V both**, IDD 12.97 uA both, AC gain vbuf
0.999997 @1kHz both, 0.99362 (119) vs 0.99393 (118) @100kHz.
vout ~0 in static state (post-SC switches off, expected).
Full SC transient / PVT / MC post-layout qualification retained.

## Retained / discrepancies (parent decisions, unchanged from 118
unless noted)
1. MIM stack 4LM MIM-B (bottom M3/top M4) vs mission115 5LM MIM-D:
   integration must pick one stack.
2. LVS needs poly_res=3k (ppolyf_u_3k); run_lvs.py hardcodes 1k.
3. Cascode NMOS bulk as-laid vss (schematic nd1/nd2): body-effect
   recheck or DNWELL still owed. Sim above uses as-laid bulk.
4. Cs centroid x-offset 19.3 um, no dummy edge caps: cap matching /
   gradient not qualified (same as 118).
5. Density DRC 8 (fill not drawn in-cell); antenna DRC-clean only.
6. Cdec distributed units: fringe/perimeter and bottom-plate
   coupling to MOS stubs are in PEX/sim above at tt27 only;
   PVT/MC + SC transient with extracted parasitics still owed.
   Clock load increase (+22..81 fF/net) needs driver check.
7. Magic ext2spice segfault (both cells): PEX is .ext-parsed caps,
   no extracted resistor network / DSPF. EM/IR not run.

## Rerun
Needs klayout venv ~/workspace/tools/klayout030-venv, PDK
~/workspace/pdk/gf180mcuD, mission115 shim for klayout binary.
1. ~/workspace/tools/klayout030-venv/bin/python gen119_notchbuf.py
2. shim/klayout -b -r $PDK/libs.tech/klayout/tech/drc/gf180mcu.drc
   -rd input=$PWD/bg119_notchbuf.gds -rd report=$PWD/drc.lyrdb
   -rd topcell=BG119_NOTCHBUF -rd variant=B
3. shim/klayout -b -r $PDK/libs.tech/klayout/tech/lvs/gf180mcu.lvs
   -rd input=$PWD/bg119_notchbuf.gds
   -rd schematic=$PWD/bg119_notchbuf_augmented.spice
   -rd topcell=BG119_NOTCHBUF -rd report=$PWD/lvs.lvsdb
   -rd target_netlist=$PWD/extracted.cir -rd metal_top=11K
   -rd metal_level=4LM -rd mim_option=B -rd mim_cap=2 -rd poly_res=3k
   -rd combine=true -rd top_lvl_pins=true -rd spice_net_names=true
4. ~/workspace/tools/klayout030-venv/bin/python draw119_notchbuf.py
5. PEX: cd magic_pex && LD_LIBRARY_PATH=$HOME/workspace/tools/klayout-libs
   ~/workspace/tools/magic/bin/magic -dnull -noconsole run119.tcl
   (extract writes .ext, then ext2spice segfaults — known, retained);
   python3 pex119.py
6. python3 sim119.py ; python3 probe119_notchbuf.py
