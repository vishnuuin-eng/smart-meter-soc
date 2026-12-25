// Mission077 prototype -- UNFROZEN baseline, production HOLD.
// ROM boot verifier FSM (logic prototype; in production this
// sequence is mask-ROM / hardwired logic, independently
// reviewed -- neither exists yet). Owner baseline: fuse ONLY
// public-key hashes in >=2 slots, signing private key never
// on the meter; rollback counter finite, bumped only for
// security fixes, burned AFTER successful boot, power-loss
// safe via otp_controller pair encoding. GF180 eFuse macro
// unqualified, 5 V-domain vs 3.3 V core (see pwr_seq.v).
//
// Flow: start -> wait pwr seq_ok (fault = fail) -> READ_MAP
// via otp_controller -> SHA-256 of presented 256b pubkey ->
// fixed-cycle compare vs both slots (revoked/invalid slots
// can never be selected, even on hash match) -> image
// security version >= rollback count -> external signature
// check -> boot_allow, else boot_fail with cpu_hold asserted.
// The signature ALGORITHM IS NOT SELECTED: sig_req/sig_done/
// sig_ok is an honest stub interface to a future verifier
// (algorithm, image digest, key format, side channels all
// open). Nothing here verifies a real signature.
//
// pubkey and image_sec_version are LATCHED when start is
// accepted; only the latched copies are hashed, compared,
// handed to the signature verifier (sig_pubkey /
// sig_image_sec_version) and used as the rollback target.
// Mutating the live inputs after start -- during signature
// verification or after boot_allow -- has no effect, so a
// mutable source cannot swap in an unfused key or exhaust
// the finite rollback counter. The signature MUST cover
// sig_image_sec_version (and the image digest) in its signed
// payload; that binding is a requirement on the future
// verifier, not implemented by the stub.
//
// After boot_allow, a boot_success pulse (firmware reached a
// known-good state) triggers rollback burns up to the latched
// version if it exceeds the counter -- upward only -- and
// also completes a half-burned pair (rb_partial) even when
// the latched version equals the effective level, so the
// level never rests on a single bit. A failed/interrupted
// burn leaves rollback_pending set and boot_allow up (the
// image already booted); the next boot re-attempts after
// its boot_success. Versions
// above 32 cannot be represented by the counter and fail
// closed. cpu_hold = ~boot_allow; integrator must also AND
// pwr_seq cpu_hold. A pwr fault at any time drops boot_allow.
`default_nettype none
module rom_verifier (
    input  wire         clk,
    input  wire         rst_n,          // synchronous, active low
    input  wire         start,          // pulse: begin/retry boot
    input  wire         seq_ok,         // pwr_seq
    input  wire         pwr_fault,      // pwr_seq fault
    input  wire [255:0] pubkey,         // presented, byte0=[255:248]
    input  wire [5:0]   image_sec_version,
    input  wire         boot_success,   // pulse from booted FW
    // signature stub interface (algorithm unselected)
    output reg          sig_req,
    output wire [255:0] sig_pubkey,   // latched key for verifier
    output wire [5:0]   sig_image_sec_version, // latched, must be
                                      // covered by signature
    input  wire         sig_done,
    input  wire         sig_ok,
    // otp_controller command port (verifier owns it while busy)
    output reg          otp_cmd_valid,
    output reg  [2:0]   otp_cmd,
    output wire [9:0]   otp_cmd_addr,
    output wire         otp_cmd_slot,
    input  wire         otp_cmd_ready,
    input  wire         otp_cmd_done,
    input  wire         otp_cmd_error,
    input  wire [1023:0] fuse_map,
    // status
    output reg          boot_allow,
    output reg          boot_fail,
    output wire         cpu_hold,
    output wire         busy,
    output reg          selected_slot,
    output reg          selected_valid,
    output reg  [3:0]   error_code,
    output reg  [5:0]   rollback_count, // as read at boot
    output reg          rollback_pending,
    output reg          rollback_done,
    output reg          rollback_error
);
    localparam CMD_READ_MAP = 3'd1, CMD_INCR_RB = 3'd4;
    localparam ERR_NONE=4'd0, ERR_PWR=4'd1, ERR_OTP=4'd2,
               ERR_KEY=4'd3, ERR_ROLLBACK=4'd4, ERR_SIG=4'd5,
               ERR_VERSION=4'd6;
    localparam S_IDLE=4'd0, S_WAIT_SEQ=4'd1, S_READ_MAP=4'd2,
               S_HASH=4'd3, S_COMPARE=4'd4, S_DECIDE=4'd5,
               S_SIG=4'd6, S_WAIT_SUCCESS=4'd7, S_RB_BURN=4'd8,
               S_DONE=4'd9, S_FAIL=4'd10;
    reg [3:0] state;
    reg [5:0] cmp_idx;                  // 0..31 bytes
    reg [7:0] diff0, diff1;             // OR of byte XORs
    reg       cmd_issued;
    reg [5:0] rb_current;               // counter incl. new burns
    reg [255:0] pubkey_r;               // latched at start
    reg [5:0]   version_r;              // latched at start
    assign sig_pubkey = pubkey_r;
    assign sig_image_sec_version = version_r;

    assign cpu_hold = ~boot_allow;
    assign busy = (state != S_IDLE && state != S_DONE &&
                   state != S_FAIL && state != S_WAIT_SUCCESS);
    assign otp_cmd_addr = 10'd0;
    assign otp_cmd_slot = 1'b0;

    // SHA-256 of the 32-byte presented public key.
    reg         sha_start;
    wire        sha_busy, sha_done, sha_err;
    wire [255:0] sha_digest;
    sha256_1block u_sha (
        .clk(clk), .rst_n(rst_n), .start(sha_start),
        .msg({pubkey_r, 184'd0}), .msg_len_bytes(6'd32),
        .busy(sha_busy), .done(sha_done), .err(sha_err),
        .digest(sha_digest));

    // Effective rollback count from the fuse map as read;
    // do not trust a stale controller shadow. Fail-closed:
    // complete prefix pairs plus a partial NEXT pair counts
    // as the new level (burn starts only after the new image
    // booted successfully, so this closes rollback without
    // bricking it). Non-prefix burns are corruption: fail.
    integer pi;
    reg [5:0] map_rb_count;
    reg map_rb_partial, map_rb_corrupt, rb_seen_open;
    always @* begin
        map_rb_count = 6'd0;
        map_rb_partial = 1'b0; map_rb_corrupt = 1'b0;
        rb_seen_open = 1'b0;
        for (pi = 0; pi < 32; pi = pi + 1) begin
            if (fuse_map[516 + pi*2] && fuse_map[517 + pi*2]) begin
                if (rb_seen_open) map_rb_corrupt = 1'b1;
                else map_rb_count = map_rb_count + 6'd1;
            end else if (fuse_map[516 + pi*2] ||
                         fuse_map[517 + pi*2]) begin
                if (rb_seen_open) map_rb_corrupt = 1'b1;
                else begin
                    map_rb_count = map_rb_count + 6'd1;
                    map_rb_partial = 1'b1;
                end
                rb_seen_open = 1'b1;
            end else
                rb_seen_open = 1'b1;
        end
    end
    reg rb_partial_r; // partial pair counted at boot

    wire slot0_usable = fuse_map[512] & ~fuse_map[513];
    wire slot1_usable = fuse_map[514] & ~fuse_map[515];
    wire match0 = slot0_usable & (diff0 == 8'd0);
    wire match1 = slot1_usable & (diff1 == 8'd0);

    task fail; input [3:0] err;
        begin
            state <= S_FAIL; boot_allow <= 1'b0; boot_fail <= 1'b1;
            error_code <= err; sig_req <= 1'b0;
            otp_cmd_valid <= 1'b0;
        end
    endtask

    always @(posedge clk) begin
        if (!rst_n) begin
            state <= S_IDLE; boot_allow <= 1'b0; boot_fail <= 1'b0;
            sig_req <= 1'b0; otp_cmd_valid <= 1'b0; otp_cmd <= 3'd0;
            sha_start <= 1'b0; selected_slot <= 1'b0;
            selected_valid <= 1'b0; error_code <= ERR_NONE;
            rollback_count <= 6'd0; rb_current <= 6'd0;
            rb_partial_r <= 1'b0;
            rollback_pending <= 1'b0; rollback_done <= 1'b0;
            rollback_error <= 1'b0; cmd_issued <= 1'b0;
            cmp_idx <= 6'd0; diff0 <= 8'd0; diff1 <= 8'd0;
            pubkey_r <= 256'd0; version_r <= 6'd0;
        end else begin
            sha_start <= 1'b0;
            otp_cmd_valid <= 1'b0;
            rollback_done <= 1'b0;
            if (pwr_fault && state != S_IDLE && state != S_FAIL) begin
                // Fail closed even after boot_allow: power
                // sequencing fault means OTP state is unknown.
                if (state == S_RB_BURN) rollback_error <= 1'b1;
                fail(ERR_PWR);
            end else case (state)
            S_IDLE, S_DONE, S_FAIL: begin
                if (start) begin
                    pubkey_r <= pubkey;
                    version_r <= image_sec_version;
                    boot_allow <= 1'b0; boot_fail <= 1'b0;
                    selected_valid <= 1'b0; error_code <= ERR_NONE;
                    rollback_error <= 1'b0;
                    state <= S_WAIT_SEQ;
                end
            end
            S_WAIT_SEQ: begin
                if (seq_ok) begin
                    otp_cmd <= CMD_READ_MAP; cmd_issued <= 1'b0;
                    state <= S_READ_MAP;
                end
            end
            S_READ_MAP: begin
                if (!cmd_issued) begin
                    if (otp_cmd_ready) begin
                        otp_cmd_valid <= 1'b1; cmd_issued <= 1'b1;
                    end
                end else if (otp_cmd_done) begin
                    cmd_issued <= 1'b0;
                    if (otp_cmd_error) fail(ERR_OTP);
                    else begin
                        rollback_count <= map_rb_count;
                        rb_current <= map_rb_count;
                        rb_partial_r <= map_rb_partial;
                        sha_start <= 1'b1;
                        state <= S_HASH;
                    end
                end
            end
            S_HASH: begin
                if (sha_done) begin
                    if (sha_err) fail(ERR_KEY);
                    else begin
                        cmp_idx <= 6'd0;
                        diff0 <= 8'd0; diff1 <= 8'd0;
                        state <= S_COMPARE;
                    end
                end
            end
            S_COMPARE: begin
                // Fixed 32 cycles, both slots, regardless of
                // match position or revocation: constant-time-
                // ish only, no side-channel proof.
                diff0 <= diff0 | (sha_digest[255 - cmp_idx*8 -: 8] ^
                                  fuse_map[255 - cmp_idx*8 -: 8]);
                diff1 <= diff1 | (sha_digest[255 - cmp_idx*8 -: 8] ^
                                  fuse_map[511 - cmp_idx*8 -: 8]);
                if (cmp_idx == 6'd31) state <= S_DECIDE;
                else cmp_idx <= cmp_idx + 6'd1;
            end
            S_DECIDE: begin
                if (map_rb_corrupt) fail(ERR_ROLLBACK);
                else if (!match0 && !match1) fail(ERR_KEY);
                else if (version_r > 6'd32)
                    fail(ERR_VERSION);
                else if (version_r < rollback_count)
                    fail(ERR_ROLLBACK);
                else begin
                    selected_slot  <= match0 ? 1'b0 : 1'b1;
                    selected_valid <= 1'b1;
                    sig_req <= 1'b1;
                    state <= S_SIG;
                end
            end
            S_SIG: begin
                if (sig_done) begin
                    sig_req <= 1'b0;
                    if (!sig_ok) fail(ERR_SIG);
                    else begin
                        boot_allow <= 1'b1; boot_fail <= 1'b0;
                        rollback_pending <=
                            (version_r > rb_current) || rb_partial_r;
                        state <= S_WAIT_SUCCESS;
                    end
                end
            end
            S_WAIT_SUCCESS: begin
                if (boot_success) begin
                    if ((version_r > rb_current) || rb_partial_r) begin
                        otp_cmd <= CMD_INCR_RB; cmd_issued <= 1'b0;
                        rollback_error <= 1'b0;
                        state <= S_RB_BURN;
                    end else begin
                        rollback_pending <= 1'b0;
                        state <= S_DONE;
                    end
                end else if (start) begin
                    pubkey_r <= pubkey;
                    version_r <= image_sec_version;
                    boot_allow <= 1'b0; selected_valid <= 1'b0;
                    state <= S_WAIT_SEQ;
                end
            end
            S_RB_BURN: begin
                if (!cmd_issued) begin
                    if (otp_cmd_ready) begin
                        otp_cmd_valid <= 1'b1; cmd_issued <= 1'b1;
                    end
                end else if (otp_cmd_done) begin
                    cmd_issued <= 1'b0;
                    if (otp_cmd_error) begin
                        // Already booted: keep boot_allow, keep
                        // pending; next boot_success retries.
                        rollback_error <= 1'b1;
                        state <= S_WAIT_SUCCESS;
                    end else if (rb_partial_r) begin
                        // Completing the already-counted partial
                        // pair: level unchanged, burn next pair
                        // if still below image version.
                        rb_partial_r <= 1'b0;
                        if (rb_current >= version_r) begin
                            rollback_pending <= 1'b0;
                            rollback_done <= 1'b1;
                            state <= S_DONE;
                        end else begin
                            otp_cmd <= CMD_INCR_RB;
                            cmd_issued <= 1'b0;
                        end
                    end else begin
                        rb_current <= rb_current + 6'd1;
                        if (rb_current + 6'd1 >=
                            version_r) begin
                            rollback_pending <= 1'b0;
                            rollback_done <= 1'b1;
                            state <= S_DONE;
                        end else begin
                            otp_cmd <= CMD_INCR_RB;
                            cmd_issued <= 1'b0;
                        end
                    end
                end
            end
            default: fail(ERR_OTP);
            endcase
        end
    end
endmodule
`default_nettype wire
