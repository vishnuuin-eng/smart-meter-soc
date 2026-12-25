// TRNG digital core (milestone 5al) for the GF180MCU smart-meter SoC.
//
// Why: 5ak wired HLS StoC challenges to an AES-CTR DRBG keyed by a
// provisioned seed. That never repeats across reboots, but its
// unpredictability rests entirely on seed secrecy -- there was no
// true entropy source on chip. This block is that source's digital
// half: it samples the ring-oscillator XOR output (rtl/ro_entropy.v),
// runs continuous health tests, debiases, and serves 32-bit words
// that firmware uses to RESEED the DRBG (fw/sec_store.c
// sec_rng_reseed). It is deliberately not a direct key generator:
// output is reseed material mixed under the provisioned seed, so a
// mediocre-but-live entropy source still strictly adds security,
// and a dead one is caught by the health tests and ignored.
//
// Health tests (SP 800-90B shaped, thresholds are sanity limits,
// NOT a 90B entropy validation -- that needs silicon data):
//   - Repetition count: 32 identical consecutive raw bits = fail
//     (stuck RO / shorted sampler). At p=0.5 false-alarm ~2^-31
//     per run start; a live jitter source never gets near it.
//   - Adaptive proportion: ones count in each 512-sample window
//     must stay in [112, 400] (catches gross bias p>~0.8).
//   - Transition count: transitions in each 512 window must stay
//     in [112, 400]. Von Neumann debiasing silently turns a
//     perfectly alternating stream into constant output, and a
//     strongly correlated stream into low-entropy output; neither
//     RCT nor APT sees that. This test does.
//   - Startup: first 1024 raw samples (2 windows) are discarded;
//     data_ready only asserts after both windows pass.
// On any failure: sticky fail, FIFO + shift register zeroized,
// sampling stops, irq if enabled. Firmware must disable, clear
// fail, and re-enable to retry; the DRBG keeps running on the
// provisioned seed meanwhile (fail-operational for metering,
// fail-closed for claiming fresh entropy).
//
// Conditioning: von Neumann pair debias (01->0, 10->1, 00/11 drop).
// At raw p=0.5 yield is 0.25 output bits/raw bit; a 16 B reseed
// needs ~512 raw samples past startup. Sampling is decimated by
// 2^DIV_LOG2 sysclks (default 16: 625 ksample/s at 10 MHz, RO
// jitter accumulates between samples; ROs only run while enabled,
// so average power is ~zero -- see fw/TRNG_RESULTS.md).
//
// MMIO: 64-byte window at 0x4000_0700 (soc_full decode), word
// registers, bus_addr[5:2] selects.
//   0x00 CTRL (W) / STATUS (R)
//        W: bit0 enable, bit1 irq_en, bit2 clear_fail
//           (clear_fail only honoured while enable=0)
//        R: bit0 enabled, bit1 startup_done, bit2 data_ready
//           (FIFO non-empty), bit3 fail (sticky), bit4 overflow
//           (sticky, word dropped because FIFO full),
//           bits[7:5] fifo_level, bit8 irq_en
//   0x04 DATA (R, pops FIFO; reads 0 when empty)
//   0x08 RAW_TOTAL (R) raw samples since enable (wraps)
//   0x0C HEALTH (R) last completed window: bits[9:0] ones count,
//        bits[19:10] transition count, bits[31:20] windows done
//        (saturating) -- silicon characterisation readout.
// IRQ (level): irq_en & (data_ready | fail) -> cpu mip[25].
`default_nettype none
module trng #(
    parameter DIV_LOG2 = 4        // sample every 2^DIV_LOG2 clks
) (
    input  wire        clk,
    input  wire        rst_n,     // synchronous, active low (5ac)
    input  wire        raw_bit,   // async RO XOR output
    output wire        ro_enable, // run the ring oscillators
    input  wire        bus_req,   // true load/store strobe (S_MEM)
    input  wire        bus_we,
    input  wire [5:2]  bus_addr,  // word index in the 64 B window
    input  wire [31:0] bus_wdata,
    output reg  [31:0] bus_rdata,
    output wire        irq
);
    reg        enable, irq_en, fail, overflow, startup_done;
    reg [1:0]  sync;              // raw_bit synchroniser
    reg [DIV_LOG2-1:0] div_cnt;
    reg        prev_bit, have_prev;
    reg [5:0]  run_len;           // RCT consecutive-same count
    reg [8:0]  win_cnt;           // samples in current window (0..511)
    reg [9:0]  win_ones, win_trans;
    reg [9:0]  last_ones, last_trans;
    reg [11:0] windows_done;
    reg [31:0] raw_total;
    reg        vn_first, vn_have; // von Neumann pair state
    reg [31:0] shift_reg;
    reg [4:0]  shift_cnt;         // bits collected toward a word
    reg [31:0] fifo [0:3];
    reg [1:0]  fifo_rd, fifo_wr;
    reg [2:0]  fifo_level;

    assign ro_enable = enable & ~fail;
    wire data_ready = (fifo_level != 3'd0);
    assign irq = irq_en & (data_ready | fail);

    wire bus_wr = bus_req & bus_we;
    wire bus_rd = bus_req & ~bus_we;
    wire fifo_pop = bus_rd & (bus_addr == 4'd1) & data_ready;

    wire sample_tick = enable & ~fail &
                       (div_cnt == {DIV_LOG2{1'b1}});
    wire sbit = sync[1];

    // Window-end health evaluation, including the current sample.
    wire [9:0] ones_now  = win_ones  + (sbit ? 10'd1 : 10'd0);
    wire [9:0] trans_now = win_trans +
                 ((have_prev & (sbit != prev_bit)) ? 10'd1 : 10'd0);
    wire win_end = sample_tick & (win_cnt == 9'd511);
    wire win_bad = (ones_now < 10'd112) | (ones_now > 10'd400) |
                   (trans_now < 10'd112) | (trans_now > 10'd400);
    wire rct_bad = sample_tick & have_prev & (sbit == prev_bit) &
                   (run_len == 6'd31);   // this sample is the 32nd
    wire health_bad = rct_bad | (win_end & win_bad);

    // Von Neumann output bit (only past startup).
    wire vn_pair = sample_tick & vn_have & (sbit != vn_first);
    wire vn_bit  = vn_first;             // 01->0, 10->1
    wire word_done = vn_pair & startup_done & (shift_cnt == 5'd31);
    wire fifo_push = word_done & (fifo_level != 3'd4);
    wire word_drop = word_done & (fifo_level == 3'd4);

    always @* begin
        case (bus_addr)
            4'd0: bus_rdata = {23'd0, irq_en, fifo_level, overflow,
                               fail, data_ready, startup_done, enable};
            4'd1: bus_rdata = data_ready ? fifo[fifo_rd] : 32'd0;
            4'd2: bus_rdata = raw_total;
            4'd3: bus_rdata = {windows_done, last_trans, last_ones};
            default: bus_rdata = 32'd0;
        endcase
    end

    always @(posedge clk) begin
        if (!rst_n) begin
            enable <= 1'b0; irq_en <= 1'b0; fail <= 1'b0;
            overflow <= 1'b0; startup_done <= 1'b0;
            sync <= 2'b00; div_cnt <= {DIV_LOG2{1'b0}};
            prev_bit <= 1'b0; have_prev <= 1'b0; run_len <= 6'd0;
            win_cnt <= 9'd0; win_ones <= 10'd0; win_trans <= 10'd0;
            last_ones <= 10'd0; last_trans <= 10'd0;
            windows_done <= 12'd0; raw_total <= 32'd0;
            vn_first <= 1'b0; vn_have <= 1'b0;
            shift_reg <= 32'd0; shift_cnt <= 5'd0;
            fifo_rd <= 2'd0; fifo_wr <= 2'd0; fifo_level <= 3'd0;
        end else begin
            sync <= {sync[0], raw_bit};

            // ---- CTRL write ----
            if (bus_wr & (bus_addr == 4'd0)) begin
                irq_en <= bus_wdata[1];
                if (bus_wdata[0] & ~enable) begin
                    // fresh start: full startup test, clean state
                    enable <= 1'b1; fail <= 1'b0; overflow <= 1'b0;
                    startup_done <= 1'b0;
                    div_cnt <= {DIV_LOG2{1'b0}};
                    have_prev <= 1'b0; run_len <= 6'd0;
                    win_cnt <= 9'd0; win_ones <= 10'd0;
                    win_trans <= 10'd0; windows_done <= 12'd0;
                    raw_total <= 32'd0; vn_have <= 1'b0;
                    shift_reg <= 32'd0; shift_cnt <= 5'd0;
                    fifo_rd <= 2'd0; fifo_wr <= 2'd0;
                    fifo_level <= 3'd0;
                end else if (~bus_wdata[0] & enable) begin
                    enable <= 1'b0; startup_done <= 1'b0;
                    shift_reg <= 32'd0; shift_cnt <= 5'd0;
                    fifo_rd <= 2'd0; fifo_wr <= 2'd0;
                    fifo_level <= 3'd0;   // zeroize on disable
                end else if (~bus_wdata[0] & bus_wdata[2]) begin
                    fail <= 1'b0; overflow <= 1'b0;
                end
            end

            // ---- FIFO pop (DATA read) ----
            if (fifo_pop) fifo_rd <= fifo_rd + 2'd1;
            case ({fifo_push, fifo_pop})
                2'b10: fifo_level <= fifo_level + 3'd1;
                2'b01: fifo_level <= fifo_level - 3'd1;
                default: ;
            endcase
            if (fifo_push) begin
                fifo[fifo_wr] <= {shift_reg[30:0], vn_bit};
                fifo_wr <= fifo_wr + 2'd1;
            end
            if (word_drop) overflow <= 1'b1;

            // ---- sampling + health + conditioning ----
            if (enable & ~fail) begin
                div_cnt <= div_cnt + 1'b1;
                if (sample_tick) begin
                    raw_total <= raw_total + 32'd1;
                    prev_bit <= sbit; have_prev <= 1'b1;
                    if (have_prev & (sbit == prev_bit))
                        run_len <= run_len + 6'd1;
                    else
                        run_len <= 6'd1;

                    if (win_end) begin
                        last_ones <= ones_now;
                        last_trans <= trans_now;
                        win_cnt <= 9'd0; win_ones <= 10'd0;
                        win_trans <= 10'd0;
                        if (windows_done != 12'hFFF)
                            windows_done <= windows_done + 12'd1;
                        if (windows_done >= 12'd1)
                            startup_done <= 1'b1;  // 2 windows passed
                    end else begin
                        win_cnt <= win_cnt + 9'd1;
                        win_ones <= ones_now;
                        win_trans <= trans_now;
                    end

                    // von Neumann pairs (discarded during startup)
                    if (!vn_have) begin
                        vn_first <= sbit; vn_have <= 1'b1;
                    end else begin
                        vn_have <= 1'b0;
                        if (vn_pair & startup_done) begin
                            shift_reg <= {shift_reg[30:0], vn_bit};
                            shift_cnt <= word_done ? 5'd0
                                                   : shift_cnt + 5'd1;
                        end
                    end

                    if (health_bad) begin
                        fail <= 1'b1; startup_done <= 1'b0;
                        shift_reg <= 32'd0; shift_cnt <= 5'd0;
                        fifo_rd <= 2'd0; fifo_wr <= 2'd0;
                        fifo_level <= 3'd0;   // zeroize on fail
                    end
                end
            end
        end
    end
endmodule
`default_nettype wire
