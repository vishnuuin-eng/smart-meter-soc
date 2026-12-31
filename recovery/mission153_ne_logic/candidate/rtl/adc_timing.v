// adc_timing.v -- digital phase/enable generator for the SC sigma-delta
// modulator (milestone 5v). Replaces the analogue RC delay chains that
// previously generated the comparator latch enable (and, in the
// modulator tops, the phi1/phi2 non-overlap clocks):
//   - en RC chain (4x 300k/400fF + weak inverters): ~100 uA crowbar
//     measured in sd_mod1/sd_mod2 (MOD1_RESULTS.md) -- the slow RC
//     edges keep the weak inverters in their linear region for
//     ~100 ns per stage, twice per modulator cycle.
//   - clkgen_no RC dead-time networks: ~20 uA.
//   - clk2 RC delay (50k/400fF): a few uA.
// Total ~120 uA / ~0.40 mW at 3.3 V, PVT-sensitive enable timing, and
// ~0.010 mm2 of poly-R/MIM-C. This block is a 4-bit counter + decode
// clocked from the master clock: dynamic power only, timing exact by
// construction at every corner.
//
// Master clock: mclk = 16 * fs. For fs = 819.2 kHz, mclk = 13.1072 MHz
// (= 32.768 kHz RTC crystal x 400, so it can come from the same
// crystal reference via PLL/multiplier, or a 13.1072 MHz crystal).
// Slot = 76.29 ns at fs = 819.2 kHz. Phase map (16 slots/cycle):
//
//   slot:  0  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15
//   phi1:  1  1  1  1  1  1  1  0  0  0  0  0  0  0  0  0   (534 ns)
//   phi2:  0  0  0  0  0  0  0  0  1  1  1  1  1  1  1  0   (534 ns)
//   clk2:  0  0  0  0  0  0  0  0  0  1  1  1  1  1  0  0   (+76 ns)
//   en:    0  0  0  0  0  0  0  0  0  0  0  0  0  1  0  0   (+381 ns)
//
//   - Dead time 1 slot (76 ns) each side: phi1/phi2 can never overlap
//     (registered decode of a single counter), vs ~40 ns RC dead time.
//   - clk1n = ~phi2 (comparator stage-1 enable, active low) asserts
//     with phi2; clk2 (stage-2) rises 1 slot (76 ns) later, vs ~20 ns
//     RC delay before -- more stage-1 differential development, still
//     simultaneous-clocking-safe (that failure needed clk2 == clk1n).
//   - en (SR hold-latch enable) rises 5 slots (381 ns) after phi2 --
//     after the worst-case ss comparator decision (226 ns from clk1n,
//     step 11) with 155 ns margin -- width 1 slot (76 ns, vs ~140 ns
//     RC; SR NOR latch settles in ns), and falls a full slot before
//     phi2/clk2, so the latch can never race the comparator
//     precharge state regardless of level-shifter skew. clk2 likewise
//     falls a slot before phi2 (after en capture): comparator
//     precharges during the last phi2 slot, stage-2 tail off early
//     (power), and no two timing edges coincide except phi2 rise /
//     clk1n fall. (Measured: simultaneous ideal en+phi2+clk2 falls
//     collapse ngspice timestep in the modulator top; staggered
//     edges are also the right silicon choice.)
//   - bit_valid pulses in slot 15 (dead time after phi2): the held
//     bit is final; use as the CIC decimator sample strobe (fs rate).
//   - fs_tick pulses in slot 0 (phi1 start) for cycle counting.
//
// All outputs registered (glitch-free decode). enable=0 or rst_n=0
// parks every output inactive (phi1=phi2=0, clk2=0, en=0, clk1n=1) and
// resets the counter, so re-enable restarts deterministically at
// slot 0 -- no partial first phase, no en pulse without a decision.
// Clock gating: gate mclk upstream when the ADC is off; this block
// has no static current either way.
`default_nettype none
module adc_timing (
    input  wire clk,        // mclk = 16 * fs (13.1072 MHz @ fs 819.2k)
    input  wire rst_n,
    input  wire enable,
    output reg  phi1,
    output reg  phi2,
    output wire comp_clk1n, // comparator stage-1 enable, active low
    output reg  comp_clk2,  // comparator stage-2 enable
    output reg  latch_en,   // SR hold-latch enable (late phi2)
    output reg  bit_valid,  // 1-slot strobe, slot 15: bit final
    output reg  fs_tick     // 1-slot strobe, slot 0: cycle start
);
    reg [3:0] slot;
    wire [3:0] next_slot = slot + 4'd1;

    assign comp_clk1n = ~phi2;

    // Decode of the slot that will be active after this edge, so all
    // outputs change together, registered, on the mclk edge.
    function [4:0] decode;   // {phi1, phi2, clk2, en, bit_valid}
        input [3:0] s;
        begin
            decode = {
                (s <= 4'd6),                    // phi1: slots 0-6
                (s >= 4'd8) && (s <= 4'd14),    // phi2: slots 8-14
                (s >= 4'd9) && (s <= 4'd13),    // clk2: slots 9-13
                (s == 4'd13),                   // en:   slot 13
                (s == 4'd15)                    // bit_valid: slot 15
            };
        end
    endfunction

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            slot      <= 4'd15;
            phi1      <= 1'b0;
            phi2      <= 1'b0;
            comp_clk2 <= 1'b0;
            latch_en  <= 1'b0;
            bit_valid <= 1'b0;
            fs_tick   <= 1'b0;
        end else if (!enable) begin
            slot      <= 4'd15;   // next enabled edge enters slot 0
            phi1      <= 1'b0;
            phi2      <= 1'b0;
            comp_clk2 <= 1'b0;
            latch_en  <= 1'b0;
            bit_valid <= 1'b0;
            fs_tick   <= 1'b0;
        end else begin
            slot <= next_slot;
            {phi1, phi2, comp_clk2, latch_en, bit_valid} <= decode(next_slot);
            fs_tick <= (next_slot == 4'd0);
        end
    end
endmodule
`default_nettype wire
