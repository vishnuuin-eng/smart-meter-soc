// Sinc3 CIC decimator for sigma-delta bitstream, R=128.
// Input 819.2 kHz 1-bit, output 6.4 kHz 18-bit signed sample.
`default_nettype none
module cic_decimator #(parameter R=128) (
    input wire clk, input wire rst_n,
    input wire bit_in,               // 1 = +1, 0 = -1
    output reg signed [17:0] sample_out,
    output reg sample_valid
);
    wire signed [17:0] x = bit_in ? 18'sd1 : -18'sd1;
    reg signed [35:0] i1,i2,i3;
    reg signed [35:0] d1,d2,d3, c1,c2;
    reg [6:0] cnt;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            i1<=0;i2<=0;i3<=0;d1<=0;d2<=0;d3<=0;c1<=0;c2<=0;cnt<=0;
            sample_out<=0;sample_valid<=0;
        end else begin
            i1 <= i1 + x;
            i2 <= i2 + i1;
            i3 <= i3 + i2;
            sample_valid <= 0;
            if (cnt == R-1) begin
                cnt <= 0;
                c1 <= i3 - d1; d1 <= i3;
                c2 <= (i3 - d1) - d2; d2 <= i3 - d1;
                sample_out <= ((i3 - d1) - d2 - d3) >>> 3;
                d3 <= (i3 - d1) - d2;
                sample_valid <= 1;
            end else cnt <= cnt + 1;
        end
    end
endmodule
`default_nettype wire
