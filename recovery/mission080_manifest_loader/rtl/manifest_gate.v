// Mission080 candidate -- UNFROZEN, production HOLD.
// Signed-manifest gate: connects rom_verifier (Mission077/078)
// to the boot/overlay loader path and enforces executed ==
// verified (Mission079) in hardware, per load.
//
// Corrected status before this mission (owner review):
// "No XIP and exact-length fetch implemented; per-load tag
// check uses the interim MAC; signed manifest specified, not
// integrated." boot_verify.v checks an AES-CBC-MAC tag from
// each image's own header under a symmetric otp_key; the
// per-slot SHA-256 manifest was Python-only and rom_verifier
// did not gate the loader, so an older overlay with a valid
// tag, same ABI and same slot ID would still load.
//
// What this module does:
//  1. Manifest ingest: byte stream (flash read by loader glue)
//     in the Mission079 format (12 B header: magic SMMF,
//     fmt, abi, sec_version; 38 B entries: slot, kind, len,
//     entry_off, sha256). Bytes are parsed, entries RETAINED
//     on-chip (resident + up to MAX_OVL overlays), and the
//     exact manifest bytes are SHA-256 hashed (sha256_stream).
//  2. One signature covers the manifest: on ingest complete
//     the gate starts rom_verifier with image_sec_version =
//     manifest sec_version (latched there, Mission078) and
//     forwards the signature stub interface with
//     sig_digest = SHA-256(manifest bytes). The future
//     verifier MUST check signature over (sig_digest,
//     sig_image_sec_version, sig_pubkey); algorithm still
//     unselected, stub here. rom_verifier checks the
//     presented pubkey hash against fused slots and
//     sec_version against the rollback counter. Only on
//     boot_allow does manifest_verified rise. A new manifest
//     ingest drops it immediately (fail-closed).
//  3. Per-load check: ld_start(kind, slot, len, entry_off,
//     mac_ok, rb_base) looks up the retained entry; exact
//     kind/slot/length/entry match required. The gate then
//     hashes the SRAM READBACK (rb_req/rb_addr -> rb_valid/
//     rb_data, sync-SRAM timing) over exactly len bytes and
//     compares to the signed entry hash. ld_ok requires
//     hash match AND mac_ok: the interim MAC is necessary,
//     never sufficient -- an old validly-tagged overlay with
//     same ABI/slot is rejected on hash. Readback (not the
//     write stream) also catches SRAM write faults.
//     ld_valid holds until the next ld_start / manifest
//     ingest. Loader glue must use the ld_done PULSE
//     (ld_done&&ld_ok / ld_done&&!ld_ok via
//     manifest_loader_glue.v), never ld_valid&&ld_ok: the
//     level still holds the previous verdict when
//     boot_verify first samples it (Mission081 stale-
//     verdict bug, owner integration probe).
//  4. Power fault: pwr_fault during a per-load hash aborts
//     the hash (sha256_stream abort), fails THAT load with
//     ld_error=6 via ld_done, and drops manifest_verified
//     (fail-closed; manifest must be re-ingested). Before
//     Mission081 the hash ran to completion and could
//     still raise ld_ok=1 after a power fault. pwr_fault
//     during manifest ingest/hash likewise aborts to idle.
//
// Limits: manifest fetch from flash, SRAM readback port
// arbitration vs CPU fetch/bus, and signature algorithm are
// NOT integrated here; eFuse behavioural/unqualified;
// DLMS/device keys separate. Prototype, not secure-boot pass.
`default_nettype none
module manifest_gate #(
    parameter integer MAX_OVL = 8,
    parameter integer RESIDENT_BYTES = 5120,
    parameter integer OVERLAY_BYTES  = 3072
) (
    input  wire         clk,
    input  wire         rst_n,
    // manifest ingest byte stream
    input  wire         mf_start,     // pulse: new manifest
    input  wire         mf_valid,
    output wire         mf_ready,
    input  wire [7:0]   mf_data,
    input  wire         mf_last,
    output reg          mf_error,
    output reg          manifest_verified,
    output reg  [255:0] manifest_digest,
    output reg  [15:0]  manifest_abi,
    output reg  [5:0]   manifest_sec_version,
    // rom_verifier environment (forwarded)
    input  wire         seq_ok,
    input  wire         pwr_fault,
    input  wire [255:0] pubkey,
    input  wire         boot_success,
    output wire         sig_req,
    output wire [255:0] sig_pubkey,
    output wire [5:0]   sig_image_sec_version,
    output wire [255:0] sig_digest,   // SHA-256(manifest bytes)
    input  wire         sig_done,
    input  wire         sig_ok,
    output wire         otp_cmd_valid,
    output wire [2:0]   otp_cmd,
    output wire [9:0]   otp_cmd_addr,
    output wire         otp_cmd_slot,
    input  wire         otp_cmd_ready,
    input  wire         otp_cmd_done,
    input  wire         otp_cmd_error,
    input  wire [1023:0] fuse_map,
    output wire         rom_boot_allow,
    output wire         rom_boot_fail,
    output wire         rollback_pending,
    // per-load check
    input  wire         ld_start,     // pulse
    input  wire         ld_kind,      // 0 resident, 1 overlay
    input  wire [7:0]   ld_slot,
    input  wire [12:0]  ld_len,
    input  wire [12:0]  ld_entry_off,
    input  wire         ld_mac_ok,    // interim MAC tag result
    input  wire [12:0]  ld_rb_base,   // SRAM byte base of copy
    output reg          ld_busy,
    output reg          ld_done,      // pulse
    output reg          ld_ok,        // valid when ld_valid
    output reg          ld_valid,     // level until next ld_start
    output reg  [2:0]   ld_error,     // 0 none 1 unverified
                                      // 2 no entry 3 len/entry
                                      // 4 hash 5 mac 6 power fault
    // SRAM readback port (sync: data valid cycle after req)
    output reg          rb_req,
    output reg  [12:0]  rb_addr,      // byte address, word aligned
    input  wire         rb_valid,
    input  wire [31:0]  rb_data
);
    localparam MAX_ENT = MAX_OVL + 1;
    // retained manifest entries
    reg [7:0]   ent_slot [0:MAX_ENT-1];
    reg         ent_kind [0:MAX_ENT-1];
    reg [12:0]  ent_len  [0:MAX_ENT-1];
    reg [12:0]  ent_entry[0:MAX_ENT-1];
    reg [255:0] ent_hash [0:MAX_ENT-1];
    reg [3:0]   ent_count;
    reg         has_resident;

    // ---- shared streaming SHA (manifest, then readback) ----
    reg         sha_start, sha_abort, sha_in_valid, sha_in_last,
                sha_finish;
    reg  [7:0]  sha_in_data;
    wire        sha_in_ready, sha_busy, sha_done;
    wire [255:0] sha_digest;
    sha256_stream u_sha (
        .clk(clk), .rst_n(rst_n), .start(sha_start),
        .abort(sha_abort),
        .in_valid(sha_in_valid), .in_ready(sha_in_ready),
        .in_data(sha_in_data), .in_last(sha_in_last),
        .finish(sha_finish), .busy(sha_busy), .done(sha_done),
        .digest(sha_digest));

    // ---- rom_verifier ----
    reg rom_start;
    wire rom_busy;
    rom_verifier u_rom (
        .clk(clk), .rst_n(rst_n), .start(rom_start),
        .seq_ok(seq_ok), .pwr_fault(pwr_fault),
        .pubkey(pubkey),
        .image_sec_version(manifest_sec_version),
        .boot_success(boot_success),
        .sig_req(sig_req), .sig_pubkey(sig_pubkey),
        .sig_image_sec_version(sig_image_sec_version),
        .sig_done(sig_done), .sig_ok(sig_ok),
        .otp_cmd_valid(otp_cmd_valid), .otp_cmd(otp_cmd),
        .otp_cmd_addr(otp_cmd_addr), .otp_cmd_slot(otp_cmd_slot),
        .otp_cmd_ready(otp_cmd_ready), .otp_cmd_done(otp_cmd_done),
        .otp_cmd_error(otp_cmd_error), .fuse_map(fuse_map),
        .boot_allow(rom_boot_allow), .boot_fail(rom_boot_fail),
        .cpu_hold(), .busy(rom_busy),
        .selected_slot(), .selected_valid(), .error_code(),
        .rollback_count(), .rollback_pending(rollback_pending),
        .rollback_done(), .rollback_error());
    assign sig_digest = manifest_digest;

    // ---- manifest ingest FSM ----
    localparam M_IDLE=3'd0, M_RECV=3'd1, M_HASH_WAIT=3'd2,
               M_ROM=3'd3, M_READY=3'd4, M_ERR=3'd5, M_ROM_WAIT=3'd6;
    reg [2:0] mstate;
    reg [12:0] mf_pos;          // byte position in manifest
    reg [5:0]  ent_pos;         // byte position in entry 0..37
    reg [7:0]  cur_slot, cur_kind_b;
    reg [15:0] cur_len16, cur_entry16;
    reg [255:0] cur_hash;
    reg [31:0] sec_ver32;
    reg        mf_bad;
    assign mf_ready = (mstate == M_RECV) && sha_in_ready;

    wire mf_fire = mf_valid && mf_ready;
    // entry field decode by position
    wire ent_complete = mf_fire && (mf_pos >= 13'd12) &&
                        (ent_pos == 6'd37);
    // validation of the entry completing this cycle (mf_bad
    // register update would be one cycle too late at mf_last)
    wire cur_entry_bad = (ent_count >= MAX_ENT[3:0]) || dup ||
        cur_kind_b > 8'd1 || cur_len16 < 16'd4 ||
        (cur_kind_b == 8'd0 && (cur_slot != 8'd0 ||
                                cur_len16 > RESIDENT_BYTES)) ||
        (cur_kind_b == 8'd1 && (cur_slot == 8'd0 ||
                                cur_len16 > OVERLAY_BYTES)) ||
        cur_entry16 >= cur_len16 || cur_entry16[0];

    integer i;
    reg dup;
    always @* begin
        dup = 1'b0;
        for (i = 0; i < MAX_ENT; i = i + 1)
            if (i < ent_count && ent_slot[i] == cur_slot &&
                ent_kind[i] == cur_kind_b[0])
                dup = 1'b1;
    end

    // ---- per-load FSM ----
    localparam L_IDLE=3'd0, L_RB_REQ=3'd1, L_RB_WAIT=3'd2,
               L_FEED=3'd3, L_HASH_WAIT=3'd4;
    reg [2:0] lstate;
    reg [255:0] ld_expect_hash;
    reg [12:0] ld_len_r, ld_base_r, rb_off;
    reg [31:0] rb_word;
    reg [1:0]  feed_idx;
    reg        ld_mac_r;

    // entry lookup (combinational)
    reg        lk_found;
    reg [255:0] lk_hash;
    reg [12:0] lk_len, lk_entry;
    always @* begin
        lk_found = 1'b0; lk_hash = 256'd0;
        lk_len = 13'd0; lk_entry = 13'd0;
        for (i = 0; i < MAX_ENT; i = i + 1)
            if (i < ent_count && ent_kind[i] == ld_kind &&
                ent_slot[i] == ld_slot) begin
                lk_found = 1'b1; lk_hash = ent_hash[i];
                lk_len = ent_len[i]; lk_entry = ent_entry[i];
            end
    end

    wire sha_for_manifest = (mstate == M_RECV) ||
                            (mstate == M_HASH_WAIT);
    // SHA input mux: manifest stream vs readback feeder
    always @* begin
        if (sha_for_manifest) begin
            sha_in_valid = mf_valid && (mstate == M_RECV);
            sha_in_data  = mf_data;
            sha_in_last  = mf_last;
        end else begin
            sha_in_valid = (lstate == L_FEED);
            sha_in_data  = rb_word[feed_idx*8 +: 8];
            sha_in_last  = (lstate == L_FEED) &&
                           (rb_off + {11'd0, feed_idx} ==
                            ld_len_r - 13'd1);
        end
    end

    always @(posedge clk) begin
        if (!rst_n) begin
            mstate <= M_IDLE; lstate <= L_IDLE;
            mf_error <= 1'b0; manifest_verified <= 1'b0;
            manifest_digest <= 256'd0; manifest_abi <= 16'd0;
            manifest_sec_version <= 6'd0;
            ent_count <= 4'd0; has_resident <= 1'b0;
            mf_pos <= 13'd0; ent_pos <= 6'd0; mf_bad <= 1'b0;
            sha_start <= 1'b0; sha_abort <= 1'b0;
            sha_finish <= 1'b0; rom_start <= 1'b0;
            ld_busy <= 1'b0; ld_done <= 1'b0; ld_ok <= 1'b0;
            ld_valid <= 1'b0; ld_error <= 3'd0;
            rb_req <= 1'b0; rb_addr <= 13'd0; rb_off <= 13'd0;
        end else begin
            sha_start <= 1'b0; sha_abort <= 1'b0;
            sha_finish <= 1'b0;
            rom_start <= 1'b0; ld_done <= 1'b0; rb_req <= 1'b0;

            // ---------- manifest ingest ----------
            if (pwr_fault && (mstate == M_RECV ||
                              mstate == M_HASH_WAIT)) begin
                // Abort ingest hash; retained entries from a
                // faulted ingest are never trusted.
                sha_abort <= 1'b1;
                manifest_verified <= 1'b0;
                mf_error <= 1'b1;
                mstate <= M_IDLE;
            end else if (mf_start && lstate == L_IDLE &&
                (mstate == M_IDLE || mstate == M_READY)) begin
                // Fail-closed: any new manifest invalidates the
                // retained one and any load verdict.
                manifest_verified <= 1'b0;
                mf_error <= 1'b0; mf_bad <= 1'b0;
                ent_count <= 4'd0; has_resident <= 1'b0;
                mf_pos <= 13'd0; ent_pos <= 6'd0;
                ld_valid <= 1'b0; ld_ok <= 1'b0;
                sha_start <= 1'b1;
                mstate <= M_RECV;
            end else case (mstate)
            M_RECV: begin
                if (mf_fire) begin
                    mf_pos <= mf_pos + 13'd1;
                    // header parse
                    case (mf_pos)
                    13'd0: if (mf_data != "S") mf_bad <= 1'b1;
                    13'd1: if (mf_data != "M") mf_bad <= 1'b1;
                    13'd2: if (mf_data != "M") mf_bad <= 1'b1;
                    13'd3: if (mf_data != "F") mf_bad <= 1'b1;
                    13'd4: if (mf_data != 8'd1) mf_bad <= 1'b1;
                    13'd5: if (mf_data != 8'd0) mf_bad <= 1'b1;
                    13'd6: manifest_abi[7:0] <= mf_data;
                    13'd7: manifest_abi[15:8] <= mf_data;
                    13'd8: sec_ver32[7:0] <= mf_data;
                    13'd9: sec_ver32[15:8] <= mf_data;
                    13'd10: sec_ver32[23:16] <= mf_data;
                    13'd11: begin
                        sec_ver32[31:24] <= mf_data;
                        if ({mf_data, sec_ver32[23:0]} > 32'd32)
                            mf_bad <= 1'b1;
                        manifest_sec_version <=
                            {mf_data, sec_ver32[23:0]} > 32'd32 ?
                            6'd63 : sec_ver32[5:0];
                    end
                    default: begin
                        // entry bytes
                        case (ent_pos)
                        6'd0: cur_slot <= mf_data;
                        6'd1: cur_kind_b <= mf_data;
                        6'd2: cur_len16[7:0] <= mf_data;
                        6'd3: cur_len16[15:8] <= mf_data;
                        6'd4: cur_entry16[7:0] <= mf_data;
                        6'd5: cur_entry16[15:8] <= mf_data;
                        default: cur_hash <=
                            {cur_hash[247:0], mf_data};
                        endcase
                        if (ent_pos == 6'd37) begin
                            ent_pos <= 6'd0;
                            // validate + retain entry
                            if (cur_entry_bad)
                                mf_bad <= 1'b1;
                            else begin
                                ent_slot[ent_count] <= cur_slot;
                                ent_kind[ent_count] <= cur_kind_b[0];
                                ent_len[ent_count] <= cur_len16[12:0];
                                ent_entry[ent_count] <=
                                    cur_entry16[12:0];
                                ent_hash[ent_count] <=
                                    {cur_hash[247:0], mf_data};
                                ent_count <= ent_count + 4'd1;
                                if (cur_kind_b == 8'd0)
                                    has_resident <= 1'b1;
                            end
                        end else ent_pos <= ent_pos + 6'd1;
                    end
                    endcase
                    if (mf_last) begin
                        if (mf_pos < 13'd49 || ent_pos != 6'd37 ||
                            mf_bad || cur_entry_bad)
                            mstate <= M_ERR;
                        else mstate <= M_HASH_WAIT;
                    end
                end
            end
            M_HASH_WAIT: begin
                if (sha_done) begin
                    manifest_digest <= sha_digest;
                    if (!has_resident) mstate <= M_ERR;
                    else begin
                        rom_start <= 1'b1;
                        // rom_boot_allow may still be high from
                        // a previous verification; wait for it
                        // to drop before trusting a rise.
                        mstate <= M_ROM_WAIT;
                    end
                end
            end
            M_ROM_WAIT: begin
                if (!rom_boot_allow) mstate <= M_ROM;
                else if (rom_boot_fail) mstate <= M_ERR;
            end
            M_ROM: begin
                if (rom_boot_allow) begin
                    manifest_verified <= 1'b1;
                    mstate <= M_READY;
                end else if (rom_boot_fail) mstate <= M_ERR;
            end
            M_ERR: begin
                mf_error <= 1'b1;
                manifest_verified <= 1'b0;
                mstate <= M_IDLE;
            end
            default: ; // M_IDLE / M_READY: retain entries
            endcase
            // Power fault after verification: fail closed.
            // (Load-hash abort below also drops verified.)
            if (pwr_fault && manifest_verified &&
                lstate == L_IDLE) begin
                manifest_verified <= 1'b0;
                ld_valid <= 1'b0; ld_ok <= 1'b0;
                mstate <= M_IDLE;
            end

            // ---------- per-load readback check ----------
            if (pwr_fault && lstate != L_IDLE) begin
                // Mission081: abort in-flight load hash and
                // FAIL that load via ld_done (error 6), even
                // if sha_done lands this same cycle -- this
                // branch overrides L_HASH_WAIT. Verified
                // manifest is dropped; re-ingest required.
                sha_abort <= 1'b1;
                manifest_verified <= 1'b0;
                mstate <= M_IDLE;
                ld_busy <= 1'b0; ld_done <= 1'b1;
                ld_valid <= 1'b1; ld_ok <= 1'b0;
                ld_error <= 3'd6;
                lstate <= L_IDLE;
            end else case (lstate)
            L_IDLE: begin
                ld_busy <= 1'b0;
                if (ld_start && pwr_fault) begin
                    // Fault on the start cycle: never begin a
                    // hash whose verdict could outlive it.
                    ld_valid <= 1'b1; ld_ok <= 1'b0;
                    ld_error <= 3'd6; ld_done <= 1'b1;
                end else if (ld_start && mstate == M_READY) begin
                    ld_valid <= 1'b0; ld_ok <= 1'b0;
                    ld_mac_r <= ld_mac_ok;
                    ld_len_r <= ld_len; ld_base_r <= ld_rb_base;
                    if (!manifest_verified) begin
                        ld_error <= 3'd1; ld_done <= 1'b1;
                        ld_valid <= 1'b1;
                    end else if (!lk_found) begin
                        ld_error <= 3'd2; ld_done <= 1'b1;
                        ld_valid <= 1'b1;
                    end else if (lk_len != ld_len ||
                                 lk_entry != ld_entry_off) begin
                        ld_error <= 3'd3; ld_done <= 1'b1;
                        ld_valid <= 1'b1;
                    end else begin
                        ld_error <= 3'd0;
                        ld_expect_hash <= lk_hash;
                        rb_off <= 13'd0;
                        ld_busy <= 1'b1;
                        sha_start <= 1'b1;
                        lstate <= L_RB_REQ;
                    end
                end else if (ld_start) begin
                    ld_valid <= 1'b1; ld_ok <= 1'b0;
                    ld_error <= 3'd1; ld_done <= 1'b1;
                end
            end
            L_RB_REQ: begin
                rb_req <= 1'b1;
                rb_addr <= ld_base_r + rb_off;
                lstate <= L_RB_WAIT;
            end
            L_RB_WAIT: begin
                if (rb_valid) begin
                    rb_word <= rb_data;
                    feed_idx <= 2'd0;
                    lstate <= L_FEED;
                end
            end
            L_FEED: begin
                if (sha_in_ready) begin
                    if (rb_off + {11'd0, feed_idx} ==
                        ld_len_r - 13'd1) begin
                        lstate <= L_HASH_WAIT;
                    end else if (feed_idx == 2'd3) begin
                        rb_off <= rb_off + 13'd4;
                        lstate <= L_RB_REQ;
                    end else feed_idx <= feed_idx + 2'd1;
                end
            end
            L_HASH_WAIT: begin
                if (sha_done) begin
                    ld_busy <= 1'b0; ld_done <= 1'b1;
                    ld_valid <= 1'b1;
                    if (sha_digest != ld_expect_hash) begin
                        ld_ok <= 1'b0; ld_error <= 3'd4;
                    end else if (!ld_mac_r) begin
                        ld_ok <= 1'b0; ld_error <= 3'd5;
                    end else begin
                        ld_ok <= 1'b1; ld_error <= 3'd0;
                    end
                    lstate <= L_IDLE;
                end
            end
            default: lstate <= L_IDLE;
            endcase
        end
    end
endmodule
`default_nettype wire
