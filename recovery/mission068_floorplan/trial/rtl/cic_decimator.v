// Sinc3 CIC decimator for sigma-delta bitstream, R=128.
// Input 819.2 kHz 1-bit, output 6.4 kHz 18-bit signed sample.
//
// Output scaling (fixed 2026-12-18, milestone 5p): comb output is
// arithmetic-shifted right by 4 (was 3) and saturated to the 18-bit
// range. Full scale is now 131072 counts = +/-400 mV differential
// at the modulator DAC (1 LSB = 3.05 uV). The old >>>3 scaling put
// full scale at 262144 counts in an 18-bit signed word: any input
// beyond ~half scale wrapped (e.g. DC +320 mV read back as -160 mV
// equivalent) — found by feeding behavioural + transistor modulator
// bitstreams through this RTL (adc/run_cic_integration.py). The
// >>>4 + saturate form can only clip, never wrap, at exact FS.
// Integrators/combs keep full 36-bit two's-complement wrap
// arithmetic (Hogenauer): intermediate overflow is intentional and
// cancels in the comb differences; only the final result is scaled.
`default_nettype none
module cic_decimator #(parameter R=128) (
    input wire clk, input wire rst_n,
    input wire en,                   // 5z: clock-enable strobe (fs rate);
                                     // tie 1 when clk == fs (soc_top path)
    input wire bit_in,               // 1 = +1, 0 = -1
    output reg signed [17:0] sample_out,
    output reg sample_valid
);
    wire signed [17:0] x = bit_in ? 18'sd1 : -18'sd1;
    reg signed [35:0] i1,i2,i3;
    reg signed [35:0] d1,d2,d3, c1,c2;
    reg [6:0] cnt;
    wire signed [35:0] comb_out = (i3 - d1) - d2 - d3;
    // Only bits [22:4] of the comb are needed (18-bit output =
    // comb_out >>> 4 truncated), so synthesis keeps the comb adders
    // ~23 bits wide. For a valid bitstream from reset state
    // |comb_out| <= R^3 = 2^21 (Hogenauer bound), hence scaled lies
    // in [-131072, +131072]. Both endpoints truncate to
    // comb[21:4] == 18'h20000: +131072 (sustained all-ones,
    // modulator overrange) must clamp to +131071, while -131072
    // (sustained all-zeros) is representable and must pass through
    // as 18'h20000. CP003-04: the pre-fix clamp mapped BOTH to
    // +131071, so sustained -1 read back as +full-scale (sign flip
    // at negative overrange). comb_out[22] distinguishes them
    // (+2^21: bit22=0; -2^21: bits[35:21] all 1, bit22=1) at the
    // cost of one extra comb-adder bit. Two wider saturation forms
    // were measured and rejected on PPA: 36-bit magnitude
    // comparators +874 cells, sign-extension check +763 cells
    // (both force full 36-bit comb adders).
    wire [17:0] trunc18 = comb_out[21:4];
    wire signed [17:0] saturated =
        (trunc18 == 18'h20000 && !comb_out[22]) ? 18'sd131071
                                                : trunc18;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            i1<=0;i2<=0;i3<=0;d1<=0;d2<=0;d3<=0;c1<=0;c2<=0;cnt<=0;
            sample_out<=0;sample_valid<=0;
        end else if (!en) begin
            sample_valid <= 0;   // 1-clk pulse even when clk >> fs
        end else begin
            i1 <= i1 + x;
            i2 <= i2 + i1;
            i3 <= i3 + i2;
            sample_valid <= 0;
            if (cnt == R-1) begin
                cnt <= 0;
                c1 <= i3 - d1; d1 <= i3;
                c2 <= (i3 - d1) - d2; d2 <= i3 - d1;
                sample_out <= saturated;
                d3 <= (i3 - d1) - d2;
                sample_valid <= 1;
            end else cnt <= cnt + 1;
        end
    end
endmodule
`default_nettype wire
