# Mission172 child A — analog interface RTL slice

Candidate only. Production HOLD, 0 fully qualified, staged local,
not pushed, no BG change, production RTL untouched.
Inputs: Mission171 `analog_interface.md/json` + `digital_audit.md` +
REPORT (136 analog ports; digital157 has no analog control, ADC
phi/comp/latch + bits on east pads, ASIG sense unrouted), and
production `rtl/chip_top.v`, `chip_pads.v`, `soc_top.v`,
`adc_timing.v`, `metrology_engine.v` (read-only).

## Files
- `analog_if.v` — synthesizable slice (module `analog_if`).
- `tb_analog_if.v` — self-checking testbench, 23 checks.
- `synth.log` — yosys GF180MCU mapping log (area evidence).

## Exact port mapping (91 of 136 analog ports)
Digital -> analog (83), all registered, safe at reset:
| Analog net(s) | Count | Source in slice |
|---|---|---|
| BG_sA0-7 / BG_sbA0-7 | 16 | trim_active[7:0] / registered complement |
| BG_sB0-7 / BG_sbB0-7 | 16 | trim_active[15:8] / complement |
| BG_tA0-5 / BG_tbA0-5 | 12 | trim_active[21:16] / complement |
| BG_tB0-5 / BG_tbB0-5 | 12 | trim_active[27:22] / complement |
| BG_bch/bchb, BG_sch/schb, BG_stA/stbA, BG_stB/stbB | 8 | bg_ctrl_active[7:0] |
| BG_ph1/ph2/ph3 | 3 | bg_ctrl_active[10:8] |
| BG_ckq1/ckq2/ckqb1/ckqb2/ckqh/ckqhb | 6 | bg_ctrl_active[16:11] |
| BG_cks1/cks2/cks3/cksb1/cksb2/cksb3/cksh/ckshb | 8 | bg_ctrl_active[24:17] |
| CLK_EN | 1 | mclk flop, gated (below) |
| CLK_M | 1 | cfg CTRL[1], default 0 |

Analog -> digital (8):
| Analog net(s) | Count | Sink |
|---|---|---|
| COMP_V_OUTP/B, COMP_I_OUTP/B, COMP_N_OUTP/B | 6 | captured on adc_timing bit_valid (slot 15) -> v_bit/i_bit/in_bit + bit_valid_out to CICs; OUTP default, OUTB cfg-selectable; OUTP==OUTB sticky fault |
| POR_OUT | 1 | 2FF sync to clk (por_ok) + mclk; async CLK_EN kill |
| BO_VALID | 1 | 2FF sync to clk (bias_valid) + mclk; async CLK_EN kill |

Not connected in RTL, deliberately (45 = 136-91):
- Supply 3 AVDD/AVSS/VREG25 + sense 6 PGA_{V,I,N}_{VIN,INP}_PAD:
  pads/PDN only. Sense p/n assignment still undocumented [U].
- Internal-only 26: PHI1/PHI1B/PHI2/PHI2B, COMP_CLK1N/COMP_CLK2,
  RST/RSTB, CHBR/CHBR_B, CH{V,I,N}_{PGA_INT1,INT1_INT2,INT2_COMP}
  (9), NB_CASCN, PB_BIAS/PB_FOLD/PB_TAIL, VREF, VCM,
  BG_VNOTCH_TP. **Do not connect** (VREF/VCM stubs terminate with
  keepout). Consequence: digital `adc_timing` phi/comp_clk/latch_en
  (east pads in digital157) must not drive the assembly — CLK134
  generates PHI/COMP_CLK internally from CLK_EN/CLK_M (assumed);
  adc_timing remains bit-capture strobe source + test mode only,
  gated by `adc_timing_en` (= CLK_EN).
- Missing-source 10: CLK_V16 (1.6 V rail, no generator),
  POR_NT1 (no BG pin), BG_ibpA/B, BG_ibnA/B, BG_icp1A/B,
  BG_icn2A/B (startup-overshoot root-cause feeds). No ports, no
  tie-offs invented; these are analog design slices, still owed.
- VDAC/VCM: no digital port. VDAC=VREF and VCM=BG-vbuf are
  assumed analog mappings; VREF drive under SC charge load and
  vbuf drive/noise unproven [U].

## Behaviour / safe defaults
- Reset: CLK_EN=0, CLK_M=0, BG ctrl = BG_CTRL_SAFE (complements
  bchb/schb/stbA/stbB/ckqb*/ckqhb/cksb*/ckshb = 1, all else 0),
  trim active = TRIM_DEFAULT with registered complements.
- Shadow regs: firmware/eFuse boot writes TRIM_SHADOW /
  BG_CTRL_SHADOW, then commit pulse copies shadow->active
  atomically in one clk edge (complements are flops, not
  combinational inverters). Commit while CLK_EN requested is
  blocked + sticky flag, unless CTRL.override.
- CLK_EN asserts only if cfg request AND POR_OUT AND BO_VALID
  (2FF-synced to mclk) AND (trim committed OR override).
  POR/BO loss kills CLK_EN asynchronously; release synchronous.
- Synchronisers: POR/BO 2FF into clk and mclk; cfg request levels
  2FF clk->mclk; comp-fault sticky in mclk, cleared by synced cfg
  toggle (a 1-mclk pulse could be missed by the 10 MHz domain).
- Cfg map (soc_top-style req/we/addr, combinational read):
  0x0 CTRL [0]clk_en_req [1]clk_m [2]bg_ctrl_en [3]comp_sel_b
  [4]override [8]trim_commit(W1) [9]ctrl_commit(W1)
  [10]fault_clear(W1); 0x1 TRIM_SHADOW {tB,tA,sB,sA};
  0x2 BG_CTRL_SHADOW[24:0]; 0x3 STATUS ro [0]i_bit [1]in_bit
  [2]por_ok [3]bias_valid [4]trim_loaded [5]clk_en
  [6]comp_fault [7]commit_blocked [8]v_bit;
  0x4 TRIM_ACTIVE ro; 0x5 BG_CTRL_ACTIVE ro.
  BG_CTRL bit order: [0]bch [1]bchb [2]sch [3]schb [4]stA
  [5]stbA [6]stB [7]stbB [8]ph1 [9]ph2 [10]ph3 [11]ckq1
  [12]ckq2 [13]ckqb1 [14]ckqb2 [15]ckqh [16]ckqhb [17]cks1
  [18]cks2 [19]cks3 [20]cksb1 [21]cksb2 [22]cksb3 [23]cksh
  [24]ckshb. Boot sequence: write shadows -> commit both ->
  bg_ctrl_en -> clk_en_req (after POR/BO).

## Assumptions (freeze owed before integration)
A1 POR_OUT/BO_VALID active-high (1 = good/valid).
A2 COMP_OUTP = true bit, OUTB = complement.
A3 COMP bits stable at bit_valid slot 15, CLK134 mclk-aligned;
   free-running CLK134 would need a CDC/phase capture redesign.
A4 Trim encoding + safe default code unknown; TRIM_DEFAULT=0 is a
   placeholder — set from BG trim plan (target 1.21555 V).
   sb/tb assumed exact complements of s/t.
A5 BG ctrl 25 sequencing undefined: slice gives registered static
   control + safe pattern only, no invented chop/startup
   sequencer. Dynamic ck*/ph* source still owed; BG_CTRL_SAFE
   pattern itself needs BG-owner freeze.
A6 CLK_M function undefined; default 0.
A7 AVDD-off level/isolation not in RTL: outputs are DVDD flops;
   isolation/level-shift at analog boundary is a physical slice.
A8 PGA gain control: no analog port exists (Mission171) — absent.

## Area estimate [M synth, E placement]
Yosys 0.33 `synth + dfflibmap + abc` vs
gf180mcu_fd_sc_mcu7t5v0 tt_025C_3v30 liberty: **493 cells,
163 flops, 19,307 um2** cell area (synth.log). ~1.7% of the
Mission153 logic area (1.128 mm2); at 0.50 placement density
~38.6k um2 of core. Area is not the cost — routing 91 nets
(south BG fence via east channel, north COMP/CLK/POR/BO) plus
the Mission171 M4/M5-over-analog reroute is; DRT/antenna/RCX
(ss hold +32 ps thin) must re-close after integration.

## Tests [M]
- `iverilog -g2012 analog_if.v tb_analog_if.v && vvp`:
  **TB PASS, 23/23 checks** (safe defaults, shadow/commit
  atomicity + complements, CLK_EN gating by POR/BO/trim,
  commit-blocked + sticky, COMP capture + diff fault + clear,
  async BO kill + sync release, BG ctrl safe/enable, override).
- `verilator --lint-only -Wall analog_if.v`: clean.
- Not done: integration into chip_top/soc_top cfg map, STA/CDC
  signoff, gate-level sim, analog co-sim. East adc pads in
  digital157 become test-only or are removed at integration —
  pad-map decision owed.
