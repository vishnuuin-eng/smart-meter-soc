# Mission143C — Pads / interface top-level routing audit + implementation plan

2026-12-29. No push. Production HOLD, AFE not closed, 0 fully qualified.
DEF-level plan with die coordinates (µm, origin SW die corner), **not routed
GDS**: no DRC/LVS/PEX/EM claim. Sources [M]: `project/meter/pnr/pad_plan.json`
(89 pads), Mission138 DEF pad coordinates, Mission137 B137 placements
(core offset 380,380; die 3300×3300, core 380–2920), block `.subckt` port
lists (PGA124, INT1_128, INT2_128, COMP128, LDO140, BG140_X2, POR132,
BIAS132, CLK132), LDO decks M108/M140 (Rpre 5 Ω, Cpre 100 nF, Cout 150 nF,
ESR 0.05 Ω, il 5 mA, inrush 58.9 mA retained).

## Plain verdict
**Pad plan fixed on paper with count preserved (89), clock/VREF/bitstream/
bias/POR/trim/eFuse interface defined with reserved-channel coordinates, and
no clock trunk crosses a sensitive analog block interior in this plan.**
Seven nets/groups remain UNDECIDED or MISSING-BLOCK (below) — chiefly the
LDO rail freeze and the vdac/vcm reference generation, for which no block
is drawn. Nothing here is assembly routing; pin positions on block edges
are mostly unverified, so every stub ends at a block edge, not a pin.

## 1. Pad assignment fix (LDO Vin/Vout/Cpre/Cout)
Audit finding beyond M137: the east test pads sit at die y≈1927–2557,
x=2924; putting LDO power there forces a ~2 mm trunk across/around BG_X2
(x1845–2726) carrying 5 mA + 58.9 mA inrush and the external-cap ESR path —
rejected. South side had 1380 µm slack (M137) and the LDO sits south-middle
(die x1417–1795, y380–702), so repurpose is by **budget, not location**:

- East ADC test 8 → **3 muxed test pads**: `test_phi` (was adc_phi1, mux
  phi1/phi2), `test_comp_clk` (was adc_comp_clk1n, mux clk1n/clk2/latch_en),
  `test_bit` (was v_bit, mux V/I/N bitstream, inject in test mode).
  Removed: adc_phi2, adc_comp_clk2, adc_latch_en, i_bit, in_bit (5).
  Test mux must not load the bitstream in normal mode; production
  depopulation of the 3 remains an option.
- South 18 → **23** at 100 µm pitch (was 144 µm spread, which had put
  in_sense at x1396/1540 — over the LDO, misaligned to all 3 channels):
  `brk_s0 avss v_sense_p/n avdd i_sense_p/n in_sense_p/n brk_s1
  ldo_vin ldo_cpre ldo_vout ldo_avss brk_s2 dvss_s rtc_clk clk mclk
  rst_n dvdd_s vdd_s vss_s`, centres x=412…2612 step 100.
  Sense pairs now land under their PGAs (V 612/712 vs PGA_V 395–693;
  I 912/1012 vs 732–1030; N 1112/1212 vs 1069–1366).
- LDO pads: `ldo_vin`=vsw (board AVDD→Rpre 5 Ω→pad), `ldo_cpre`=vpre
  (Cpre 100 nF→AVSS), `ldo_vout`=out (Cout 150 nF→AVSS, 2.493 V),
  `ldo_avss`=dedicated cap/inrush return. Three signal/power pads cover
  Vin/Cpre/Vout+Cout because Cout sits on the out node in every deck;
  the 4th pad is the return, which the inrush needs more than a Kelvin
  sense. Centres x1412/1512/1612/1712, straight-north escape into the
  LDO south edge. **in_sense_n (x1212) to ldo_vin (x1412) = 200 µm with
  brk_s1 between** — sense field and LDO power segment are separated;
  brk_s2 separates LDO segment from south digital. [check PASS in script]
- Pad cell type for ldo_* is **provisional asig_3p3 (`asig*`)**: current
  capability/ESD of asig pad + bondwire at 58.9 mA inrush is unverified;
  a vdd-type cell would tie into the ring and break segment isolation.
  ESD review owed before this is real.
- Totals: **S23 W18 N25 E23 = 89**, min south pitch 100 µm ≥ 75 µm pad
  width [PASS]. East pitch stays 90 µm, extra slots become IO fill.
  W/N pads unchanged at M138 DEF coordinates.

## 2. Supply separation (owner-confirmed separate analog/digital)
| Domain | Pads | Feeds | Isolation |
|---|---|---|---|
| AVDD/AVSS | avdd, avss, ldo_avss (S) | analog blocks (see rail freeze) | brk_s0/s1/s2 segment breaks; star to other grounds off-chip only |
| DVDD/DVSS | 1 pair/side | IO ring only | ring segments broken at brk5 |
| VDD/VSS core | 1 pair/side | digital logic + SRAM12 (assumed, confirm macro pins) | PDN redo obstruction-aware (M138 PDN broken) |
On-chip ESD clamp between AVSS/DVSS/VSS domains: **not designed, owed.**
AVDD trunk plan: M5 E–W at die y=405, AVSS/shield at y=430, stubs north
in inter-block gaps. Honest limit: y405/430 overlays the south edge strip
of PGA/LDO/BG bboxes — legal only if block power pins are on that edge;
pin positions unverified, so this is a trunk corridor, not a connection.

**RAIL FREEZE UNDECIDED:** LDO out 2.493 V feeds the AFE? All AFE decks
run 3.3 V. Option A: AVDD feeds AFE, LDO_OUT is pad-only/external.
Option B: LDO_OUT west trunk (y≈400) feeds PGA/INT/COMP vdd and the AFE
must be requalified at 2.493 V. B137 floorplan (LDO near AFE) only pays
off under B. No route in this plan connects both.

## 3. Interface nets (48 in interface_nets.csv)
Every analog block port is mapped to pad / digital net / other block:
sense pairs→PGA inp/vin (which pin is p/n/common-mode **TBD** — port list
does not say), PGA→INT1→INT2→COMP in-column, **COMP bitstreams ×3** north
to interface channel y1190–1230 then east (separate tracks y1190/1195/1200)
to east logic + test mux (outp vs outb choice TBD), VREF BG→LDO/POR west
in shielded channel y=1225 (vout vs vbuf TBD), bias pb_tail/pb_fold/
nb_cascn trunk y=1150 shielded, **POR por_out + bo_valid** north to the
M094 bias_valid FSM (async kill, gates conversion/relay/DLMS/cal),
**BG trim 56 lines** (s/sb[7:0]+t/tb[5:0] ×2 cores) from a shadow
register in the spill-above-stack logic south into BG north edge, loaded
from eFuse at boot; BG ctrl/clocks (st/sch/ph/cks/ckq/bch…) via east
guard channel x=1827; **eFuse reserve** (die 1780,2530–2244,2896) SPI-like
interface to north logic. Clock/bias/trim register interface is defined
at net level only — no RTL, no level/isolation design for AVDD-off.

## 4. Clock routing check [M, script geometry]
Clock trunk: CLK132 north up the BIAS|POR gap (x=1550, gap 1522–1585),
west in interface channel y=1210, south stubs in inter-channel gaps
x=712 (V|I), 1050 (I|N), 1390 (N|middle); BG clocks east guard x=1827.
Segment-vs-block test against PGA/INT/COMP/BG interiors: **all 5 clock
routes PASS, zero crossings.** The direct west route at CLK height
(y≈756) was rejected: it crosses INT1_N. Cost: longer, channel-to-channel
skew must be matched by construction; phase assignment
(cmd/div/chbr→phi/chp/chn/comp-clk) is TBD. VREF likewise crosses the
middle stack only in the channel above the blocks, AVSS-shielded.
21 escape/trunk routes with coordinates/widths/layers in escape_routes.csv.

## 5. Unrouted / undecided — honest list
1. **LDO_OUT rail freeze** (above) — blocks AVDD trunk finalisation.
2. **VDAC/VCM ×3 MISSING-BLOCK**: INT vdac/vcm + COMP vrefcm have no
   DAC/reference-buffer block drawn; BG 1.216 V alone doesn't define them.
3. **BG_BIAS_FEED** ibp/ibn/icp1/icn2 ×2: source/termination undocumented
   (this is the startup-overshoot root-cause net — do not improvise).
4. **POR nt1**: no nt1 pin on BG140_X2 port list (flagged since M132).
5. **CLK v16 source + en/m control** (M132 flag); iref centring/DLL owed.
6. **eFuse VPP/programming pad missing** (5 V domain, macro unqualified);
   test-pad reuse vs new pad undecided. Trim-load boot sequence TBD.
7. Pin-level: block edge pin positions unverified (except BG bch/bchb
   local x481/484.2, M140); LDO gc/gp/gpre/ns exposed internal ports need
   assembly tie-off decision; PGA bpb_* vs pb_* bias-domain mapping TBD;
   COMP nb source TBD; SRAM supply pins assumed core.
8. Not done: GDS trunks, DRC/LVS/PEX, EM/IR (LDO escape width 20 µm M5 is
   a placeholder, not EM-checked), density fill interaction, thermal
   LDO→N-channel, substrate coupling, package/bond pitch check at
   100 µm south pitch, pad-ring rerun in LibreLane with new south order.

## Files
`gen143c.py` (rerun regenerates all), `pin_map.csv`/`pin_map.json`
(89 pads + 5 removed), `interface_nets.csv` (48 nets), `escape_routes.csv`
(21 routes), `interface143c.png`. Staged local only, no push.
