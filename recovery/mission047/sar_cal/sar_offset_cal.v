// sar_offset_cal.v -- Mission047 SAR-assisted D-trim offset calibration FSM.
//
// Searches trim code in [CODE_MIN, CODE_MAX] (default -31..+31, the existing
// OTA trim DAC range) for the smallest code with sign(D(code)-threshold) >= 0,
// where threshold = target - LSB/2 is realised on the analog/measurement side
// (half-LSB centring, Mission046). Binary search: <=6 sign decisions for the
// default 63-code range. Algorithm identical to mission046 sar_cal.sar_search
// and to sar_cal_hw.SarFsmModel (co-verified by the testbenches).
//
// Measurement interface (analog/digital contract, see README.md):
//   trial_code  -> trim DAC code input (changes only in SETTLE entry)
//   meas_req    -> level: FSM requests one averaged sign measurement at
//                  trial_code, asserted after cfg_settle_cycles of settling
//   meas_valid  -> pulse/level from measurement block: meas_sign is valid
//   meas_sign   -> 1 if averaged D(trial_code) >= threshold, else 0
// The measurement block owns averaging (noise) and threshold generation;
// this FSM is sign-only and therefore immune to ADC gain error.
//
// Failure handling:
//   - meas timeout (cfg_timeout_cycles, 0=disabled): abort search, restore
//     trial_code to committed_code, sticky err_timeout, done with success=0.
//   - abort input: same restore, err_abort.
//   - reset: trial/committed = cfg_reset_code sampled at reset release path
//     (committed_code loads cfg_reset_code on rst_n=0).
//   - start while busy: ignored. Spurious meas_valid outside WAIT: ignored.
//   - clip: final code at CODE_MAX with negative sign at CODE_MAX, or at
//     CODE_MIN with positive sign at CODE_MIN, sets clip_hi/clip_lo. A limit
//     check measurement is taken when the search ends on a limit without
//     having measured that limit (extra decision, counted in meas_count);
//     cfg_skip_limit_check=1 suppresses it (clip flags then mean at-limit).
//   - optional verify (cfg_verify_en): one extra measurement at final code;
//     if sign<0 and code<CODE_MAX, step +1 once, set verify_corrected.
//     Default off preserves the <=6-decision budget.
// committed_code updates only on successful completion (double-buffered:
// trial codes never corrupt the last good calibration on failure).
`timescale 1ns/1ps
module sar_offset_cal #(
    parameter signed [5:0] CODE_MIN = -6'sd31,
    parameter signed [5:0] CODE_MAX =  6'sd31
) (
    input  wire        clk,
    input  wire        rst_n,
    input  wire        start,
    input  wire        abort,
    input  wire [15:0] cfg_settle_cycles,   // DAC/OTA settle before meas_req
    input  wire [15:0] cfg_timeout_cycles,  // max wait for meas_valid, 0=off
    input  wire        cfg_verify_en,
    input  wire        cfg_skip_limit_check,
    input  wire signed [5:0] cfg_reset_code,
    // measurement interface
    output reg  signed [5:0] trial_code,
    output reg         meas_req,
    input  wire        meas_valid,
    input  wire        meas_sign,
    // results / status
    output reg  signed [5:0] committed_code,
    output reg         busy,
    output reg         done,            // 1-cycle pulse
    output reg         success,         // valid with done, held until next start
    output reg  [3:0]  meas_count,      // sign decisions consumed
    output reg         clip_hi,
    output reg         clip_lo,
    output reg         verify_corrected,
    output reg         err_timeout,
    output reg         err_abort
);
    localparam [2:0] S_IDLE=3'd0, S_SETTLE=3'd1, S_WAIT=3'd2,
                     S_DECIDE=3'd3, S_FINISH=3'd4, S_FAIL=3'd5;
    localparam [1:0] PH_SEARCH=2'd0, PH_LIMIT=2'd1, PH_VERIFY=2'd2;

    reg [2:0] state;
    reg [1:0] phase;
    reg signed [6:0] lo, hi;        // search bounds, 7-bit to avoid overflow
    reg signed [5:0] final_code;
    reg        last_sign;           // sign at last measured code
    reg signed [5:0] last_code;
    reg        have_last;
    reg [15:0] timer;

    // Bounds update after a search decision. NOTE: sign-extend via signed
    // wire assignment -- a raw concatenation is unsigned in Verilog and
    // would turn >>> into a logical shift (clip_lo TB caught exactly this).
    wire signed [6:0] last_ext = {last_code[5], last_code};
    wire signed [6:0] new_lo = last_sign ? lo : (last_ext + 7'sd1);
    wire signed [6:0] new_hi = last_sign ? last_ext : hi;
    wire signed [6:0] next_mid = (new_lo + new_hi) >>> 1;  // floor /2

    task begin_meas;
        input signed [5:0] code;
        input [1:0] ph;
        begin
            trial_code <= code;
            phase      <= ph;
            timer      <= 16'd0;
            meas_req   <= 1'b0;
            state      <= S_SETTLE;
        end
    endtask

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state <= S_IDLE; phase <= PH_SEARCH;
            trial_code <= cfg_reset_code; committed_code <= cfg_reset_code;
            final_code <= cfg_reset_code;
            lo <= {CODE_MIN[5], CODE_MIN}; hi <= {CODE_MAX[5], CODE_MAX};
            meas_req <= 1'b0; busy <= 1'b0; done <= 1'b0; success <= 1'b0;
            meas_count <= 4'd0; clip_hi <= 1'b0; clip_lo <= 1'b0;
            verify_corrected <= 1'b0; err_timeout <= 1'b0; err_abort <= 1'b0;
            last_sign <= 1'b0; last_code <= 6'sd0; have_last <= 1'b0;
            timer <= 16'd0;
        end else begin
            done <= 1'b0;
            if (abort && busy) begin
                err_abort <= 1'b1;
                state <= S_FAIL;
            end else begin
                case (state)
                S_IDLE: begin
                    meas_req <= 1'b0;
                    if (start) begin
                        busy <= 1'b1; success <= 1'b0;
                        meas_count <= 4'd0; clip_hi <= 1'b0; clip_lo <= 1'b0;
                        verify_corrected <= 1'b0;
                        err_timeout <= 1'b0; err_abort <= 1'b0;
                        have_last <= 1'b0;
                        lo <= {{1{CODE_MIN[5]}}, CODE_MIN};
                        hi <= {{1{CODE_MAX[5]}}, CODE_MAX};
                        // first mid of [CODE_MIN,CODE_MAX]
                        begin_meas((CODE_MIN + CODE_MAX) >>> 1, PH_SEARCH);
                    end
                end
                S_SETTLE: begin
                    if (timer >= cfg_settle_cycles) begin
                        meas_req <= 1'b1;
                        timer <= 16'd0;
                        state <= S_WAIT;
                    end else begin
                        timer <= timer + 16'd1;
                    end
                end
                S_WAIT: begin
                    if (meas_valid) begin
                        meas_req <= 1'b0;
                        last_sign <= meas_sign;
                        last_code <= trial_code;
                        have_last <= 1'b1;
                        meas_count <= meas_count + 4'd1;
                        state <= S_DECIDE;
                    end else if (cfg_timeout_cycles != 16'd0 &&
                                 timer >= cfg_timeout_cycles) begin
                        meas_req <= 1'b0;
                        err_timeout <= 1'b1;
                        state <= S_FAIL;
                    end else begin
                        timer <= timer + 16'd1;
                    end
                end
                S_DECIDE: begin
                    if (phase == PH_SEARCH) begin
                        lo <= new_lo; hi <= new_hi;
                        if (new_lo >= new_hi) begin
                            final_code <= new_lo[5:0];
                            state <= S_FINISH;
                        end else begin
                            begin_meas(next_mid[5:0], PH_SEARCH);
                        end
                    end else begin
                        state <= S_FINISH;  // LIMIT / VERIFY handled in FINISH
                    end
                end
                S_FINISH: begin
                    // limit check if ending on a limit never measured
                    if (!cfg_skip_limit_check &&
                        ((final_code == CODE_MAX && !(have_last && last_code == CODE_MAX)) ||
                         (final_code == CODE_MIN && !(have_last && last_code == CODE_MIN))) &&
                        phase == PH_SEARCH) begin
                        begin_meas(final_code, PH_LIMIT);
                    end else if (cfg_verify_en && phase != PH_VERIFY &&
                                 !(have_last && last_code == final_code)) begin
                        begin_meas(final_code, PH_VERIFY);
                    end else begin
                        if (phase == PH_VERIFY && !last_sign && final_code < CODE_MAX) begin
                            final_code <= final_code + 6'sd1;
                            committed_code <= final_code + 6'sd1;
                            trial_code <= final_code + 6'sd1;
                            verify_corrected <= 1'b1;
                        end else begin
                            committed_code <= final_code;
                            trial_code <= final_code;
                        end
                        if (final_code == CODE_MAX && have_last &&
                            last_code == CODE_MAX && !last_sign)
                            clip_hi <= 1'b1;
                        if (final_code == CODE_MIN && have_last &&
                            last_code == CODE_MIN && last_sign)
                            clip_lo <= 1'b1;
                        busy <= 1'b0; success <= 1'b1; done <= 1'b1;
                        state <= S_IDLE;
                    end
                end
                S_FAIL: begin
                    meas_req <= 1'b0;
                    trial_code <= committed_code;  // restore last good code
                    busy <= 1'b0; success <= 1'b0; done <= 1'b1;
                    state <= S_IDLE;
                end
                default: state <= S_IDLE;
                endcase
            end
        end
    end
endmodule
