// droop_comp.v -- sinc3 CIC droop compensation, 3 channels
// (milestone 5au, queued at 5as: harmonic energy error -0.366%
// was partly sinc3 droop).
//
// The R=128 sinc3 CIC at 6.4 kHz output attenuates 0.9997 at
// 50 Hz but 0.964 at 550 Hz, 0.826 at 1.25 kHz and 0.467 at
// 2.45 kHz (49th harmonic). This block applies a 2nd-order IIR
// approximating the inverse droop to 2.5 kHz, identical on
// V / I-phase / I-neutral so per-harmonic V-I phase (hence
// active power) is preserved; only the common magnitude is
// corrected. Coefficients Q12, fitted by weighted least squares
// on log magnitude (adc/run_droop.py), b0 adjusted so
// sum(b) == sum(a) exactly: DC gain is exactly 1.
//   b = [5993, 3979, -92] / 4096
//   a = [4096, 4491, 1293] / 4096
// Combined CIC+comp magnitude error: <=0.031% to 500 Hz,
// <=0.14% to 1.5 kHz, <=1.6% to 2.45 kHz. Residual droop
// contribution to harmonic active-power error: -0.001%
// (was -0.083% uncompensated; the remaining -0.28% in the
// behavioural sim is flat modulator gain, removed by factory
// gain calibration). A 4th-order parallel-MAC version measured
// 0.115 mm2 and was rejected on PPA: its residual droop error
// (-0.00004%) buys nothing against the calibration term.
// Poles |z| = 0.562 (stable, settles in ~10 samples). Group
// delay at 50 Hz is common to all channels, so V-I phase is
// untouched. Gain at 3.2 kHz Nyquist is 2.14, so shaped
// quantisation noise near Nyquist is amplified -- the
// metrology accumulators average it; see adc/DROOP_RESULTS.md.
//
// PPA: ONE bit-serial MAC time-multiplexed over 3 channels x
// 5 terms x 13 coefficient bits = 195 mclk cycles per sample
// triple (budget 2048 mclk cycles at 6.4 kHz). A parallel
// 24x14 multiplier alone measured ~0.038 mm2 in this library;
// the serial form needs only a 38b adder + shift register.
// Internal y carries 4 fractional bits (measured: integer-y
// feedback limit-cycles +/-6 counts at DC; 4 frac bits settle
// exactly), is bounded by sum|h| = 2.53x FS for bounded input,
// and feedback uses the unsaturated value clamped at ~4x FS;
// the 18b output saturates, never wraps, and pulses sat.
//
// Datapath registers have NO reset (async-reset FFs cost
// 81 um2 vs 44 um2 in gf180mcu_as_sc_mcu7t3v3). Instead the
// FSM runs 2 dummy zero-input samples after reset release to
// flush the histories to known zeros (operand forced to 0,
// ~420 mclk cycles = 32 us, done before the first real sample
// at 156 us); out_valid never pulses for dummy samples.
//
// Domain: mclk, between the CIC decimators and the CDC hold
// registers in chip_top. in_valid = cic_valid (1 mclk pulse);
// out_valid pulses ~212 mclk cycles (16 us) later, still
// ~140 us before the next sample, so CDC timing is unchanged.
`default_nettype none
module droop_comp (
    input  wire               clk,       // mclk (13.1072 MHz)
    input  wire               rst_n,     // mclk-domain, async assert
    input  wire               in_valid,  // cic_valid pulse
    input  wire signed [17:0] v_in,
    input  wire signed [17:0] i_in,
    input  wire signed [17:0] n_in,
    output reg                out_valid,
    output reg  signed [17:0] v_out,
    output reg  signed [17:0] i_out,
    output reg  signed [17:0] n_out,
    output reg                sat        // any channel saturated
);
    // histories: xh[c][k] = x[n-1-k], yh[c][k] = y[n-1-k] (counts<<4)
    reg signed [17:0] xh [0:2][0:1];
    reg signed [23:0] yh [0:2][0:1];
    reg signed [17:0] x_cur [0:2];
    reg signed [23:0] y_new [0:2];

    reg        busy;
    reg [1:0]  flush;           // dummy samples remaining after reset
    reg [3:0]  term_idx;        // 0..14 (ch*5+term), 15 = commit
    reg [3:0]  bit_idx;         // 0 = load, 1..13 = coeff bits
    reg signed [37:0] acc;
    reg signed [37:0] shifted;  // operand << bit position
    reg [12:0] coeff_mag;
    reg        coeff_neg;

    wire [1:0] ch   = (term_idx < 5)  ? 2'd0 :
                      (term_idx < 10) ? 2'd1 : 2'd2;
    wire [2:0] term = (term_idx < 5)  ? term_idx[2:0] :
                      (term_idx < 10) ? (term_idx - 4'd5) :
                                        (term_idx - 4'd10);

    // coefficient (sign/magnitude) + operand mux
    reg [12:0] coeff_mag_mux;
    reg        coeff_neg_mux;
    reg signed [23:0] operand;
    always @* begin
        case (term)
            3'd0: begin coeff_mag_mux = 13'd5993; coeff_neg_mux = 1'b0;
                        operand = {{2{x_cur[ch][17]}}, x_cur[ch], 4'b0000}; end
            3'd1: begin coeff_mag_mux = 13'd3979; coeff_neg_mux = 1'b0;
                        operand = {{2{xh[ch][0][17]}}, xh[ch][0], 4'b0000}; end
            3'd2: begin coeff_mag_mux = 13'd92;   coeff_neg_mux = 1'b1;
                        operand = {{2{xh[ch][1][17]}}, xh[ch][1], 4'b0000}; end
            3'd3: begin coeff_mag_mux = 13'd4491; coeff_neg_mux = 1'b1;
                        operand = yh[ch][0]; end
            default: begin coeff_mag_mux = 13'd1293; coeff_neg_mux = 1'b1;
                        operand = yh[ch][1]; end
        endcase
        if (flush != 2'd0) operand = 24'sd0;
    end

    wire signed [37:0] addend = coeff_neg ? -shifted : shifted;
    wire signed [37:0] acc_next =
        acc + (coeff_mag[0] ? addend : 38'sd0);
    // round-to-nearest, >>12 (Q12 coefficients); y in counts<<4
    wire signed [37:0] y_round = (acc_next + 38'sd2048) >>> 12;
    wire signed [23:0] y_clamp = (y_round > 38'sd8388607)  ? 24'sd8388607 :
                                 (y_round < -38'sd8388608) ? -24'sd8388608 :
                                 y_round[23:0];

    // y is counts<<4: round to counts, then saturate to 18b
    function signed [17:0] sat18;
        input signed [23:0] y;
        reg signed [23:0] yr;
        begin
            yr = (y + 24'sd8) >>> 4;
            sat18 = (yr > 24'sd131071)  ? 18'sd131071 :
                    (yr < -24'sd131072) ? -18'sd131072 : yr[17:0];
        end
    endfunction
    function is_sat;
        input signed [23:0] y;
        reg signed [23:0] yr;
        begin
            yr = (y + 24'sd8) >>> 4;
            is_sat = (yr > 24'sd131071) || (yr < -24'sd131072);
        end
    endfunction

    integer c;
    // Control: async-assert reset (mclk domain, 5ac convention).
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            busy <= 1'b0; term_idx <= 4'd0; bit_idx <= 4'd0;
            out_valid <= 1'b0; flush <= 2'd2;
        end else begin
            out_valid <= 1'b0;
            if (!busy) begin
                if (flush != 2'd0 || in_valid) begin
                    term_idx <= 4'd0; bit_idx <= 4'd0; busy <= 1'b1;
                end
            end else if (term_idx < 4'd15) begin
                if (bit_idx == 4'd13) begin
                    bit_idx <= 4'd0;
                    term_idx <= term_idx + 4'd1;
                end else begin
                    bit_idx <= bit_idx + 4'd1;
                end
            end else begin
                if (flush != 2'd0)
                    flush <= flush - 2'd1;
                else
                    out_valid <= 1'b1;
                busy <= 1'b0;
            end
        end
    end

    // Datapath: no reset (see header); flush samples zero it.
    always @(posedge clk) begin
        if (!busy && (flush != 2'd0 || in_valid)) begin
            x_cur[0] <= (flush != 2'd0) ? 18'sd0 : v_in;
            x_cur[1] <= (flush != 2'd0) ? 18'sd0 : i_in;
            x_cur[2] <= (flush != 2'd0) ? 18'sd0 : n_in;
            acc <= 38'sd0;
        end else if (busy && term_idx < 4'd15) begin
            if (bit_idx == 4'd0) begin
                shifted <= {{14{operand[23]}}, operand};
                coeff_mag <= coeff_mag_mux;
                coeff_neg <= coeff_neg_mux;
            end else begin
                acc <= acc_next;
                shifted <= shifted <<< 1;
                coeff_mag <= coeff_mag >> 1;
                if (bit_idx == 4'd13 && term == 3'd4) begin
                    y_new[ch] <= y_clamp;
                    acc <= 38'sd0;
                end
            end
        end else if (busy) begin
            for (c = 0; c < 3; c = c + 1) begin
                xh[c][1] <= xh[c][0]; xh[c][0] <= x_cur[c];
                yh[c][1] <= yh[c][0]; yh[c][0] <= y_new[c];
            end
            v_out <= sat18(y_new[0]);
            i_out <= sat18(y_new[1]);
            n_out <= sat18(y_new[2]);
            sat <= is_sat(y_new[0]) | is_sat(y_new[1]) |
                   is_sat(y_new[2]);
        end
    end
endmodule
`default_nettype wire
