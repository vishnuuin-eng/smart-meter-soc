# Mission121 DAC 5LM redraw — REPORT (const + PTAT)

Owner approved option (a): 5LM + redraw MIM caps M4/M5. Block DAC only.
Production HOLD, no push. Mission119 originals untouched; edited copy
`gen121_dac.py` only.

## Verdict

- **BG119_DAC_CONST: DRC geometry = 0, LVS match** (5LM, mim B).
- **BG119_DAC_PTAT: DRC geometry = 0, LVS match** (5LM, mim B).
- Remaining DRC items are density-only (listed below), same class as
  Mission119 plus one new M5.4 per cell.

## PTAT cap check

Verified: PTAT has **no MIM caps** — no `cap_item` calls in
`build_ptat`, extracted netlist has 0 capacitors. PTAT geometry is
byte-for-byte the Mission119 drawing (regenerated unchanged) and it
passes DRC-geometry/LVS at 5LM as-is. Its only new item vs 119 is
M5.4 density (Metal5 ratio 0.0% — no M5 shapes in the cell; fill is
an integration/chip-level job).

## Changes (cap_item only)

Const caps redrawn: XCgp 160x25 (8 pF, vdd/gpcap) and XCmil 12.5x2
(50 fF, vr/gp). Plate sizes/values, devices, placement, pins, cap
item size and terminal positions/kinds (`rel_terms`) unchanged —
items/bands/route_um in `info121_dac.json` are identical to
`info119_dac.json`; augmented netlists differ from 119 in header
comments only (m3m4 -> m4m5), cap lines unchanged.

5LM MIM-B drawing per cap:
- Bottom plate M4 (+0.6 enclosure of fusetop), CAPMK = bottom extent;
  top plate FUSETOP + M5; MIMLMK 0.1 strip as before; VIA4 sea inside
  fusetop on the same grid as the 119 VIA3 sea (enclosure >= 0.87).
- Bottom terminal (left, kind M2, same position): M4 tab extension to
  x-2.0 -> VIA4 at x-1.3 (1.17 from fusetop edge, outside the
  fusetop+1.06 virtual bottom; MIMTM.5 >= 0.4) -> M5 stub (right edge
  x-0.8, 0.8 clear of top plate M5) -> VIA4 at terminal -> isolated
  M4 pad (right edge x-3.5, 2.44 from virtual bottom; MIMTM.1 >= 1.2)
  -> VIA3 -> M3 pad -> VIA2 -> M2 terminal pad. Bottom plate connects
  only through VIA4 (MIMTM.10 clean: no VIA3 touches bottom M4).
- Top terminal (right, kind M3, same position): M5 tab -> VIA4 at
  terminal -> M4 pad (2.8 from virtual bottom) -> VIA3 -> M3 pad;
  channel routing adds the VIA2 stub exactly as in 119.
- No other geometry touched: M4 spine trunks/labels, M3 bus channel,
  guard ring unchanged (M4 labels still connect at 5LM; spine is far
  from both cap plates, so MIMTM.1 vs spine is not engaged).

Extracted caps (LVS): `C$305 GPCAP VDD 8e-12 cap_mim_2f0fF A=4000P`,
`C$306 GP VR 5e-14 cap_mim_2f0fF A=25P` — values/nets preserved.

## BBox vs Mission119 (unchanged)

| cell | 121 w x h (um) | 119 w x h (um) | bbox |
|---|---|---|---|
| BG119_DAC_CONST | 241.13 x 309.31 | 241.13 x 309.31 | [1.6, 1.6, 242.73, 310.905] |
| BG119_DAC_PTAT | 221.74 x 146.68 | 221.74 x 146.68 | [1.6, 1.6, 223.34, 148.28] |
| BG119_DAC_COMBINED (stacked) | 241.13 x 465.99 | 241.13 x 465.99 | [1.6, 1.6, 242.73, 467.59] |

## Verify (run_verify121_dac.sh)

DRC variant D (5LM, mim B, 11K) + LVS `metal_level=5LM mim_option=B
mim_cap=2 metal_top=11K poly_res=3k combine=true top_lvl_pins=true
check_ports=true run_mode=deep`, per cell, foundry decks via shim.

### DRC by rule — const: 10, all density (119 variant B: 9)

| rule | count | note |
|---|---|---|
| DCF.1a | 3 | COMP/poly density windows (COMP 15.41%, Poly2 18.12%) |
| DCF.1b | 1 | density |
| M1.4 / M2.4 / M3.4 / M4.4 | 1 each | metal density (7.88 / 3.93 / 7.42 / 7.15%) |
| M5.4 | 1 | **new vs 119** — Metal5 density 5.42% |
| MT.3 | 1 | top-metal density 5.42% |
| geometry (incl. all MIMTM.*) | **0** | |

### DRC by rule — ptat: 9, all density (119 variant B: 8)

| rule | count | note |
|---|---|---|
| DCF.1a | 3 | COMP 34.14%, Poly2 28.08% |
| M1.4 / M2.4 / M3.4 / M4.4 | 1 each | metal density (8.35 / 4.79 / 10.35 / 2.33%) |
| M5.4 | 1 | **new vs 119** — Metal5 ratio 0.0% (no M5 in cell) |
| MT.3 | 1 | top-metal density 0.0% |
| geometry (incl. all MIMTM.*) | **0** | |

### LVS

- const: `Congratulations! Netlists match.` (`lvs_const.log`)
- ptat: `Congratulations! Netlists match.` (`lvs_ptat.log`)

## Outputs (this dir)

`gen121_dac.py`, `bg121_dac.gds` (BG119_DAC_CONST, BG119_DAC_PTAT,
BG119_DAC_COMBINED), `info121_dac.json`,
`bg121_dac_const_augmented.spice`, `bg121_dac_ptat_augmented.spice`,
`run_verify121_dac.sh`, `drc_{const,ptat}.{log,lyrdb}`,
`lvs_{const,ptat}.{log,lvsdb}`, `extracted_{const,ptat}.cir`,
`gen121.log`, this report.

## Retained / not done

- Density fill (DCF, M1-M5, MT) owed at integration/chip level, as in
  119; PTAT needs M5 fill from neighbours/integration (0% in-cell).
- PEX/post-layout sim not rerun: terminals/routing unchanged, but cap
  bottom plate moved M3 -> M4, so cap-plate parasitic coupling from
  PEX119 is stale — redo PEX at integration.
- Combined stacked cell regenerated but not verified standalone
  (task scope: const + PTAT cells).
- Mission120 integration still blocked on the other blocks
  (aux/notch) redraw; DAC block itself is 5LM-clean.
- Production HOLD, no push.
