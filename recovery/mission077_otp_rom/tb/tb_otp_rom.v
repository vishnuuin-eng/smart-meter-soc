// Mission077 prototype TB -- UNFROZEN baseline, production HOLD.
// Self-checking: prints PASS/FAIL per case, $fatal at the end
// if any case failed. Signature verifier is a TB stub (the
// algorithm is unselected); eFuse is the behavioral model
// (macro unqualified, 5 V-domain). Hash vectors below are
// python hashlib.sha256 of the byte strings shown.
`default_nettype none
module tb_otp_rom;
    reg clk = 1'b0;
    always #5 clk = ~clk;

    // ---- DUT wiring ----
    reg rst_n, v33_good, v5_good, brownout, power_loss;
    reg sim_factory_fresh;
    wire pump_enable, ls_enable, otp_read_enable, seq_ok;
    wire pwr_fault, pwr_cpu_hold;
    pwr_seq #(.STABLE_CYCLES(8)) u_pwr (
        .clk(clk), .rst_n(rst_n), .v33_good(v33_good),
        .v5_good(v5_good), .brownout(brownout),
        .pump_enable(pump_enable), .ls_enable(ls_enable),
        .otp_read_enable(otp_read_enable), .seq_ok(seq_ok),
        .fault(pwr_fault), .cpu_hold(pwr_cpu_hold));

    wire [9:0] fuse_rd_addr, fuse_burn_addr;
    wire fuse_rd_data, fuse_rd_marginal;
    wire fuse_burn_req, fuse_burn_busy, fuse_burn_done, fuse_burn_ok;
    efuse_model #(.PULSE_CYCLES(8)) u_fuse (
        .clk(clk), .rst_n(rst_n),
        .sim_factory_fresh(sim_factory_fresh),
        .rd_addr(fuse_rd_addr), .rd_data(fuse_rd_data),
        .rd_marginal(fuse_rd_marginal),
        .burn_req(fuse_burn_req), .burn_addr(fuse_burn_addr),
        .vpp_ok(ls_enable), .power_loss(power_loss),
        .burn_busy(fuse_burn_busy), .burn_done(fuse_burn_done),
        .burn_ok(fuse_burn_ok));

    // Controller command mux: TB provisions, verifier boots.
    reg        tb_owns_otp, tb_cmd_valid, tb_cmd_slot;
    reg [2:0]  tb_cmd;
    reg [9:0]  tb_cmd_addr;
    wire       ver_cmd_valid, ver_cmd_slot, otp_cmd_ready;
    wire [2:0] ver_cmd;
    wire [9:0] ver_cmd_addr;
    wire       otp_cmd_done, otp_cmd_error, otp_busy, map_valid;
    wire [3:0] otp_error_code;
    wire [1023:0] fuse_map, marginal_map;
    wire [5:0] otp_rb_count;
    otp_controller #(.MAX_ATTEMPTS(3)) u_otp (
        .clk(clk), .rst_n(rst_n),
        .otp_read_enable(otp_read_enable), .vpp_ok(ls_enable),
        .power_loss(power_loss),
        .cmd_valid(tb_owns_otp ? tb_cmd_valid : ver_cmd_valid),
        .cmd(tb_owns_otp ? tb_cmd : ver_cmd),
        .cmd_addr(tb_owns_otp ? tb_cmd_addr : ver_cmd_addr),
        .cmd_slot(tb_owns_otp ? tb_cmd_slot : ver_cmd_slot),
        .cmd_ready(otp_cmd_ready), .cmd_done(otp_cmd_done),
        .cmd_error(otp_cmd_error), .error_code(otp_error_code),
        .busy(otp_busy), .fuse_map(fuse_map),
        .marginal_map(marginal_map), .map_valid(map_valid),
        .rollback_count(otp_rb_count),
        .fuse_rd_addr(fuse_rd_addr), .fuse_rd_data(fuse_rd_data),
        .fuse_rd_marginal(fuse_rd_marginal),
        .fuse_burn_req(fuse_burn_req),
        .fuse_burn_addr(fuse_burn_addr),
        .fuse_burn_done(fuse_burn_done),
        .fuse_burn_ok(fuse_burn_ok));

    reg         start, boot_success, sig_ok_cfg;
    reg [255:0] pubkey;
    reg [5:0]   image_sec_version;
    wire sig_req, boot_allow, boot_fail, ver_cpu_hold, ver_busy;
    wire selected_slot, selected_valid, rollback_pending;
    wire rollback_done, rollback_error;
    wire [3:0] ver_error_code;
    wire [5:0] ver_rb_count;
    wire [255:0] sig_pubkey;
    wire [5:0] sig_image_sec_version;
    reg sig_done_r;
    rom_verifier u_ver (
        .clk(clk), .rst_n(rst_n), .start(start),
        .seq_ok(seq_ok), .pwr_fault(pwr_fault),
        .pubkey(pubkey), .image_sec_version(image_sec_version),
        .boot_success(boot_success),
        .sig_req(sig_req), .sig_pubkey(sig_pubkey),
        .sig_image_sec_version(sig_image_sec_version),
        .sig_done(sig_done_r),
        .sig_ok(sig_ok_cfg),
        .otp_cmd_valid(ver_cmd_valid), .otp_cmd(ver_cmd),
        .otp_cmd_addr(ver_cmd_addr), .otp_cmd_slot(ver_cmd_slot),
        .otp_cmd_ready(otp_cmd_ready), .otp_cmd_done(otp_cmd_done),
        .otp_cmd_error(otp_cmd_error), .fuse_map(fuse_map),
        .boot_allow(boot_allow), .boot_fail(boot_fail),
        .cpu_hold(ver_cpu_hold), .busy(ver_busy),
        .selected_slot(selected_slot),
        .selected_valid(selected_valid),
        .error_code(ver_error_code),
        .rollback_count(ver_rb_count),
        .rollback_pending(rollback_pending),
        .rollback_done(rollback_done),
        .rollback_error(rollback_error));

    // Signature stub: answer sig_req after 3 cycles.
    integer sig_cnt;
    always @(posedge clk) begin
        if (!rst_n) begin sig_done_r <= 1'b0; sig_cnt <= 0; end
        else begin
            sig_done_r <= 1'b0;
            if (sig_req) begin
                if (sig_cnt >= 2) begin
                    sig_done_r <= 1'b1; sig_cnt <= 0;
                end else sig_cnt <= sig_cnt + 1;
            end else sig_cnt <= 0;
        end
    end

    // Standalone SHA for vectors.
    reg sha_start; reg [439:0] sha_msg; reg [5:0] sha_len;
    wire sha_busy, sha_done, sha_err; wire [255:0] sha_digest;
    sha256_1block u_sha (
        .clk(clk), .rst_n(rst_n), .start(sha_start),
        .msg(sha_msg), .msg_len_bytes(sha_len), .busy(sha_busy),
        .done(sha_done), .err(sha_err), .digest(sha_digest));

    // ---- keys / hashes (hashlib.sha256 of key bytes) ----
    localparam [255:0] KEY0 =
        256'h00112233445566778899aabbccddeeff00112233445566778899aabbccddeeff;
    localparam [255:0] HASH0 =
        256'h4773d12e2371bb935b9a0f5439b4a1c3ad3f2414b86980f8418d1cfabdfadfef;
    localparam [255:0] KEY1 =
        256'hffeeddccbbaa99887766554433221100ffeeddccbbaa99887766554433221100;
    localparam [255:0] HASH1 =
        256'h5df404c22ba4e956e7ef06b6499f07ee62894450c25c928a7f5db26f6ea499a4;
    localparam [255:0] KEY_WRONG =
        256'hdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeefdeadbeef;
    localparam CMD_READ_MAP=3'd1, CMD_BURN_BIT=3'd2,
               CMD_REVOKE=3'd3, CMD_INCR_RB=3'd4;

    integer errors, case_errors, i, timeout_c;
    reg [8*80-1:0] cur_case;
    reg last_cmd_error; reg [3:0] last_error_code;
    reg saw_rb_done, saw_rb_error, cmd_done_seen;

    task begin_case; input [8*80-1:0] name;
        begin cur_case = name; case_errors = 0; end
    endtask
    task check; input cond; input [8*80-1:0] what;
        begin
            if (!cond) begin
                case_errors = case_errors + 1;
                $display("  FAIL detail [%0s]: %0s", cur_case, what);
            end
        end
    endtask
    task end_case;
        begin
            if (case_errors == 0) $display("PASS: %0s", cur_case);
            else begin
                $display("FAIL: %0s (%0d checks)", cur_case,
                         case_errors);
                errors = errors + case_errors;
            end
        end
    endtask

    // Reset logic (fuse state persists); optionally fresh die.
    // Leaves rails good and waits for seq_ok unless wait_seq=0.
    task do_reset; input fresh; input wait_seq;
        begin
            @(negedge clk);
            rst_n = 1'b1; start = 1'b0; boot_success = 1'b0;
            brownout = 1'b0; power_loss = 1'b0; sig_ok_cfg = 1'b1;
            tb_owns_otp = 1'b1; tb_cmd_valid = 1'b0;
            v33_good = 1'b1; v5_good = 1'b1;
            if (fresh) begin
                sim_factory_fresh = 1'b1;
                @(negedge clk); sim_factory_fresh = 1'b0;
            end
            rst_n = 1'b0;
            repeat (4) @(negedge clk);
            rst_n = 1'b1;
            if (wait_seq) begin
                timeout_c = 0;
                while (!seq_ok && timeout_c < 200) begin
                    @(negedge clk); timeout_c = timeout_c + 1;
                end
                check(seq_ok, "seq_ok after reset");
                check(otp_read_enable && ls_enable && pump_enable,
                      "enables up after seq");
            end
        end
    endtask

    task otp_cmd; input [2:0] c; input [9:0] addr; input slot;
        begin
            tb_owns_otp = 1'b1;
            timeout_c = 0;
            while (!otp_cmd_ready && timeout_c < 5000) begin
                @(negedge clk); timeout_c = timeout_c + 1;
            end
            @(negedge clk);
            tb_cmd = c; tb_cmd_addr = addr; tb_cmd_slot = slot;
            tb_cmd_valid = 1'b1;
            // Sample done from the first cycle: immediate
            // errors (e.g. no otp_read_enable) pulse done
            // right after the accepting edge.
            timeout_c = 0; last_cmd_error = 1'b0;
            cmd_done_seen = 1'b0;
            while (timeout_c < 20000 && !cmd_done_seen) begin
                @(negedge clk); tb_cmd_valid = 1'b0;
                timeout_c = timeout_c + 1;
                if (otp_cmd_done) begin
                    cmd_done_seen = 1'b1;
                    last_cmd_error = otp_cmd_error;
                    last_error_code = otp_error_code;
                end
            end
            check(cmd_done_seen, "otp cmd completed");
        end
    endtask

    task burn_bit; input [9:0] addr; input expect_err;
        begin
            otp_cmd(CMD_BURN_BIT, addr, 1'b0);
            check(last_cmd_error == expect_err,
                  "burn_bit error expectation");
        end
    endtask

    task provision; input slot; input [255:0] hash;
        integer b;
        begin
            for (b = 0; b < 256; b = b + 1)
                if (hash[b])
                    burn_bit((slot ? 10'd256 : 10'd0) + b[9:0],
                             1'b0);
            burn_bit(slot ? 10'd514 : 10'd512, 1'b0); // valid
        end
    endtask

    task read_map;
        begin
            otp_cmd(CMD_READ_MAP, 10'd0, 1'b0);
            check(!last_cmd_error, "READ_MAP ok");
            check(map_valid, "map_valid");
        end
    endtask

    // Boot and wait for allow/fail. Leaves tb_owns_otp=0 so the
    // verifier owns the controller for rollback burns.
    task boot; input [255:0] key; input [5:0] version;
        begin
            @(negedge clk);
            pubkey = key; image_sec_version = version;
            tb_owns_otp = 1'b0; start = 1'b1;
            @(negedge clk); start = 1'b0;
            timeout_c = 0;
            while (!boot_allow && !boot_fail && timeout_c < 20000) begin
                @(negedge clk); timeout_c = timeout_c + 1;
            end
            check(boot_allow || boot_fail, "boot resolved");
        end
    endtask

    // Pulse boot_success; wait for rollback done/error/none.
    task boot_success_and_wait;
        begin
            saw_rb_done = 1'b0; saw_rb_error = 1'b0;
            @(negedge clk); tb_owns_otp = 1'b0;
            boot_success = 1'b1;
            @(negedge clk); boot_success = 1'b0;
            timeout_c = 0;
            while (timeout_c < 20000) begin
                @(negedge clk); timeout_c = timeout_c + 1;
                if (rollback_done) saw_rb_done = 1'b1;
                if (rollback_error) saw_rb_error = 1'b1;
                if (saw_rb_done || saw_rb_error ||
                    (timeout_c > 20 && !rollback_pending &&
                     !ver_busy))
                    timeout_c = 20000;
            end
        end
    endtask

    task sha_check; input [439:0] m; input [5:0] len;
                    input [255:0] exp_digest;
        begin
            @(negedge clk);
            sha_msg = m; sha_len = len; sha_start = 1'b1;
            @(negedge clk); sha_start = 1'b0;
            timeout_c = 0;
            while (!sha_done && timeout_c < 500) begin
                @(negedge clk); timeout_c = timeout_c + 1;
            end
            check(sha_done && !sha_err, "sha done no err");
            check(sha_digest == exp_digest, "sha digest matches");
        end
    endtask

    initial begin
        errors = 0;
        rst_n = 1'b0; v33_good = 1'b0; v5_good = 1'b0;
        brownout = 1'b0; power_loss = 1'b0;
        sim_factory_fresh = 1'b0; tb_owns_otp = 1'b1;
        tb_cmd_valid = 1'b0; tb_cmd = 3'd0; tb_cmd_addr = 10'd0;
        tb_cmd_slot = 1'b0; start = 1'b0; boot_success = 1'b0;
        sig_ok_cfg = 1'b1; pubkey = 256'd0;
        image_sec_version = 6'd0; sha_start = 1'b0;
        sha_msg = 440'd0; sha_len = 6'd0;

        // 1. SHA-256 vs hashlib vectors
        begin_case("sha256 known vectors (abc/empty/55B/key0)");
        do_reset(1'b1, 1'b1);
        sha_check({"abc", 416'd0}, 6'd3,
            256'hba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad);
        sha_check(440'd0, 6'd0,
            256'he3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855);
        sha_check({55{8'h61}}, 6'd55,
            256'h9f4390f8d30c2dd92ec9f095b65e2b9ae9b0a925a5258e241c9f1e910f734318);
        sha_check({KEY0, 184'd0}, 6'd32, HASH0);
        end_case;

        // 2. Happy boot slot0
        begin_case("happy boot slot0");
        do_reset(1'b1, 1'b1);
        provision(1'b0, HASH0);
        boot(KEY0, 6'd0);
        check(boot_allow && !boot_fail, "boot_allow");
        check(selected_valid && selected_slot == 1'b0, "slot0");
        check(!ver_cpu_hold && !pwr_cpu_hold, "cpu released");
        boot_success_and_wait;
        check(!rollback_pending && !saw_rb_done,
              "v0=counter0, no rollback burn");
        end_case;

        // 3. Slot1 after slot0 revoked
        begin_case("slot1 boots after slot0 revoked");
        do_reset(1'b1, 1'b1);
        provision(1'b0, HASH0);
        provision(1'b1, HASH1);
        otp_cmd(CMD_REVOKE, 10'd0, 1'b0);
        check(!last_cmd_error, "revoke slot0 ok");
        boot(KEY1, 6'd0);
        check(boot_allow, "boot_allow via slot1");
        check(selected_valid && selected_slot == 1'b1, "slot1");
        end_case;

        // 4. Revoked-only key fails (state persists over reset)
        begin_case("revoked-only key fails");
        do_reset(1'b0, 1'b1);
        boot(KEY0, 6'd0);
        check(boot_fail && !boot_allow, "boot_fail");
        check(ver_cpu_hold, "cpu held");
        check(ver_error_code == 4'd3, "ERR_KEY");
        end_case;

        // 5. Wrong key fails
        begin_case("wrong key fails");
        do_reset(1'b0, 1'b1);
        boot(KEY_WRONG, 6'd0);
        check(boot_fail && !boot_allow && ver_cpu_hold,
              "fail-closed");
        end_case;

        // 6. Rollback: burn after success, < fails, = passes,
        //    > passes then advances counter
        begin_case("rollback burn-after-success to v1");
        do_reset(1'b1, 1'b1);
        provision(1'b0, HASH0);
        boot(KEY0, 6'd1);
        check(boot_allow && rollback_pending, "v1 boots, pending");
        read_map; // counter must NOT advance before success
        check(otp_rb_count == 6'd0, "counter 0 before success");
        boot_success_and_wait;
        check(saw_rb_done && !rollback_pending, "burn done");
        read_map;
        check(otp_rb_count == 6'd1, "counter 1 after success");
        check(fuse_map[516] && fuse_map[517], "pair0 both bits");
        end_case;

        begin_case("rollback image v0 < counter1 fails");
        do_reset(1'b0, 1'b1);
        boot(KEY0, 6'd0);
        check(boot_fail && ver_cpu_hold, "fail-closed");
        check(ver_error_code == 4'd4, "ERR_ROLLBACK");
        end_case;

        begin_case("rollback image v1 = counter1 passes");
        do_reset(1'b0, 1'b1);
        boot(KEY0, 6'd1);
        check(boot_allow && !rollback_pending, "allow, no burn");
        boot_success_and_wait;
        check(!saw_rb_done, "no counter advance at equal");
        end_case;

        begin_case("rollback image v2 > counter passes, advances");
        do_reset(1'b0, 1'b1);
        boot(KEY0, 6'd2);
        check(boot_allow && rollback_pending, "v2 boots");
        boot_success_and_wait;
        check(saw_rb_done, "burn to v2 done");
        read_map;
        check(otp_rb_count == 6'd2, "counter 2");
        end_case;

        // 7. Power loss mid-rollback-burn: pair incomplete,
        //    counter unchanged, old image boots, resume completes
        begin_case("power loss mid-rollback-burn, resume");
        do_reset(1'b0, 1'b1);
        boot(KEY0, 6'd3);
        check(boot_allow && rollback_pending, "v3 boots");
        fork
            boot_success_and_wait;
            begin : ploss
                // pair2 bit A = 520; kill power mid-pulse
                wait (fuse_burn_req && fuse_burn_addr == 10'd520);
                repeat (2) @(negedge clk);
                power_loss = 1'b1;
                repeat (6) @(negedge clk);
                power_loss = 1'b0;
            end
        join
        check(saw_rb_error && rollback_pending,
              "burn error, still pending");
        check(boot_allow, "already-booted image stays allowed");
        read_map;
        check(otp_rb_count == 6'd2, "counter unchanged at 2");
        check(!fuse_map[520] && !fuse_map[521],
              "pair2 incomplete reads 0");
        check(marginal_map[520], "interrupted bit marginal");
        do_reset(1'b0, 1'b1);
        boot(KEY0, 6'd2);           // old image still boots
        check(boot_allow, "old v2 image boots");
        do_reset(1'b0, 1'b1);
        boot(KEY0, 6'd3);           // resume on next v3 boot
        check(boot_allow && rollback_pending, "v3 boots again");
        boot_success_and_wait;
        check(saw_rb_done && !rollback_pending, "resume done");
        read_map;
        check(otp_rb_count == 6'd3, "counter 3 after resume");
        do_reset(1'b0, 1'b1);
        boot(KEY0, 6'd2);
        check(boot_fail, "v2 now rolled back");
        end_case;

        // 7b. Power loss during rollback bit B: bit A burned,
        //     partial pair counts as new level (fail-closed):
        //     old image rejected, new image boots, later
        //     increment completes pair then advances.
        begin_case("power loss mid-rollback bit B fail-closed");
        do_reset(1'b0, 1'b1);
        boot(KEY0, 6'd4);
        check(boot_allow && rollback_pending, "v4 boots");
        fork
            boot_success_and_wait;
            begin : ploss_b
                // pair3 bit B = 523; kill power mid-pulse
                wait (fuse_burn_req && fuse_burn_addr == 10'd523);
                repeat (2) @(negedge clk);
                power_loss = 1'b1;
                repeat (6) @(negedge clk);
                power_loss = 1'b0;
            end
        join
        check(saw_rb_error && rollback_pending,
              "burn error, still pending");
        read_map;
        check(fuse_map[522] && !fuse_map[523],
              "pair3 partial A=1 B=0");
        check(otp_rb_count == 6'd4,
              "partial pair counts as level 4");
        do_reset(1'b0, 1'b1);
        boot(KEY0, 6'd3);
        check(boot_fail, "old v3 rejected after partial burn");
        do_reset(1'b0, 1'b1);
        boot(KEY0, 6'd4);
        check(boot_allow, "v4 boots at partial level");
        do_reset(1'b0, 1'b1);
        boot(KEY0, 6'd5);
        check(boot_allow && rollback_pending, "v5 boots");
        boot_success_and_wait;
        check(saw_rb_done && !rollback_pending,
              "complete pair3 + burn pair4 done");
        read_map;
        check(otp_rb_count == 6'd5, "counter 5");
        check(fuse_map[522] && fuse_map[523],
              "pair3 completed");
        end_case;

        // 8. Brownout during boot read: fail-closed, latched
        begin_case("brownout during boot read fail-closed");
        do_reset(1'b1, 1'b1);
        provision(1'b0, HASH0);
        do_reset(1'b0, 1'b1);
        @(negedge clk);
        pubkey = KEY0; image_sec_version = 6'd0;
        tb_owns_otp = 1'b0; start = 1'b1;
        @(negedge clk); start = 1'b0;
        repeat (50) @(negedge clk);   // inside READ_MAP scan
        check(ver_busy, "verifier busy reading OTP");
        brownout = 1'b1;
        timeout_c = 0;
        while (!boot_fail && timeout_c < 5000) begin
            @(negedge clk); timeout_c = timeout_c + 1;
        end
        check(boot_fail && !boot_allow, "boot_fail");
        check(ver_cpu_hold && pwr_cpu_hold, "cpu held");
        check(pwr_fault && !otp_read_enable && !ls_enable &&
              !pump_enable && !seq_ok, "enables dropped, fault");
        brownout = 1'b0;              // rails back: still fault
        repeat (50) @(negedge clk);
        check(pwr_fault && !seq_ok, "fault latched until reset");
        do_reset(1'b0, 1'b1);         // recovery via reset only
        boot(KEY0, 6'd0);
        check(boot_allow, "boots after reset recovery");
        end_case;

        // 9. 5V never good: no boot, no OTP read
        begin_case("5V never good, no boot");
        do_reset(1'b0, 1'b0);
        @(negedge clk); v5_good = 1'b0;
        repeat (100) @(negedge clk);
        check(pump_enable && !seq_ok && !otp_read_enable,
              "pump on, OTP not readable");
        otp_cmd(CMD_READ_MAP, 10'd0, 1'b0);
        check(last_cmd_error && last_error_code == 4'd1,
              "READ_MAP refused without otp_read_enable");
        @(negedge clk);
        pubkey = KEY0; image_sec_version = 6'd0;
        tb_owns_otp = 1'b0; start = 1'b1;
        @(negedge clk); start = 1'b0;
        repeat (200) @(negedge clk);
        check(!boot_allow && ver_cpu_hold, "no boot without 5V");
        check(!boot_fail && !pwr_fault, "waiting, not faulted");
        @(negedge clk); v5_good = 1'b1;
        timeout_c = 0;
        while (!boot_allow && !boot_fail && timeout_c < 20000) begin
            @(negedge clk); timeout_c = timeout_c + 1;
        end
        check(boot_allow, "boots once 5V stable");
        end_case;

        // 10. provision_lock blocks hash burn, revoke/rollback ok
        begin_case("provision_lock blocks hash, revoke ok");
        do_reset(1'b1, 1'b1);
        provision(1'b0, HASH0);
        burn_bit(10'd580, 1'b0);      // provision_lock
        // first zero bit of HASH0: a real hash-change attempt
        i = 0;
        while (HASH0[i]) i = i + 1;
        burn_bit(i[9:0], 1'b1);
        check(last_error_code == 4'd2, "ERR_LOCKED on hash burn");
        burn_bit(10'd514, 1'b1);      // valid1 also locked
        check(last_error_code == 4'd2, "ERR_LOCKED on valid burn");
        otp_cmd(CMD_REVOKE, 10'd0, 1'b0);
        check(!last_cmd_error, "revoke still works under lock");
        otp_cmd(CMD_INCR_RB, 10'd0, 1'b0);
        check(!last_cmd_error, "rollback incr works under lock");
        read_map;
        check(fuse_map[255:0] == HASH0, "hash unchanged");
        check(fuse_map[513] && otp_rb_count == 6'd1,
              "revoked + counter 1");
        end_case;

        // 11. Marginal bit reads 0, flag readable, re-burn fixes
        begin_case("marginal bit reads 0, flag set");
        do_reset(1'b1, 1'b1);
        fork
            burn_bit(10'd10, 1'b1);
            begin : ploss2
                wait (fuse_burn_req && fuse_burn_addr == 10'd10);
                repeat (2) @(negedge clk);
                power_loss = 1'b1;
                repeat (6) @(negedge clk);
                power_loss = 1'b0;
            end
        join
        check(last_error_code == 4'd5, "ERR_POWER_LOSS");
        read_map;
        check(!fuse_map[10], "marginal bit reads 0");
        check(marginal_map[10], "marginal flag readable");
        burn_bit(10'd10, 1'b0);       // full pulse completes it
        read_map;
        check(fuse_map[10] && !marginal_map[10],
              "re-burn completes, marginal cleared");
        end_case;

        // 12. Signature stub rejection fails closed
        begin_case("signature stub reject fails closed");
        provision(1'b0, HASH0);       // bit10 already burned=HASH0[10]
        do_reset(1'b0, 1'b1);
        sig_ok_cfg = 1'b0;
        boot(KEY0, 6'd0);
        check(boot_fail && !boot_allow && ver_cpu_hold,
              "fail-closed on sig reject");
        check(ver_error_code == 4'd5, "ERR_SIG");
        do_reset(1'b0, 1'b1);
        boot(KEY0, 6'd0);
        check(boot_allow, "boots when sig stub accepts");
        end_case;

        // 13. Regression (owner probe 1): key/version swap
        //     while signature pending must not affect boot;
        //     verifier receives latched key + version.
        begin_case("regression key swap during sig pending");
        do_reset(1'b1, 1'b1);
        provision(1'b0, HASH0);
        @(negedge clk);
        pubkey = KEY0; image_sec_version = 6'd1;
        tb_owns_otp = 1'b0; start = 1'b1;
        @(negedge clk); start = 1'b0;
        timeout_c = 0;
        while (!sig_req && timeout_c < 20000) begin
            @(negedge clk); timeout_c = timeout_c + 1;
        end
        check(sig_req, "sig_req asserted");
        check(sig_pubkey == KEY0, "sig verifier gets latched key");
        check(sig_image_sec_version == 6'd1,
              "sig verifier gets latched version");
        pubkey = KEY_WRONG; image_sec_version = 6'd32;
        timeout_c = 0;
        while (!boot_allow && !boot_fail && timeout_c < 20000) begin
            @(negedge clk); timeout_c = timeout_c + 1;
        end
        check(boot_allow && !boot_fail,
              "boot_allow despite live-input swap");
        check(sig_pubkey == KEY0 &&
              sig_image_sec_version == 6'd1,
              "latched copies unchanged after swap");
        check(rollback_pending, "pending for latched v1");
        end_case;

        // 14. Regression (owner probe 2): mutating
        //     image_sec_version to 32 after boot must not
        //     exhaust the rollback counter on boot_success.
        begin_case("regression version mutation no exhaustion");
        // continues case 13 state: booted latched v1, pending
        image_sec_version = 6'd32;
        boot_success_and_wait;
        check(saw_rb_done && !rollback_pending, "burn done");
        read_map;
        check(otp_rb_count == 6'd1,
              "counter burned only to latched v1, not 32");
        check(fuse_map[516] && fuse_map[517] && !fuse_map[518],
              "only pair0 burned");
        end_case;

        // 15. Regression (owner probe 3): half-burned pair
        //     (A=1,B=0) rebooted at same version must set
        //     pending and complete the pair on boot_success.
        begin_case("regression half-burned pair completed");
        do_reset(1'b1, 1'b1);
        provision(1'b0, HASH0);
        boot(KEY0, 6'd1);
        check(boot_allow && rollback_pending, "v1 boots, pending");
        fork
            boot_success_and_wait;
            begin : ploss_c
                // pair0 bit B = 517; kill power mid-pulse
                wait (fuse_burn_req && fuse_burn_addr == 10'd517);
                repeat (2) @(negedge clk);
                power_loss = 1'b1;
                repeat (6) @(negedge clk);
                power_loss = 1'b0;
            end
        join
        check(saw_rb_error && rollback_pending,
              "bit B burn interrupted, still pending");
        read_map;
        check(fuse_map[516] && !fuse_map[517],
              "pair0 partial A=1 B=0");
        do_reset(1'b0, 1'b1);
        boot(KEY0, 6'd1);
        check(boot_allow, "v1 boots at partial level");
        check(rollback_pending,
              "pending set to complete partial pair");
        boot_success_and_wait;
        check(saw_rb_done && !rollback_pending,
              "pair completion burn done");
        read_map;
        check(fuse_map[516] && fuse_map[517],
              "pair0 both bits after completion");
        check(otp_rb_count == 6'd1, "counter still 1");
        end_case;


        if (errors == 0) begin
            $display("ALL PASS: mission077 otp/rom prototype");
            $finish;
        end else begin
            $display("FAILURES: %0d check(s)", errors);
            $fatal(1, "mission077 tb failed");
        end
    end

    initial begin
        #20000000;
        $fatal(1, "tb watchdog timeout");
    end
endmodule
`default_nettype wire
