# Mission174 child A — corridor audit quantification

[M] measured from Mission173 files, [E] estimate (pitch/assumptions stated),
[U] unmeasured/owed. No PnR run. Machine twin: `audit174.json` (script `audit174.py`).
Inputs [M]: GRT DEF `mission173_placement_reroute/candidate/runs/RUN173B/40-openroad-globalrouting/chip_pads.def`,
guide `after_grt.guide` beside it, `candidate/config173c.yaml`,
DRC `46-openroad-detailedrouting/drt-run-0/chip_pads.drc` (= **356**, best iter9)
and `drt-run-1/chip_pads.drc` (= **636**, second-pass plateau in Mission173 REPORT).
Geometry [M]: die 3300, core [380,380]-[2920,2920], analog envelope
[380,380]-[2726.1,1190], BG x1810-2726.1.

## Plain verdict

**Two binding constraints. For NEW reserved traffic: the south fence
corridor height. For EXISTING Mission173 DRC: BG east/north-east tile-gap
escape** — 251/356 best-356
violations sit at x>=2400,y>=800 and 318 inside the BG
rect, mostly Metal4 shorts against tile obstructions
(305 with obstruction source). East channel and
north crossing have ample raw tracks but are **occupied**: east channel
holds 1879 logic
cells by origin and the north channel y1190-1230 holds
1243 — reserving
R2/R3/R5/R7/R8 there requires placement blockage/relief, not just routing
reservation. The 48 BG south-fence lines eastbound need
26.88 um on M3 alone
(or M3 32 + M5 16 = 17.9 + 14.4 um stacked by layer); the 16 um stub-fence
band (y364-380) offers only
40.79
M3+M5 tracks net of the PDN AVSS strap — short of 48, and shorter still
with the 4 south-pad clocks detoured east (52). Widening the corridor to
32 um (fence + 16 um analog south strip, or over pad tops pending LEF
check [U]) fits with shield margin. East channel (194 um wide) and north
crossing have ample raw tracks; their problem is allocation/shielding,
existing cell occupancy, and sharing with existing digital traffic
(156 guide nets cross y800 in
the east channel, 594 cross
y1190 over the analog x-range, mostly north-strip void-cell escape). Inside the analog envelope,
M2/M3 are band-blocked and M4/M5 tile-blocked, so existing digital
traffic + void cells are forced into tile gaps — that is where the DRC
violations sit. Reserve ALL traffic in fence/east/north corridors and
keep the analog interior closed (R10).

## 1. South pads [M]

DEF PINS/components, PAD_SOUTH order from config173c. Digital signal pads
that must cross the analog bbox northward or detour around it:
**4** — pad_rtc_clk @x=1939.5, pad_clk @x=2083.5, pad_mclk @x=2227.5, pad_rst_n @x=2371.5.
All four sit under BG x-range (1810-2726), so a straight north route
crosses BG interior where M2/M3 are blocked and M4/M5 are tile-blocked.
Sense (6) and AVDD/AVSS pads are analog destinations, not crossings.
Note [M]: DEF south pad pitch is 144 um (pin x above); Mission171 pad
table (100 um pitch, e.g. v_sense_p 612, avdd 812) does **not** match
this DEF (v_sense_p pin x=713.5,
avdd pin x=1001.5) —
sense/PDN fanout dx must be recomputed from DEF pins, and there is no
ldo_vout/VREG25 pad in PAD_SOUTH. Guide bboxes for the 4 clock/reset
nets [M]: {'clk': [1386.0, 369.6, 2730.0, 1764.0], 'mclk': [2217.6, 369.6, 2545.2, 2469.6], 'rst_n': [2402.4, 369.6, 2797.2, 537.6], 'rtc_clk': [1780.8, 369.6, 1974.0, 1024.8]}.

| pad | kind | pin net | pin x (um) | under BG x | cross/detour |
|---|---|---|---:|---|---|
| u_pad_brk_s0 | break | None | None | False | False |
| u_pad_avss | analog_supply | AVSS | 569.5 | False | False |
| u_pad_v_sense_p | sense_analog | pad_v_sense_p | 713.5 | False | False |
| u_pad_v_sense_n | sense_analog | pad_v_sense_n | 857.5 | False | False |
| u_pad_avdd | analog_supply | AVDD | 1001.5 | False | False |
| u_pad_i_sense_p | sense_analog | pad_i_sense_p | 1145.5 | False | False |
| u_pad_i_sense_n | sense_analog | pad_i_sense_n | 1289.5 | False | False |
| u_pad_in_sense_p | sense_analog | pad_in_sense_p | 1433.5 | False | False |
| u_pad_in_sense_n | sense_analog | pad_in_sense_n | 1577.5 | False | False |
| u_pad_brk_s1 | break | None | None | False | False |
| u_pad_dvss_s | digital_supply | None | None | False | False |
| u_pad_rtc_clk | digital_signal | pad_rtc_clk | 1939.5 | True | True |
| u_pad_clk | digital_signal | pad_clk | 2083.5 | True | True |
| u_pad_mclk | digital_signal | pad_mclk | 2227.5 | True | True |
| u_pad_rst_n | digital_signal | pad_rst_n | 2371.5 | True | True |
| u_pad_dvdd_s | digital_supply | None | None | False | False |
| u_pad_vdd_s | digital_supply | None | None | False | False |
| u_pad_vss_s | digital_supply | None | None | False | False |

## 2. Existing Mission173 traffic [M]

GRT DEF signal NETS (37839 nets) contain **0 routed
lines** — traffic is in `after_grt.guide` (37839 nets,
426982 guide rects, gcell-sized so rect counts overstate
tracks; distinct-net counts are the demand proxy). PDN/special shapes are
routed in SPECIALNETS; special-net points inside analog envelope:
{'AVDD|Metal2': 6, 'AVDD|Metal3': 6, 'AVDD|Metal4': 6, 'AVDD|Metal5': 6, 'AVSS|Metal2': 6, 'AVSS|Metal3': 6, 'AVSS|Metal4': 6, 'AVSS|Metal5': 6, 'VDD|Metal1': 251, 'VDD|Metal2': 189, 'VDD|Metal3': 189, 'VDD|Metal4': 39, 'VDD|Metal5': 4, 'VSS|Metal1': 254, 'VSS|Metal2': 190, 'VSS|Metal3': 190, 'VSS|Metal4': 37, 'VSS|Metal5': 4}.

- Guide nets with rects inside analog envelope: **2569**
  distinct; by layer {'Metal1': 2489, 'Metal2': 2532, 'Metal3': 1767, 'Metal4': 828, 'Metal5': 250};
  rects {'Metal1': 7193, 'Metal2': 8552, 'Metal3': 6480, 'Metal4': 2909, 'Metal5': 453}.
- Inside BG rect: 173 distinct {'Metal1': 71, 'Metal2': 133, 'Metal3': 152, 'Metal4': 129, 'Metal5': 100}.
- Inside east channel: 2098 distinct {'Metal1': 2089, 'Metal2': 2090, 'Metal3': 1394, 'Metal4': 733, 'Metal5': 131}.
- Inside south fence band y364-380: 13 distinct {'Metal1': 4, 'Metal2': 13, 'Metal3': 13, 'Metal4': 12, 'Metal5': 4}.
- Cutline distinct guide nets crossing: y=1190 analog x380-2726:
  **594** {'Metal1': 398, 'Metal2': 482, 'Metal3': 316, 'Metal4': 348, 'Metal5': 49};
  y=800 analog: **42** {'Metal1': 0, 'Metal2': 2, 'Metal3': 3, 'Metal4': 40, 'Metal5': 2};
  y=380 analog: 12;
  y=800 east channel: **156**;
  y=1190 east channel: 227;
  y=1190 full x380-2920: 807;
  x=2726 y380-1190: **129** {'Metal1': 56, 'Metal2': 63, 'Metal3': 93, 'Metal4': 45, 'Metal5': 61};
  x=1810 y380-1190: **47** {'Metal1': 15, 'Metal2': 16, 'Metal3': 18, 'Metal4': 3, 'Metal5': 32}.
- Cells by origin inside analog envelope: {'total_by_origin': 3460, 'by_class': {'antenna_diode': 3, 'filler_tap_endcap': 1202, 'logic': 2225, 'tie': 30}, 'by_status': {'PLACED': 2258, 'FIXED': 1202}, 'logic_excl_pad_sram': 3460};
  inside BG rect: {'total_by_origin': 0, 'by_class': {}, 'by_status': {}, 'logic_excl_pad_sram': 0};
  east channel: {'total_by_origin': 3203, 'by_class': {'antenna_diode': 4, 'filler_tap_endcap': 1247, 'logic': 1879, 'tie': 73}, 'by_status': {'PLACED': 1956, 'FIXED': 1247}, 'logic_excl_pad_sram': 3203}.
  In FP-obstructed area: 0;
  in voids (envelope minus stepped FP obstructions): {'total_by_origin': 3460, 'by_class': {'antenna_diode': 3, 'filler_tap_endcap': 1202, 'logic': 2225, 'tie': 30}, 'by_status': {'PLACED': 2258, 'FIXED': 1202}, 'logic_excl_pad_sram': 3460}.
  Void logic x-bins: {'380-580': 197, '580-780': 232, '780-980': 231, '980-1180': 229, '1180-1380': 196, '1380-1580': 549, '1580-1780': 530, '1780-1980': 61};
  y-bands: {'1110_1190': 1595, '1000_1110': 562, '944_1000': 68}.
  FP obstruction union in envelope 1736794.64 of
  1900341.0 um2.

## 3. DRC violations [M]

Best 356 (drt-run-0, task-named file): by type {'Metal Spacing': 30, 'Short': 326}, by layer
{'Metal2': 34, 'Metal3': 44, 'Metal4': 242, 'Metal5': 36}, inside analog envelope (bbox centre)
**332/356**, inside BG
318, east channel 0,
south of y380 0, with obstruction source
305. x-bins (200 um): {'1000-1200': 8, '1200-1400': 1, '1400-1600': 1, '1600-1800': 2, '1800-2000': 51, '2000-2200': 15, '2200-2400': 9, '2400-2600': 155, '2600-2800': 104, '400-600': 2, '600-800': 5, '800-1000': 3}.
y-bands: {'1190-1230': 2, '380-800': 32, '800-1190': 300, '>1230': 22}. Inside-analog by layer: {'Metal2': 10, 'Metal3': 44, 'Metal4': 242, 'Metal5': 36}.
Second pass 636 (drt-run-1): by type {'Metal Spacing': 55, 'Short': 581}, by layer {'Metal2': 64, 'Metal3': 88, 'Metal4': 414, 'Metal5': 70},
inside analog **597/636**, BG
569, east channel 0,
obstruction-src 548. x-bins: {'1000-1200': 16, '1200-1400': 2, '1400-1600': 2, '1600-1800': 4, '1800-2000': 102, '2000-2200': 29, '2200-2400': 16, '2400-2600': 264, '2600-2800': 187, '400-600': 3, '600-800': 7, '800-1000': 4}.

## 4. Track capacity [M blockage, E pitch]

Pitches [E, task]: M2/M4 vertical 0.56, M3 horizontal 0.56, M5 horizontal
0.9 um. GRT derate [M config173c]: M2 0.85, M3 0.65. Free = segment minus
union of ROUTING_OBSTRUCTIONS rects strictly containing the cutline
(edge cuts shown just inside/outside). Full gap lists in JSON.

Routing obstructions [M]: {"Metal2": {"rects": 22, "by_class": {"analog_envelope": 9, "sram": 12, "efuse_reserve": 1}, "union_area_in_analog_envelope_um2": 1669666.16, "analog_envelope_area_um2": 1900341.0}, "Metal3": {"rects": 22, "by_class": {"analog_envelope": 9, "sram": 12, "efuse_reserve": 1}, "union_area_in_analog_envelope_um2": 1669666.16, "analog_envelope_area_um2": 1900341.0}, "Metal4": {"rects": 4001, "by_class": {"other": 157, "analog_envelope": 3842, "efuse_reserve": 2}, "union_area_in_analog_envelope_um2": 503183.4, "analog_envelope_area_um2": 1900341.0}, "Metal5": {"rects": 2705, "by_class": {"other": 55, "analog_envelope": 2650}, "union_area_in_analog_envelope_um2": 503093.0, "analog_envelope_area_um2": 1900341.0}}.
Metal2/Metal3 22 rects each = 9 analog stepped bands + 12 SRAM + 1 eFuse;
analog bands [[380.0, 380.0, 654.5, 721.1], [716.3, 380.0, 991.2, 721.1], [1053.0, 380.0, 1327.9, 721.1], [1401.1, 380.0, 1810.0, 721.1], [380.0, 721.1, 1810.0, 943.6], [380.0, 943.6, 1417.1, 1000.0], [1522.0, 943.6, 1810.0, 1000.0], [380.0, 1000.0, 1417.0, 1110.0], [1810.0, 380.0, 2726.1, 1190.0]]. Gaps between PGA channels
(x654.5-716.3, 991.2-1053, 1327.9-1401.1) and the north notch
(x1417-1810, y943.6-1190; y1110-1190 west) are **not** M2/M3-blocked —
those void channels carry the existing traffic. Metal4/Metal5 are tile
blockage over analog170 metal (union area in envelope above).

| cut | M2 free tr (derated) | M3 free tr (derated) | M4 free tr | M5 free tr | largest M4 gap um |
|---|---:|---:|---:|---:|---:|
| y1190_just_inside_1189p9_x380_2726 | 2553.57 (2170.54) | 2553.57 (1659.82) | 2492.86 | 2426.67 | 320.0 |
| y1190_just_north_1190p1_x380_2726 | 4189.46 (3561.04) | 4189.46 (2723.15) | 2492.86 | 2426.67 | 320.0 |
| y800_x380_2726 | 0.0 (0.0) | 0.0 (0.0) | 4189.46 | 2606.78 | 2346.1 |
| y380_just_south_379p9_x380_2726 | 4189.46 (3561.04) | 4189.46 (2723.15) | 3975.18 | 586.67 | 372.0 |
| y380_just_inside_380p1_x380_2726 | 351.43 (298.71) | 351.43 (228.43) | 1557.14 | 2257.78 | 116.0 |
| y800_eastch_x2726_2920 | 346.25 (294.31) | 346.25 (225.06) | 346.25 | 215.44 | 193.9 |
| y1190_eastch_x2726_2920 | 346.25 (294.31) | 346.25 (225.06) | 342.86 | 213.33 | 192.0 |
| x2726_just_inside_2725p9_y380_1190 | 0.0 (0.0) | 0.0 (0.0) | 1385.71 | 0.0 | 312.0 |
| x2726_just_east_2726p2_y380_1190 | 1446.43 (1229.46) | 1446.43 (940.18) | 1385.71 | 0.0 | 312.0 |
| x1810_y380_1190 | 1446.43 (1229.46) | 1446.43 (940.18) | 264.29 | 744.44 | 124.0 |
| x2200_fence16_y364_380 | 28.57 (24.29) | 28.57 (18.57) | 28.57 | 13.33 | 16.0 |
| x2200_fence36_y344_380 | 64.29 (54.64) | 64.29 (41.79) | 64.29 | 35.56 | 36.0 |
| x2600_fence16_y364_380 | 28.57 (24.29) | 28.57 (18.57) | 28.57 | 8.89 | 16.0 |

Band-sampled capacity [M/E] (offset cutlines every 20 um; exact lines can
fall between 4 um tile rows, e.g. y=800 M4/M5 blocked=0): over BG
x1810-2726, M2/M3 mean/min free tracks =
0.0/
0.0 at every
sampled height — BG interior is closed on M2/M3, full stop. M4 over BG
mean 1131.33
min 35.71 tracks
(fragmented tile gaps, not a bundle corridor). East channel sampled
M2/M4 mean 346.25/
345.37 tracks
(full width, no routing obstruction — occupancy is cells, not blockage).
Fence y364-380 sampled M3 mean
28.57,
M5 mean 10.81
min 0.0 tracks
(M5 south trunk tiles eat the fence). Full sampled table in JSON.

## 5. Required tracks [E] and required-vs-free

Interface split [M counts]: 91 = 48 south fence (32 BG s/sb trim + 16 BG
ctrl) east-then-north + 43 north fence (24 BG t/tb trim + 9 BG ctrl +
10 data) north. PDN [E, Mission171 sizes]: south AVDD M4 8 um
(14.29 M4 tracks) +
AVSS M5 5 um (5.56 M5 tracks);
east riser 12 um/rail; north 8 um/rail. Sense 6 (3 pairs + guards);
south-pad digital 4 (+2 shields = 3.36 um).
East channel demand: BG 48 split M2/M4 13.44 um/layer
+ PDN 24 um + clock slot + existing 156
guide nets crossing y800 there [M]. North crossing demand: 43 interface
(24.08 um one layer)
+ existing 594 guide nets [M],
sharing the 40 um north channel with PDN north pair (16 um horizontal).

| cut | required | free / existing | verdict |
|---|---|---|---|
| south fence eastbound, height 16um (y364-380) at x2200 | 48 | free_tracks_M3plusM5net_E=40.79 | BINDING: 48 (+4 clock detour =52) > M3+M5(net of PDN) capacity of 16um fence; needs corridor widening or M4 horizontal use |
| south fence eastbound, height 32um (y364-396, +16 analog south strip) | 52 | free_tracks_M3plusM5net_E=87.14 | fits with shield/spare margin if analog-side strip agreed |
| y1190 north crossing x380-2726, vertical M2+M4 free just north | 43 | free_tracks_M2=4189.46, free_tracks_M4=2492.86, existing_guide_nets_M=594 | track count ample north of envelope; constraint is north-channel PDN/stub layer sharing, not raw tracks |
| y800 inside analog x380-2726, vertical M2+M4 free | existing digital only (interface must NOT cross here) | free_tracks_M2=0.0, free_tracks_M4=4189.46, existing_guide_nets_M=42 | M2/M3 band-blocked over analog; existing traffic forced into M4/M5 tile gaps + voids = DRC source |
| east channel y800 x2726-2920, vertical M2+M4 free | 48 BG + 4 clock + PDN 24um + existing digital | free_tracks_M2=346.25, free_tracks_M4=346.25, existing_guide_nets_M=156 | width ample (194um); allocation/shielding discipline is the issue, not raw tracks |
| x1810 BG west edge y380-1190, horizontal M3+M5 free just at edge | existing digital only | free_tracks_M3=1446.43, free_tracks_M5=744.44, existing_guide_nets_M=47 | BG interior must stay closed to digital horizontal traffic; route around via fence/east/north |

**Binding cut (new traffic): south fence eastbound height** (16 um fence
short of 48-52 tracks on M3+M5 net of PDN; M4 horizontal use there is the
current unreserved path). **Binding cut (existing DRC): BG east/north-east
escape** through M4/M5 tile gaps (251/356
at x>=2400,y>=800). East channel/north crossing are occupancy+allocation
problems, not raw-track problems.

## 6. Reserve proposal [E] — concrete corridors (die um)

| reserve | rect die um [x1,y1,x2,y2] | layers | justification [E] |
|---|---|---|---|
| R1 BG fence east run (widened corridor) | [2050, 364, 2790, 397] | Metal3 (32 nets, y364-382) + Metal5 (16 nets, y382-397); AVSS shield Metal4 y380-388 under M5 subset | 48 nets = 17.9um on M3 + 14.4um on M5; 33um corridor incl. guards/spare. Needs analog-side keepout strip y380-397 over BG south edge (static trim only, no clocks, coupling PEX owed) OR south expansion over pad tops y344-364 pending pad-LEF top-metal check [U]. 16um fence alone is short (see comparison). |
| R2 East riser BG bundle | [2786, 364, 2846, 1230] | Metal2+Metal4 vertical (24+24 nets = 13.4um/layer) + guard tracks both sides | 60um wide: bundle + via farms + shield separation from PDN pair (west) and clock slot (east); spare absorbs jogs. Static trim/ctrl only beside BG. Requires placement blockage: east channel currently holds 1879 logic cells by origin [M]. |
| R3 PDN east riser pair | [2746, 364, 2774, 1230] | AVSS Metal4+Metal5 x2746-2758 (inboard shield, 20um from BG edge 2726), AVDD Metal4+Metal5 x2762-2774 | 12um/rail per Mission171 sizing; DC only beside BG. |
| R4 PDN south pair | [440, 364, 2790, 372] | AVDD Metal4 8um y364-372; AVSS Metal5 5um y364-369 (stacked, offset) | Mission171 south stack; sense/clock crossings vertical on Metal2/Metal4 jogs clear of AVDD band; taps at avdd/avss pads + east stubs. |
| R5 South-pad clock escape (fence + east slot) | [1880, 374, 2878, 380] | Metal4 eastbound y374-380 (clk/mclk/rtc_clk/rst_n + AVSS guards, clk/mclk guard-separated), then east riser slot x2854-2878 y364-1230 Metal2/Metal4 | 4 nets + 2 shields = 3.4um; 6um fence band + 24um riser slot gives shield/spacing. Avoids clock routes over BG interior (M2/M3 blocked, M4/M5 tile gaps) - the current DRC/coupling path. |
| R6 Sense fanout | [440, 344, 1620, 384] | Metal2 vertical crossings + Metal3/Metal5 pair fanout, AVSS guard both sides of each pair | 6 nets/3 pairs; pair+2 guards = 2.2um on M3 per pair, width is for fanout dx (label-to-pad, up to ~400um with DEF pad pitch - see report) and pair spacing, not track count. Cross PDN south pair on Metal2 under AVSS shield. |
| R7 Interface north escape | [1100, 1190, 2726, 1230] | Metal2/Metal4 vertical crossings (43 nets = 24.1um one layer, split); COMP/CLK/POR sub-band x1100-1900, BG t-trim sub-band x2050-2726 | North channel 40um tall (SRAM south row y1230); crossings share channel with R8 PDN north pair on M4/M5 horizontal - cross PDN on Metal2, via north of strap. No digital cells in channel (currently 1243 logic cells by origin y1190-1230 [M] - placement relief required). |
| R8 PDN north pair | [380, 1196, 2790, 1216] | AVSS Metal5 8um y1196-1204; AVDD Metal4 8um y1208-1216 | 8um/rail Mission171; 20um of 40um channel incl. spacing, leaving stub/crossing room; closes south+east+north ring. |
| R9 Digital spare east channel | [2886, 380, 2916, 1190] | Metal2-Metal5 | Preserves existing south-east digital escape so R2/R3/R5 reservation does not seal it (Mission172 notch-seal lesson); 30um + R2 spare. |
| R10 Analog interior closure (keep) | [380, 380, 2726, 1190] | Keep Metal2/Metal3 band blockage + Metal4/Metal5 tile blockage; no new digital cells in voids adjacent to BG/PGA inputs | Existing void cells/traffic are the DRC source; corridor reservation only works if interior stays closed except R1 strip. |

Conditions/owed [U]: analog-side agreement for R1 strip y380-397 over BG
south edge (or pad-LEF top-metal check for south expansion); coupling
PEX for trim bundle over BG south edge and clock slot beside BG;
sense p/n assignment; VREG25 pad absence; interface level/isolation;
existing void-cell disposition (relocate vs slow-logic-only with
reserved escape) and east/north-channel cell relocation under R2/R3/R5/
R7/R8 placement blockage — corridor reserve alone does not fix void-cell
escape if cells stay, and density cost of clearing east+north channels
must be re-measured in PnR (not run here). No BG change, no push (per task).
