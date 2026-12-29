# Mission135 — BG right, right-side blocks middle, LDO near AFE: checked

No push. Production HOLD. AFE not closed, 0 fully qualified.
Placement + routing-length accounting from real Mission134 drawn
block bboxes [M]. NOT routed assembly GDS: no assembly DRC/LVS/PEX
claim. Block pin positions are not exported, so route lengths are
Manhattan centre estimates [E]; IR numbers use a labelled
illustrative sheet resistance, not PDK extraction.

## Plain verdict
Vishnuu's idea is geometrically free and electrically mostly right
IF the LDO regulated rail is the AFE supply: swapping the BG column
with the LDO/CLK/POR/BIAS stack keeps the exact Mission134 envelope
2475.4x807.6 um = 1.999 mm2, fill 85.9%, and cuts the LDO-to-AFE
power trunk by ~1.02 mm (-46% far channel, -67% near channel).
The price is VREF: BG-to-COMP grows ~0.46 mm (+31%) and must cross
the middle stack, clockgen ends up between AFE and BG (the M117
owner rule), and LDO heat/noise moves from the SE corner to beside
the N channel. Recommended form is B135_ISO below, which spends
the existing core-width slack on isolation instead of area saving.
One owner confirmation decides it: is LDO out (2.493 V) actually
the AFE rail? AFE decks so far run at 3.3 V (Int2 conditional on
regulated 3.3 V, M094); if AFE stays on raw 3.3 V and LDO feeds
something else, keep A134.

## Options computed (floorplan135.py, 0 overlaps asserted all)
| Option | Arrangement west->east | Envelope um | mm2 | Fill | Core slack |
|---|---|---|---|---|---|
| A134 current | channels \| BG \| LDO/CLK/POR/BIAS | 2475.4x807.6 | 1.999 | 85.9% | +64.6 um |
| B135 owner literal | channels \| LDO/CLK/POR/BIAS \| BG | 2475.4x807.6 | 1.999 | 85.9% | +64.6 um |
| B135_ISO recommended | B135 + 35 um guard channels, CLK west-aligned (shield void to BG), BIAS west/POR east, +12 um VREF channel | 2525.4x819.6 | 2.070 | 82.9% | +14.6 um |
| C135_CLKE | B135, CLK vertical strip east of BG | 2577.9x807.6 | 2.082 | 82.5% | **-37.9 um FAIL core** |
| D135_CLKN | B135, CLK rotated on top of BG | 2475.4x897.0 | 2.220 | 77.3% | +64.6 um |

North digital region: A/B 4.400 mm2, B_ISO 4.370 mm2, D 4.173 mm2
vs SRAM12+logic ~2.902 mm2 — north fit unchanged in kind, still
unproven. C rejected (over core), D rejected (+0.221 mm2 to save
clock placement only).

## Routing lengths [E] centre-Manhattan, um
| Net | A134 | B135 | B135_ISO | Change B vs A |
|---|---|---|---|---|
| LDO -> PGA_V far | 2195 | 1180 | 1205 | -1015 (-46%) |
| LDO -> PGA_I | 1858 | 843 | 868 | -1015 |
| LDO -> PGA_N near | 1521 | 506 | 531 | -1015 (-67%) |
| LDO -> COMP_V far | 2352 | 1337 | 1362 | -1015 |
| VREF BG -> COMP_V far | 1495 | 1954 | 2004 | **+459 (+31%)** |
| VREF BG -> COMP_N near | 822 | 1280 | 1330 | +458 |
| VREF BG -> LDO | 857 | 857 | 882 | 0 (adjacent either side) |
| VREF BG -> POR | 963 | 1187 | 1000 | +224 literal; POR-east swap in ISO recovers most |
| CLK -> PGA_V far | 2555 | 1540 | 1509 | -1015 (-40%) |
| BIAS -> PGA_V far | 2714 | 1699 | 1503 | -1015; BIAS-west in ISO -1211 total |

Channel-to-channel spread is unchanged by the swap (LDO->PGA
506/843/1180 vs 1521/1858/2195, spread 674 um both): B reduces
absolute drop/capacitance, not inter-channel gradient. Same for
VREF and clock skew spread.

## Power check — why owner is right, with numbers
AFE is the big consumer: PGA 0.364-0.381 mA/ch ss105 x3 =
1.09-1.14 mA (M134B), parallel AFE ~4.77 mW tt earlier (~1.45 mA
at 3.3 V), BG x2 257 uA. LDO Iq ~0.58 mA, load tested 5 mA class
(M108), vout 2.493 V. LDO dissipation (3.3-2.493)*Iload + 3.3*Iq
= 3.12 mW at 1.5 mA load, 5.95 mW at 5 mA [E from M numbers].
Trunk IR, illustrative Rsheet 0.05 ohm/sq top metal [E, not PDK]:
far-PGA trunk 20 um wide: A134 R 5.49 ohm, drop 8.2 mV @1.5 mA /
27.4 mV @5 mA; B135 R 2.95 ohm, drop 4.4 / 14.8 mV. Halving the
trunk halves uncompensated drop (divider senses at LDO, no remote
sense drawn) or lets the trunk be half width for same drop.
Caveat: a 40 um trunk in A134 (4.1/13.7 mV) already matches B135
at 20 um — width is a substitute for distance if routing space
allows; B wins when trunk width/channel space is the constraint,
and on transient inductance/decap distance regardless.

## Costs / risks of B (why not literal)
1. VREF crossing: BG west edge to channels must cross the 448 um
   middle stack. Clean path is the horizontal channel between CLK
   top and POR/BIAS bottom — only 8 um in literal B (funnel,
   CLK below / POR above), widened to 20 um in B135_ISO (+12 um
   height). Shield VREF both sides, no clock crossing; or M5
   shielded trunk over POR/BIAS (coupling check owed). VREF is
   the flicker-critical net (budget frozen M103), so this crossing
   is the main electrical price.
2. Clockgen between quiet blocks: literal B puts CLK 10 um from
   BG west edge and 65.5 um from COMP_N, violating the M117 rule.
   B135_ISO west-aligns CLK: 90.5 um to BG (55.5 um shield/decap
   void + 35 um guard channel), 35 um to COMP_N. Clock routes to
   PGA/BG get ~1 mm shorter, which helps skew/buffering, but
   substrate/supply coupling into BG and N channel must be
   checked with guard rings + separate CLK supply return.
3. LDO heat/noise beside N channel: edge gap LDO-PGA_N 1040 um
   (A) -> 25.6 um (B) -> 50.6 um (ISO); LDO-COMP_N 1025 -> 10 ->
   35 um. ~3-6 mW dissipation now gradients across V/I/N
   unequally (N hottest) — channel offset/gain tempco mismatch
   risk, thermal sim owed. In A, BG (also heat-sensitive) was
   already 10 um from LDO; B_ISO improves that to 35 um while
   exposing N channel. Mirror LDO so pass device/out pin faces
   west (AFE) and vref/divider east (BG) if pin map allows —
   pin map not exported, owed.
4. Pads: LDO supply/Cout pads move from SE corner to south-middle,
   under/near PGA input pad field. Pad map not yet frozen; check
   south pad assignment + external cap pin escape before adopting.
5. BG at east edge: trim/control from digital north unchanged;
   BG east edge near core boundary — guard ring / substrate tap
   space east of BG is core slack 64.6 um (B) / 14.6 um (ISO),
   keep tap ring inside BG bbox assumption to verify at assembly.

## Recommendation
Adopt **B135_ISO** as the floorplan direction IF owner confirms
LDO out feeds AFE (or will after rail freeze): channels west,
middle stack LDO south / CLK west-aligned shielded / BIAS west +
POR east, BG right, 35 um guard channels, 20 um shielded VREF
channel. Envelope 2.070 mm2 (+3.5% vs 134) buys isolation with
slack that was otherwise unused; literal B135 keeps 1.999 mm2 if
area is judged tighter than coupling. If LDO does not feed AFE,
keep A134 (quiet BG centre, CLK far-east, LDO heat in corner).
Either way next decisive test is unchanged: north SRAM+logic fit,
then assembly routing/pin map/thermal/EM-IR.

## Retained / owed
Power-rail freeze (LDO load identity), pad map south-middle check,
thermal gradient sim LDO->N channel/BG, VREF crossing coupling,
CLK substrate coupling + guard drawing, assembly routing GDS +
pin map + DRC/LVS/PEX, density fill, EM/IR on narrower trunks,
post-layout MC/noise. AFE not closed, 0 fully qualified,
production HOLD. Staged local only (121-135 unpushed).

## Files
floorplan135.py (reruns standalone, asserts 0 overlaps),
floorplan135.json, analog135_biso_nofill.png,
analog135_a134_nofill.png, probe135.py.
