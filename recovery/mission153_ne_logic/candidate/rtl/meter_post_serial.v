// Post-processing v2: calibration gain, creep suppression, tamper flag.
// Same ports/results as meter_post.v, but the 64x16 combinational gain
// multiplier (8,276 generic cells as written) is replaced by a bit-serial
// shift-add FSM: 16 cycles once per 2 s window is free at this rate.
// result_valid pulses 17 cycles after window_done.
//
// Mission153 Tier1 (candidate-isolated): p_sum is a 49-bit window sum
// (metrology_v4 meter49b, sign-extended to 64b), so the datapath is
// 49/65-bit and the creep/tamper threshold + i_diff latch banks are
// dropped (tamper decided at load; creep compares live creep_thresh --
// firmware must not write creep_thresh during the 17-cycle compute).
// NOTE: the rtl_audit post_narrow_delatch prototype shifted a 49-bit
// p_shift left per gain bit, which truncates p<<k and is WRONG at
// full-scale p (measured p=2^47, gain=1.0 -> p_cal=0). This version
// uses MSB-first Horner instead: acc = (acc<<1) + (gain_bit ? p : 0),
// exact for every 16-bit gain and 49-bit p (|p*gain| < 2^64 fits the
// signed 65-bit acc), with no p_shift register at all.
`default_nettype none
module meter_post_serial (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        window_done,
    input  wire signed [63:0] p_sum,
    input  wire signed [63:0] i2_sum,
    input  wire signed [63:0] in2_sum,
    input  wire [15:0] gain_q14,          // calibration gain
    input  wire [63:0] creep_thresh,      // min |p_sum| to count energy
    input  wire [63:0] tamper_thresh,     // min |i2-in2| to flag tamper
    output reg  signed [63:0] p_cal,
    output reg         creep_active,
    output reg         tamper_flag,
    output reg         result_valid
);
    reg busy;
    reg [3:0] bit_idx;                    // counts 15..0 (MSB first)
    reg signed [48:0] p_lat;
    reg signed [64:0] acc;                // Horner partial product
    reg [15:0] gain_lat;
    reg tamper_lat;

    // combinational next partial product (includes current bit)
    wire signed [64:0] acc_next = (acc <<< 1) +
        (gain_lat[bit_idx] ? {{16{p_lat[48]}}, p_lat} : 65'sd0);
    wire signed [63:0] p_scaled_f = {{13{acc_next[64]}}, acc_next[64:14]};
    wire [63:0] p_abs_f = p_scaled_f[63] ? -p_scaled_f : p_scaled_f;

    always @(posedge clk) begin
        if (!rst_n) begin
            busy<=0; bit_idx<=0; p_lat<=0; acc<=0; gain_lat<=0;
            tamper_lat<=0;
            p_cal<=0; creep_active<=0; tamper_flag<=0; result_valid<=0;
        end else begin
            result_valid <= 0;
            if (!busy && window_done) begin
                p_lat <= p_sum[48:0];
                gain_lat <= gain_q14;
                tamper_lat <= (((i2_sum-in2_sum)<0) ? -(i2_sum-in2_sum)
                                                    :  (i2_sum-in2_sum))
                              > tamper_thresh;
                acc <= 0; bit_idx <= 4'd15; busy <= 1;
            end else if (busy) begin
                acc <= acc_next;
                if (bit_idx == 4'd0) begin
                    busy <= 0;
                    creep_active <= (p_abs_f < creep_thresh);
                    p_cal <= (p_abs_f < creep_thresh) ? 64'sd0 : p_scaled_f;
                    tamper_flag <= tamper_lat;
                    result_valid <= 1;
                end else bit_idx <= bit_idx - 4'd1;
            end
        end
    end
endmodule
`default_nettype wire
