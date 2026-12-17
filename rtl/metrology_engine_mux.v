// Metrology engine v2: one shared multiplier, time-multiplexed.
// Sample rate (6.4 kHz) << clock (MHz), so 3 cycles/sample is free.
// PPA: ~3x smaller than parallel version.
`default_nettype none
module metrology_engine_mux #(
    parameter WINDOW = 12800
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
    reg [1:0] phase;
    reg signed [17:0] v_r, i_r;
    reg busy;

    wire signed [17:0] mul_a = (phase == 2'd2) ? i_r : v_r;
    wire signed [17:0] mul_b = (phase == 2'd0) ? i_r :
                               (phase == 2'd1) ? v_r : i_r;
    wire signed [35:0] prod = mul_a * mul_b;

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            p_acc<=0; v2_acc<=0; i2_acc<=0; count<=0; phase<=0; busy<=0;
            p_sum<=0; v2_sum<=0; i2_sum<=0; window_done<=0; v_r<=0; i_r<=0;
        end else begin
            window_done <= 0;
            if (!busy && sample_valid) begin
                v_r <= v_sample; i_r <= i_sample; phase <= 0; busy <= 1;
            end else if (busy) begin
                case (phase)
                    2'd0: p_acc  <= p_acc  + prod;
                    2'd1: v2_acc <= v2_acc + prod;
                    2'd2: i2_acc <= i2_acc + prod;
                    default: ;
                endcase
                if (phase == 2'd2) begin
                    busy <= 0;
                    if (count == WINDOW-1) begin
                        p_sum  <= p_acc;
                        v2_sum <= v2_acc;
                        i2_sum <= i2_acc + prod;
                        p_acc<=0; v2_acc<=0; i2_acc<=0; count<=0;
                        window_done <= 1;
                    end else begin
                        count <= count + 1;
                    end
                end else begin
                    phase <= phase + 1;
                end
            end
        end
    end
endmodule
`default_nettype wire
