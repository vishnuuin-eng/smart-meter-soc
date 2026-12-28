# Mission118 sub-block A — BG118_AUX (per-core AUX layout)

Production HOLD. No push. Cell drawn bottom-up from `bg111_r2s15` defaults
(startup + servo chop + MIM caps + Xmvbn + XRseed2 + clamp), reusing
Mission115 geometry/routing scheme (finger-row bands, M3 bus channels,
M4 spine trunks interval-coloured, vss guard ring). Mission115 files
not modified.

## Result

- Bbox (measured from GDS): 1.6,1.6 → 282.4,256.8 µm =
  **280.8 × 255.2 µm, area 71,660 µm², aspect ratio 1.10**.
- Devices: 38 active + 23 dummy = 61 registry entries (augmented netlist).
- Spine: 18 M4 tracks at 1.1 µm pitch; external pins labelled (M4) at
  trunk bottom ends: vdd vss vref nt1 nt2 pg nb vbc gsin1 gsin2 snd1
  snd2 ssc1 ssc2 ch chb st stb.
- Floorplan bottom→top: chop band (branch NMOS / input TG NMOS+PMOS
  mirrored about array centre, schematic dummies at centre, edge dummies)
  + Xmvbn + RseedB/Rddet serpentines; startup MOS band (NMOS L1, PMOS L1
  split wells per bulk, Xsup L20, Xsseed L8) + RseedA; resistor band
  (Rseedpg split 2×10×50 µm joined via internal bus net rpgm, RseedC
  10×37.5, Rseed2 10×34.5; all W=1 ppolyf_u_3k serpentines, dummy rows
  top/bottom tied vss); cap band (Cnt1/Cnt2 100×100 side by side,
  Cvref 50×70 rotated, Cpg 50×30, Cnb 100×5, Cst 25×5) with M2 drops to
  an M3 channel below the caps, so M4 trunks never cross cap top plates.
- Caps (top plate = c_length×c_width, 2 fF/µm²): Cvref 70×50 = 7 pF
  (vref/vss), Cpg 50×30 = 3 pF (pg/vdd), Cnb 100×5 = 1 pF (nb/vss),
  Cnt1/Cnt2 100×100 = 20 pF each (nt1/vss, nt2/vss), Cst 25×5 = 0.25 pF
  (st/vss). Bottom M3 plate +0.6 µm enclosure, fusetop (75,0) = top
  plate, cap_mk (117,5) = bottom-plate size, mim_l_mk (117,10) strip at
  top-plate bottom edge, VIA3 array in top plate, tabs out the bottom
  edge to via stacks / M2 drops.

## Verification (separate verdicts)

- **KLayout foundry DRC** (gf180mcu.drc, metal_level=4LM, mim_option=B,
  metal_top=11K): **geometry violations 0**; 11 density/fill only —
  DCF.1a ×6, DCF.1b ×1, M1.4 ×1, M2.4 ×1, PL.8 ×1, V3.4a ×1
  (`drc_aux.log`). No fill drawn in this sub-block.
- **KLayout LVS** (gf180mcu.lvs, 4LM/B/11K, poly_res=3k, mim_cap=2,
  combine, top_lvl_pins) vs `bg118_aux_augmented.spice`:
  **"Congratulations! Netlists match."** (`lvs_aux.log`,
  `extracted_aux.cir`). Extracted caps cap_mim_2f0fF exact values
  1/0.25/3/20/20/7 pF; extracted resistors exact L/W incl. Rseedpg
  L=1000 W=1 combined through rpgm.
- **Magic DRC** (gf180mcuD.tech): **0 errors** (`magic_drc.log`).
- Probe (stdlib only): `python3 probe118_aux.py`.

Stack-setting note: variant D (5LM, poly_res=1k) used for the Mission115
core cannot extract M3/M4 MIM caps (needs 4LM top=M4) or ppolyf_u_3k
(needs poly_res=3k), so DRC/LVS here use 4LM + 3k with all other D
settings retained. If the final chip stack is 5LM, these caps must move
to M4/M5 — integration decision retained for the parent/owner.
Augmented-netlist cap form: deck extracts `cap_mim_2f0fF` with A/P
computed from W/L params, so caps are recorded `C<name> bot top
cap_mim_2f0fF W=<w>u L=<h>u` (c_length/c_width dims in info json);
the xschem `cap_mim_2f0_m3m4_noshield c_length/c_width` form is not
parsed without schematic_translate.

## Retained limits

- Xseedd bulk is p-substrate vss as laid (schematic seedm; no deep
  n-well in this cell) — recorded in augmented netlist, same class as
  Mission115 SNC bulk discrepancy. Body-effect impact not re-simulated.
- Cnt1/Cnt2 are single 100×100 plates (not 4×50×50 common-centroid
  unit arrays, no dummy cap ring); matched pair placed side by side.
  MIMTM.8b max single-cap area 10,000 µm² is met exactly at the limit.
- Density/fill DRC (11) not closed; no dummy fill drawn.
- No PEX, no post-layout simulation, no antenna-specific fix beyond
  foundry DRC pass (antenna decks ran clean).
- Pins are trunk-end M4 labels inside the guard ring (bottom edge);
  top-level pin escape / integration with BG115 core not done.
- Coverage: COMP 2.93%, POLY 4.34%, M1 3.40%, M2 1.70%, M3 41.37%,
  M4 36.98% (cap plates dominate M3/M4).

## Files

`gen118_aux.py` (generator), `draw118_aux.py`, `bg118_aux.gds`,
`bg118_aux_augmented.spice`, `extracted_aux.cir`, `info118_aux.json`,
`drc_aux.log`, `lvs_aux.log`, `magic_drc.log`,
`bg118_aux_nofill.png/.svg` (PNG also copied to
`~/workspace/bg118_aux_nofill.png`), `probe118_aux.py`, this report.
Rerun: klayout venv python gen118_aux.py; DRC/LVS commands in the logs
(shim from mission115_bg_layout/shim/klayout).
