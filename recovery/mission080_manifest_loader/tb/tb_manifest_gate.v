// Mission080 TB: sha256_stream vectors + manifest_gate with
// rom_verifier (signature stub checks digest+version+key in
// TB, as the future verifier must) + per-load SRAM readback.
// Key case: OLD overlay with valid interim MAC tag (mac_ok=1),
// same ABI/slot/length/entry, must be REJECTED on manifest
// hash. Also SRAM write-fault (corrupted readback word),
// wrong slot, length mismatch, mac_ok=0, tampered manifest
// (sig stub rejects digest), rollback version below counter.
// Mission081 additions: sha abort+restart, pwr_fault mid
// load-hash aborts and fails that load (ld_error=6, never
// ld_ok), manifest re-ingest + load recovery after fault.
`default_nettype none
`timescale 1ns/1ps
module tb_manifest_gate;
    reg clk = 0, rst_n = 0;
    always #5 clk = ~clk;
    integer errors = 0, cases = 0;
    task check; input cond; input [511:0] name;
        begin
            cases = cases + 1;
            if (!cond) begin
                errors = errors + 1;
                $display("FAIL %0s", name);
            end else $display("PASS %0s", name);
        end
    endtask

    // ---------- sha256_stream unit ----------
    reg s_start=0, s_abort=0, s_valid=0, s_last=0, s_finish=0;
    reg [7:0] s_data=0;
    wire s_ready, s_busy, s_done;
    wire [255:0] s_digest;
    sha256_stream u_sha (.clk(clk), .rst_n(rst_n),
        .start(s_start), .abort(s_abort),
        .in_valid(s_valid), .in_ready(s_ready),
        .in_data(s_data), .in_last(s_last), .finish(s_finish),
        .busy(s_busy), .done(s_done), .digest(s_digest));

    task sha_run; input [31:0] n; input [255:0] expct;
        input [511:0] name;
        integer i;
        begin
            @(negedge clk); s_start = 1;
            @(negedge clk); s_start = 0;
            if (n == 0) begin
                @(negedge clk); s_finish = 1;
                @(negedge clk); s_finish = 0;
            end else begin
                for (i = 0; i < n; i = i + 1) begin
                    @(negedge clk);
                    s_valid = 1; s_data = (i*7+3) & 255;
                    s_last = (i == n-1);
                    @(posedge clk);
                    while (!s_ready) @(posedge clk);
                end
                @(negedge clk); s_valid = 0; s_last = 0;
            end
            wait (s_done); @(negedge clk);
            check(s_digest == expct, name);
        end
    endtask

    // ---------- manifest_gate ----------
    reg mf_start=0, mf_valid=0, mf_last=0;
    reg [7:0] mf_data=0;
    wire mf_ready, mf_error, manifest_verified;
    wire [255:0] manifest_digest, sig_pubkey, sig_digest;
    wire [15:0] manifest_abi;
    wire [5:0] manifest_sec_version, sig_ver;
    wire sig_req, rom_allow, rom_fail, rb_pend;
    reg sig_done=0, sig_ok=0, boot_success=0, pwr_fault=0;
    wire otp_cmd_valid; wire [2:0] otp_cmd;
    wire [9:0] otp_cmd_addr; wire otp_cmd_slot;
    reg otp_cmd_ready=1, otp_cmd_done=0, otp_cmd_error=0;
    reg [1023:0] fuse_map;
    reg ld_start=0, ld_kind=0, ld_mac_ok=0;
    reg [7:0] ld_slot=0;
    reg [12:0] ld_len=0, ld_entry=0, ld_base=0;
    wire ld_busy, ld_done, ld_ok, ld_valid;
    wire [2:0] ld_error;
    wire rb_req; wire [12:0] rb_addr;
    reg rb_valid=0; reg [31:0] rb_data=0;

    // SRAM model: resident @0 (64B), overlay @0x1400 (48B)
    reg [7:0] sram [0:8191];
    integer si;
    always @(posedge clk) begin
        rb_valid <= rb_req;
        if (rb_req)
            rb_data <= {sram[rb_addr+3], sram[rb_addr+2],
                        sram[rb_addr+1], sram[rb_addr]};
    end

    manifest_gate u_gate (
        .clk(clk), .rst_n(rst_n),
        .mf_start(mf_start), .mf_valid(mf_valid),
        .mf_ready(mf_ready), .mf_data(mf_data), .mf_last(mf_last),
        .mf_error(mf_error),
        .manifest_verified(manifest_verified),
        .manifest_digest(manifest_digest),
        .manifest_abi(manifest_abi),
        .manifest_sec_version(manifest_sec_version),
        .seq_ok(1'b1), .pwr_fault(pwr_fault),
        .pubkey({8'd0,8'd1,8'd2,8'd3,8'd4,8'd5,8'd6,8'd7,
                 8'd8,8'd9,8'd10,8'd11,8'd12,8'd13,8'd14,8'd15,
                 8'd16,8'd17,8'd18,8'd19,8'd20,8'd21,8'd22,8'd23,
                 8'd24,8'd25,8'd26,8'd27,8'd28,8'd29,8'd30,8'd31}),
        .boot_success(boot_success),
        .sig_req(sig_req), .sig_pubkey(sig_pubkey),
        .sig_image_sec_version(sig_ver), .sig_digest(sig_digest),
        .sig_done(sig_done), .sig_ok(sig_ok),
        .otp_cmd_valid(otp_cmd_valid), .otp_cmd(otp_cmd),
        .otp_cmd_addr(otp_cmd_addr), .otp_cmd_slot(otp_cmd_slot),
        .otp_cmd_ready(otp_cmd_ready), .otp_cmd_done(otp_cmd_done),
        .otp_cmd_error(otp_cmd_error), .fuse_map(fuse_map),
        .rom_boot_allow(rom_allow), .rom_boot_fail(rom_fail),
        .rollback_pending(rb_pend),
        .ld_start(ld_start), .ld_kind(ld_kind), .ld_slot(ld_slot),
        .ld_len(ld_len), .ld_entry_off(ld_entry),
        .ld_mac_ok(ld_mac_ok), .ld_rb_base(ld_base),
        .ld_busy(ld_busy), .ld_done(ld_done), .ld_ok(ld_ok),
        .ld_valid(ld_valid), .ld_error(ld_error),
        .rb_req(rb_req), .rb_addr(rb_addr),
        .rb_valid(rb_valid), .rb_data(rb_data));

    // OTP stub: acknowledge every command next cycle; rollback
    // increment burns next pair in fuse_map (pairs @516).
    integer rb_level;
    always @(posedge clk) begin
        otp_cmd_done <= otp_cmd_valid;
        if (otp_cmd_valid && otp_cmd == 3'd4) begin
            fuse_map[516 + rb_level*2] <= 1'b1;
            fuse_map[517 + rb_level*2] <= 1'b1;
            rb_level = rb_level + 1;
        end
    end

    // Signature stub: ok only if digest+version are the ones
    // this TB signed (manifest sec_version=2). Tampered
    // manifest digest -> reject, as a real verifier would.
    localparam [255:0] MF_HASH =
        256'hf3f8cf209dd1713c70bf0f5938eec17e5e419a2988bf6a2372086bc94275d246;
    always @(posedge clk) begin
        sig_done <= sig_req && !sig_done;
        sig_ok <= sig_req && (sig_digest == MF_HASH) &&
                  (sig_ver == 6'd2) &&
                  (sig_pubkey[255:248] == 8'd0);
    end

    // Manifest bytes: sec_version=2 abi=1 resident 64B entry0,
    // overlay slot3 48B entry0 (tools/manifest.py canonical).
    reg [7:0] mf [0:87];
    task load_manifest; input tamper;
        integer i;
        begin
            @(negedge clk); mf_start = 1;
            @(negedge clk); mf_start = 0;
            for (i = 0; i < 88; i = i + 1) begin
                @(negedge clk);
                mf_valid = 1;
                mf_data = mf[i] ^ ((tamper && i == 60) ? 8'h01 : 8'h00);
                mf_last = (i == 87);
                @(posedge clk);
                while (!mf_ready) @(posedge clk);
            end
            @(negedge clk); mf_valid = 0; mf_last = 0;
        end
    endtask

    task do_load; input kind; input [7:0] slot;
        input [12:0] len; input [12:0] entry;
        input mac; input [12:0] base;
        input exp_ok; input [2:0] exp_err;
        input [511:0] name;
        begin
            @(negedge clk);
            ld_kind = kind; ld_slot = slot; ld_len = len;
            ld_entry = entry; ld_mac_ok = mac; ld_base = base;
            ld_start = 1;
            @(negedge clk); ld_start = 0;
            wait (ld_done); @(negedge clk);
            check(ld_valid && ld_ok == exp_ok &&
                  ld_error == exp_err, name);
        end
    endtask

    initial begin
        // fuse slot0 = sha256(pubkey 0..31), valid, not revoked;
        // rollback counter = 1 (one complete pair)
        fuse_map = 1024'd0;
        fuse_map[255:0] =
            256'h630dcd2966c4336691125448bbb25b4ff412a49c732db2c8abc1b8581bd710dd;
        fuse_map[512] = 1'b1;
        fuse_map[516] = 1'b1; fuse_map[517] = 1'b1;
        rb_level = 1;
        for (si = 0; si < 8192; si = si + 1) sram[si] = 0;
        for (si = 0; si < 64; si = si + 1)
            sram[si] = (si*3+1) & 255;          // resident
        for (si = 0; si < 48; si = si + 1)
            sram[13'h1400+si] = (si*5+2) & 255; // overlay slot3
        // manifest hex (canonical, see header)
        begin : mf_init
            reg [703:0] hexv;
            hexv = 704'h534d4d460100010002000000000040000000ce7ccfd59b8c3d5ca8bb16d35920e9373a5742e0017ca2e2eceafc44324cc6570301300000000a116864e079d4be5411e1b308e5f819bf30df7fe7d8eee80dcb3c36f204611f;
            for (si = 0; si < 88; si = si + 1)
                mf[si] = hexv[703 - si*8 -: 8];
        end
        repeat (4) @(negedge clk); rst_n = 1;

        // SHA-256 stream vectors (hashlib, pattern i*7+3)
        sha_run(0, 256'he3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855, "sha len0");
        sha_run(1, 256'h084fed08b978af4d7d196a7446a86b58009e636b611db16211b65a9aadff29c5, "sha len1");
        sha_run(55, 256'he7313d333c272e639f790978283f9eb392e843d0f29b7016828bb1daa4aac70b, "sha len55");
        sha_run(56, 256'h4324d65f3c103567f5589c710bc08f8523f929a9272e3af36fc968e52abc6c27, "sha len56 pad2blk");
        sha_run(64, 256'h39e3d7b6b5d075d37d053ad89b24b41bef4f3c29760c84447cab3f3be1882241, "sha len64");
        sha_run(119, 256'h9ce7368e4daf32341631b492e80359dc9f594b48453cd0dd5bf0b19279cc177e, "sha len119");
        sha_run(128, 256'hd2742f1f4ac6bb7ca2b239ee18402ba8b3f9f8e652d2a72973c2b9ba11c08cf6, "sha len128");
        sha_run(300, 256'h04773f8726c81cafcfa1a09a82664b98b00d2021031a1715bca1154f2dad3472, "sha len300");
        // Mission081: abort mid-message, then restart clean
        @(negedge clk); s_start = 1;
        @(negedge clk); s_start = 0; s_valid = 1; s_data = 8'hA5;
        repeat (4) @(negedge clk);
        s_valid = 0; s_abort = 1;
        @(negedge clk); s_abort = 0;
        check(!s_busy && !s_done, "sha abort idle no done");
        sha_run(1, 256'h084fed08b978af4d7d196a7446a86b58009e636b611db16211b65a9aadff29c5, "sha restart after abort");

        // Load before manifest verified: reject
        do_load(1, 3, 48, 0, 1, 13'h1400, 0, 1,
                "load before manifest rejected");

        // Ingest + verify manifest (sig stub + rom_verifier)
        load_manifest(0);
        wait (manifest_verified || mf_error);
        repeat (4) @(negedge clk);
        check(manifest_verified && manifest_digest == MF_HASH &&
              manifest_sec_version == 6'd2 && manifest_abi == 16'd1,
              "manifest verified digest/version/abi");
        check(rb_pend, "rollback pending v2>counter1");

        // Resident + overlay readback checks pass
        do_load(0, 0, 64, 0, 1, 13'h0000, 1, 0,
                "resident readback ok");
        do_load(1, 3, 48, 0, 1, 13'h1400, 1, 0,
                "overlay readback ok");

        // OLD overlay: valid MAC tag, same slot/len/entry,
        // different bytes -> hash reject (owner case)
        for (si = 0; si < 48; si = si + 1)
            sram[13'h1400+si] = (si*5+9) & 255;
        do_load(1, 3, 48, 0, 1, 13'h1400, 0, 4,
                "old valid-MAC overlay rejected hash");
        // restore good overlay, MAC bad -> reject
        for (si = 0; si < 48; si = si + 1)
            sram[13'h1400+si] = (si*5+2) & 255;
        do_load(1, 3, 48, 0, 0, 13'h1400, 0, 5,
                "good hash bad MAC rejected");
        // SRAM write fault: one corrupted byte in copy
        sram[13'h1400+10] = sram[13'h1400+10] ^ 8'h40;
        do_load(1, 3, 48, 0, 1, 13'h1400, 0, 4,
                "SRAM write fault caught readback");
        sram[13'h1400+10] = sram[13'h1400+10] ^ 8'h40;
        // wrong slot / length / entry
        do_load(1, 4, 48, 0, 1, 13'h1400, 0, 2,
                "unknown slot rejected");
        do_load(1, 3, 44, 0, 1, 13'h1400, 0, 3,
                "length mismatch rejected");
        do_load(1, 3, 48, 4, 1, 13'h1400, 0, 3,
                "entry mismatch rejected");

        // boot_success burns rollback to 2
        @(negedge clk); boot_success = 1;
        @(negedge clk); boot_success = 0;
        repeat (20) @(negedge clk);
        check(rb_level == 2 && !rb_pend,
              "rollback burned to 2 after success");

        // Mission081: pwr_fault mid load-hash must abort and
        // FAIL that load (error 6), never finish ld_ok=1;
        // manifest_verified drops, re-ingest recovers.
        @(negedge clk);
        ld_kind = 1; ld_slot = 3; ld_len = 48; ld_entry = 0;
        ld_mac_ok = 1; ld_base = 13'h1400; ld_start = 1;
        @(negedge clk); ld_start = 0;
        wait (ld_busy);
        repeat (12) @(negedge clk);   // hashing readback
        pwr_fault = 1;
        @(negedge clk); pwr_fault = 0;
        check(ld_done && !ld_ok && ld_error == 3'd6 &&
              !ld_busy && !manifest_verified,
              "pwr fault mid-hash fails load err6");
        repeat (80) @(negedge clk);   // hash would have ended
        check(!ld_ok && ld_error == 3'd6,
              "no late ld_ok after pwr abort");
        load_manifest(0);
        wait (manifest_verified || mf_error);
        repeat (4) @(negedge clk);
        check(manifest_verified,
              "manifest re-ingest after pwr fault");
        do_load(1, 3, 48, 0, 1, 13'h1400, 1, 0,
                "load ok after pwr recovery");

        // Tampered manifest: digest changes, sig stub rejects,
        // manifest_verified drops, loads rejected
        load_manifest(1);
        wait (mf_error || rom_fail);
        repeat (6) @(negedge clk);
                check(!manifest_verified, "tampered manifest not verified");
        do_load(1, 3, 48, 0, 1, 13'h1400, 0, 1,
                "load after tamper rejected");

        $display("CASES %0d ERRORS %0d", cases, errors);
        if (errors == 0) $display("ALL PASS");
        else $display("FAILURES %0d", errors);
        $finish;
    end
    initial begin
        #2000000; $display("FAIL timeout"); $finish;
    end
endmodule
`default_nettype wire
