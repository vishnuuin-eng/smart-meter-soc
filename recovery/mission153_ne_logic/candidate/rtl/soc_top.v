// Smart meter SoC top (milestone 5c): metrology chain + MMIO registers.
// Wraps metrology_v4 + meter_post_serial (and optionally 3x cic_decimator
// for sigma-delta bitstreams) behind the register map in fw/meter_regs.h,
// so the DLMS firmware skeleton (fw/main.c) runs against this block
// unchanged. A RV32IMC core attaches later through the simple bus below.
//
// Bus: zero-wait-state MMIO. bus_req + bus_we + bus_addr (byte offset)
// + bus_wdata sampled on posedge clk; bus_rdata is combinational.
// The RV32IMC bridge (next step) presents this same interface.
//
// Clock gating (PPA): the DSP blocks run on a latch-gated clk. The
// metrology FSM needs only 6 cycles per 6.4 kHz sample (38.4 kHz of
// active cycles); with enable=0 the whole chain is frozen and draws
// no dynamic power. Disable only between windows (firmware does this
// in WFI between IRQs).
//
// CTRL.hpf_en is stored for firmware compatibility; in metrology_v4
// the DC-blocking HPF is always active (it is the v4 robustness fix).
`default_nettype none
module soc_top #(
    parameter WINDOW  = 12800,
    parameter USE_CIC = 0          // 1: bitstream inputs via 3x cic_decimator
) (
    input  wire        clk,
    input  wire        rst_n,
    // decimated-sample inputs (USE_CIC=0)
    input  wire        sample_valid,
    input  wire signed [17:0] v_sample,
    input  wire signed [17:0] i_sample,
    input  wire signed [17:0] in_sample,
    // sigma-delta bitstream inputs (USE_CIC=1)
    input  wire        v_bit,
    input  wire        i_bit,
    input  wire        in_bit,
    // MMIO bus
    input  wire        bus_req,
    input  wire        bus_we,
    input  wire [7:0]  bus_addr,
    input  wire [31:0] bus_wdata,
    output wire [31:0] bus_rdata,
    // interrupts
    output wire        irq_window,   // STATUS.done
    output wire        irq_result,   // FLAGS.valid (post_serial done)
    output wire        dbg_sample_valid
);
    // ---- control / configuration registers ----
    reg        ctrl_enable, ctrl_hpf_en;
    reg [15:0] gain_q14;
    // M153 Tier1: 50b thresh store, SATURATING (not truncating):
    // a high-half write with bits above [49:32] sets *_ovf; effective
    // thresh = 2^50-1 until a non-overflowing high-half write clears
    // it. Low-half writes always update stored low bits (so clearing
    // overflow later reveals the true low half). Compare semantics of
    // any written value >=2^50 are preserved (p_abs/i_diff < 2^50 by
    // 49b sums); MMIO readback of such values reads saturated.
    reg [49:0] creep_thresh50, tamper_thresh50;
    reg creep_ovf, tamper_ovf;
    wire [63:0] creep_thresh={14'd0, creep_ovf ? {50{1'b1}} : creep_thresh50};
    wire [63:0] tamper_thresh={14'd0, tamper_ovf ? {50{1'b1}} : tamper_thresh50};

    // Latch-based clock gate (5z: plain clk & ctrl_enable glitches --
    // ctrl_enable is a flop output changing after the clk rise, and
    // PnR STA flagged the gated-clock hold check at -48 ns).
    reg ctrl_en_latched;
    /* verilator lint_off LATCH */
    // 5ac: DSP flops are synchronous-reset, so the gate must pass
    // clk while rst_n is low (ctrl_enable resets to 0 and would
    // otherwise leave the DSP chain unreset forever).
    always @* if (!clk) ctrl_en_latched = ctrl_enable | !rst_n;
    /* verilator lint_on LATCH */
    wire dsp_clk = clk & ctrl_en_latched;

    // ---- optional CIC decimators (819.2 kHz bitstream -> 6.4 kHz) ----
    wire        cic_valid;
    wire signed [17:0] v_dec, i_dec, in_dec;
    generate
        if (USE_CIC) begin : g_cic
            cic_decimator cic_v (.clk(clk), .rst_n(rst_n), .en(1'b1), .bit_in(v_bit),
                                 .sample_out(v_dec), .sample_valid(cic_valid));
            cic_decimator cic_i (.clk(clk), .rst_n(rst_n), .en(1'b1), .bit_in(i_bit),
                                 .sample_out(i_dec), .sample_valid());
            cic_decimator cic_n (.clk(clk), .rst_n(rst_n), .en(1'b1), .bit_in(in_bit),
                                 .sample_out(in_dec), .sample_valid());
        end else begin : g_nocic
            assign cic_valid = 1'b0;
            assign v_dec = 18'sd0; assign i_dec = 18'sd0; assign in_dec = 18'sd0;
        end
    endgenerate

    wire        s_valid = USE_CIC ? cic_valid : sample_valid;
    wire signed [17:0] s_v = USE_CIC ? v_dec : v_sample;
    wire signed [17:0] s_i = USE_CIC ? i_dec : i_sample;
    wire signed [17:0] s_n = USE_CIC ? in_dec : in_sample;
    assign dbg_sample_valid = s_valid & ctrl_enable;

    // ---- metrology DSP chain ----
    wire signed [63:0] p_sum, q_sum, v2_sum, i2_sum, in2_sum;
    wire [31:0] period_samples, q_count;
    wire        window_done;

    metrology_v4 #(.WINDOW(WINDOW), .QDELAY(32)) u_met (
        .clk(dsp_clk), .rst_n(rst_n),
        .sample_valid(s_valid & ctrl_enable),
        .v_sample(s_v), .i_sample(s_i), .in_sample(s_n),
        .p_sum(p_sum), .q_sum(q_sum), .v2_sum(v2_sum),
        .i2_sum(i2_sum), .in2_sum(in2_sum),
        .period_samples(period_samples), .q_count(q_count),
        .window_done(window_done));

    wire signed [63:0] p_cal_w;
    wire        creep_w, tamper_w, result_valid_w;

    meter_post_serial u_post (
        .clk(dsp_clk), .rst_n(rst_n),
        .window_done(window_done),
        .p_sum(p_sum), .i2_sum(i2_sum), .in2_sum(in2_sum),
        .gain_q14(gain_q14),
        .creep_thresh(creep_thresh), .tamper_thresh(tamper_thresh),
        .p_cal(p_cal_w), .creep_active(creep_w),
        .tamper_flag(tamper_w), .result_valid(result_valid_w));

    // ---- status / flags (sticky, firmware-cleared) ----
    reg        st_done, st_first, first_pending;
    reg        fl_creep, fl_tamper, fl_valid;
    wire signed [63:0] p_cal_lat = p_cal_w;

    always @(posedge clk) begin
        if (!rst_n) begin
            ctrl_enable <= 0; ctrl_hpf_en <= 0;
            gain_q14 <= 16'd16384;
            creep_thresh50 <= 0; tamper_thresh50 <= 0; creep_ovf <= 0; tamper_ovf <= 0;
            st_done <= 0; st_first <= 0; first_pending <= 1;
            fl_creep <= 0; fl_tamper <= 0; fl_valid <= 0;
            
        end else begin
            if (window_done) begin
                st_done <= 1;
                st_first <= first_pending;   // this window was the first?
                first_pending <= 0;
                fl_valid <= 0;               // new measurement cycle; the
                                             // post result re-sets it ~17
                                             // cycles later (fw/main.c
                                             // clears STATUS before
                                             // spinning on FLAGS.valid)
            end
            if (result_valid_w) begin
                fl_valid <= 1;
                fl_creep <= creep_w;
                fl_tamper <= tamper_w;
                
            end
            if (bus_req && bus_we) begin
                case (bus_addr)
                    8'h00: begin ctrl_enable <= bus_wdata[0]; ctrl_hpf_en <= bus_wdata[1]; end
                    8'h04: begin st_done <= 0; st_first <= 0; end // fw writes 0 to clear done only; FLAGS.valid is cleared by the next window_done
                    8'h48: gain_q14 <= bus_wdata[15:0];
                    8'h4C: creep_thresh50[31:0] <= bus_wdata;
                    8'h50: begin creep_thresh50[49:32] <= bus_wdata[17:0];
                                 creep_ovf <= |bus_wdata[31:18]; end
                    8'h54: tamper_thresh50[31:0] <= bus_wdata;
                    8'h58: begin tamper_thresh50[49:32] <= bus_wdata[17:0];
                                 tamper_ovf <= |bus_wdata[31:18]; end
                    default: ;
                endcase
            end
        end
    end

    assign irq_window = st_done;
    assign irq_result = fl_valid;

    // ---- read mux (offsets per fw/meter_regs.h) ----
    reg [31:0] rdata;
    always @* begin
        case (bus_addr)
            8'h00: rdata = {30'b0, ctrl_hpf_en, ctrl_enable};
            8'h04: rdata = {30'b0, st_first, st_done};
            8'h10: rdata = p_sum[31:0];
            8'h14: rdata = p_sum[63:32];
            8'h18: rdata = q_sum[31:0];
            8'h1C: rdata = q_sum[63:32];
            8'h20: rdata = v2_sum[31:0];
            8'h24: rdata = v2_sum[63:32];
            8'h28: rdata = i2_sum[31:0];
            8'h2C: rdata = i2_sum[63:32];
            8'h30: rdata = in2_sum[31:0];
            8'h34: rdata = in2_sum[63:32];
            8'h40: rdata = period_samples;
            8'h44: rdata = q_count;
            8'h48: rdata = {16'b0, gain_q14};
            8'h4C: rdata = creep_thresh[31:0];
            8'h50: rdata = creep_thresh[63:32];
            8'h54: rdata = tamper_thresh[31:0];
            8'h58: rdata = tamper_thresh[63:32];
            8'h5C: rdata = p_cal_lat[31:0];
            8'h60: rdata = p_cal_lat[63:32];
            8'h64: rdata = {29'b0, fl_valid, fl_tamper, fl_creep};
            default: rdata = 32'hDEADBEEF;
        endcase
    end
    assign bus_rdata = rdata;
endmodule
`default_nettype wire
