// Post-processing v2: calibration gain, creep suppression, tamper flag.
// Same ports/results as meter_post.v, but the 64x16 combinational gain
// multiplier (8,276 generic cells as written) is replaced by a bit-serial
// shift-add FSM: 16 cycles once per 2 s window is free at this rate.
// result_valid pulses 17 cycles after window_done.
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
    reg [3:0] bit_idx;
    reg signed [63:0] p_shift;    // p_sum << bit_idx, shifted each cycle
    reg signed [79:0] acc;        // partial product (64+16 bits)
    reg [15:0] gain_lat;
    reg [63:0] creep_lat, tamper_lat;
    reg [63:0] i_diff_abs_lat;

    // combinational next partial product (includes current bit)
    wire signed [79:0] acc_next = acc + (gain_lat[bit_idx] ?
                                       {{16{p_shift[63]}}, p_shift} : 80'sd0);
    wire signed [63:0] p_scaled_f = acc_next[77:14];  // == acc_next>>>14 truncated to 64b (gain~1.0 in Q14)
    wire [63:0] p_abs_f = p_scaled_f[63] ? -p_scaled_f : p_scaled_f;

    always @(posedge clk) begin
        if (!rst_n) begin
            busy<=0; bit_idx<=0; p_shift<=0; acc<=0; gain_lat<=0;
            creep_lat<=0; tamper_lat<=0; i_diff_abs_lat<=0;
            p_cal<=0; creep_active<=0; tamper_flag<=0; result_valid<=0;
        end else begin
            result_valid <= 0;
            if (!busy && window_done) begin
                p_shift <= p_sum;
                gain_lat <= gain_q14;
                creep_lat <= creep_thresh;
                tamper_lat <= tamper_thresh;
                i_diff_abs_lat <= ((i2_sum - in2_sum) < 0) ?
                                  -(i2_sum - in2_sum) : (i2_sum - in2_sum);
                acc <= 0; bit_idx <= 0; busy <= 1;
            end else if (busy) begin
                acc <= acc_next;
                p_shift <= {p_shift[62:0], 1'b0};
                if (bit_idx == 4'd15) begin
                    busy <= 0;
                    creep_active <= (p_abs_f < creep_lat);
                    p_cal <= (p_abs_f < creep_lat) ? 64'sd0 : p_scaled_f;
                    tamper_flag <= (i_diff_abs_lat > tamper_lat);
                    result_valid <= 1;
                end else bit_idx <= bit_idx + 1;
            end
        end
    end
endmodule
`default_nettype wire
