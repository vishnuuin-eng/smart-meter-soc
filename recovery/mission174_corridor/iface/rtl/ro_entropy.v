// Ring-oscillator entropy source (milestone 5al): three free-running
// ROs of different odd lengths (13/17/19 inverting stages incl. the
// enable NAND), XORed into one raw bit for rtl/trng.v. Different
// lengths decorrelate the oscillators so injection locking to a
// common supply/clock spur has to capture all three at once; the
// health tests in trng.v are the detector if it ever does.
//
// PPA: ROs run ONLY while `enable` is high (firmware enables for a
// ~2.5 ms reseed collection at boot / association, then disables).
// While running, each RO burns roughly C_stage*VDD^2/(2*t_stage);
// at GF180 3.3 V that is order 0.1-0.3 mW per RO (estimate, needs
// silicon/PnR parasitics), i.e. ~1 uJ per 16 B reseed -- negligible
// against the meter budget, and exactly zero when disabled (the
// NAND holds the loop at a fixed point, no oscillation).
//
// Implementation notes / open items (honest limits):
// - The stages are (* keep *) modules, not bare assigns: measured
//   5al, bare-assign chains collapse in yosys (inverter pairs
//   cancel, 49 stages -> 8 cells) even with (* keep *) on the
//   wires. PnR must
//   also treat these as dont_touch and place each RO compactly
//   with matched routing; an RO spread across the die still
//   oscillates, just slower and more supply-coupled. LibreLane
//   dont_touch config + placement constraints are a PnR-step item
//   (die-size decision pending, 5ag), as is SP 800-90B entropy
//   characterisation on silicon (HEALTH register in trng.v is
//   the readout for that).
// - Zero-delay RTL simulation: with enable=0 the loop settles and
//   nothing oscillates, so soc_full testbenches are unaffected.
//   With enable=1 a zero-delay simulator will spin -- testbenches
//   drive trng.v's raw_bit directly instead (tb/tb_trng.v).
// - Entropy claim: NONE yet. Jitter accumulation between the
//   decimated samples (trng DIV_LOG2=4, 1.6 us at 10 MHz) is the
//   mechanism; min-entropy per sample is a silicon measurement,
//   not a simulation result. Firmware use is DRBG reseed mixing
//   under a provisioned seed, which is safe at any entropy >= 0
//   and better the more there is.
`default_nettype none
module ro_entropy (
    input  wire enable,
    output wire raw_bit
);
    wire ro13, ro17, ro19;

    // One RO: NAND2(enable, last) + (N-1) inverters, N odd.
    wire [12:0] c13;
    wire [16:0] c17;
    wire [18:0] c19;
    ro_nand u13_0 (.a(enable), .b(c13[12]), .y(c13[0]));
    ro_nand u17_0 (.a(enable), .b(c17[16]), .y(c17[0]));
    ro_nand u19_0 (.a(enable), .b(c19[18]), .y(c19[0]));
    genvar g;
    generate
        for (g = 1; g < 13; g = g + 1) begin : g13
            ro_inv u (.a(c13[g-1]), .y(c13[g]));
        end
        for (g = 1; g < 17; g = g + 1) begin : g17
            ro_inv u (.a(c17[g-1]), .y(c17[g]));
        end
        for (g = 1; g < 19; g = g + 1) begin : g19
            ro_inv u (.a(c19[g-1]), .y(c19[g]));
        end
    endgenerate
    assign ro13 = c13[12];
    assign ro17 = c17[16];
    assign ro19 = c19[18];

    assign raw_bit = ro13 ^ ro17 ^ ro19;
endmodule

(* keep = "true" *)
module ro_inv (input wire a, output wire y);
    assign y = ~a;
endmodule

(* keep = "true" *)
module ro_nand (input wire a, input wire b, output wire y);
    assign y = ~(a & b);
endmodule
`default_nettype wire
