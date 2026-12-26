// Mission094-B candidate: bias_valid = por_started AND bo_valid AND dwell.
// Schematic/RTL candidate only. POR42 NOT executed (owner-reserved).
// No push, production HOLD.
//
// Why not a plain AND (Mission091/093 measured hazards):
//  - bo_valid (brownout093) asserts spuriously at vdd 0.69-0.89 V before
//    vref rises; on a fast ramp it never deasserts (vdiv > vref all the
//    way up), on a slow ramp it deasserts at vdd ~1.82 V and reasserts
//    at ~3.01 V. bo_valid alone is not bias_valid.
//  - por_started (por091) asserts mid-ramp (t_por 0.6 us ss-40 r1,
//    2943 us ff-40 r5000 at vdd ~1.94 V). It is a started flag only.
//  - Dwell 300 us candidate from Mission090/091: accuracy settle
//    t_acc 44-71 us (r1) / 178-189 us (r200); a 20 us dwell would
//    release at vref err -49.1 mV (ss-40 r1), 300 us at <=0.111 mV.
//
// Architecture / fail-safe properties:
//  1. ok_raw = por_started & bo_valid asynchronously resets the FSM,
//     dwell counter and reset-synchroniser, and combinationally gates
//     bias_valid. Any drop of either input -- brownout, por loss, or a
//     sub-clock glitch -- kills bias_valid with gate delay only, even
//     if clk has stopped (clock may die in a brownout). No deglitch on
//     deassert: deassert is immediate, assert is dwell-deglitched.
//  2. Assert requires ok_raw continuously high for DWELL_CYCLES clk
//     cycles (plus 2 synchroniser cycles). Any interruption resets the
//     counter to zero: no partial dwell credit, no fast revalidate
//     after brownout recovery or chatter. Full re-dwell every time.
//  3. Reset release is synchronised (2FF, D=1, async clear by !ok_raw)
//     so counting starts cleanly w.r.t. clk; por/bo themselves are
//     async comparator outputs and are never sampled directly except
//     through this synchroniser / the async reset+gate path.
//  4. Illegal state decodes to bias_valid=0 and recovers to IDLE.
//
// Integration requirements (owed, see REPORT.md):
//  - clk must be running and ok_raw held low for >=1 clk edge (true in
//    the normal sequence: por is low until the BG starts) before ok_raw
//    first rises, so flops leave power-up X/random state via reset.
//    Clock source/accuracy before bias_valid is unqualified [U]:
//    dwell_time = DWELL_CYCLES / f_clk. Default 300 cycles assumes a
//    nominal 1 MHz clk [P]; even 2x fast clk gives 150 us dwell, still
//    >3x the r1 accuracy-settle gap (t_acc-t_inband ~45 us, 090).
//  - bias_valid must gate conversion/relay/DLMS/cal consumers; ungated
//    nb consumers are not protected by this block (091/093).
//  - FSM cannot detect a wrong-but-plausible vref (093 seed312 alt
//    state 1.178 V: por and bo would both assert) nor distinguish the
//    bo hysteresis band 2.90-3.03 V entered from below. See REPORT.

`timescale 1ns/1ps

module bias_valid_fsm #(
    parameter DWELL_CYCLES = 300   // 300 us at nominal 1 MHz [P/U clock]
) (
    input  wire       clk,
    input  wire       por_started, // por091 comparator output (async)
    input  wire       bo_valid,    // brownout093 comparator output (async)
    output wire       bias_valid,  // async-gated, dwell-qualified
    output wire       ok_raw,      // por & bo, for observability
    output wire [1:0] state_dbg    // debug only; may be left unconnected
);
    localparam [1:0] S_IDLE  = 2'b00;
    localparam [1:0] S_DWELL = 2'b01;
    localparam [1:0] S_VALID = 2'b10;
    // 2'b11 illegal -> bias_valid=0, recovers to S_IDLE on next clk.

    localparam CNT_W = (DWELL_CYCLES > 1) ? $clog2(DWELL_CYCLES) : 1;

    assign ok_raw = por_started & bo_valid;

    // Reset synchroniser: async clear on !ok_raw, sync release.
    reg [1:0] ok_sync_q;
    always @(posedge clk or negedge ok_raw) begin
        if (!ok_raw)
            ok_sync_q <= 2'b00;
        else
            ok_sync_q <= {ok_sync_q[0], 1'b1};
    end
    wire ok_sync = ok_sync_q[1];

    reg [1:0]       state;
    reg [CNT_W-1:0] cnt;

    always @(posedge clk or negedge ok_raw) begin
        if (!ok_raw) begin
            state <= S_IDLE;
            cnt   <= {CNT_W{1'b0}};
        end else begin
            case (state)
                S_IDLE: begin
                    cnt <= {CNT_W{1'b0}};
                    if (ok_sync)
                        state <= S_DWELL;
                end
                S_DWELL: begin
                    if (!ok_sync) begin
                        // Unreachable while ok_raw high (sync only falls
                        // via async clear); kept as belt-and-braces.
                        state <= S_IDLE;
                        cnt   <= {CNT_W{1'b0}};
                    end else if (cnt == DWELL_CYCLES - 1) begin
                        state <= S_VALID;
                        cnt   <= {CNT_W{1'b0}};
                    end else begin
                        cnt <= cnt + 1'b1;
                    end
                end
                S_VALID: begin
                    // Hold while ok_raw high. Any drop async-resets
                    // above; recovery must re-run the full dwell.
                    cnt <= {CNT_W{1'b0}};
                end
                default: begin
                    state <= S_IDLE;
                    cnt   <= {CNT_W{1'b0}};
                end
            endcase
        end
    end

    // Combinational async kill: brownout/por loss deasserts bias_valid
    // without waiting for clk or the synchroniser.
    assign bias_valid = (state == S_VALID) & ok_raw;
    assign state_dbg  = state;
endmodule
