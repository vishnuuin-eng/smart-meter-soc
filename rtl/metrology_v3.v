// Metrology engine v3: active + reactive power, Vrms/Irms sums,
// frequency (zero-crossing period), anti-tamper (neutral vs phase I).
// One shared multiplier, 5 phases/sample. 128 samples/cycle @50Hz,
// quarter-cycle delay = 32 samples for reactive power.
`default_nettype none
module metrology_v3 #(
    parameter WINDOW = 12800,
    parameter QDELAY = 32
) (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        sample_valid,
    input  wire signed [17:0] v_sample,
    input  wire signed [17:0] i_sample,
    input  wire signed [17:0] in_sample,   // neutral current
    output reg  signed [63:0] p_sum,
    output reg  signed [63:0] q_sum,
    output reg  signed [63:0] v2_sum,
    output reg  signed [63:0] i2_sum,
    output reg  signed [63:0] in2_sum,
    output reg  [31:0] period_samples,     // samples per mains cycle
    output reg         window_done
);
    reg signed [63:0] p_acc,q_acc,v2_acc,i2_acc,in2_acc;
    reg [31:0] count;
    reg [2:0] phase;
    reg signed [17:0] v_r,i_r,in_r;
    reg busy;
    reg signed [17:0] vdelay [0:QDELAY-1];
    reg [5:0] dptr;
    reg signed [17:0] v_q;
    reg signed [17:0] v_prev;
    reg [31:0] since_zc;

    wire signed [17:0] mul_a = (phase==3'd0)? v_r :
                               (phase==3'd1)? v_q :
                               (phase==3'd2)? v_r :
                               (phase==3'd3)? i_r : in_r;
    wire signed [17:0] mul_b = (phase==3'd0)? i_r :
                               (phase==3'd1)? i_r :
                               (phase==3'd2)? v_r :
                               (phase==3'd3)? i_r : in_r;
    wire signed [35:0] prod = mul_a * mul_b;

    integer k;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            p_acc<=0;q_acc<=0;v2_acc<=0;i2_acc<=0;in2_acc<=0;
            count<=0;phase<=0;busy<=0;dptr<=0;v_q<=0;v_prev<=0;
            since_zc<=0;period_samples<=0;window_done<=0;
            p_sum<=0;q_sum<=0;v2_sum<=0;i2_sum<=0;in2_sum<=0;
            v_r<=0;i_r<=0;in_r<=0;
            for(k=0;k<QDELAY;k=k+1) vdelay[k]<=0;
        end else begin
            window_done <= 0;
            if (!busy && sample_valid) begin
                v_r<=v_sample; i_r<=i_sample; in_r<=in_sample;
                v_q <= vdelay[dptr];
                vdelay[dptr] <= v_sample;
                dptr <= (dptr==QDELAY-1)? 0 : dptr+1;
                // frequency: rising zero crossing of voltage
                if (v_prev < 0 && v_sample >= 0) begin
                    period_samples <= since_zc + 1;
                    since_zc <= 0;
                end else begin
                    since_zc <= since_zc + 1;
                end
                v_prev <= v_sample;
                phase <= 0; busy <= 1;
            end else if (busy) begin
                case (phase)
                    3'd0: p_acc   <= p_acc   + prod;
                    3'd1: q_acc   <= q_acc   + prod;
                    3'd2: v2_acc  <= v2_acc  + prod;
                    3'd3: i2_acc  <= i2_acc  + prod;
                    3'd4: in2_acc <= in2_acc + prod;
                    default: ;
                endcase
                if (phase == 3'd4) begin
                    busy <= 0;
                    if (count == WINDOW-1) begin
                        p_sum<=p_acc; q_sum<=q_acc; v2_sum<=v2_acc;
                        i2_sum<=i2_acc; in2_sum<=in2_acc+prod;
                        p_acc<=0;q_acc<=0;v2_acc<=0;i2_acc<=0;in2_acc<=0;
                        count<=0; window_done<=1;
                    end else count <= count+1;
                end else phase <= phase+1;
            end
        end
    end
endmodule
`default_nettype wire
