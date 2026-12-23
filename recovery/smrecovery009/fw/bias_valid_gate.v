// SM-RECOVERY-009 PROPOSAL: bias_valid / brownout gating contract.
// NOT integrated into soc_full/chip_top; POR42 execution remains
// owner-reserved and was not run.  This module is the synthesizable
// digital side of the contract the analog POR/bias comparator must
// meet, so the interface can be reviewed and bench-tested offline.
//
// Contract
// --------
// Inputs (analog domain, asynchronous to clk):
//   bias_valid_async : 1 only while bandgap/bias are inside their
//                      qualified window (thresholds/hysteresis are an
//                      analog/POR42 decision, not defined here).
//   brownout_n_async : 0 while supply is below the brownout threshold.
//                      Async-assert: metering/relay inhibit must not
//                      wait for clk (clk may be stopped/unstable).
// Behaviour:
//   * metering_enable asserts only after bias_valid has been
//     continuously true (synchronised) for DWELL_CYCLES clk cycles
//     with no brownout.  Any drop restarts the dwell from zero.
//     DWELL_CYCLES default = 200 = 20 us at 10 MHz, matching the
//     provisional POR42 dwell discussed in SM-RECOVERY-008 context;
//     the qualified value is a POR42 output, hence a parameter.
//   * brownout or bias loss deasserts metering_enable and asserts
//     relay_inhibit immediately (combinational async path for
//     brownout; <=2 clk sync latency for bias loss) and latches
//     bias_fault_pend (sticky, W1C by firmware via fault_clear).
//   * relay safe state = coils OFF, latching relay holds its state.
//     This gate never commands a disconnect/connect by itself;
//     relay_inhibit only blocks NEW relay commands (cmd_ok gating in
//     rtl/relay.v) and forces coil outputs off if a pulse is in
//     flight when brownout hits (coil drive during supply collapse
//     is undefined-energy actuation).
//   * first_window_discard is asserted from metering_enable rising
//     until firmware/RTL reports the first completed window
//     (window_done pulse); that window must be dropped (HPF/bias
//     settling), mirroring the existing first-window drop in FW.
//   * CDC: bias_valid_async enters through a 2-flop synchroniser;
//     brownout_n_async async-asserts the inhibit latch and is
//     released synchronously through the same style of synchroniser.
//     Metastability MTBF / comparator glitch filtering are analog +
//     STA sign-off items, not proven by this bench.
// Firmware interface (proposed, not implemented): expose
// {bias_fault_pend, metering_enable, bias_valid_sync} in a STATUS
// register + IRQ on fault pend; FW must not set M_CTRL_ENABLE or call
// relay_command() while metering_enable=0 / relay_inhibit=1, and must
// budget the poll/IRQ handler against the imem reserve (see report).
`default_nettype none
module bias_valid_gate #(
    parameter DWELL_CYCLES = 200   // 20 us @ 10 MHz (provisional)
) (
    input  wire clk,
    input  wire rst_n,             // async assert, sync release upstream
    input  wire bias_valid_async,  // analog domain
    input  wire brownout_n_async,  // analog domain, 0 = brownout
    input  wire window_done,       // 1-clk pulse, metrology window done
    input  wire fault_clear,       // FW write-1-to-clear strobe
    output wire metering_enable,   // gate M_CTRL enable / sample path
    output wire relay_inhibit,     // block new relay cmds, coils off
    output wire first_window_discard,
    output reg  bias_fault_pend,   // sticky, survives re-qualification
    output wire bias_valid_sync    // synchronised level (FW status)
);
    // ---- CDC: 2-flop synchronisers ----
    reg [1:0] bv_sync, bo_sync;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            bv_sync <= 2'b00;
            bo_sync <= 2'b00;      // assume brownout until proven else
        end else begin
            bv_sync <= {bv_sync[0], bias_valid_async};
            bo_sync <= {bo_sync[0], brownout_n_async};
        end
    end
    assign bias_valid_sync = bv_sync[1];
    wire supply_ok_sync = bo_sync[1];

    // ---- dwell qualification ----
    reg [$clog2(DWELL_CYCLES+1)-1:0] dwell_cnt;
    reg qualified;
    wire dwell_done = (dwell_cnt == DWELL_CYCLES-1);
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            dwell_cnt <= 0;
            qualified <= 1'b0;
        end else if (!bias_valid_sync || !supply_ok_sync) begin
            dwell_cnt <= 0;        // any interruption restarts dwell
            qualified <= 1'b0;
        end else if (!qualified) begin
            if (dwell_done) qualified <= 1'b1;
            else dwell_cnt <= dwell_cnt + 1'b1;
        end
    end

    // Async brownout path: inhibit must not wait for clk/synchroniser.
    // (rst_n likewise.)  Bias loss is sync-detected (<=2 clk) because
    // bias_valid_async is a level from a comparator that can glitch;
    // if analog sign-off requires async bias-loss inhibit too, OR
    // ~bias_valid_async into async_inhibit and re-qualify glitch
    // behaviour -- flagged in report, not silently chosen here.
    wire async_inhibit = !rst_n || !brownout_n_async;
    assign metering_enable = qualified && bias_valid_sync &&
                             supply_ok_sync && !async_inhibit;
    assign relay_inhibit = !metering_enable;

    // ---- first-window discard ----
    reg discard;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            discard <= 1'b1;
        end else begin
            if (!metering_enable)
                discard <= 1'b1;               // re-arm on any loss
            else if (window_done)
                discard <= 1'b0;               // first window dropped
        end
    end
    assign first_window_discard = discard;

    // ---- sticky fault: qualified-then-lost, or brownout after boot ----
    reg ever_qualified;
    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            bias_fault_pend <= 1'b0;
            ever_qualified <= 1'b0;
        end else begin
            if (qualified) ever_qualified <= 1'b1;
            if (fault_clear && metering_enable)
                bias_fault_pend <= 1'b0;       // clear only when healthy
            else if (ever_qualified &&
                     (!bias_valid_sync || !supply_ok_sync))
                bias_fault_pend <= 1'b1;
        end
    end
endmodule
`default_nettype wire
