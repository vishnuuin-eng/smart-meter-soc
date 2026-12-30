// adc_dither.v -- HP-shaped PRBS dither control for the sigma-delta
// AFE (milestone 5as, user decision 2026-12-19: 2 pF sampling caps
// + dither for idle-tone breaking, SNDR re-specified to the 500 Hz
// metrology band).
//
// One 16-bit LFSR (x^16+x^14+x^13+x^11+1, maximal length 65535)
// advances once per modulator sample (en = bit_valid strobe from
// adc_timing, mclk domain). Outputs to the analogue channel:
//   dit  = p[n]        (1 => dither cap 1 samples vdacp)
//   ditb = NOT p[n-1]  (1 => dither cap 2 samples vdacp, giving
//                       the -p[n-1] term; see sd_mod2.spice)
// so the input-referred dither charge is proportional to
// p[n]-p[n-1]: peak +/-6 mV with 15 fF caps on a 2 pF sampling
// cap, zero mean, spectrum shaped by (1-z^-1) -- negligible
// power in the 500 Hz metrology band, no digital cancellation
// needed. White (unshaped) input dither was measured to cost
// more in-band SNDR than it recovers, with or without
// cancellation (adc/DITHER_RESULTS.md).
//
// Instantiate one per channel with a DIFFERENT seed: a shared
// sequence would correlate the V and I dither and bias active
// power by E[d^2] (~+0.11% at 6 mV peak). Seeds below are
// phases of the same maximal sequence spaced far apart, which
// decorrelates the channels over any metering window.
`default_nettype none
module adc_dither #(
    parameter [15:0] SEED = 16'hACE1
) (
    input  wire clk,        // mclk (13.1072 MHz)
    input  wire rst_n,      // mclk-domain reset, async assert
    input  wire en,         // bit_valid strobe, once per fs sample
    output wire dit,        // p[n]
    output wire ditb        // NOT p[n-1]
);
    reg [15:0] lfsr;
    reg        p_prev;
    wire       fb = lfsr[15] ^ lfsr[13] ^ lfsr[12] ^ lfsr[10];
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            lfsr   <= SEED;
            p_prev <= 1'b0;
        end else if (en) begin
            p_prev <= lfsr[15];
            lfsr   <= {lfsr[14:0], fb};
        end
    end
    assign dit  = lfsr[15];
    assign ditb = ~p_prev;
endmodule
`default_nettype wire
