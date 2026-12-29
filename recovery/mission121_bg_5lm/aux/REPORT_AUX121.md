# Mission121 — BG119_AUX 5LM MIM-B redraw (AUX block only)

Production HOLD. No push. Owner approved option (a): 5LM + redraw
MIM caps M4/M5. Cell name kept `BG119_AUX` for integration; outputs
`bg121_aux.gds`, `info121_aux.json`, `bg121_aux_augmented.spice`.
Mission119 originals untouched (generator edited is the 121 copy).

## Result

| | Mission119 (4LM M3/M4) | Mission121 (5LM M4/M5) |
|---|---|---|
| bbox (µm) | 266.0 × 202.4 | **266.0 × 202.4 (unchanged)** |
| area (µm²) | 53,838 | **53,838 (unchanged)** |
| cap plates / values | 100×100×2, 50×70, 50×30, 100×5, 25×5 | identical sizes/values |
| devices | 61 (38 active + 23 dummy) | identical; augmented device lines diff-clean vs 119 (only header + `m3m4`→`m4m5` comment) |
| pin positions (M4 spine labels) | — | unchanged |
| DRC geometry violations | 0 claimed (but see V3.4a below) | **0** |
| DRC density/fill violations | 9 | 9 (different set, below) |
| LVS | match (4LM) | **match (5LM)** |

No placement, device, plate-size, drop-x/y, channel-routing or pin
change was needed. Coverage now: M3 4.84% (was 54.11%), M4 50.30%,
M5 47.68%; COMP/POLY/M1/M2 unchanged (3.60/5.78/4.12/2.29%).

## What changed (generator `gen121_aux.py`, `mim_cap` only + 1 fix)

Per cap (x,y = bottom-plate lower-left, w×h = top plate):

- Bottom plate **M4** (46,0) = top + 1.2 µm; **CAPMK** = bottom
  extent; top plate **FUSETOP + M5** (81,0) at w×h, MIMLMK strip as
  before; **VIA4** (41,0) sea inside fusetop, same 6 µm grid /
  positions as the 119 VIA3 sea (fusetop enclosure ≥0.4, MIMTM.4).
- Top terminal: M5 tab (1.2 wide) south from the plate → VIA4 →
  M4 pad whose top edge is **1.3 µm clear of the virtual bottom
  plate** (MIMTM.1 ≥1.2) → VIA3/M3 pad/VIA2 at the original drop
  point (top_drop_x, y−1.7). Channel M2 stub unchanged.
- Bottom terminal: M4 tab extension (same polygon as bottom plate,
  1.2 wide) at bot_drop_x+2.5 → **VIA4 outside fusetop** (≥0.4 from
  fusetop edge, MIMTM.5) → M5 stub (1.2 tall) → VIA4 down to a
  **separate M4 pad** 1.3 µm clear of the virtual bottom plate
  (incl. 1.4 µm horizontal clear of the virtual tab protrusion) →
  VIA3/M3 pad/VIA2 at the original drop point (bot_drop_x, y−2.0).
  Bottom plate connects **only through VIA4**; verified
  VIA3 ∩ FUSETOP area = 0 (MIMTM.10).
- Existing M4 spine trunks (tops ≤ y85.8) are ≥2.9 µm from the
  lowest virtual bottom plates (y88.7) — no spine change. Upper-cap
  terminal stacks fit the existing inter-cap strips (e.g. Cnt1/Cvref
  pads ≥1.3 µm from both neighbouring virtual bottom plates).
- One non-cap fix: vss M4 trunk extended 0.3 µm south (separate box
  y4.7–5.2, pin label/track end unchanged) to fully overlap the
  guard-ring VIA3. This removes a **pre-existing Mission119 V3.4a**
  geometry violation (0.03 µm via sliver at y4.97–5.0) that the 119
  report had counted in its 9 "density" violations.

## Verification

- **Foundry DRC** `gf180mcu.drc`, variant=D (log confirms 5LM,
  mim_option=B, metal_top=11K; mim_b + antenna decks executed),
  topcell BG119_AUX: **9 violations, all density/fill, geometry 0,
  MIMTM.* 0** (`drc121_aux.log/.lyrdb`):
  DCF.1a ×4, DCF.1b ×1, PL.8 ×1, M1.4 ×1, M2.4 ×1, **M3.4 ×1 (new —
  M3 cap plates moved to M4, M3 coverage now 4.84% < 30%)**.
  V3.4a gone (fix above). No M4/M5/MT/V4/antenna items.
- **LVS** `gf180mcu.lvs`, metal_level=5LM, mim_option=B, mim_cap=2,
  metal_top=11K, poly_res=3k, combine, top_lvl_pins, check_ports,
  deep, vs `bg121_aux_augmented.spice`:
  **"Congratulations! Netlists match."** (`lvs121_aux.log`,
  `extracted121_aux.cir`). Extracted caps exact: Cnt1/Cnt2 20 pF
  (A=10000P), Cvref 7 pF, Cpg 3 pF, Cnb 1 pF, Cst 0.25 pF, correct
  top/bot nets.
- Rerun: `klayout030-venv/bin/python gen121_aux.py` then
  `./run_verify121_aux.sh` (DRC+LVS, Mission120 invocation style).

## Retained limits

- Density/fill 9 not closed (fill at integration, as 119; note M3
  fill is now also needed — cap zone no longer provides M3 density,
  while M4/M5 are ~50/48% covered there). Integration M5 routing
  must avoid the AUX cap zone (M5 top plates/tabs/stubs occupy it),
  likewise M4 bottom plates/tabs.
- Xseedd bulk = vss as laid (schematic seedm), retained from 119.
- Cnt1/Cnt2 single 100×100 plates, no dummy cap ring, MIMTM.8b at
  limit, retained.
- PEX / post-layout sim **not rerun** in this slice: 119 wire-cap
  PEX is stale for the cap terminal stacks and M3-plate parasitics;
  rerun before any PPA/accuracy claim. Block-level DRC/LVS only —
  integration (mirrored placement, pin escape, fill) is parent work.
- Pins remain M4 trunk-end labels inside the guard ring.

## Files

`gen121_aux.py`, `bg121_aux.gds`, `bg121_aux_augmented.spice`,
`info121_aux.json`, `run_verify121_aux.sh`, `drc121_aux.log/.lyrdb`,
`lvs121_aux.log/.lvsdb`, `extracted121_aux.cir`, this report.
