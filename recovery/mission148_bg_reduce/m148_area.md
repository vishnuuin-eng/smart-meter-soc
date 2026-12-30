# Mission148 slice A — BG x2 area breakdown (713,763 um2)
2026-12-30. Analysis only, no redraw/push. [M]=measured from GDS/report/json,
[E]=estimate/arithmetic. Base = `mission140_bg_shield/` (=136 bbox, delta 0,
Cout/shield absorbed in gaps) over `mission136_bg_shrink/`,
`mission121_bg_5lm/`, `mission120_bg_integrate/REPORT_LAYOUT120.md`,
block reports `mission119_bg_blocks/{aux,dac,notchbuf}/REPORT_*119.md`,
core `mission115_bg_layout/REPORT.md`+`info115.json`. All paths under
`~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/`.

## 1. Top-level accounting [M]
Bbox 881.14 x 810.04 um = 713,763 um2, AR 1.088, fill 88.6%
(`mission136_bg_shrink/info136_bg.json`, `mission140_bg_shield/REPORT.md`).
Block cells are byte-identical instances from 115/119/121; only PTAT is
rotated 90deg in 136/140. Placement (x,y,w,h um) in info136/info140 json.

| block | cell | dims um [M] | area ea | xN | total | % bbox | dup/shared |
|---|---|---|---|---|---|---|---|
| CORE | BG115_CORE | 409.8x238.6 | 97,778 | x2 | 195,557 | 27.4% | duplicated A/B mirror |
| CONST DAC | BG119_DAC_CONST | 241.13x309.3 | 74,582 | x2 | 149,163 | 20.9% | duplicated |
| NOTCH+buffer | BG119_NOTCHBUF | 386.48x296.72 | 114,676 | x1 | 114,676 | 16.1% | **shared** |
| AUX | BG119_AUX | 266.0x202.4 | 53,838 | x2 | 107,677 | 15.1% | duplicated |
| PTAT DAC | BG119_DAC_PTAT | 221.74x146.68 (placed 146.68x221.74 rot90) | 32,525 | x2 | 65,050 | 9.1% | duplicated |
| **block sum** | | | | | **632,125** | **88.6%** | |
| integration overhead | channels/gaps/margins/guards/power/escapes/voids | | | | **81,638** | **11.4%** | shared frame |
| **bbox** | 881.14x810.04 | | | | **713,763** | 100% | |

Per duplicated side (CORE+AUX+CONST+PTAT) = 258,723 um2 block area [M sum];
two sides 517,446 (72.5% bbox) + shared NOTCH 114,676 + overhead 81,638.
History [M]: 120/121 integrated 1025.9x813.0=834,046 (fill 75.8%) ->
134 1004.9x796.5=800,392 -> 136/140 881.1x810.0=713,763. Block sum never
changed (632,125); all gains were integration/repack (PTAT rot90 in 136).

### Row/void decomposition of the 81,638 overhead [M arithmetic on placement]
Shelf: bottom CONST|NOTCH|CONST, core row, top AUX+PTAT(rot) per side.
Width bottleneck = bottom row (5+241.13+4+386.48+4+241.13+~5 margins);
height = 7.6 bot margin +309.3 +8.6 ch1 +238.6 core +14.1 ch2 +221.74 top
(PTAT-rot height) +~10.3 top margin = 810.0.

| strip | height | strip bbox | blocks in strip | void/channel |
|---|---|---|---|---|
| bottom row | 309.3 | 272,537 | 263,839 | 8,697 (gaps 4x2, margins, 12.6 slack over NOTCH h296.72) |
| ch1 routing/power | 8.6 | 7,578 | 0 | 7,578 |
| core row | 238.6 | 210,240 | 195,557 | 14,683 (centre gap 35.1 wide, side margins ~14/12.4) |
| ch2 routing/power | 14.1 | 12,424 | 0 | 12,424 |
| top row | 221.74 | 195,384 | 172,726 | 22,658 (19.34 slack over AUX h202.4 x2 sides, centre gap 39.4, margins) |
| top+bottom margins | ~17.7 | 15,596 | 0 | 15,596 (power ring/guard/escapes) |
| total | 810.04 | 713,763 | 632,125 | 81,638 |

So true routing channels+margins = ~35.6k; in-row voids/slack = ~46.0k,
largest single void = above-AUX slack + centre gaps in top/core rows.
140 additions inside existing voids [M]: Cout 2.03pF plate 12x84.67=1,016
in top-centre gap, VSS shields/bch reroute in corridors — bbox delta 0.
Guard: perimeter p+ ring + centre ptap strips + per-block guard frames
(120 report); power M4 trunks w1.8 (136) in ch1/ch2/margins, M5 verticals.
94 top ports [M]: per-side duplicated ibp/ibn/icp1/icn2/st/stb (6x2),
const trim s/sb 8+8 per side (32), PTAT trim t/tb 6+6 per side (24);
shared ph1-3, sch/schb, notch clocks (cks/cksh/bch/ckq families, 16),
vout/vbuf/vnotch, vdd/vss. **Trim register + clockgen are NOT drawn**
(136/140 retained limits) — sharing trim saves 0 drawn um2, only ports/
escapes (28 of 56 trim ports) and external register bits.

## 2. Inside each block [M dims; band areas = width x band height, E split]

### CORE x2 — 97,778 ea (largest duplicated item)
Bands (info115.json): PASSIVE h63 (PNP ring 57x47.5, R1 30.2x27,
R2 array 114x54, NMIR/DEM/NCASC nested beside), SIN h23.8, SFD h18.8,
SNC h29.8, SPLOAD h20.8, PCASC h37.8 (15-net channel, tallest), PMIR h31.8;
26-track spine w26.0 (6.3% of width) + guard/margins. COMP cov 31.6%,
POLY 21.5% — densest block; remaining empties SIN sides/SPLOAD/PCASC
(115 report). No MIM caps. 136 lever: spine/band redraw core h-12..24
=> bbox 11-21k [E], deferred (matching/thermal/PEX risk).

### CONST DAC x2 — 74,582 ea (8b const-current servo DAC + Rref)
Bands bottom->top (119 DAC report): RREF_RBIAS_DUM h104.8 (34% of cell;
Rref ppolyf_u L4514 W1, 2colx40, field h96.6, field area 14,031/side
per 136 report; Rbias 3k L720, Rz 3k L33), AMP_REF 21.4, STAND_BIAS 22.7,
XCGP 30.8 (XCgp 8pF plate 160x25=4,000 + XCmil 50fF 12.5x2=25),
OUT_SEG_A 23.7, SEG_B_COMP 24.7, SEG_CASC 29.0, ATT_SW 42.2.
Width set by ATT_SW/RREF rows ~203 + 29-track spine pitch0.92 (~26.7)
+ guard. Segment array k0-k7 = 1,1,1,1,2,4,8,16 fingers unit 12/4,
CC order asserted; att/dump ABBA. Caps are only 4,025 plate (5.4% cell);
area is resistor field + segment/cascode/switch bands + bus channels.

### PTAT DAC x2 — 32,525 ea (6b, cap-free)
Bands: SEG_A 23.8, SEG_B 23.8, CASC_SW 42.1, ATT 25.3, STAND_OUT 21.5;
22-track spine. Seg unit 16.4/20 counts 1,1,1,1,2,4. No caps (M5 cov 0%
in-cell) — which is why 136 could rotate it and run M5 escapes over it.

### AUX x2 — 53,838 ea (startup + servo chop + seed/clamp + caps)
Cap-dominated: plate total 25,625 ea = 47.6% of cell [M plates]:
Cnt1+Cnt2 20pF ea 100x100 (20,000), Cvref 7pF 50x70 (3,500),
Cpg 3pF 50x30 (1,500), Cnb 1pF 100x5 (500), Cst 0.25pF 25x5 (125).
Zones (119 AUX report): cap zone y99-202 (~103 tall, width cap-driven
258.6 content), small-cap strip, RC channel 11 buses, resistor band
h27.6 (Rseedpg 3k L1000, Rseed2 L345, RseedC L375, RseedA/B L125),
startup MOS row, AB channel 22 buses, chop row (chb/chi TG arrays).
MOS/resistors are small; bbox is set by the Cnt pair + right cap column.

### NOTCH+buffer x1 shared — 114,676 (SC notch A/B banks + chopped buffer)
Cap plate total 55,002 = 48.0% of cell [M plates]: Cs 5pF x6 50x50
(15,000, A/B checkerboard), Chold+Chold2 20pF ea 100x100 (20,000),
Cq1+Cq2 10pF ea 50x100 (10,000), Cdec 20pF as 6 units 100x16.67
(10,002, laid OVER MOS rows — plate overlaps device footprint, not
additive). Plus 140 Cout 2.03pF (1,016) outside cell in top gap.
X-zones: left cap col 108 | channel 10 | MOS bands 114 (input pair
240/4 x2 ABBA, fold/cascode/mirror, chop TG) | M4 trunk 27 (29 tracks)
| channel 9 | right col 108 (Chold2/Cq/resistor bank Rpb/Rnb2 2.55M ea).
Already shared: one buffer/notch serves vrefA+vrefB; Cs/Chold/Cq retain
A/B sub-banks inside the shared cell.

### Capacitor plate total (all BG) [M]
AUX 25,625x2 + CONST 4,025x2 + NOTCH 55,002 + Cout 1,016 = 115,318 um2
plate = 16.2% of bbox (Cdec 10,002 overlaps MOS, so footprint share is
lower). MIM density 2fF/um2: total drawn MIM ~230pF, of which NOTCH
110pF, AUX 51.25pF/side. Cap value cuts do NOT convert 1:1 to bbox:
136 measured plate vs bbox deltas (Cnt halve: plate-20k, bbox~0;
NOTCH halve: plate-27.5k, bbox 20-40k [E]) because row bottlenecks move.

## 3. Options [E unless M; electrical verdicts from 136 options table]

### (a) x1 — drop one CORE/AUX/CONST/PTAT, keep shared NOTCH
Block sum 632,125-258,723=373,402. Shelf bbox: width set by bottom
CONST+NOTCH = ~644, height unchanged 810 => **~644x810 = 521,640,
saving 192,123 (-26.9%)** [E arithmetic].
CORRECTION: 136 report states "~279k [E] bbox ~644x810" — inconsistent:
713,763-521,640=192,123, not 279k (279k would need ~535x810). Use 192k.
Further NOTCH single-bank shrink (one Cs bank, maybe Chold/Cq single)
could plausibly take width to ~590-610 => 478-494k, saving ~220-236k
[E, speculative, no drawn cell]. Electrical: REJECT per 136 — BG noise
power x2, SNDR20 85.76 -> ~84.9-85.0dB vs 85 gate, no PVT/MC margin;
Idd ~128uA. x2 was chosen for exactly this gate (103/105/109/112).

### (b) x2 sharing AUX + CONST + PTAT DACs (+NOTCH/buffer already shared, trim undrawn)
Block sum 632,125-160,946 (53,838+74,582+32,525) = 471,178 [M sum].
But bbox does NOT follow block sum: two COREs side-by-side set width
819.6+gaps/margins ~834, shelf height still ~810 (bottom CONST+NOTCH
309 + core 238.6 + top AUX/PTAT 221.7 + channels/margins)
=> **~834x810 = 675,540, saving only ~38,223 (-5.4%)** [E].
Aggressive non-shelf repack (shared blocks into centre/top voids, cores
stacked or offset, mirror symmetry abandoned): ~700x900=630,000 to
750x850=637,500, saving 76-84k [E, no search/drawing proof; 136 search
found column stacks >=1.047mm2 model under symmetry/escape rules, so
this needs escape-rule redesign]. Sub-cases [E, 136]: share CONST+PTAT
only ~37k bbox (block -107,108); share AUX only ~20k; share NOTCH 0
(already done); share trim 0 drawn. Electrical: REJECT per 136 — one
servo vr + one PTAT trim for two cores loses independent 8b+6b trim,
core mismatch/TC uncorrected, 128/128 trim MC invalid; shared AUX =
startup race + chop/nt cross-coupling. Biggest paper saving, worst
requal; do not price it as 161k.

### (c) x2 smaller, same architecture (layout + cap-value levers)
From 136 table, non-additive (bottlenecks: bottom-row width, top-row
PTAT height, core-row height): NOTCH caps halve bbox 20-40k [E] (kT/C
x2, notch ratio/droop — sim owed, biggest lever); CORE spine/band
redraw 11-21k [E]; CONST/ATT_SW band redraw ~10k [E]; Rref->3k ~11k [E]
(TC/matching requal, reject/defer); further squeeze ~3k [E]; Cnt/Cgp
halve ~0 bbox [E]. Realistic combined, overlaps removed:
**saving 35-60k => bbox ~654,000-679,000 (-4.9..-8.4%), ~840x790 class**
[E]. Every item needs DRC/LVS/PEX and most need noise/trim MC rerun;
none is free. Layout-only subset (core+const+squeeze, no value change):
~15-30k [E].

### (d) Wide-short repack (aspect change, e.g. 1050x680)
144 target: BG 1050x680=714,000 — **same BG area as today** [M arith.];
gain is envelope: analog strip height 810->714 frees +0.106mm2 digital
free area (density 0.560->0.534 alone) [144 report]. Existing blocks
cannot shelf-repack to 680 tall: row stack is 309.3+238.6+221.7+channels
=810, and 136 search (541 shelf layouts + column stacks) proved no
symmetry/escape-compliant repack of unrotated blocks beats 134, column
stacks >=1.047mm2. Wide-short therefore = block redraw class (CONST
309 tall and PTAT-rot 221.7 tall are the height setters; CONST 2-col/
Rref 4-col variants were measured area-worse in 119). Estimate redrawn
wide-short at same devices: **1050x680 to 1050x720 = 714,000-756,000
(0 to +6% vs today)** [E]; combined with (c) levers 1050x630-660 =
661,500-693,000 [E]. Value is DRT/envelope, not BG um2; cost is matching/
PEX/MC requal of redrawn blocks. Risk/effort high per 144.

## 4. Bottom line
- Duplication is 72.5% of bbox; shared NOTCH 16.1%; integration 11.4%.
- Only x1 gives a step change (~192k, corrected) and it fails the noise
  gate that justified x2. Sharing AUX/DAC looks like 161k on block sum
  but is ~38k on bbox (core-row bottleneck) and breaks trim/startup.
- Honest near-term area: (c) 35-60k with sim/MC requal, or wide-short
  for envelope/DRT at ~0 BG-area gain. No option reaches x1-class
  saving while keeping x2 noise + independent trim.
