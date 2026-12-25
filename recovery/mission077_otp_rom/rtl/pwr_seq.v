// Mission077 prototype -- UNFROZEN baseline, production HOLD.
// 5 V sequencing / brownout interlock for the eFuse domain.
// GF180 eFuse macros are 5 V-domain vs the 3.3 V core, so ROM
// boot depends on the 5 V rail + level shifters on EVERY boot;
// sequencing/brownout behaviour is a freeze gate and the macro
// is unqualified (Mission075/076). Rail-good thresholds, pump
// ramp, level-shifter behaviour and brownout detector design
// are NOT modelled here -- only the logic interlock.
//
// Sequence: wait v33_good -> pump_enable -> wait v5_good
// stable STABLE_CYCLES consecutive cycles -> ls_enable +
// otp_read_enable + seq_ok. Fail-closed: brownout at any time,
// loss of v33_good after it was seen, or loss of v5_good after
// seq_ok latches fault, drops all enables, holds cpu_hold.
// (v5_good dropping before seq_ok only restarts the stability
// count -- pump ramp chatter is not yet a fault.) Recovery
// from fault is via reset ONLY; rails returning do not clear it.
//
// cpu_hold here means "held for power sequencing"; it drops at
// seq_ok, BEFORE image verification. The integrator must gate
// CPU release with rom_verifier boot_allow as well -- this
// output alone must never release the CPU.
`default_nettype none
module pwr_seq #(
    parameter integer STABLE_CYCLES = 16
) (
    input  wire clk,
    input  wire rst_n,          // synchronous, active low
    input  wire v33_good,
    input  wire v5_good,
    input  wire brownout,
    output reg  pump_enable,
    output reg  ls_enable,
    output reg  otp_read_enable,
    output reg  seq_ok,
    output reg  fault,
    output wire cpu_hold
);
    localparam S_WAIT33 = 2'd0, S_WAIT5 = 2'd1,
               S_READY  = 2'd2, S_FAULT = 2'd3;
    reg [1:0]  state;
    reg [15:0] stable_cnt;

    assign cpu_hold = fault | ~seq_ok;

    always @(posedge clk) begin
        if (!rst_n) begin
            state <= S_WAIT33; stable_cnt <= 16'd0;
            pump_enable <= 1'b0; ls_enable <= 1'b0;
            otp_read_enable <= 1'b0; seq_ok <= 1'b0; fault <= 1'b0;
        end else if (state == S_FAULT) begin
            pump_enable <= 1'b0; ls_enable <= 1'b0;
            otp_read_enable <= 1'b0; seq_ok <= 1'b0; fault <= 1'b1;
        end else if (brownout ||
                     (state != S_WAIT33 && !v33_good) ||
                     (state == S_READY && !v5_good)) begin
            state <= S_FAULT; stable_cnt <= 16'd0;
            pump_enable <= 1'b0; ls_enable <= 1'b0;
            otp_read_enable <= 1'b0; seq_ok <= 1'b0; fault <= 1'b1;
        end else begin
            case (state)
            S_WAIT33: begin
                if (v33_good) begin
                    pump_enable <= 1'b1;
                    stable_cnt  <= 16'd0;
                    state       <= S_WAIT5;
                end
            end
            S_WAIT5: begin
                if (v5_good) begin
                    if (stable_cnt >= STABLE_CYCLES - 1) begin
                        ls_enable       <= 1'b1;
                        otp_read_enable <= 1'b1;
                        seq_ok          <= 1'b1;
                        state           <= S_READY;
                    end else stable_cnt <= stable_cnt + 16'd1;
                end else stable_cnt <= 16'd0;
            end
            S_READY: begin
                ls_enable <= 1'b1; otp_read_enable <= 1'b1;
                seq_ok <= 1'b1; pump_enable <= 1'b1;
            end
            default: state <= S_FAULT;
            endcase
        end
    end
endmodule
`default_nettype wire
