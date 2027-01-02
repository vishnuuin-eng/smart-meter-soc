// analog_if.v -- Mission172 child A: minimal digital<->analog170
// interface slice. CANDIDATE ONLY: production HOLD, not integrated
// into rtl/chip_top.v, no BG change, staged local, not pushed.
//
// Scope = exactly the 91 digital-interface ports of ANALOG170F
// (Mission171 analog_interface.md/json, 136 unique ports):
//   out to analog (83): BG trim 56 + BG ctrl 25 + CLK_EN + CLK_M
//   in  from analog (8): COMP_{V,I,N}_OUT{P,B} 6 + POR_OUT + BO_VALID
// NOT here (by design, Mission171 classes):
//   supply 3 (AVDD/AVSS/VREG25) + sense 6 (PGA_{V,I,N}_{VIN,INP}_PAD)
//     -> pads/PDN, no logic.
//   internal-only 26 (PHI1/1B/2/2B, COMP_CLK1N/2, RST/RSTB, CHBR/B,
//     CH{V,I,N}_*, NB_CASCN, PB_*, VREF, VCM, BG_VNOTCH_TP)
//     -> DO NOT CONNECT at integration. In particular the digital
//     adc_timing phi/comp/latch outputs (east test pads in
//     digital157) must NOT also drive PHI/COMP_CLK: CLK134 inside
//     the assembly generates them from CLK_EN/CLK_M (assumed, see
//     README). adc_timing stays only as the bit-capture strobe
//     source (bit_valid_in) and test-pad driver in test mode.
//   missing-source 10 (CLK_V16 1.6V, POR_NT1, BG_ibp/ibn/icp1/icn2
//     x{A,B}) -> no digital source exists; analog design slices,
//     NOT tie-offs. This module deliberately has no ports for them.
//   VDAC (=VREF assumed) / VCM (=BG vbuf assumed): internal analog
//     mapping assumptions, no digital port; drive/noise unproven.
//
// ASSUMPTIONS (freeze owed, see README.md):
//  A1 POR_OUT=1 power-good/reset-released, BO_VALID=1 bias valid
//     (active-high). Invert at wrapper if silicon deck says else.
//  A2 COMP_OUTP is the true bit, OUTB its complement; selectable.
//  A3 COMP bits are stable at adc_timing bit_valid (slot 15) in the
//     mclk domain, i.e. CLK134 phase is mclk-aligned. If CLK134 is
//     free-running, a phase/CDC capture redesign is owed.
//  A4 BG trim logical bits: sA[7:0] sB[7:0] tA[5:0] tB[5:0] (28),
//     sb/tb are exact complements. Encoding (binary/thermometer)
//     and safe default code are NOT known: TRIM_DEFAULT=0 is a
//     placeholder, must be set from the BG trim plan (frozen static
//     target 1.21555 V) before any tapeout claim.
//  A5 BG ctrl 25 semantics/sequencing (ckq/cks chopped clocks,
//     ph1-3, sch, st startup, bch) are undefined in Mission171.
//     This slice provides registered static control + safe pattern
//     only; it does NOT invent a chop/startup sequencer. A dynamic
//     source for ck*/ph* is still owed.
//  A6 CLK_M function undefined; registered cfg bit, default 0.
//  A7 Level/isolation when AVDD off: not in RTL. Outputs are
//     DVDD-domain flops; isolation/level-shift cells at the analog
//     boundary are a physical-design slice (Mission171 blocker 6).
//
// Safety behaviour:
//  - Reset: CLK_EN=0, CLK_M=0, BG ctrl = BG_CTRL_SAFE, trim active
//    = TRIM_DEFAULT (complements registered, matched), bits=0.
//  - CLK_EN (mclk-registered) asserts only if cfg request AND
//    POR_OUT AND BO_VALID (2FF-synced to mclk) AND (trim committed
//    OR cfg override). Async POR/BO loss kills CLK_EN immediately
//    (async reset of the enable flop), release is synchronous.
//  - Trim/ctrl commit (shadow->active, atomic single clk edge) is
//    blocked while CLK_EN requested, unless override; a blocked
//    commit sets sticky commit_blocked. Firmware sequence:
//    write shadow -> commit -> set clk_en_req.
//  - COMP differential fault (OUTP==OUTB at capture) is sticky.
`default_nettype none
module analog_if #(
    parameter [27:0] TRIM_DEFAULT = 28'h0,
    // BG ctrl safe pattern, bit order = BG_CTRL_SHADOW map below:
    // complements asserted (bchb/schb/stb/ck*b=1), all else 0.
    parameter [24:0] BG_CTRL_SAFE = 25'b10111_00010_11000_00101_01010
) (
    input  wire        clk,          // 10 MHz system / cfg domain
    input  wire        mclk,         // 13.1072 MHz ADC domain
    input  wire        rst_n,        // async assert, active low
    // cfg bus, soc_top style: sampled on posedge clk when req&we
    input  wire        cfg_req,
    input  wire        cfg_we,
    input  wire [3:0]  cfg_addr,
    input  wire [31:0] cfg_wdata,
    output reg  [31:0] cfg_rdata,
    // ---- from analog (8) ----
    input  wire        por_out,      // POR_OUT
    input  wire        bo_valid,     // BO_VALID
    input  wire        comp_v_outp, input wire comp_v_outb,
    input  wire        comp_i_outp, input wire comp_i_outb,
    input  wire        comp_n_outp, input wire comp_n_outb,
    // capture strobe from adc_timing (mclk domain, slot 15)
    input  wire        bit_valid_in,
    // ---- to analog: clock control (2) ----
    output reg         clk_en,       // CLK_EN (mclk registered)
    output wire        clk_m,        // CLK_M  (cfg registered)
    // ---- to analog: BG trim (56) ----
    output wire [7:0]  bg_s_a,  output wire [7:0] bg_sb_a,
    output wire [7:0]  bg_s_b,  output wire [7:0] bg_sb_b,
    output wire [5:0]  bg_t_a,  output wire [5:0] bg_tb_a,
    output wire [5:0]  bg_t_b,  output wire [5:0] bg_tb_b,
    // ---- to analog: BG ctrl (25), bit order in README ----
    output wire        bg_bch,  output wire bg_bchb,
    output wire        bg_sch,  output wire bg_schb,
    output wire        bg_st_a, output wire bg_stb_a,
    output wire        bg_st_b, output wire bg_stb_b,
    output wire        bg_ph1,  output wire bg_ph2,
    output wire        bg_ph3,
    output wire        bg_ckq1, output wire bg_ckq2,
    output wire        bg_ckqb1,output wire bg_ckqb2,
    output wire        bg_ckqh, output wire bg_ckqhb,
    output wire        bg_cks1, output wire bg_cks2,
    output wire        bg_cks3,
    output wire        bg_cksb1,output wire bg_cksb2,
    output wire        bg_cksb3,
    output wire        bg_cksh, output wire bg_ckshb,
    // ---- to digital core ----
    output reg         v_bit,        // captured COMP bits (mclk)
    output reg         i_bit,
    output reg         in_bit,
    output reg         bit_valid_out,// 1 mclk after bit_valid_in
    output wire        bias_valid,   // clk-domain synced BO_VALID
    output wire        por_ok,       // clk-domain synced POR_OUT
    output wire        trim_loaded,
    output wire        adc_timing_en // gate for adc_timing.enable
);
    // ---------- cfg registers (clk domain) ----------
    reg        ctrl_clk_en_req, ctrl_clk_m, ctrl_bg_ctrl_en;
    reg        ctrl_comp_sel_b, ctrl_override;
    reg [27:0] trim_shadow;          // {tB,tA,sB,sA}
    reg [24:0] bg_ctrl_shadow;
    reg [27:0] trim_active;
    reg [24:0] bg_ctrl_active;
    reg        trim_loaded_r, commit_blocked;
    reg        fault_clear_tgl;  // clk->mclk clear toggle
    // complements registered alongside active trim (matched flops,
    // no combinational inverter skew path to the analog fence)
    reg [27:0] trim_active_b;

    wire cfg_wr = cfg_req & cfg_we;
    wire unused_ok = &{1'b0, cfg_wdata[31:28], cfg_wdata[27:11]};
    wire commit_ok = ~ctrl_clk_en_req | ctrl_override;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            ctrl_clk_en_req <= 1'b0; ctrl_clk_m <= 1'b0;
            ctrl_bg_ctrl_en <= 1'b0; ctrl_comp_sel_b <= 1'b0;
            ctrl_override   <= 1'b0;
            trim_shadow     <= TRIM_DEFAULT;
            bg_ctrl_shadow  <= BG_CTRL_SAFE;
            trim_active     <= TRIM_DEFAULT;
            trim_active_b   <= ~TRIM_DEFAULT;
            bg_ctrl_active  <= BG_CTRL_SAFE;
            trim_loaded_r   <= 1'b0;
            commit_blocked  <= 1'b0;
            fault_clear_tgl <= 1'b0;
        end else begin
            if (cfg_wr) begin
                case (cfg_addr)
                4'h0: begin
                    ctrl_clk_en_req <= cfg_wdata[0];
                    ctrl_clk_m      <= cfg_wdata[1];
                    ctrl_bg_ctrl_en <= cfg_wdata[2];
                    ctrl_comp_sel_b <= cfg_wdata[3];
                    ctrl_override   <= cfg_wdata[4];
                    if (cfg_wdata[8]) begin        // trim commit
                        if (commit_ok) begin
                            trim_active   <= trim_shadow;
                            trim_active_b <= ~trim_shadow;
                            trim_loaded_r <= 1'b1;
                        end else commit_blocked <= 1'b1;
                    end
                    if (cfg_wdata[9]) begin        // bg ctrl commit
                        if (commit_ok)
                            bg_ctrl_active <= bg_ctrl_shadow;
                        else commit_blocked <= 1'b1;
                    end
                    if (cfg_wdata[10]) begin       // fault clear
                        fault_clear_tgl <= ~fault_clear_tgl;
                        commit_blocked <= 1'b0;
                    end
                end
                4'h1: trim_shadow    <= cfg_wdata[27:0];
                4'h2: bg_ctrl_shadow <= cfg_wdata[24:0];
                default: ;
                endcase
            end
        end
    end

    // ---------- synchronisers: POR/BO -> clk and -> mclk ----------
    reg [1:0] por_sync_c, bo_sync_c, por_sync_m, bo_sync_m;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin por_sync_c <= 2'b00; bo_sync_c <= 2'b00; end
        else begin
            por_sync_c <= {por_sync_c[0], por_out};
            bo_sync_c  <= {bo_sync_c[0],  bo_valid};
        end
    end
    always @(posedge mclk or negedge rst_n) begin
        if (!rst_n) begin por_sync_m <= 2'b00; bo_sync_m <= 2'b00; end
        else begin
            por_sync_m <= {por_sync_m[0], por_out};
            bo_sync_m  <= {bo_sync_m[0],  bo_valid};
        end
    end
    assign por_ok     = por_sync_c[1];
    assign bias_valid = bo_sync_c[1];
    assign trim_loaded = trim_loaded_r;

    // cfg-domain request bits -> mclk (quasi-static levels, 2FF)
    reg [1:0] en_req_sync_m, trim_ok_sync_m;
    wire trim_gate_ok = trim_loaded_r | ctrl_override;
    always @(posedge mclk or negedge rst_n) begin
        if (!rst_n) begin en_req_sync_m <= 2'b00; trim_ok_sync_m <= 2'b00; end
        else begin
            en_req_sync_m  <= {en_req_sync_m[0],  ctrl_clk_en_req};
            trim_ok_sync_m <= {trim_ok_sync_m[0], trim_gate_ok};
        end
    end

    // CLK_EN: async kill on POR/BO loss, synchronous release.
    wire clk_en_kill_n = rst_n & por_out & bo_valid;
    always @(posedge mclk or negedge clk_en_kill_n) begin
        if (!clk_en_kill_n) clk_en <= 1'b0;
        else clk_en <= en_req_sync_m[1] & por_sync_m[1] &
                       bo_sync_m[1] & trim_ok_sync_m[1];
    end
    assign adc_timing_en = clk_en;
    assign clk_m = ctrl_clk_m;

    // ---------- COMP bit capture (mclk) ----------
    wire sel_v = ctrl_comp_sel_b ? comp_v_outb : comp_v_outp;
    wire sel_i = ctrl_comp_sel_b ? comp_i_outb : comp_i_outp;
    wire sel_n = ctrl_comp_sel_b ? comp_n_outb : comp_n_outp;
    wire diff_bad = (comp_v_outp == comp_v_outb) |
                    (comp_i_outp == comp_i_outb) |
                    (comp_n_outp == comp_n_outb);
    // sticky in mclk domain (a 1-mclk pulse could be missed by clk);
    // cleared by synced cfg toggle edge.
    reg comp_fault_m;
    reg [2:0] fault_clear_sync_m;
    always @(posedge mclk or negedge rst_n) begin
        if (!rst_n) begin
            v_bit <= 1'b0; i_bit <= 1'b0; in_bit <= 1'b0;
            bit_valid_out <= 1'b0; comp_fault_m <= 1'b0;
            fault_clear_sync_m <= 3'b000;
        end else begin
            fault_clear_sync_m <= {fault_clear_sync_m[1:0],
                                   fault_clear_tgl};
            if (fault_clear_sync_m[2] ^ fault_clear_sync_m[1])
                comp_fault_m <= 1'b0;
            bit_valid_out <= bit_valid_in & clk_en;
            if (bit_valid_in & clk_en) begin
                v_bit <= sel_v; i_bit <= sel_i; in_bit <= sel_n;
                if (diff_bad) comp_fault_m <= 1'b1;
            end
        end
    end

    // ---------- analog output mapping ----------
    assign {bg_t_b, bg_t_a, bg_s_b, bg_s_a}     = trim_active;
    assign {bg_tb_b, bg_tb_a, bg_sb_b, bg_sb_a} = trim_active_b;
    // bg_ctrl_active bit order (also BG_CTRL_SHADOW / SAFE):
    // [0]bch [1]bchb [2]sch [3]schb [4]stA [5]stbA [6]stB [7]stbB
    // [8]ph1 [9]ph2 [10]ph3 [11]ckq1 [12]ckq2 [13]ckqb1 [14]ckqb2
    // [15]ckqh [16]ckqhb [17]cks1 [18]cks2 [19]cks3 [20]cksb1
    // [21]cksb2 [22]cksb3 [23]cksh [24]ckshb
    wire [24:0] bg_ctrl_out = ctrl_bg_ctrl_en ? bg_ctrl_active
                                              : BG_CTRL_SAFE;
    assign {bg_ckshb, bg_cksh, bg_cksb3, bg_cksb2, bg_cksb1,
            bg_cks3, bg_cks2, bg_cks1, bg_ckqhb, bg_ckqh,
            bg_ckqb2, bg_ckqb1, bg_ckq2, bg_ckq1,
            bg_ph3, bg_ph2, bg_ph1,
            bg_stb_b, bg_st_b, bg_stb_a, bg_st_a,
            bg_schb, bg_sch, bg_bchb, bg_bch} = bg_ctrl_out;

    // ---------- cfg readback ----------
    always @* begin
        case (cfg_addr)
        4'h0: cfg_rdata = {25'b0, 2'b00,
                           ctrl_override, ctrl_comp_sel_b,
                           ctrl_bg_ctrl_en, ctrl_clk_m, ctrl_clk_en_req};
        4'h1: cfg_rdata = {4'b0, trim_shadow};
        4'h2: cfg_rdata = {7'b0, bg_ctrl_shadow};
        4'h3: cfg_rdata = {24'b0, commit_blocked, comp_fault_m,
                           clk_en, trim_loaded_r, bias_valid, por_ok,
                           in_bit, i_bit}; // [1:0] last bits, v in [8]
        4'h4: cfg_rdata = {4'b0, trim_active};
        4'h5: cfg_rdata = {7'b0, bg_ctrl_active};
        default: cfg_rdata = 32'h0;
        endcase
        if (cfg_addr == 4'h3) cfg_rdata[8] = v_bit;
    end
endmodule
`default_nettype wire
