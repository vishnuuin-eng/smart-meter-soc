# Mission171 child A — digital157 DEF audit

Date: 2027-01-01. Read-only audit of
`mission157_sram_hold/drt157x/chip_pads_routed.def` (51 MB, DESIGN chip_pads,
UNITS 2000/µm, DIEAREA 6600000² = 3300×3300 µm). Parser:
`audit_digital157.py` (streaming, this dir); full data `digital_audit.json`.
[M] measured from DEF, [E] estimate. Production HOLD, no BG change, no push.
DEF not modified.

## Plain verdict

**Digital DEF is a complete routed core + pad ring, but it is NOT a clean
overlay for the analog assembly.** Placement/M2/M3 respect the south analog
strip, and the VDD/VSS PDN stays out of it — but **810 signal nets route
764,410 µm of Metal4/Metal5 straight over the hard analog blockage**
(M4 356,232 µm + M5 408,178 µm + M3 213 µm) [M], and 4,562 digital cells
sit in the soft-partial notches at the strip's north edge [M]. A naive
GDS merge shorts/collides with analog M4/M5 (MIM caps, trunks). Clearing
that routing invalidates Mission157 DRT0/antenna0/RCX-STA and must be
re-closed (ss hold only +32 ps). Separately, **no analog control interface
exists in digital**: ADC timing/bits and sense inputs are external pads,
PGA gain / BG trim / POR / bias_valid / VREF / LDO control nets are absent.
AVDD/AVSS reach only a pad stub at y≤450 µm. DEF routed+PDN metal alone is
1.5–8.3% die coverage per layer [M/E] — die density closure needs heavy
fill outside analog (cell-internal metal not in DEF, see §6).

Validation: parsed NETS wirelength 5,505,450 µm vs Mission157 reported
5,505,469 µm; via points 343,003 vs reported 343,031 vias [M].

## 1. Components (61,392) [M]

| class | count | notes |
|---|---:|---|
| stdcell logic | 33,303 | dfxtp_2 6,162 largest master; 87 masters total |
| tap_2 | 18,271 | PHY_EDGE/distributed taps, FIXED |
| buff (all drives) | 3,639 | incl. fanout/load_slew |
| antenna diode_2 | 3,945 | all ANTENNA_* instances |
| clkbuff | 826 | clkbuff_12 600 / _8 134 / _4 92 |
| tieh/tiel | 626 | |
| dlybuff_2 | 174 | incl. Mission157 +105 SRAM-hold buffers |
| SRAM macro | 12 | sram1024x8m8wm1, below |
| IO pad | 89 | §1.2 |
| IO fill | 504 | fill10 313 / fill1 117 / fill5 74; S208 W154 N81 E61 |
| IO corner | 3 | NE/NW/SE — **no SW corner cell** [M], verify ring continuity at SW |

PLACED 42,168 / FIXED 19,224. Rows: 804 row fragments, x 380.24–2919.84,
y 380.24–2912.56 µm (core inset 380, east soft strip to 2920). No endcap/
decap/filler stdcells in DEF (tap+diode only) — COMP/POLY/M1 density from
cells is therefore only what logic/tap/diode cells themselves contain.

### 1.1 SRAM macros (12) [M]

Origins below; M2/M3 routing blockage over each macro is
301.3 × 512.81 µm starting +3 µm in y (e.g. 380,1233–681.3,1745.81), so
macro ≈301.3×515.8 µm [E from blockage]. imem 8×1 KB (x 380–1621.2),
dmem 4×1 KB (x 1633.2–2247.8), two rows y 1230 / 1785.81, 12 µm column
gaps, ~40 µm row gap. No SRAM east of x 2247.8 or north of y 2301.6.

| instance | origin µm |
|---|---|
| u_core.u_soc.u_dmem.g_lane\[0\].u_lane | [1633.2, 1230.0] N |
| u_core.u_soc.u_dmem.g_lane\[1\].u_lane | [1946.5, 1230.0] N |
| u_core.u_soc.u_dmem.g_lane\[2\].u_lane | [1633.2, 1785.81] N |
| u_core.u_soc.u_dmem.g_lane\[3\].u_lane | [1946.5, 1785.81] N |
| u_core.u_soc.u_imem.g_lane\[0\].u_b0 | [380.0, 1230.0] N |
| u_core.u_soc.u_imem.g_lane\[0\].u_b1 | [380.0, 1785.81] N |
| u_core.u_soc.u_imem.g_lane\[1\].u_b0 | [693.3, 1230.0] N |
| u_core.u_soc.u_imem.g_lane\[1\].u_b1 | [693.3, 1785.81] N |
| u_core.u_soc.u_imem.g_lane\[2\].u_b0 | [1006.6, 1230.0] N |
| u_core.u_soc.u_imem.g_lane\[2\].u_b1 | [1006.6, 1785.81] N |
| u_core.u_soc.u_imem.g_lane\[3\].u_b0 | [1319.9, 1230.0] N |
| u_core.u_soc.u_imem.g_lane\[3\].u_b1 | [1319.9, 1785.81] N |

### 1.2 IO pads (89) [M]

By master: bi_t 52, in_c 6, in_s 5, asig_3p3 6 (sense), vdd 5, vss 5,
dvdd 4, dvss 4, brk5 2. By side: S18 N25 W18 E28. Power feeds: VDD/VSS/
DVDD/DVSS 4 pads each (one/side), AVDD 1 (S, x964), AVSS 1 (S, x532),
brk5 breaks S x458/x1684 (analog/digital ring segmentation). Full table
(origin = cell corner, orient as in DEF):

| side | instance | master | origin µm |
|---|---|---|---|
| E | u_pad_dvdd_e | dvdd | [2924.0, 397.0] W |
| E | u_pad_lcd_seg16 | bi_t | [2924.0, 487.0] W |
| E | u_pad_lcd_seg17 | bi_t | [2924.0, 577.0] W |
| E | u_pad_lcd_seg18 | bi_t | [2924.0, 667.0] W |
| E | u_pad_lcd_seg19 | bi_t | [2924.0, 757.0] W |
| E | u_pad_lcd_seg20 | bi_t | [2924.0, 847.0] W |
| E | u_pad_lcd_seg21 | bi_t | [2924.0, 937.0] W |
| E | u_pad_lcd_seg22 | bi_t | [2924.0, 1027.0] W |
| E | u_pad_lcd_seg23 | bi_t | [2924.0, 1117.0] W |
| E | u_pad_lcd_seg24 | bi_t | [2924.0, 1207.0] W |
| E | u_pad_lcd_seg25 | bi_t | [2924.0, 1297.0] W |
| E | u_pad_lcd_seg26 | bi_t | [2924.0, 1387.0] W |
| E | u_pad_lcd_seg27 | bi_t | [2924.0, 1477.0] W |
| E | u_pad_lcd_seg28 | bi_t | [2924.0, 1567.0] W |
| E | u_pad_lcd_seg29 | bi_t | [2924.0, 1657.0] W |
| E | u_pad_lcd_seg30 | bi_t | [2924.0, 1747.0] W |
| E | u_pad_lcd_seg31 | bi_t | [2924.0, 1837.0] W |
| E | u_pad_adc_phi1 | bi_t | [2924.0, 1927.0] W |
| E | u_pad_adc_phi2 | bi_t | [2924.0, 2017.0] W |
| E | u_pad_adc_comp_clk1n | bi_t | [2924.0, 2107.0] W |
| E | u_pad_adc_comp_clk2 | bi_t | [2924.0, 2197.0] W |
| E | u_pad_adc_latch_en | bi_t | [2924.0, 2287.0] W |
| E | u_pad_v_bit | in_c | [2924.0, 2377.0] W |
| E | u_pad_i_bit | in_c | [2924.0, 2467.0] W |
| E | u_pad_in_bit | in_c | [2924.0, 2557.0] W |
| E | u_pad_dvss_e | dvss | [2924.0, 2647.0] W |
| E | u_pad_vdd_e | vdd | [2924.0, 2737.0] W |
| E | u_pad_vss_e | vss | [2924.0, 2827.0] W |
| N | u_pad_dvdd_n | dvdd | [412.0, 2924.0] FS |
| N | u_pad_lcd_seg0 | bi_t | [512.0, 2924.0] FS |
| N | u_pad_lcd_seg1 | bi_t | [612.0, 2924.0] FS |
| N | u_pad_lcd_seg2 | bi_t | [712.0, 2924.0] FS |
| N | u_pad_lcd_seg3 | bi_t | [812.0, 2924.0] FS |
| N | u_pad_lcd_seg4 | bi_t | [912.0, 2924.0] FS |
| N | u_pad_lcd_seg5 | bi_t | [1012.0, 2924.0] FS |
| N | u_pad_lcd_seg6 | bi_t | [1112.0, 2924.0] FS |
| N | u_pad_lcd_seg7 | bi_t | [1212.0, 2924.0] FS |
| N | u_pad_lcd_seg8 | bi_t | [1312.0, 2924.0] FS |
| N | u_pad_lcd_seg9 | bi_t | [1412.0, 2924.0] FS |
| N | u_pad_lcd_seg10 | bi_t | [1512.0, 2924.0] FS |
| N | u_pad_lcd_seg11 | bi_t | [1612.0, 2924.0] FS |
| N | u_pad_lcd_seg12 | bi_t | [1712.0, 2924.0] FS |
| N | u_pad_lcd_seg13 | bi_t | [1812.0, 2924.0] FS |
| N | u_pad_lcd_seg14 | bi_t | [1912.0, 2924.0] FS |
| N | u_pad_lcd_seg15 | bi_t | [2012.0, 2924.0] FS |
| N | u_pad_lcd_com0 | bi_t | [2112.0, 2924.0] FS |
| N | u_pad_lcd_com1 | bi_t | [2212.0, 2924.0] FS |
| N | u_pad_lcd_com2 | bi_t | [2312.0, 2924.0] FS |
| N | u_pad_lcd_com3 | bi_t | [2412.0, 2924.0] FS |
| N | u_pad_lcd_pol | bi_t | [2512.0, 2924.0] FS |
| N | u_pad_dvss_n | dvss | [2612.0, 2924.0] FS |
| N | u_pad_vdd_n | vdd | [2712.0, 2924.0] FS |
| N | u_pad_vss_n | vss | [2812.0, 2924.0] FS |
| S | u_pad_brk_s0 | brk5 | [458.0, 26.0] N |
| S | u_pad_avss | vss | [532.0, 26.0] N |
| S | u_pad_v_sense_p | asig_3p3 | [676.0, 26.0] N |
| S | u_pad_v_sense_n | asig_3p3 | [820.0, 26.0] N |
| S | u_pad_avdd | vdd | [964.0, 26.0] N |
| S | u_pad_i_sense_p | asig_3p3 | [1108.0, 26.0] N |
| S | u_pad_i_sense_n | asig_3p3 | [1252.0, 26.0] N |
| S | u_pad_in_sense_p | asig_3p3 | [1396.0, 26.0] N |
| S | u_pad_in_sense_n | asig_3p3 | [1540.0, 26.0] N |
| S | u_pad_brk_s1 | brk5 | [1684.0, 26.0] N |
| S | u_pad_dvss_s | dvss | [1758.0, 26.0] N |
| S | u_pad_rtc_clk | in_s | [1902.0, 26.0] N |
| S | u_pad_clk | in_c | [2046.0, 26.0] N |
| S | u_pad_mclk | in_c | [2190.0, 26.0] N |
| S | u_pad_rst_n | in_s | [2334.0, 26.0] N |
| S | u_pad_dvdd_s | dvdd | [2478.0, 26.0] N |
| S | u_pad_vdd_s | vdd | [2622.0, 26.0] N |
| S | u_pad_vss_s | vss | [2766.0, 26.0] N |
| W | u_pad_dvdd_w | dvdd | [26.0, 448.0] FW |
| W | u_pad_uart_rxd | in_s | [26.0, 585.0] FW |
| W | u_pad_uart_txd | bi_t | [26.0, 722.0] FW |
| W | u_pad_spi_sck | bi_t | [26.0, 859.0] FW |
| W | u_pad_spi_mosi | bi_t | [26.0, 996.0] FW |
| W | u_pad_spi_miso | in_c | [26.0, 1133.0] FW |
| W | u_pad_spi_cs_n0 | bi_t | [26.0, 1270.0] FW |
| W | u_pad_spi_cs_n1 | bi_t | [26.0, 1407.0] FW |
| W | u_pad_spi_cs_n2 | bi_t | [26.0, 1544.0] FW |
| W | u_pad_spi_cs_n3 | bi_t | [26.0, 1681.0] FW |
| W | u_pad_dvss_w | dvss | [26.0, 1818.0] FW |
| W | u_pad_vdd_w | vdd | [26.0, 1955.0] FW |
| W | u_pad_vss_w | vss | [26.0, 2092.0] FW |
| W | u_pad_relay_zc | in_s | [26.0, 2229.0] FW |
| W | u_pad_relay_fb | in_s | [26.0, 2366.0] FW |
| W | u_pad_relay_coil_set | bi_t | [26.0, 2503.0] FW |
| W | u_pad_relay_coil_reset | bi_t | [26.0, 2640.0] FW |
| W | u_pad_cpu_fault | bi_t | [26.0, 2777.0] FW |

### 1.3 Blockages (70) [M]

- **South analog strip**: bbox (380,380)–(2726.1,1190) = 2346.1×810 µm
  [M], matching the analog envelope. Hard placement union inside bbox
  1,736,776 µm²; the rest is soft-partial 0.7 notches
  (380,1110)–(1417,1190), (1417,1000)–(1810,1190),
  (1417.1,943.6)–(1522,1000) (163,546 µm²). Hard rects are stepped
  (channel gaps at x 654.5–716.3, 991.2–1053, 1327.9–1401.1 in the
  y380–721.1 band are hard-blocked by duplicate rects). Routing blockage
  M2+M3 over the same hard rects; **no M1/M4/M5 routing blockage over
  analog** — hence §5 crossing. Component origins inside hard rects: 0;
  inside soft notches: 4,562 (buff 1,303, tap 1,202, diode 1,142,
  logic 764, tie 124, clkbuff 27) [M]. Merge must check these against
  actual analog geometry, not the bbox.
- **eFuse keepout** (north): placement+M2/M3 (1780,2530)–(2244.46,2895.82),
  169,927 µm², 0 components inside; but M4/M5 signal routing crosses it
  (7,304 + 6,975 µm) [M] — eFuse macro insertion later faces the same
  overlay problem.
- SRAM M2/M3 blockages: 12 macros ×2 layers (above).
- East soft placement strip (2900,380)–(2920,2920) (Mission155 PDN/M2
  fix); 1,241 component origins at x≥2900 inside core y [M].
- M4 routing blockages: north strip (380,2906)–(2920,2920) and east
  (2908,2690)–(2920,2920).
- **Mission156 ECO keepout**: single M2 rect (2390.9,1602)–(2391.7,1602.9),
  0.8×0.9 µm, router-only, no physical shape [M]. Fill/merge must keep
  this spot clear or the last DRT short can return as a fill short.
- Union areas: hard placement (analog+eFuse) 1,906,703 µm²; soft
  placement 214,346 µm²; M2 routing 3,693,692 µm²; M3 3,693,691 µm²;
  M4 38,152 µm² [M]. Full 70 rects in JSON.

## 2. Top pins (75) [M]

69 INOUT SIGNAL (pad_*), AVDD INOUT POWER, AVSS INOUT GROUND,
VDD INPUT POWER, VSS INPUT GROUND, 2 DVDD/DVSS_RING INPUT. All signal/
sense pins: single M5 port rect at pad centre (coords below). AVDD port
M5 75×11 µm at (1001.5,373.5), AVSS same at (569.5,373.5) — at core south
edge, not at the pad (pad centres x~1000/568, y~58) [M]. VDD/VSS pins have
5 ports: port0 = PDN stripe shapes (101/99 rects M4+M5, §3), 3 pad ports,
and an **empty port at (0,0)** — west VDD/VSS pad has no pin-port shape in
DEF (specialnet connection exists) [M]. VDD pad ports 60×60 µm M5;
VSS pad ports only 5×7/7×5 µm at pad inner edge — export asymmetry, pad
cell geometry itself is not in DEF. RING pins: 4 small M5 ports each at
ring feed points. 89 pads vs 75 pins: 18 power pads + 2 brk5 are not top
pins; AVDD/AVSS/VDD/VSS/RING×2 are the 6 non-pad_* pins.

| pin | dir/use | port placed µm + layers |
|---|---|---|
| AVDD | INOUT/POWER | [1001.5, 373.5] {'Metal5': 1} |
| AVSS | INOUT/GROUND | [569.5, 373.5] {'Metal5': 1} |
| IO_CORNER_NORTH_WEST_INST.DVDD_RING | INPUT/POWER | [363.5, 450.5] {'Metal5': 1}; [414.5, 2936.5] {'Metal5': 1}; [2936.5, 399.5] {'Metal5': 1}; [2480.5, 363.5] {'Metal5': 1} |
| IO_CORNER_NORTH_WEST_INST.DVSS_RING | INPUT/GROUND | [119.5, 1820.5] {'Metal5': 1}; [2614.5, 3180.5] {'Metal5': 1}; [3180.5, 2649.5] {'Metal5': 1}; [1760.5, 119.5] {'Metal5': 1} |
| VDD | INPUT/POWER | [2576.16, 2875.78] {'Metal5': 31, 'Metal4': 70}; [2749.5, 3242.0] {'Metal5': 1}; [3242.0, 2774.5] {'Metal5': 1}; [2659.5, 58.0] {'Metal5': 1}; [0.0, 0.0] EMPTY |
| VSS | INPUT/GROUND | [2576.16, 2879.08] {'Metal5': 30, 'Metal4': 69}; [2814.5, 2952.5] {'Metal5': 1}; [2952.5, 2829.5] {'Metal5': 1}; [2768.5, 347.5] {'Metal5': 1}; [0.0, 0.0] EMPTY |
| pad_adc_comp_clk1n | INOUT/SIGNAL | [3242.0, 2144.5] {'Metal5': 1} |
| pad_adc_comp_clk2 | INOUT/SIGNAL | [3242.0, 2234.5] {'Metal5': 1} |
| pad_adc_latch_en | INOUT/SIGNAL | [3242.0, 2324.5] {'Metal5': 1} |
| pad_adc_phi1 | INOUT/SIGNAL | [3242.0, 1964.5] {'Metal5': 1} |
| pad_adc_phi2 | INOUT/SIGNAL | [3242.0, 2054.5] {'Metal5': 1} |
| pad_clk | INOUT/SIGNAL | [2083.5, 58.0] {'Metal5': 1} |
| pad_cpu_fault | INOUT/SIGNAL | [58.0, 2814.5] {'Metal5': 1} |
| pad_i_bit | INOUT/SIGNAL | [3242.0, 2504.5] {'Metal5': 1} |
| pad_i_sense_n | INOUT/SIGNAL | [1289.5, 58.0] {'Metal5': 1} |
| pad_i_sense_p | INOUT/SIGNAL | [1145.5, 58.0] {'Metal5': 1} |
| pad_in_bit | INOUT/SIGNAL | [3242.0, 2594.5] {'Metal5': 1} |
| pad_in_sense_n | INOUT/SIGNAL | [1577.5, 58.0] {'Metal5': 1} |
| pad_in_sense_p | INOUT/SIGNAL | [1433.5, 58.0] {'Metal5': 1} |
| pad_lcd_com0 | INOUT/SIGNAL | [2149.5, 3242.0] {'Metal5': 1} |
| pad_lcd_com1 | INOUT/SIGNAL | [2249.5, 3242.0] {'Metal5': 1} |
| pad_lcd_com2 | INOUT/SIGNAL | [2349.5, 3242.0] {'Metal5': 1} |
| pad_lcd_com3 | INOUT/SIGNAL | [2449.5, 3242.0] {'Metal5': 1} |
| pad_lcd_pol | INOUT/SIGNAL | [2549.5, 3242.0] {'Metal5': 1} |
| pad_lcd_seg0 | INOUT/SIGNAL | [549.5, 3242.0] {'Metal5': 1} |
| pad_lcd_seg1 | INOUT/SIGNAL | [649.5, 3242.0] {'Metal5': 1} |
| pad_lcd_seg10 | INOUT/SIGNAL | [1549.5, 3242.0] {'Metal5': 1} |
| pad_lcd_seg11 | INOUT/SIGNAL | [1649.5, 3242.0] {'Metal5': 1} |
| pad_lcd_seg12 | INOUT/SIGNAL | [1749.5, 3242.0] {'Metal5': 1} |
| pad_lcd_seg13 | INOUT/SIGNAL | [1849.5, 3242.0] {'Metal5': 1} |
| pad_lcd_seg14 | INOUT/SIGNAL | [1949.5, 3242.0] {'Metal5': 1} |
| pad_lcd_seg15 | INOUT/SIGNAL | [2049.5, 3242.0] {'Metal5': 1} |
| pad_lcd_seg16 | INOUT/SIGNAL | [3242.0, 524.5] {'Metal5': 1} |
| pad_lcd_seg17 | INOUT/SIGNAL | [3242.0, 614.5] {'Metal5': 1} |
| pad_lcd_seg18 | INOUT/SIGNAL | [3242.0, 704.5] {'Metal5': 1} |
| pad_lcd_seg19 | INOUT/SIGNAL | [3242.0, 794.5] {'Metal5': 1} |
| pad_lcd_seg2 | INOUT/SIGNAL | [749.5, 3242.0] {'Metal5': 1} |
| pad_lcd_seg20 | INOUT/SIGNAL | [3242.0, 884.5] {'Metal5': 1} |
| pad_lcd_seg21 | INOUT/SIGNAL | [3242.0, 974.5] {'Metal5': 1} |
| pad_lcd_seg22 | INOUT/SIGNAL | [3242.0, 1064.5] {'Metal5': 1} |
| pad_lcd_seg23 | INOUT/SIGNAL | [3242.0, 1154.5] {'Metal5': 1} |
| pad_lcd_seg24 | INOUT/SIGNAL | [3242.0, 1244.5] {'Metal5': 1} |
| pad_lcd_seg25 | INOUT/SIGNAL | [3242.0, 1334.5] {'Metal5': 1} |
| pad_lcd_seg26 | INOUT/SIGNAL | [3242.0, 1424.5] {'Metal5': 1} |
| pad_lcd_seg27 | INOUT/SIGNAL | [3242.0, 1514.5] {'Metal5': 1} |
| pad_lcd_seg28 | INOUT/SIGNAL | [3242.0, 1604.5] {'Metal5': 1} |
| pad_lcd_seg29 | INOUT/SIGNAL | [3242.0, 1694.5] {'Metal5': 1} |
| pad_lcd_seg3 | INOUT/SIGNAL | [849.5, 3242.0] {'Metal5': 1} |
| pad_lcd_seg30 | INOUT/SIGNAL | [3242.0, 1784.5] {'Metal5': 1} |
| pad_lcd_seg31 | INOUT/SIGNAL | [3242.0, 1874.5] {'Metal5': 1} |
| pad_lcd_seg4 | INOUT/SIGNAL | [949.5, 3242.0] {'Metal5': 1} |
| pad_lcd_seg5 | INOUT/SIGNAL | [1049.5, 3242.0] {'Metal5': 1} |
| pad_lcd_seg6 | INOUT/SIGNAL | [1149.5, 3242.0] {'Metal5': 1} |
| pad_lcd_seg7 | INOUT/SIGNAL | [1249.5, 3242.0] {'Metal5': 1} |
| pad_lcd_seg8 | INOUT/SIGNAL | [1349.5, 3242.0] {'Metal5': 1} |
| pad_lcd_seg9 | INOUT/SIGNAL | [1449.5, 3242.0] {'Metal5': 1} |
| pad_mclk | INOUT/SIGNAL | [2227.5, 58.0] {'Metal5': 1} |
| pad_relay_coil_reset | INOUT/SIGNAL | [58.0, 2677.5] {'Metal5': 1} |
| pad_relay_coil_set | INOUT/SIGNAL | [58.0, 2540.5] {'Metal5': 1} |
| pad_relay_fb | INOUT/SIGNAL | [58.0, 2403.5] {'Metal5': 1} |
| pad_relay_zc | INOUT/SIGNAL | [58.0, 2266.5] {'Metal5': 1} |
| pad_rst_n | INOUT/SIGNAL | [2371.5, 58.0] {'Metal5': 1} |
| pad_rtc_clk | INOUT/SIGNAL | [1939.5, 58.0] {'Metal5': 1} |
| pad_spi_cs_n0 | INOUT/SIGNAL | [58.0, 1307.5] {'Metal5': 1} |
| pad_spi_cs_n1 | INOUT/SIGNAL | [58.0, 1444.5] {'Metal5': 1} |
| pad_spi_cs_n2 | INOUT/SIGNAL | [58.0, 1581.5] {'Metal5': 1} |
| pad_spi_cs_n3 | INOUT/SIGNAL | [58.0, 1718.5] {'Metal5': 1} |
| pad_spi_miso | INOUT/SIGNAL | [58.0, 1170.5] {'Metal5': 1} |
| pad_spi_mosi | INOUT/SIGNAL | [58.0, 1033.5] {'Metal5': 1} |
| pad_spi_sck | INOUT/SIGNAL | [58.0, 896.5] {'Metal5': 1} |
| pad_uart_rxd | INOUT/SIGNAL | [58.0, 622.5] {'Metal5': 1} |
| pad_uart_txd | INOUT/SIGNAL | [58.0, 759.5] {'Metal5': 1} |
| pad_v_bit | INOUT/SIGNAL | [3242.0, 2414.5] {'Metal5': 1} |
| pad_v_sense_n | INOUT/SIGNAL | [857.5, 58.0] {'Metal5': 1} |
| pad_v_sense_p | INOUT/SIGNAL | [713.5, 58.0] {'Metal5': 1} |

## 3. SPECIALNETS / PDN (80 nets) [M]

Only 4 nets have routed geometry: VDD, VSS, AVDD, AVSS. The other 76
(69 pad_* + 7 ring fragments) are connection-only — pad/ring geometry
lives inside IO cells, not DEF. Ring nets are fragmented
(IO_CORNER…DVDD/DVSS_RING 478 conns each, u_pad_avdd.DVDD/DVSS_RING 107
each, IO_FILL_IO_SOUTH_0_0.*_RING 10 each) and rely on IO abutment;
continuity (esp. SW corner, brk5 breaks) is unproven from DEF alone.

| net | conns | segs | via pts | gross area µm² by layer | bbox µm |
|---|---:|---:|---:|---|---|
| VDD | 102,752 | 667 | 15,756 | M1 194,670 / M2 4,380 / M3 4,380 / M4 73,212 / M5 83,389 | 368,368–2932,2932 |
| VSS | 102,764 | 661 | 15,497 | M1 193,603 / M2 5,160 / M3 5,160 / M4 73,987 / M5 80,798 | 368,368–2932,2932 |
| AVDD | 9 | 24 | 840 | M2–M5 4,920 each | 966.16,368–1035.94,450 |
| AVSS | 9 | 24 | 840 | M2–M5 4,920 each | 534.16,368–603.94,450 |

- VDD/VSS grid: M5 horizontal stripes width 1.6 µm, VDD/VSS pair pitch
  153.18 µm, pair offset 3.3 µm; M4 vertical stripes width 1.6 µm, pitch
  153.6 µm, offset 3.3 µm; ring at core edge (M4 x≈396.6/399.9 west,
  2878.8/2882.1 east; M5 y≈1162.8/1166.1 south — just inside analog top
  edge y1190 in the soft notch — and 2875.8/2879.1 north) [M]. Long-stripe
  centres in JSON. M1 followpin rails width 0.6 µm, 402 segs/net,
  324,449 µm (VDD) / 322,671 µm (VSS) [M]. M2/M3: no stripes, only pad
  feed fingers (width 9.5/10.25 µm, length 11–26 µm) + via stacks.
  SRAM straps: M4 width 0.8 µm ×24–27, M5 width 19 µm ×5 (VDD), one
  M4 width-1140 µm × 1.6 µm vertical strap (VSS, x≈1002) [M].
  Pad feeds: 4 VDD + 4 VSS pads, each fingered on M2–M5.
  **PDN does not enter hard analog** (specialnet length inside hard
  rects = AVDD/AVSS stubs only) [M] — obstruction-aware PDN confirmed.
- AVDD/AVSS: single-pad feed each. Stub = 6 fingers/layer on M2,M3,M4,M5,
  widths 9.5/10.25 µm, length 82 µm, y 368–450 (70 µm into analog strip),
  840 via points each, no M1 [M]. Connections: top pin + 6 sense-pad
  VDD/VSS pins + u_pad_avdd/avss VDD/VSS pins (ASIG ESD rail on analog
  supply). No distribution beyond y450 — analog trunk multi-feed/widening
  (Mission170 EM/IR flag) must be designed at integration; single AVDD/
  AVSS pad is the EM/IR bottleneck.
- **Duplicate representation warning**: VDD/VSS pin port0 rects
  (M4 49,352 / M5 65,781 µm² VDD; M4 49,524 / M5 51,384 µm² VSS, gross)
  overlap the SPECIALNETS PDN stripes. Do not sum both in density or GDS
  conversion; pick one, verify overlap/shorts in the merged GDS [M/E].

## 4. NETS routed geometry [M, widths E]

38,302 nets, 340,418 segments, 343,003 via points, 66,028 RECT
extensions, 0 diagonal segments. Signal widths assumed from DEF CTS_NDR +
RECT widths: M1 0.23 / M2–M4 0.28 / M5 0.44 µm [E]. M1 has no signal
segments (138,269 via points only — pin access inside cells).

| layer | NETS length µm | NETS gross µm² | PDN gross µm² | raster union µm² | die % | core % |
|---|---:|---:|---:|---:|---:|---:|
| Metal1 | 0 | 0 | 388,272 | 373,005 | 3.43 | 5.78 |
| Metal2 | 492,717 | 141,002 | 19,380 | 162,249 | 1.49 | 2.40 |
| Metal3 | 1,046,288 | 295,389 | 19,380 | 315,292 | 2.90 | 4.76 |
| Metal4 | 2,289,398 | 641,512 | 157,039 | 797,109 | 7.32 | 12.23 |
| Metal5 | 1,677,047 | 738,314 | 174,027 | 904,338 | 8.30 | 13.89 |

Raster union = 0.14 µm grid union of NETS+SPECIALNETS segment/RECT/via-
landing rects [E, ±grid quantisation]; gross = Σ length×width + RECT
areas (joint overlaps double-counted). Via mix: Via1 138,268, Via2
119,374+generated, Via3 59,369+generated, Via4 25,991 (full table JSON).

## 5. Analog interface: present vs missing [M]

Present in digital, but **all terminated at external east/south pads, none
routed to the analog strip**:
- ADC timing out: adc_phi1, adc_phi2, adc_comp_clk1n, adc_comp_clk2,
  adc_latch_en — flops _54209–_54216 at x≈2830–2925 (east edge) driving
  bi_t pads u_pad_adc_* (E side, y1927–2287). Single-ended, no
  differential/companion, no level shift.
- ADC bits in: i_bit (u_pad_i_bit), in_bit (u_pad_in_bit),
  u_core.cic_v.bit_in (u_pad_v_bit; net named cic_v.bit_in, no v_bit net)
  — in_c pads E side y2377–2557, fanout-buffered into CICs at NE.
- Sense in: pad_v/i/in_sense_p/n → asig_3p3 pads S side
  (x676–1540) — specialnet connection only, **no internal route at all**
  from ASIG3V3 pin toward analog strip [M].
- Clocks: clk (u_pad_clk S x2046) routes along south edge y≈375 then
  north; mclk (S x2190) routes vertically x≈2200–2388 **through the
  analog bbox**; rtc_clk (S x1902) vertical x≈1973 through analog bbox;
  rst_n along south edge. No tap/feed to analog clockgen [M].
- AVDD/AVSS stubs to y450 (§3). That is the entire analog-facing
  connectivity in the DEF.

Missing (0 nets matching, searched by name) [M]: PGA gain/chop control,
BG trim, POR output, bias_valid, VREF/VCM/VDAC, LDO enable / VREG25
(Rail A depopulated — correctly absent), AFE enable, analog test mux,
temperature/PMU interface. `gain_q14/gain_lat` are digital meter
calibration registers, `u_rtc.trim` is RTC trim, `cooldown_ms` is relay —
none is an analog control. Reconnecting ADC bits/timing from pads to
analog, or adding any control net, changes the digital netlist/loads and
reopens STA (east flops/CIC fanouts were timed to pad loads).

Crossing summary [M]: NETS length inside hard analog rects — M3 213 µm,
M4 356,232 µm, M5 408,178 µm, 810 distinct nets (top: _19955_ 3,249 µm,
relay cooldown_ms, uart/rtc/spi memory nets — ordinary digital traffic
using M4/M5 over the strip as a routing highway, incl. mclk/rtc_clk).
Inside soft notches: 2,963 nets, M2 32,614 / M3 82,661 / M4 102,628 /
M5 77,677 µm. Raster coverage inside analog bbox: M1 1.24 / M2 0.94 /
M3 1.67 / M4 7.49 / M5 11.89% — this digital metal cannot coexist with
analog geometry on M4/M5; it is not additive density, it is collision.

## 6. Density estimate [M/E]

DEF routed+PDN only (raster union, §4): die coverage M1 3.43 / M2 1.49 /
M3 2.90 / M4 7.32 / M5 8.30%; outside analog bbox 3.89 / 1.61 / 3.15 /
7.28 / 7.55%. **Underestimate**: stdcell/SRAM/IO internal metal, pad
openings, and COMP/POLY are not in DEF at all; M1 signal pin-access metal
inside cells is missing; via landings approximated as width² squares.
Even so, vs deck >30% metal (Mission170) and its rest-of-die requirement
≈32–35% average, routed digital supplies only ~2–8 points — **die metal
density closure depends overwhelmingly on aggressive dummy fill outside
analog/clock plus cell-internal metal**, unproven until merged-GDS
density audit with foundry window rules. Do not relax analog keepouts to
chase it. COMP/POLY: no DEF data; analog assembly COMP 30.49 / POLY
15.50% (Mission170, envelope-local) cannot be extrapolated to die.

## 7. STA / closure preservation

- Nothing in a pure GDS overlay changes the digital netlist, but the
  overlay as-is is electrically/physically invalid (§5 M4/M5 collision,
  soft-notch cells vs analog geometry, AVDD/AVSS stub-only feed).
- Any reroute to clear analog (M4/M5 blockage over strip), reconnect
  ADC/sense/clock interface, or move soft-notch cells invalidates
  Mission157 DRT0 / antenna 0/0 / RCX STA (tt/ss125-margin/ff setup+hold
  PASS, ss hold +32 ps thin). Re-closure = DRT + antenna repair + RCX
  STA all corners, with 3,945 antenna diodes and 174 dlybuffs in place;
  hold margin is the binding risk.
- ECO keepout (2390.9,1602)–(2391.7,1602.9) M2 is router-only: merged
  fill must respect it; it has no GDS shape to inherit.
- East soft strip (x2900–2920) and PDN ring geometry are load-bearing
  for DRT0 (Mission155/156); do not place analog/fill shapes that
  recreate the east M2 hotspot.
- Fill after routing, cautious near analog/clock (standing rule);
  dummy-aware PEX/EM/IR still owed (Mission170).

## Honest blockers for integration

1. M4/M5 digital highway over hard analog (810 nets, 764k µm) — reroute
   with analog M4/M5 blockage or prove per-net clearance vs analog GDS;
   either way re-close DRT/antenna/STA. [M]
2. 4,562 cells in soft notches vs analog north-edge geometry — overlap
   check on merged GDS; possible placement ECO. [M]
3. No analog control interface in digital; ADC/sense/clock all pad-
   terminated. Interface definition + RTL/netlist change + re-STA, or
   external-pad operation only. [M]
4. AVDD/AVSS single-pad stub feed to y450; analog PDN multi-feed/EM/IR
   undesigned. [M]
5. SW corner cell absent; ring continuity/fragmentation unproven from
   DEF; west VDD/VSS pin port empty. Verify in merged GDS/LVS. [M]
6. Die density: DEF metal 1.5–8.3%/layer; fill burden ~25–33 points
   outside analog, window rules owed. [M/E]
7. eFuse keepout crossed by M4/M5 routing (14.3k µm) — same overlay
   issue when macro lands. [M]

Files: `digital_audit.json` (all pins/pads/SRAM/blockages/specialnets,
masters, geometry, crossing, stripe centres), `audit_digital157.py`.
