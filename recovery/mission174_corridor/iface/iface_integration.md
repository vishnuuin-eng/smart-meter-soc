# Mission174 child B — analog_if integration feasibility

Candidate only. Production HOLD, 0 fully qualified, no BG change,
production RTL untouched (candidate copies only), not pushed,
no PnR run. [M] measured/read from files, [E] estimate, [U] owed.
Inputs: Mission172 `rtl_slice/{analog_if.v,README.md,tb_analog_if.v}`,
Mission173 candidate `rtl/{chip_top,chip_pads,soc_full,soc_top,
adc_timing}.v` + `config173c.yaml`, Mission171
`analog_interface.md` (136 ports, stub coords, PDN plan).

## Plain verdict

**Integration is feasible in RTL now, and the candidate below does
it; it is not yet feasible to claim timing/DRT closure.** The glue
is small: one MMIO decode carve-out, COMP capture replacing east
test-pad bits, `adc_timing.enable = CLK_EN`, CIC enable delayed
one mclk. The real costs are physical: 48 south-fence nets through
the east channel, 10 long north-channel nets (COMP/CLK/POR/BO) to
east-channel cells, a 70-net cfg bus if the whole slice sits east,
plus the pre-existing blockers (BG ck/ph sequencing undefined,
missing-source 10, AVDD-off isolation, sense p/n undocumented).
Blocker in this session: **no yosys/verilator/iverilog in the VM**
(PATH and apt checked [M]), so compile/TB/synth were not rerun;
structural checker passes and TBs are provided ready to run.

## 1. What exists today [M read]

| Signal/path | Today in Mission173 candidate |
|---|---|
| COMP bits | Single-ended `v_bit/i_bit/in_bit` top inputs from east test pads (`pad_v_bit` etc. in chip_pads), wired straight into 3 CICs, `en = adc_timing.bit_valid`. No differential pair, no capture register, no fault check. |
| adc_timing | `enable` tied `1'b1` (always running). phi1/phi2/comp_clk1n/comp_clk2/latch_en go to east test pads. `bit_valid` slot 15 is the CIC strobe. |
| Dither | `adc_dit{,b}_{v,i,n}` top outputs in chip_top, **not connected in chip_pads at all**, and ANALOG170F has **no dither port** in its 136 [M171]. Destination missing — open analog slice. |
| POR/BO | Nothing. Only `rst_n` pad + reset synchronisers. No bias_valid FSM, no por_ok consumer anywhere. |
| Trim/ctrl regs | Nothing. No BG trim, BG ctrl, CLK_EN or CLK_M source exists in digital. |
| CPU bus | RV32IMC in soc_full, zero-wait MMIO, combinational read. All eight `bus_addr[10:8]` slots taken: meter 0x000, RTC 0x100, UART 0x200, SPI 0x300, LCD 0x400, relay 0x500, AES 0x600, TRNG 0x700. Meter window offsets used: 0x00–0x64 only (soc_top read mux/write decode [M]); 0x68–0xFF free, upper half 0x80–0xFF entirely free. |
| Clocks | clk 10 MHz, mclk 13.1072 MHz, rtc 32.768 kHz, south pads; SDC async groups clk/mclk/rtc. |
| Sense pads | `av_{v,i,in}_sense_{p,n}` core nets dangling in chip_pads (asig pads, not connected to chip_top). Analog side `PGA_{V,I,N}_{VIN,INP}_PAD`; **which of VIN/INP is p vs n is undocumented [U]** — do not wire by guess. |
| East test pads | adc_phi1/phi2/comp_clk1n/comp_clk2/latch_en out, v/i/in_bit in (8 pads, east side after LCD seg16–31). |

## 2. Port-by-port hookup plan (91 = 83 out + 8 in)

Candidate implements exactly this (`rtl/chip_top_iface.v` +
`rtl/soc_full_iface.v` + unchanged `rtl/analog_if.v`).

### Analog → digital (8, north fence)
| Analog net | Hookup | Exists / invented |
|---|---|---|
| COMP_V_OUTP/OUTB, COMP_I_OUTP/OUTB, COMP_N_OUTP/OUTB (6) | analog_if capture on `adc_timing.bit_valid` (slot 15); registered `v_bit/i_bit/in_bit` + `bit_valid_out` (1 mclk later) drive the 3 CICs (`en=bit_valid_out`, replacing `en=bit_valid`); dither LFSR enable likewise. OUTP default, OUTB cfg-selectable, OUTP==OUTB sticky fault in STATUS. | CICs/adc_timing exist; capture/fault invented in Mission172. Phase assumption A3 (CLK134 mclk-aligned, bits stable slot 15) [U]. |
| POR_OUT (1) | analog_if 2FF sync to clk (`por_ok`, status) and mclk; async CLK_EN kill. **Not** CPU reset, **not** metrology gate (see §3). | Invented; active-high A1 [U]. |
| BO_VALID (1) | Same: `bias_valid` status + CLK_EN gate + async kill. | Invented; A1 [U]. |

Timing consequence [E]: CIC sampling shifts +1 mclk slot (76 ns)
on all 3 channels together; droop/CDC/sample_valid path
unchanged, no rate change. Firmware-visible sample phase shift
only.

### Digital → analog (83)
| Analog nets | Count / fence | Source |
|---|---|---|
| BG_sA0–7/sbA0–7, BG_sB0–7/sbB0–7 | 32, south → east channel | `trim_active[15:0]` + registered complements. Invented regs; encoding/default code A4 [U], TRIM_DEFAULT=0 placeholder. |
| BG_tA0–5/tbA0–5, BG_tB0–5/tbB0–5 | 24, north | `trim_active[27:16]` + complements. Same [U]. |
| BG_bch/bchb, BG_ckq1/2, ckqb1/2, ckqh/ckqhb, BG_cks1/2/3, cksb1/2/3, cksh/ckshb | 16, south → east channel | `bg_ctrl_active` bits [1:0],[16:11],[24:17], gated by cfg `bg_ctrl_en`, else BG_CTRL_SAFE. **Static registered control only — dynamic chop/clock sequencing source still owed A5 [U].** |
| BG_sch/schb, BG_stA/stbA, BG_stB/stbB, BG_ph1/ph2/ph3 | 9, north | `bg_ctrl_active` [7:2],[10:8]. Same A5 [U]. |
| CLK_EN | 1, north | mclk flop: cfg req AND POR AND BO (synced) AND (trim committed OR override); async kill. Invented. Also gates `adc_timing.enable` (was `1'b1`). |
| CLK_M | 1, north | cfg CTRL[1], default 0. Function undefined A6 [U]. |

### Deliberately NOT connected (45 = 136 − 91)
- **Missing-source 10 — no ports, no tie-offs invented:**
  CLK_V16 (1.6 V, no generator), POR_NT1 (no BG pin),
  BG_ibpA/B, BG_ibnA/B, BG_icp1A/B, BG_icn2A/B (startup-overshoot
  feeds). Analog design slices, still owed.
- **Internal-only 26 — do not connect:** PHI1/1B/2/2B,
  COMP_CLK1N/2, RST/RSTB, CHBR/CHBR_B, CH{V,I,N}_* (9),
  NB_CASCN, PB_BIAS/PB_FOLD/PB_TAIL, VREF, VCM, BG_VNOTCH_TP.
  In particular digital `adc_phi*/adc_comp_clk*/adc_latch_en`
  must not drive PHI/COMP_CLK (CLK134 internal, assumed);
  they stay test-pad outputs only. Name-collision risk:
  `adc_comp_clk1n` (digital test) vs `COMP_CLK1N` (analog
  internal) — keep distinct in every netlist/DEF.
- **Supply 3 + sense 6 — pads/PDN only, no RTL:** AVDD/AVSS/
  VREG25 (Rail A, VREG25 depopulated; ldo_vin/cpre connect to
  nothing as drawn [M171]), PGA sense ×6 with **p/n assignment
  undocumented [U]**.
- VDAC=VREF, VCM=BG-vbuf remain assumed analog mappings [U];
  no digital port. PGA gain: no analog port exists [M171].

## 3. Register access path — invented glue (small)

No existing register block can host trim/ctrl, and all 8 MMIO
slots are taken, so the candidate carves the **free upper half
of the meter window**: `is_analog = is_meter && bus_addr[7]`,
i.e. **0x4000_0080 + cfg_addr×4** (CTRL 0x80, TRIM_SHADOW 0x84,
BG_CTRL_SHADOW 0x88, STATUS 0x8C, TRIM_ACTIVE 0x90,
BG_CTRL_ACTIVE 0x94; map per Mission172 README). Meter
`bus_req` is gated off in that half; analog `cfg_rdata` muxed
ahead of meter. No other decode/alias changes. Alternative if a
cleaner map is wanted: widen decode to `bus_addr[11:8]` and use
0x4000_0800 — but that changes today's aliasing of
0x4000_0800+ onto the meter window; firmware header decision,
owner/fw call. Glue size [E]: ~30–60 cells, <1k µm², on top of
analog_if 493 cells / 163 flops / 19,307 µm² [M172 synth,
mcu7t5v0 liberty — PnR library is as_sc_mcu7t3v3, re-synth owed].

Firmware owed (does not exist): boot sequence write shadows →
commit both → bg_ctrl_en → clk_en_req after POR/BO; trim data
source (no eFuse block exists; flash/OTP data + loader owed);
STATUS polling (no IRQ invented — `irq_ext` mip[16..25] all
assigned [M]; a fault IRQ would need a new mip bit or sharing).
`por_ok/bias_valid/trim_loaded` are status-only in candidate:
gating CPU reset on POR_OUT would deadlock trim load and kill
diagnosis with AVDD off; gating `sample_valid` on bias_valid
would drop samples mid-window. Both are owner decisions, not
done here.

Reset: analog_if takes raw `rst_n` (async assert, both domains,
as designed). soc_full clk-domain convention is sync reset
(async flops cost area/DRT [M soc_full comment]); 163 async
flops are already in the 19.3k µm², but recovery/removal STA
and SN-net routing are owed checks.

## 4. Candidate RTL (rtl/)

- `chip_top_iface.v` — chip_top copy + analog_if, 91 analog top
  ports (83 out/8 in) for PnR pin placement, v/i/in_bit inputs
  removed, adc_timing gated, CIC/dither en = bit_valid_out,
  phi/comp/latch + dither kept test-only.
- `soc_full_iface.v` — soc_full copy, only changes: rename,
  cfg bus exported, §3 decode/mux (diff-verified [M]).
- `analog_if.v`, `tb_analog_if.v` — Mission172, byte-identical
  (md5 [M]).
- All other Mission173 candidate RTL copied byte-identical
  (`cmp` verified [M]) so the set is self-contained.
  `chip_pads.v` not copied: pad wrapper must be regenerated
  (east test pads test-only/removal + 91 macro pins are not
  pads) — owed, pad-map decision.
- `tb_chip_top_iface.v` — integration TB (forces CPU bus to
  exercise 0x4000_0080 decode → trim commit → CLK_EN gating →
  COMP capture → CIC pulses → async BO kill). **Not run** (no
  simulator in VM [M]); run commands in its header.
  `tb_analog_if.v` 23/23 was Mission172-measured, not rerun.
- `check_iface.py` — structural checker, **PASS [M]**: 91 analog
  top pins, all 42 analog_if ports connected, no
  missing-source/internal top ports, decode/mux present,
  adc_timing gated, pin CSV 91 unique with pitch minima.
- Compile/elaborate/synth: **not done, tool blocker stated
  above** — first step when tools return:
  `iverilog -g2012 rtl/*.v -s tb_chip_top_iface` (behavioural
  SRAM, no GF180_SRAM_MACRO), verilator lint, yosys synth vs
  as_sc_mcu7t3v3 for true PnR-library area.

## 5. Placement proposal

Geometry [M]: analog envelope die [380,380]–[2726,1190], north
stubs to y1225, east bbox x2828, core [380,380]–[2920,2920].
**North strip y1190–1400 is not available** for cells west/
central: SRAM macros occupy x380–2248, y1230–2302 (12 macros
[M config173c]), leaving only the 40 µm interface channel
y1190–1230, already carrying north stubs + planned north PDN
pair (~24 µm [M171]) + SRAM south escape. Do not place cells
there. East of SRAM (x2248–2920, y1230+) is NE logic
(meter/droop/CIC hotspot, Mission173 DRT best 356) — usable
only for the cfg/shadow part, at density cost.

East channel x2726–2920 (194 µm wide, y380–1190) is the only
empty area adjacent to analog. Width budget [E, M171 straps]:
AVSS shield + AVDD/AVSS riser pair x2726–2776 (~50 µm, ≥20 µm
from BG east edge), south-fence bundle 48 nets on M2/M3
x2776–2796 (~20 µm = 24 tracks/layer at 0.56 µm pitch [M
techLEF]), digital cell column x2800–2896 (96 µm), east PDN
strip blockage x2900–2920 kept. Cell column area
96×740 ≈ 71k µm² vs analog_if 19.3k µm² cell area [M172] —
fits unsplit at ~27% density, split preferred:

| Region | Die box [E] | Contents | Why |
|---|---|---|---|
| R_OUT | x2800–2896, y430–950 | trim_active+complements (56 flops), bg_ctrl_active (25 flops), output buffers | Adjacent east bundle column; south 48 exit west/south, north 33 exit north. Static nets. |
| R_CAP | x2800–2896, y950–1170 | COMP capture, POR/BO sync, CLK_EN flop (~25 flops, mclk) | NE corner: bit_valid in / bit_valid_out to CICs short; COMP/POR/BO/CLK_EN route west along north channel (10 nets, ~0.2–2.2 mm, M2/M3, delay ≪ 76 ns slot [E]; coupling vs north PDN/SRAM escape to check [U]). |
| R_CFG | x2300–2896, y1230–1420 (NE south edge) | shadow regs (53 flops), CTRL, cfg read mux (clk) | Near CPU MMIO bus: avoids 70-net cfg bus (wdata32+rdata32+addr/req/we) entering east channel; shadow→active commit data (53 static nets) crosses channel-top opening x2800–2896 instead. Density cost in NE [U]. |

Fallback if placer cannot region-split one instance: whole
analog_if in east column x2800–2896, y430–1170, cfg bus routed
in over the channel top — reserve that corridor explicitly.
Next RTL slice should split analog_if into cfg/out/capture
modules to make regions hierarchical. Also co-place
adc_timing at NE south edge near R_CAP (bit_valid/adc_timing_en
short); CICs stay with meter logic.

Clock/power [E/U]: DVDD/VSS domain only (not AVDD); PDN must
extend into east column + decap in spare column area; isolation/
level cells at analog boundary when AVDD off still owed
(Mission171 blocker 6, not RTL). mclk trunk on east side
x≈2888 with VSS shield (≥160 µm from BG east edge x2726);
clk to R_CFG + R_CAP sync flops; both clocks from south pads,
route east of analog, never over BG/VREF. CLK_EN static west
along north channel; keep clock routes away from BG north
fence per owner shield rule. Antenna/RCX/STA (ss hold was
+32 ps thin pre-integration) must re-close; async POR/BO kill
path and COMP capture are new STA/CDC constraints owed.

## 6. Pin placement (91) — `pin_placement_91.csv`

Proxy top-pin coordinates for PnR (final: ANALOG170F macro pins
at stub locations). North 43 at y=1225 (stub row [M171]),
x at stub x for data/CLK/POR/BO, trim/ctrl clusters spread
order-preserving to 5.6 µm pitch about cluster centroid.
East-channel 48 at x=2786 (bundle column), y=460–1118,
14.0 µm pitch, order = south-stub x order (no crossings in
south corridor/east turn). Groups: north trim 24 / ctrl 11 /
data-in 8; east trim 32 / ctrl 16.

Pitch check [M techLEF]: M2/M3/M4 pitch 0.56 µm, M5 0.90 µm,
cell height 3.92 µm. North min pitch 5.6 µm = 10 M2 tracks;
east pitch 14.0 µm = 25 M3 tracks — both comfortable.
The tight pitch is at the analog stubs themselves
(0.92–1.0 µm trim fence = 1.6–1.8 tracks [M171]): fanout from
stub pitch to pin pitch must happen in the fence/channel
corridor, reserved by corridor audit (child A / main), not
assumed free. North channel capacity check [E]: 40 µm −
PDN pair ~24 µm ≈ 16 µm ≈ 28 M3 tracks for 10 long nets +
SRAM escape crossings — plausible, not proven; M4/M5 over
analog envelope stays prohibited (Mission171 shorts).

Full list (die µm):

| Pin | Dir | Group | Edge | x (µm) | y (µm) |
|---|---|---|---|---|---|
| COMP_V_OUTP | in | data | north | 617.2 | 1225.0 |
| COMP_V_OUTB | in | data | north | 641.2 | 1225.0 |
| COMP_I_OUTP | in | data | north | 953.8 | 1225.0 |
| COMP_I_OUTB | in | data | north | 977.8 | 1225.0 |
| COMP_N_OUTP | in | data | north | 1290.4 | 1225.0 |
| COMP_N_OUTB | in | data | north | 1314.4 | 1225.0 |
| CLK_EN | out | ctrl | north | 1504.0 | 1225.0 |
| CLK_M | out | ctrl | north | 1535.8 | 1225.0 |
| POR_OUT | in | data | north | 1654.0 | 1225.0 |
| BO_VALID | in | data | north | 1685.8 | 1225.0 |
| BG_stA | out | ctrl | north | 1992.6 | 1225.0 |
| BG_stbA | out | ctrl | north | 1998.2 | 1225.0 |
| BG_tA0 | out | trim | north | 2117.9 | 1225.0 |
| BG_tA1 | out | trim | north | 2123.5 | 1225.0 |
| BG_tA2 | out | trim | north | 2129.1 | 1225.0 |
| BG_tA3 | out | trim | north | 2134.7 | 1225.0 |
| BG_tA4 | out | trim | north | 2140.3 | 1225.0 |
| BG_tA5 | out | trim | north | 2145.9 | 1225.0 |
| BG_tbA0 | out | trim | north | 2151.5 | 1225.0 |
| BG_tbA1 | out | trim | north | 2157.1 | 1225.0 |
| BG_tbA2 | out | trim | north | 2162.7 | 1225.0 |
| BG_tbA3 | out | trim | north | 2168.3 | 1225.0 |
| BG_tbA4 | out | trim | north | 2173.9 | 1225.0 |
| BG_tbA5 | out | trim | north | 2179.5 | 1225.0 |
| BG_ph1 | out | ctrl | north | 2259.4 | 1225.0 |
| BG_ph2 | out | ctrl | north | 2265.0 | 1225.0 |
| BG_ph3 | out | ctrl | north | 2270.6 | 1225.0 |
| BG_sch | out | ctrl | north | 2276.2 | 1225.0 |
| BG_schb | out | ctrl | north | 2281.8 | 1225.0 |
| BG_tbB5 | out | trim | north | 2391.6 | 1225.0 |
| BG_tbB4 | out | trim | north | 2397.2 | 1225.0 |
| BG_tbB3 | out | trim | north | 2402.8 | 1225.0 |
| BG_tbB2 | out | trim | north | 2408.4 | 1225.0 |
| BG_tbB1 | out | trim | north | 2414.0 | 1225.0 |
| BG_tbB0 | out | trim | north | 2419.6 | 1225.0 |
| BG_tB5 | out | trim | north | 2425.2 | 1225.0 |
| BG_tB4 | out | trim | north | 2430.8 | 1225.0 |
| BG_tB3 | out | trim | north | 2436.4 | 1225.0 |
| BG_tB2 | out | trim | north | 2442.0 | 1225.0 |
| BG_tB1 | out | trim | north | 2447.6 | 1225.0 |
| BG_tB0 | out | trim | north | 2453.2 | 1225.0 |
| BG_stbB | out | ctrl | north | 2573.5 | 1225.0 |
| BG_stB | out | ctrl | north | 2579.1 | 1225.0 |
| BG_sA0 | out | trim | east_channel | 2786.0 | 460.0 |
| BG_sA1 | out | trim | east_channel | 2786.0 | 474.0 |
| BG_sA2 | out | trim | east_channel | 2786.0 | 488.0 |
| BG_sA3 | out | trim | east_channel | 2786.0 | 502.0 |
| BG_sA4 | out | trim | east_channel | 2786.0 | 516.0 |
| BG_sA5 | out | trim | east_channel | 2786.0 | 530.0 |
| BG_sA6 | out | trim | east_channel | 2786.0 | 544.0 |
| BG_sA7 | out | trim | east_channel | 2786.0 | 558.0 |
| BG_sbA0 | out | trim | east_channel | 2786.0 | 572.0 |
| BG_sbA1 | out | trim | east_channel | 2786.0 | 586.0 |
| BG_sbA2 | out | trim | east_channel | 2786.0 | 600.0 |
| BG_sbA3 | out | trim | east_channel | 2786.0 | 614.0 |
| BG_sbA4 | out | trim | east_channel | 2786.0 | 628.0 |
| BG_sbA5 | out | trim | east_channel | 2786.0 | 642.0 |
| BG_sbA6 | out | trim | east_channel | 2786.0 | 656.0 |
| BG_sbA7 | out | trim | east_channel | 2786.0 | 670.0 |
| BG_bch | out | ctrl | east_channel | 2786.0 | 684.0 |
| BG_bchb | out | ctrl | east_channel | 2786.0 | 698.0 |
| BG_cks1 | out | ctrl | east_channel | 2786.0 | 712.0 |
| BG_cksh | out | ctrl | east_channel | 2786.0 | 726.0 |
| BG_ckshb | out | ctrl | east_channel | 2786.0 | 740.0 |
| BG_ckq1 | out | ctrl | east_channel | 2786.0 | 754.0 |
| BG_cksb3 | out | ctrl | east_channel | 2786.0 | 768.0 |
| BG_ckq2 | out | ctrl | east_channel | 2786.0 | 782.0 |
| BG_cksb2 | out | ctrl | east_channel | 2786.0 | 796.0 |
| BG_ckqb1 | out | ctrl | east_channel | 2786.0 | 810.0 |
| BG_cksb1 | out | ctrl | east_channel | 2786.0 | 824.0 |
| BG_ckqb2 | out | ctrl | east_channel | 2786.0 | 838.0 |
| BG_cks3 | out | ctrl | east_channel | 2786.0 | 852.0 |
| BG_ckqh | out | ctrl | east_channel | 2786.0 | 866.0 |
| BG_cks2 | out | ctrl | east_channel | 2786.0 | 880.0 |
| BG_ckqhb | out | ctrl | east_channel | 2786.0 | 894.0 |
| BG_sbB7 | out | trim | east_channel | 2786.0 | 908.0 |
| BG_sbB6 | out | trim | east_channel | 2786.0 | 922.0 |
| BG_sbB5 | out | trim | east_channel | 2786.0 | 936.0 |
| BG_sbB4 | out | trim | east_channel | 2786.0 | 950.0 |
| BG_sbB3 | out | trim | east_channel | 2786.0 | 964.0 |
| BG_sbB2 | out | trim | east_channel | 2786.0 | 978.0 |
| BG_sbB1 | out | trim | east_channel | 2786.0 | 992.0 |
| BG_sbB0 | out | trim | east_channel | 2786.0 | 1006.0 |
| BG_sB7 | out | trim | east_channel | 2786.0 | 1020.0 |
| BG_sB6 | out | trim | east_channel | 2786.0 | 1034.0 |
| BG_sB5 | out | trim | east_channel | 2786.0 | 1048.0 |
| BG_sB4 | out | trim | east_channel | 2786.0 | 1062.0 |
| BG_sB3 | out | trim | east_channel | 2786.0 | 1076.0 |
| BG_sB2 | out | trim | east_channel | 2786.0 | 1090.0 |
| BG_sB1 | out | trim | east_channel | 2786.0 | 1104.0 |
| BG_sB0 | out | trim | east_channel | 2786.0 | 1118.0 |

## 7. Honest blockers / next steps

1. No EDA tools in this VM session [M]: compile, TB run,
   lint, re-synth vs as_sc_mcu7t3v3 all owed before any
   closure claim. Structural check only.
2. BG ctrl ck*/ph* dynamic sequencing + BG_CTRL_SAFE freeze
   (A5), trim encoding/default (A4), CLK_M function (A6),
   POR/BO polarity (A1), COMP phase (A3): analog-owner freezes.
3. Missing-source 10, VDAC/VCM drive, sense p/n, dither
   destination, AVDD-off isolation: analog slices, unchanged.
4. Firmware: trim load/boot sequence, STATUS polling, header
   for 0x4000_0080 window; eFuse/trim data source owed.
5. Physical: corridor reserve (south bundle + east channel
   width budget + north channel 10 nets + cfg/commit crossing),
   chip_pads regeneration / east test-pad decision, PDN into
   east column, STA/CDC/antenna/RCX re-close, DRT vs
   Mission173 best 356 baseline. No PnR run here per task.
