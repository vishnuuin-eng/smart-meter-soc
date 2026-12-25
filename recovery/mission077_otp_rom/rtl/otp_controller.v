// Mission077 prototype -- UNFROZEN baseline, production HOLD.
// OTP controller over the (behavioral, unqualified) eFuse
// model. Fuse map in efuse_model.v. Policy:
//  - READ_MAP only while otp_read_enable (5 V seq complete);
//    losing it mid-command aborts with an error, fail-closed.
//  - BURN_BIT: hash slots / valid bits / lock bits only.
//    Revoke bits only via REVOKE_SLOT, rollback pair bits only
//    via INCREMENT_ROLLBACK, reserved bits never. After
//    provision_lock, hash/valid burns are refused; revoke,
//    rollback and test/debug lock burns remain allowed
//    (in-field revocation+rollback carry that risk and are
//    unqualified on the real macro).
//  - Every burn is verify-after-burn with a bounded retry
//    limit; power_loss aborts without retry (bit may be
//    marginal, reads 0). INCREMENT_ROLLBACK burns pair bit A
//    then B, verifying each; an interrupted increment does
//    counts as the new level (fail-closed) and re-issuing
//    resumes by completing the first incomplete pair.
//  - Rollback counter is finite: 32 increments, then
//    ERR_COUNTER_FULL. Bump only for security fixes (policy
//    above this block; rom_verifier burns after boot success).
//
// Command handshake: pulse cmd_valid while cmd_ready; cmd_done
// pulses at completion, with cmd_error + error_code on failure
// (error_code holds until the next command). fuse_map /
// marginal_map are the shadow from the last scan (map_valid);
// rollback_count is derived from that shadow.
`default_nettype none
module otp_controller #(
    parameter integer MAX_ATTEMPTS = 3
) (
    input  wire         clk,
    input  wire         rst_n,          // synchronous, active low
    input  wire         otp_read_enable,
    input  wire         vpp_ok,
    input  wire         power_loss,
    // command port
    input  wire         cmd_valid,
    input  wire [2:0]   cmd,
    input  wire [9:0]   cmd_addr,       // BURN_BIT
    input  wire         cmd_slot,       // REVOKE_SLOT
    output wire         cmd_ready,
    output reg          cmd_done,
    output reg          cmd_error,
    output reg  [3:0]   error_code,
    output wire         busy,
    output reg  [1023:0] fuse_map,
    output reg  [1023:0] marginal_map,
    output reg          map_valid,
    output wire [5:0]   rollback_count,
    // eFuse model port
    output wire [9:0]   fuse_rd_addr,
    input  wire         fuse_rd_data,
    input  wire         fuse_rd_marginal,
    output reg          fuse_burn_req,
    output reg  [9:0]   fuse_burn_addr,
    input  wire         fuse_burn_done,
    input  wire         fuse_burn_ok
);
    localparam CMD_READ_MAP = 3'd1, CMD_BURN_BIT = 3'd2,
               CMD_REVOKE   = 3'd3, CMD_INCR_RB  = 3'd4;
    localparam ERR_NONE=4'd0, ERR_NO_OTP_EN=4'd1, ERR_LOCKED=4'd2,
               ERR_BAD_ADDR=4'd3, ERR_BURN_FAIL=4'd4,
               ERR_POWER_LOSS=4'd5, ERR_COUNTER_FULL=4'd6,
               ERR_NO_VPP=4'd7, ERR_BAD_CMD=4'd8;
    localparam S_IDLE=3'd0, S_SCAN=3'd1, S_DECIDE=3'd2,
               S_BURN=3'd3, S_VERIFY=3'd4;
    localparam [9:0] A_VALID0=10'd512, A_REVOKE0=10'd513,
                     A_VALID1=10'd514, A_REVOKE1=10'd515,
                     A_RB_BASE=10'd516, A_PROV_LOCK=10'd580,
                     A_DEBUG_LOCK=10'd582;

    reg [2:0] state, cur_cmd;
    reg [9:0] cur_addr, scan_addr, scan_end, burn_target;
    reg       cur_slot, phase_b;   // increment: 0=bit A, 1=bit B
    reg [4:0] pair_idx;
    reg [7:0] attempts;

    assign cmd_ready = (state == S_IDLE);
    assign busy      = (state != S_IDLE);
    assign fuse_rd_addr = (state == S_VERIFY) ? burn_target :
                          (state == S_DECIDE) ? cur_addr : scan_addr;

    // Effective count, fail-closed: complete prefix pairs plus
    // a partial NEXT pair (any bit burned) counts as the new
    // level. The burn starts only after the new image booted
    // successfully, so counting the partial pair closes
    // rollback without bricking the new image. A marginal bit
    // reads 0, so interruption during bit A counts nothing and
    // is retried next boot (residual window, documented).
    integer pi;
    reg [5:0] rb_cnt;
    reg rb_seen_open;
    always @* begin
        rb_cnt = 6'd0; rb_seen_open = 1'b0;
        for (pi = 0; pi < 32; pi = pi + 1) begin
            if (!rb_seen_open &&
                fuse_map[A_RB_BASE + pi*2] &&
                fuse_map[A_RB_BASE + pi*2 + 1])
                rb_cnt = rb_cnt + 6'd1;
            else if (!rb_seen_open &&
                     (fuse_map[A_RB_BASE + pi*2] ||
                      fuse_map[A_RB_BASE + pi*2 + 1])) begin
                rb_cnt = rb_cnt + 6'd1;
                rb_seen_open = 1'b1;
            end else
                rb_seen_open = 1'b1;
        end
    end
    assign rollback_count = rb_cnt;

    task finish; input [3:0] err;
        begin
            state <= S_IDLE; fuse_burn_req <= 1'b0;
            cmd_done <= 1'b1; cmd_error <= (err != ERR_NONE);
            error_code <= err;
        end
    endtask
    task start_burn; input [9:0] addr;
        begin
            burn_target <= addr; fuse_burn_addr <= addr;
            fuse_burn_req <= 1'b1; attempts <= 8'd1;
            state <= S_BURN;
        end
    endtask

    integer i;
    reg found_pair;
    reg [4:0] sel_pair;
    always @(posedge clk) begin
        if (!rst_n) begin
            state <= S_IDLE; cmd_done <= 1'b0; cmd_error <= 1'b0;
            error_code <= ERR_NONE; fuse_burn_req <= 1'b0;
            fuse_map <= 1024'd0; marginal_map <= 1024'd0;
            map_valid <= 1'b0; attempts <= 8'd0; phase_b <= 1'b0;
        end else begin
            cmd_done <= 1'b0; cmd_error <= 1'b0;
            case (state)
            S_IDLE: begin
                fuse_burn_req <= 1'b0;
                if (cmd_valid) begin
                    cur_cmd <= cmd; cur_addr <= cmd_addr;
                    cur_slot <= cmd_slot;
                    if (cmd != CMD_READ_MAP && cmd != CMD_BURN_BIT &&
                        cmd != CMD_REVOKE && cmd != CMD_INCR_RB)
                        finish(ERR_BAD_CMD);
                    else if (!otp_read_enable)
                        finish(ERR_NO_OTP_EN);
                    else if (power_loss)
                        finish(ERR_POWER_LOSS);
                    else if (cmd != CMD_READ_MAP && !vpp_ok)
                        finish(ERR_NO_VPP);
                    else begin
                        // Refresh the shadow bits this command
                        // decides on; never trust a stale map
                        // for lock/counter decisions.
                        case (cmd)
                        CMD_READ_MAP: begin
                            scan_addr <= 10'd0; scan_end <= 10'd1023;
                        end
                        CMD_BURN_BIT: begin
                            scan_addr <= A_PROV_LOCK;
                            scan_end  <= A_PROV_LOCK;
                        end
                        CMD_REVOKE: begin
                            scan_addr <= cmd_slot ? A_REVOKE1
                                                  : A_REVOKE0;
                            scan_end  <= cmd_slot ? A_REVOKE1
                                                  : A_REVOKE0;
                        end
                        default: begin // CMD_INCR_RB
                            scan_addr <= A_RB_BASE;
                            scan_end  <= A_RB_BASE + 10'd63;
                        end
                        endcase
                        state <= S_SCAN;
                    end
                end
            end
            S_SCAN: begin
                if (!otp_read_enable) finish(ERR_NO_OTP_EN);
                else if (power_loss)  finish(ERR_POWER_LOSS);
                else begin
                    fuse_map[scan_addr]     <= fuse_rd_data;
                    marginal_map[scan_addr] <= fuse_rd_marginal;
                    if (scan_addr == scan_end) state <= S_DECIDE;
                    else scan_addr <= scan_addr + 10'd1;
                end
            end
            S_DECIDE: begin
                if (!otp_read_enable) finish(ERR_NO_OTP_EN);
                else case (cur_cmd)
                CMD_READ_MAP: begin
                    map_valid <= 1'b1; finish(ERR_NONE);
                end
                CMD_BURN_BIT: begin
                    if (cur_addr == A_REVOKE0 ||
                        cur_addr == A_REVOKE1 ||
                        (cur_addr >= A_RB_BASE &&
                         cur_addr < A_PROV_LOCK) ||
                        cur_addr > A_DEBUG_LOCK)
                        finish(ERR_BAD_ADDR);
                    else if (fuse_map[A_PROV_LOCK] &&
                             cur_addr < A_PROV_LOCK)
                        finish(ERR_LOCKED); // hash/valid locked
                    else if (fuse_rd_data) begin
                        fuse_map[cur_addr] <= 1'b1;
                        finish(ERR_NONE);   // already burned
                    end else start_burn(cur_addr);
                end
                CMD_REVOKE: begin
                    if (fuse_map[cur_slot ? A_REVOKE1 : A_REVOKE0])
                        finish(ERR_NONE);   // already revoked
                    else start_burn(cur_slot ? A_REVOKE1
                                             : A_REVOKE0);
                end
                default: begin // CMD_INCR_RB
                    // First incomplete pair; completing it is
                    // also the resume path after an interrupted
                    // increment. NOTE: completing a partial pair
                    // does not advance the effective count (it
                    // already counted); callers tracking the
                    // level must account for that.
                    found_pair = 1'b0; sel_pair = 5'd0;
                    for (i = 0; i < 32; i = i + 1)
                        if (!found_pair &&
                            !(fuse_map[A_RB_BASE + i*2] &&
                              fuse_map[A_RB_BASE + i*2 + 1])) begin
                            found_pair = 1'b1;
                            sel_pair = i[4:0];
                        end
                    if (!found_pair) finish(ERR_COUNTER_FULL);
                    else begin
                        pair_idx <= sel_pair;
                        if (!fuse_map[A_RB_BASE + {sel_pair,1'b0}]) begin
                            phase_b <= 1'b0;
                            start_burn(A_RB_BASE + {sel_pair,1'b0});
                        end else begin
                            phase_b <= 1'b1;
                            start_burn(A_RB_BASE + {sel_pair,1'b1});
                        end
                    end
                end
                endcase
            end
            S_BURN: begin
                if (fuse_burn_done) begin
                    fuse_burn_req <= 1'b0;
                    state <= S_VERIFY;
                end else if (!otp_read_enable) begin
                    finish(ERR_NO_OTP_EN);
                end
            end
            S_VERIFY: begin
                fuse_map[burn_target]     <= fuse_rd_data;
                marginal_map[burn_target] <= fuse_rd_marginal;
                if (fuse_rd_data) begin
                    if (cur_cmd == CMD_INCR_RB && !phase_b &&
                        !fuse_map[A_RB_BASE + {pair_idx,1'b1}]) begin
                        phase_b <= 1'b1;
                        start_burn(A_RB_BASE + {pair_idx,1'b1});
                    end else begin
                        phase_b <= 1'b0; finish(ERR_NONE);
                    end
                end else if (power_loss) begin
                    phase_b <= 1'b0; finish(ERR_POWER_LOSS);
                end else if (!otp_read_enable) begin
                    phase_b <= 1'b0; finish(ERR_NO_OTP_EN);
                end else if (attempts < MAX_ATTEMPTS) begin
                    attempts <= attempts + 8'd1;
                    fuse_burn_addr <= burn_target;
                    fuse_burn_req  <= 1'b1;
                    state <= S_BURN;
                end else begin
                    phase_b <= 1'b0; finish(ERR_BURN_FAIL);
                end
            end
            default: finish(ERR_BAD_CMD);
            endcase
        end
    end
endmodule
`default_nettype wire
