# Mission118 sub-block B — BG per-core trim DAC layout (const + PTAT)

Production HOLD. No push. Mission115 files unmodified; primitives
adapted from `mission115_bg_layout/gen115.py` (finger-row bands, M3 bus
channel above each band, M2 terminal stubs, M4 spine trunks at right,
guard-ring frame tied to vss). Bottom-up cells, one GDS:
`bg118_dac.gds` with `BG118_DAC_CONST`, `BG118_DAC_PTAT`, and
`BG118_DAC_COMBINED` (stacked placement instance pair).

Schematics: `bg109_dac_attstandwl3` (standw=14.705u, outw=6u,
rzlen=33u, cgplen=160u, others default) and `bg109_ptat_att3stand2`
(uw=2.05u, standk=6.405). All devices drawn at schematic total W/L;
unit fingers with tied dummies at array ends; see augmented netlists.

## Verdicts (separate per cell)

| cell | bbox um | W x H um | area um2 | AR W/H | DRC | LVS |
|---|---|---|---|---|---|---|
| BG118_DAC_CONST | [1.6,1.6,260.55,388.31] | 258.95 x 386.70 | 100,137 | 0.670 | geometry clean, density-only (13) | PASS match |
| BG118_DAC_PTAT | [1.6,1.6,242.40,180.73] | 240.80 x 179.13 | 43,135 | 1.344 | geometry clean, density-only (7) | PASS match |
| combined stacked (const bottom, PTAT top, 10 um gap) | [1.6,1.6,260.55,577.43] | 258.95 x 575.83 | 149,111 | 0.450 | — | — |

Combined is one core's DAC pair. Two cores (x2 BG, each own pair)
would be 2x this pair area before inter-core spacing/routing; not
drawn here. Areas include guard ring, routing spine (const 29 tracks
x 1.1 um pitch, PTAT 22) and bus channels — not device-only area.

DRC: foundry deck `gf180mcu.drc -rd variant=B` (4LM, MIM option B).
Geometry clean both cells. Density-only violations, no fills drawn:
- const (13): DCF.1a x6, DCF.1b x1, M1.4, M2.4, M3.4, M4.4, MT.3, PL.8
- PTAT (7): DCF.1a x2, M1.4, M2.4, M3.4, M4.4, MT.3

LVS: foundry deck `gf180mcu.lvs` direct with `metal_level=4LM
metal_top=11K mim_option=B mim_cap=2 poly_res=3k combine=true
top_lvl_pins=true check_ports=true`, vs augmented as-laid netlists
(dummies included, total-W form). Both: "Congratulations! Netlists
match." Logs: `drc_const.log`, `drc_ptat.log`, `lvs_const.log`,
`lvs_ptat.log`; extracted: `extracted_const.cir`,
`extracted_ptat.cir`.

### Stack note (retained, integration decision)
Task MIM geometry (bottom M3 / top M4, `cap_mim_2f0_m3m4`) and
`ppolyf_u_3k` devices require 4LM + mim B + poly_res=3k for correct
extraction; that is what was verified. Mission115 core was verified
at variant D (5LM), where this MIM would extract as M4/M5 and the 3k
resistors as 1k type. If the chip stack stays 5LM, XCgp/XCmil must be
redrawn M4/M5 (and M4 trunk pitch 1.1 already satisfies top-metal
spacing either way). Not silently assumed — parent/owner call.

## Const DAC floorplan (bands bottom -> top)

RREF_RBIAS (h128.4) | AMP_REF (27.8) | XCGP (37.0) | STAND_OUT (29.5)
| SEG_A_COMP (37.8) | SEG_B (24.8) | SEG_CASC (33.8) | ATT_SW (52.8).
Row widths 120–208 um; spine at right. Pins (M4 trunk labels at top;
internal nets also labelled for LVS): vdd vss vref s0..s7 sb0..sb7.

- Servo amp: Xa1/Xa2 nfet 2x10/2 ABBA interleaved (a1 a2 a2 a1) +
  tail/bias in same row; PMOS mirror load 10/2 x2; Rbias ppolyf_u_3k
  L720 W1 serpentine 36x20 um beside Rref; Xpref 4x6/2, Xprec 2x6/1
  (bulk prd), gpc bias stack 3/2 + 3/2 (bulk gpcm) + nfet 1/2.
- Rref: ppolyf_u L4514 W1, 80 unit segments 56.425 um, 2 columns x
  40, pitch 2.8 um, dummy segment both ends of each column (ends
  strapped to ntap columns, bulk vdd), M3 top link between columns.
  Array centroid x≈84 um; amp input pair centre x≈55 um in band
  above the cap/stand bands — vr routes via spine, not a short
  centroid-adjacent hookup (retained layout limit).
- Compensation: XCgp MIM 160x25 (8 pF) bottom M3 +0.6 enclosure /
  top M4 / FUSETOP=top / CAPMK=bottom / MIM_L_MK 0.1 um strip,
  via3 array pitch 4 um, tabs left (bottom, M2 pad+via2) and right
  (top, via3 to M3 pad) so no M3/M4 routing crosses the plates.
  Rz drawn ppolyf_u_3k L33 W1 = 33 sq x 3k = 99k, exactly the ideal
  Rz = rzlen*3e9 at rzlen=33u. XRgpd ppolyf_u_3k L1 W1. Both with
  dummy segments tied vss. XCmil: schematic 1x25 (50 fF) redrawn
  12.5x2, same area 25 um2 / 50 fF — a 1 um-wide plate cannot fit a
  via3 with the required 0.4 um FUSETOP enclosure (max 0.37 um;
  measured MIMTM.4 x12 on a test cell, and no-via leaves the top
  plate floating in extraction). Perimeter/fringe differs; retained.
- Standing source Xpstand 6 fingers x 14.705/6 (total W88.23) +
  dummies, Xpstandc 2x9/3 (bulk std). Output Xnout 2x9/6,
  Xnoutc 2x9/3. nbc bias Xpnb 2x6/2, Xpbnbc 6/1 (bulk nbd),
  Xnnbc 3/1, Xnnb 3/2.
- Segments: unit finger W12 L4; counts k3..k7 = 1,2,4,8,16 fingers,
  k0/k1/k2 single fingers W1.5/3/6. Ordering
  S = [7,6,7,5,7,6,7,4,7,6,7,5,7,6,7, 2,0,3,1, reverse(half)],
  folded: row A = S[:17], row B = reverse(S[17:]), dummies both
  ends of each row. k4..k7 palindromic => coincident 2D centroid at
  array centre (asserted in generator); k0..k3 centre block, small
  centroid offsets retained. Cascode row grouped by segment in own
  NWELLs (bulk = dk, as schematic), group order [1,3,5,7,6,4,2,0],
  dummies at array ends only — cascode centroids spread by group
  (well isolation prevents finger interleaving; retained).
- Attenuation/dump: diode row L6 and cascode row L3, A/B ABBAABBA
  4x18 each + dummies, A/B centroids coincident. Switches L1
  W2/2/2/2/4/4/8/8 pairs + dummies, same band as att/dump.

## PTAT DAC floorplan (bands bottom -> top)

SEG_A (27.2) | SEG_B (27.2) | CASC_SW (53.2) | ATT (29.8) |
STAND_OUT (26.9). Pins: vdd vss vref pg vbc t0..t5 tb0..tb5.

- Segments L20, unit finger W16.4; counts k3..k5 = 1,2,4, k0/k1/k2
  W2.05/4.1/8.2. Ordering S = [5,4,5, 2,0,3,1, 5,4,5], folded two
  rows + dummies; k4/k5 centroid coincident (asserted), small
  segments centre block. Cascode L1 grouped by segment (bulk dk),
  order [1,3,5,4,2,0]. Switches W2/2/2/4/4/8 pairs.
- Standing source Xpstand 13.13/40 single finger + dummy fingers
  both ends (dummy cost is the L40 pitch, retained), Xpstandc
  13.13/2 (bulk std). Att/dump ABBA as const. Output 9/6 + 9/3.
  nbc bias Xpnb 1.7/2, Xpbnbc 1.7/1, Xnnbc 3/1, Xnnb 3/2.

## As-laid discrepancies / retained limits

- NMOS cascode bulk = vss as laid (att cascodes, output cascodes;
  schematic gn/gnb/yo). Substrate NMOS cannot tie bulk to source
  without isolated wells; augmented netlists state bulk=vss, same
  convention as Mission115 SNC. Body-effect difference retained.
- XCmil reshaped 12.5x2 (above). Stack 4LM vs 115 variant D (above).
- No density fills (density violations listed), no PEX, no
  post-layout simulation, no antenna/EM/IR signoff beyond foundry
  DRC deck result. Trim register / level shifters not drawn (pins
  s/sb, t/tb at trunk tops). Dummy resistors extract combined in
  parallel where identical; augmented lists them per segment.
- Routing is bus/spine style (M2 stubs, M3 buses, M4 trunks), not
  hand-optimized analog routing; sensitive nodes (vr, gp, gpd, gn)
  cross bus channels on M2/M3. Parasitic coupling not assessed.
- Production HOLD; nothing pushed.

## Files / rerun

- `gen118_dac.py` — generator (GDS + augmented netlists + info json)
- `bg118_dac.gds`, `info118_dac.json` (per-cell/combined bbox, area,
  AR, bands, items, segment ordering, spine tracks)
- `bg118_dac_const_augmented.spice`, `bg118_dac_ptat_augmented.spice`
- `run_verify118_dac.sh` — DRC + LVS both cells (logs + lyrdb/lvsdb
  + extracted netlists)
- `draw118_dac.py` — `bg118_dac_nofill.png` / `.svg` (outline only,
  contact/via layers omitted; PNG also copied to
  `~/workspace/bg118_dac_nofill.png`)
- `probe118_dac.py` — stdlib probe

Rerun (klayout venv + mission115 shim, PDK gf180mcuD):
```
~/workspace/tools/klayout030-venv/bin/python gen118_dac.py
bash run_verify118_dac.sh
~/workspace/tools/klayout030-venv/bin/python draw118_dac.py
python3 probe118_dac.py
```
