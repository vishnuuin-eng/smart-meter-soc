# Mission142 — Full-chip GDS photo BEFORE density fill

No push. Production HOLD, AFE not fully qualified.
Owner asked for GDS photo of full chip before fill; previous
fullchip137 image was floorplan rectangles, not GDS — this render
uses actual block geometry.

## Image
`fullchip142_gds_nofill.png` 4180x4410 px (also ~/workspace/fullchip142_gds_nofill.png),
die 3.3x3.3 mm at 1.2 px/um, dark GDS-style layer colours, labels + legend.

## What is actual geometry
- Analog south strip (B137 BG-right placement, core offset 380,380 um):
  BG140 x2 and LDO140 (Mission140 shield/short/PSRR fixes), PGA/Int1/Int2/
  COMP x3 channels, POR/BIAS/CLK (Mission134) — all rendered from their
  GDS polygons (COMP/poly/M1-M5/MIM/resistor layers), not rectangles.
- SRAM: 12x PDK gf180mcu_ocd_ip_sram__sram1024x8m8wm1 GDS polygons
  (8 imem + 4 dmem) at Mission138 DEF fixed coordinates.
- Pads: 596 IO/fill/corner components rendered from PDK gf180mcu_ocd_io
  GDS cells at DEF coordinates/orientations (89 signal/power pads in plan).
  Note DEF has only 3 corner cells (NE/NW/SE); SW corner is empty in DEF.
- Digital logic: 59,409 DEF components parsed; 41,732 stdcells +
  17,069 tap/fill/endcap drawn as LEF-size placement rectangles,
  293 PDN stripes from SPECIALNETS routed geometry.
- eFuse OTP: dashed reserve outline only, no macro placed yet.

## Honest limits (also printed on image)
- NO density fill drawn — that is Mission141 (cautious analog/clock keepouts).
- Digital detailed routing does not exist yet (Mission138 = placement+GRT,
  DRT not run), so no signal routes are drawn; stdcells are placement
  rectangles, not stdcell GDS polygons.
- Analog-to-digital assembly routing/pin-map not drawn (not routed yet).
- LDO/CLK are rotated in B137; rotation direction was unspecified there,
  assumed 90 CW in this render — pin-map must confirm.
- Composite render of separate block GDS + DEF placement, NOT a merged
  signoff GDS, no DRC/LVS claim for the assembly.

## Files
render142.py (rerun: klayout030-venv python render142.py),
fullchip142_gds_nofill.png, render142_stats.json, probe142.py.
