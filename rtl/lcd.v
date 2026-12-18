// Segment LCD driver (milestone 5t) for the GF180MCU smart-meter SoC.
// Role: the meter display -- typically 6-8 seven-segment digits plus
// annunciators (kWh, tamper, relay, battery) required by IS 16444.
// 4 COM x 32 SEG = 128 segments covers 16 digits in the fw glass map
// (fw/lcd_regs.h) or 8 digits + 64 annunciator segments.
//
// Drive scheme: 1/4 duty, AC polarity flips every half frame so each
// segment sees zero net DC over a full frame (8 phases: COM0..3 at
// pol=0, then COM0..3 at pol=1) -- DC across an LCD segment destroys
// it, so this is a correctness feature, not a nicety. seg_out carries
// pixel XOR polarity and com_out is one-hot phase; the multi-level
// bias waveforms (1/3-bias ladder) are generated in the pad ring /
// analog mux from these logic signals, exactly as the modulator's
// Vcm/DAC levels live in the analog block. Keeping the bias network
// out of the digital core is the PPA choice: this block is a 128-bit
// framebuffer + phase counter, toggling at frame rate only.
//
// Features: programmable phase divider (frame = fclk/((DIV+1)*8),
// 64 Hz at DIV=19530 @10 MHz), all-on glass test, blink (blank
// alternate 2^N-frame periods, for tamper/prepaid-low alerts),
// frame-complete pending + IRQ (cpu mip[22]) so firmware updates the
// framebuffer tear-free once per frame and otherwise sleeps.
// No shadow framebuffer (128 FFs saved, PPA): firmware writes on the
// frame IRQ, during COM0/pol0, so tearing is not visible in practice.
// Disabled (CTRL.en=0): com_out=0, seg_out=0 (blank, no DC stress).
//
// MMIO: 64-byte window at 0x4000_0400 (soc_full decode), word regs:
//   0 CTRL   [0]en [1]irq_en [2]blink_en [3]all_on [7:4]blink_shift
//   1 DIV    [15:0] clocks per COM phase minus 1
//   2 STATUS [0]frame_pend (W1C) [2:1]com [3]pol [4]blink_phase
//            [23:8]frame_count
//   3 RSVD   reads 0
//   4..7 FB0..FB3  segment bits for COM0..COM3 (bit s = SEG s)
`default_nettype none
module lcd (
    input  wire        clk,
    input  wire        rst_n,
    output wire [3:0]  com_out,       // one-hot COM phase (0 = disabled)
    output wire [31:0] seg_out,       // pixel XOR polarity, per SEG pin
    output wire        pol_out,       // AC polarity of current half frame
    input  wire        bus_req,       // true load/store strobe (S_MEM)
    input  wire        bus_we,
    input  wire [5:2]  bus_addr,      // word index in the 64 B window
    input  wire [31:0] bus_wdata,
    output reg  [31:0] bus_rdata,
    output wire        irq
);
    reg        ctrl_en, irq_en, blink_en, all_on;
    reg [3:0]  blink_shift;
    reg [15:0] div_reg;
    reg        frame_pend;
    reg [31:0] fb [0:3];

    reg [15:0] div_cnt;
    reg [2:0]  phase;                 // [2]=polarity, [1:0]=COM
    reg [15:0] frame_cnt;

    wire [1:0] com = phase[1:0];
    wire       pol = phase[2];
    // blink_phase toggles every 2^blink_shift frames (frame_cnt bit)
    wire blink_phase = blink_en & frame_cnt[blink_shift];

    wire [31:0] pixels = all_on ? 32'hFFFF_FFFF :
                         blink_phase ? 32'd0 : fb[com];
    assign com_out = ctrl_en ? (4'b0001 << com) : 4'b0000;
    assign seg_out = ctrl_en ? (pixels ^ {32{pol}}) : 32'd0;
    assign pol_out = ctrl_en & pol;
    assign irq = frame_pend & irq_en;

    wire bus_wr = bus_req & bus_we;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            ctrl_en <= 1'b0; irq_en <= 1'b0;
            blink_en <= 1'b0; all_on <= 1'b0; blink_shift <= 4'd5;
            div_reg <= 16'd19530;     // 64 Hz frame @ 10 MHz
            frame_pend <= 1'b0;
            fb[0] <= 32'd0; fb[1] <= 32'd0; fb[2] <= 32'd0; fb[3] <= 32'd0;
            div_cnt <= 16'd0; phase <= 3'd0; frame_cnt <= 16'd0;
        end else begin
            // ---- scan engine ----
            if (ctrl_en) begin
                if (div_cnt == div_reg) begin
                    div_cnt <= 16'd0;
                    phase <= phase + 3'd1;
                    if (phase == 3'd7) begin   // full AC frame done
                        frame_cnt <= frame_cnt + 16'd1;
                        frame_pend <= 1'b1;
                    end
                end else begin
                    div_cnt <= div_cnt + 16'd1;
                end
            end else begin
                div_cnt <= 16'd0;
                phase <= 3'd0;
            end
            // ---- MMIO writes (frame_pend set above wins over W1C
            // only if both land same cycle; W1C below is later in
            // this block, so guard it: a fresh frame must not be lost)
            if (bus_wr) begin
                case (bus_addr)
                    4'd0: begin
                        ctrl_en     <= bus_wdata[0];
                        irq_en      <= bus_wdata[1];
                        blink_en    <= bus_wdata[2];
                        all_on      <= bus_wdata[3];
                        blink_shift <= bus_wdata[7:4];
                    end
                    4'd1: div_reg <= bus_wdata[15:0];
                    4'd2: if (bus_wdata[0] && !(ctrl_en &&
                              div_cnt == div_reg && phase == 3'd7))
                              frame_pend <= 1'b0;
                    4'd4: fb[0] <= bus_wdata;
                    4'd5: fb[1] <= bus_wdata;
                    4'd6: fb[2] <= bus_wdata;
                    4'd7: fb[3] <= bus_wdata;
                    default: ;
                endcase
            end
        end
    end

    always @* begin
        case (bus_addr)
            4'd0: bus_rdata = {24'd0, blink_shift, all_on, blink_en,
                               irq_en, ctrl_en};
            4'd1: bus_rdata = {16'd0, div_reg};
            4'd2: bus_rdata = {8'd0, frame_cnt, 3'd0, blink_phase,
                               pol, com, frame_pend};
            4'd4: bus_rdata = fb[0];
            4'd5: bus_rdata = fb[1];
            4'd6: bus_rdata = fb[2];
            4'd7: bus_rdata = fb[3];
            default: bus_rdata = 32'd0;
        endcase
    end
endmodule
`default_nettype wire
