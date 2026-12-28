# Mission117 — All-analog floorplan, aspect ratios (floorplan ONLY)

No push. Production HOLD. Not drawn layout, no DRC/LVS/PEX claim.
Owner ask: plan aspect ratios properly (rect/square/L), place all analog
blocks compact once, see how it looks.

## Arrangement (1560x900 um = 1.404 mm2, south strip; digital/SRAM north)
Signal flow west (pads) -> east (digital). 3 identical channel rows V/I/N.
BG x2 as east column (quiet, away from inputs, short VREF trunk west of it
feeding all channels). Shared row south: LDO near supply, POR, bias/Vcm,
clockgen (shielded, east, near digital edge). Decap/guard L-strip far east
+ IF decap column per channel = the L-shape/reserve elements.

## Aspect-ratio plan per block
| Block | Shape | W x H um | AR W/H | Why this shape |
|---|---|---|---|---|
| PGA x3 | wide rect | 230x170 | 1.35 | OTA core + Rf/R1 serpentine beside it + chop/bootstrap at input edge; wide = input west, output east, short diff pair |
| ADC Int1 x3 | near-square | 210x170 | 1.24 | OTA + Cs/Cd/Cf cap array square-ish for common-centroid unit caps |
| Int2 x3 | near-square | 190x170 | 1.12 | smaller caps, same row height as channel (tileable) |
| COMP x3 | tall rect | 110x170 | 0.65 | preamp top, bucket caps bottom, stacked; narrow = short kickback path to Int2 |
| IF/decap x3 | tall strip | 90x170 | 0.53 | decap + route funnel to digital, absorbs row slack |
| LDO | near-square | 280x250 | 1.12 | pass device array + divider + comp caps; square-ish for pass-finger tiling, heat spread |
| POR | tall rect | 170x250 | 0.68 | comparator + FSM logic stacked |
| Bias+Vcm | tall rect | 200x250 | 0.80 | mirror arrays vertical, trunks north to channels |
| Clockgen | tall rect | 200x250 | 0.80 | divider logic + drivers, shielded east edge |
| BG core x2 | wide rect | 410x239 | 1.72 | DRAWN [M115] 97,778 um2/core, DRC/LVS pass, PEX sim pass M116; B mirrored vs A |
| BG DAC+notch+buffer | wide rect | 410x221 | 1.86 | same width as cores = clean column, caps in one band |
| BG startup+chop+caps | flat strip | 410x100 | 4.10 | strip under column, fills L foot |
| Decap/guard | L-strip | 100x860 | 0.12 | east isolation from digital + decap |

Channel row height fixed 170 um all blocks = identical tiled slices,
same orientation/environment per channel (matching). Row pitch 190 um
(20 um guard/route channel between channels).

## Area accounting [E envelopes except BG core M]
Region 1,404,000 um2 (vs 1.50 mm2 trial keepout M068/069, inside it).
Blocks 1,049,390 um2 = 74.7% fill; free 354,610 um2 = routing channels,
guard rings, decap, density fill. Per channel 141,100 um2 incl IF strip;
shared row 212,500; BG column 327,590; decap strip 86,000.
Envelopes are planning allowances from OTA keepout >=18.7k/ch (M044),
Int2 ~21k/ch, BG drawn core; each block must still prove its envelope
when drawn (PGA resistors, LDO divider, DAC caps are the risks).
Old M069 drawn-sparse 1.56M / compact-passive 1.27M estimates are NOT
reconciled with this envelope sum - drawing each block decides.

## Alternatives noted (owner pick at layout time)
- BG cores side-by-side (820 wide) instead of stacked: shorter VREF
  trunk to N channel, worse to V; stacked chosen for column tiling.
- PGA square 200x200: breaks common row height, rejected for tiling.
- LDO flat strip along south edge: better heat to pad ring, longer
  regulated-rail trunk; revisit when pass device drawn.

## Next
Owner review of shapes/arrangement -> draw startup+chop+caps into BG
strip -> PGA layout slice (next biggest) -> per-block envelope proof.
