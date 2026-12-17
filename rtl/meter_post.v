// Post-processing: calibration gain, creep suppression, tamper flag.
// Firmware writes gain (Q2.14, 16384 = 1.0) and thresholds; HW applies
// on window_done. PPA: one multiplier reused, evaluated once/window.
`default_nettype none
module meter_post (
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
    wire signed [79:0] scaled = p_sum * $signed({1'b0, gain_q14});
    wire signed [63:0] p_scaled = scaled >>> 14;
    wire [63:0] p_abs = p_scaled[63] ? -p_scaled : p_scaled;
    wire signed [63:0] i_diff = i2_sum - in2_sum;
    wire [63:0] i_diff_abs = i_diff[63] ? -i_diff : i_diff;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            p_cal<=0; creep_active<=0; tamper_flag<=0; result_valid<=0;
        end else begin
            result_valid <= 0;
            if (window_done) begin
                creep_active <= (p_abs < creep_thresh);
                p_cal <= (p_abs < creep_thresh) ? 64'sd0 : p_scaled;
                tamper_flag <= (i_diff_abs > tamper_thresh);
                result_valid <= 1;
            end
        end
    end
endmodule
`default_nettype wire
