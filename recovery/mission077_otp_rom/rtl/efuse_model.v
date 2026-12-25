// Mission077 prototype -- UNFROZEN baseline, production HOLD.
// BEHAVIORAL 1024-bit eFuse array model. NOT synthesizable, NOT
// a macro model: no PVT, sense-margin, retention, programming
// current/voltage or failure-rate behaviour is represented.
// The real GF180 eFuse macros are 5 V-domain vs the 3.3 V core,
// boot reads at 3.3 V are uncharacterised, and in-field
// programming is unqualified (Mission075/076) -- this model
// exists only to exercise controller/verifier logic.
//
// Fuse map (1024b):
//   [255:0]   slot0 public-key hash (hashes only, never a
//             private key; signing key never on the meter)
//   [511:256] slot1 public-key hash
//   512 valid0   513 revoke0   514 valid1   515 revoke1
//   [579:516] rollback unary pairs: 32 increments x 2 bits,
//             pair i = bits 516+2i (A), 517+2i (B); an
//             increment counts only when BOTH pair bits burn
//   580 provision_lock  581 test_lock  582 debug_lock
//   [1023:583] reserved (controller refuses burns there)
//
// Burn semantics: hold burn_req with burn_addr stable until
// burn_done pulses, then drop burn_req (model re-arms only
// after req is seen low, so a held req cannot retrigger). A burn needs vpp_ok for the full
// PULSE_CYCLES; power_loss (or vpp_ok loss) mid-pulse aborts
// and leaves the bit MARGINAL: reads 0, rd_marginal=1. A later
// full pulse on a marginal bit completes it (resume path).
// Burned bits can never unburn; re-burning a burned bit is an
// immediate ok no-op. Fuse state survives rst_n (reset only
// clears the pulse counter) -- that persistence is the point.
// sim_factory_fresh is a simulation-only "new die" clear for
// the TB; tie to 0 in any integration, never a field path.
`default_nettype none
module efuse_model #(
    parameter integer PULSE_CYCLES = 8
) (
    input  wire        clk,
    input  wire        rst_n,          // synchronous, active low
    input  wire        sim_factory_fresh,
    // read port (combinational)
    input  wire [9:0]  rd_addr,
    output wire        rd_data,
    output wire        rd_marginal,
    // burn port
    input  wire        burn_req,
    input  wire [9:0]  burn_addr,
    input  wire        vpp_ok,
    input  wire        power_loss,
    output reg         burn_busy,
    output reg         burn_done,      // 1-cycle pulse
    output reg         burn_ok         // valid with burn_done
);
    reg [1023:0] fuse_bits;
    reg [1023:0] marginal_bits;
    reg [9:0]    active_addr;
    reg [15:0]   pulse_cnt;
    reg          wait_req_low;

    initial begin
        fuse_bits = 1024'd0;
        marginal_bits = 1024'd0;
    end

    assign rd_data     = fuse_bits[rd_addr];
    assign rd_marginal = marginal_bits[rd_addr] & ~fuse_bits[rd_addr];

    always @(posedge clk) begin
        if (!rst_n) begin
            burn_busy <= 1'b0; burn_done <= 1'b0; burn_ok <= 1'b0;
            pulse_cnt <= 16'd0; wait_req_low <= 1'b0;
            // fuse_bits / marginal_bits intentionally NOT reset
        end else if (sim_factory_fresh) begin
            fuse_bits <= 1024'd0; marginal_bits <= 1024'd0;
            burn_busy <= 1'b0; burn_done <= 1'b0; burn_ok <= 1'b0;
            pulse_cnt <= 16'd0; wait_req_low <= 1'b0;
        end else begin
            burn_done <= 1'b0;
            if (!burn_busy) begin
                if (!burn_req) wait_req_low <= 1'b0;
                else if (!wait_req_low) begin
                    if (fuse_bits[burn_addr]) begin
                        burn_done <= 1'b1; burn_ok <= 1'b1; wait_req_low <= 1'b1;
                    end else if (!vpp_ok || power_loss) begin
                        burn_done <= 1'b1; burn_ok <= 1'b0; wait_req_low <= 1'b1;
                    end else begin
                        burn_busy   <= 1'b1;
                        active_addr <= burn_addr;
                        pulse_cnt   <= 16'd1;
                    end
                end
            end else begin
                if (power_loss || !vpp_ok) begin
                    // Interrupted pulse: marginal, reads 0.
                    marginal_bits[active_addr] <= 1'b1;
                    burn_busy <= 1'b0;
                    burn_done <= 1'b1; burn_ok <= 1'b0; wait_req_low <= 1'b1;
                    pulse_cnt <= 16'd0;
                end else if (pulse_cnt >= PULSE_CYCLES - 1) begin
                    fuse_bits[active_addr]     <= 1'b1;
                    marginal_bits[active_addr] <= 1'b0;
                    burn_busy <= 1'b0;
                    burn_done <= 1'b1; burn_ok <= 1'b1; wait_req_low <= 1'b1;
                    pulse_cnt <= 16'd0;
                end else begin
                    pulse_cnt <= pulse_cnt + 16'd1;
                end
            end
        end
    end
endmodule
`default_nettype wire
