// Single-phase metrology energy engine (GF180MCU smart meter SoC)
// Inputs: signed 18-bit V and I samples (post sigma-delta decimation),
// one sample pair per sample_valid pulse (e.g. 6400 Hz = 128/cycle @50Hz).
// Accumulates over a window of WINDOW samples, then latches:
//   p_sum  : sum(v*i)          -> active power / energy
//   v2_sum : sum(v*v)          -> Vrms
//   i2_sum : sum(i*i)          -> Irms
// Scaling/calibration handled by CPU firmware (PPA: keep HW minimal).
`default_nettype none
module metrology_engine #(
    parameter WINDOW = 12800  // 2 s at 6400 Hz
) (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        sample_valid,
    input  wire signed [17:0] v_sample,
    input  wire signed [17:0] i_sample,
    output reg  signed [63:0] p_sum,
    output reg  signed [63:0] v2_sum,
    output reg  signed [63:0] i2_sum,
    output reg         window_done
);
    reg signed [63:0] p_acc, v2_acc, i2_acc;
    reg [31:0] count;

    wire signed [35:0] p_prod  = v_sample * i_sample;
    wire signed [35:0] v2_prod = v_sample * v_sample;
    wire signed [35:0] i2_prod = i_sample * i_sample;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            p_acc <= 0; v2_acc <= 0; i2_acc <= 0; count <= 0;
            p_sum <= 0; v2_sum <= 0; i2_sum <= 0; window_done <= 0;
        end else begin
            window_done <= 0;
            if (sample_valid) begin
                if (count == WINDOW-1) begin
                    p_sum  <= p_acc  + p_prod;
                    v2_sum <= v2_acc + v2_prod;
                    i2_sum <= i2_acc + i2_prod;
                    p_acc <= 0; v2_acc <= 0; i2_acc <= 0; count <= 0;
                    window_done <= 1;
                end else begin
                    p_acc  <= p_acc  + p_prod;
                    v2_acc <= v2_acc + v2_prod;
                    i2_acc <= i2_acc + i2_prod;
                    count  <= count + 1;
                end
            end
        end
    end
endmodule
`default_nettype wire
