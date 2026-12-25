// Mission081 integration TB: boot_verify (REQUIRE_MANIFEST=1)
// + manifest_loader_glue + manifest_gate, real SPI flash
// loads and real aes128 interim MAC. Regression for the
// owner probe: with ld_valid-level wiring, a good load
// followed by an OLD overlay (valid MAC tag, same ABI/
// slot/length/entry) raised overlay_valid on the previous
// verdict while the gate was still hashing, and stayed high
// after the gate rejected it. Glue wires ld_done&&ld_ok /
// ld_done&&!ld_ok instead. Cases:
//   boot resident through gate; good overlay loads;
//   good -> old overlay REJECTED (overlay_valid never
//   rises); failed -> good overlay loads again;
//   pwr_fault mid gate-hash fails the load (overlay_valid
//   never rises, ld_error=6, manifest dropped);
//   manifest re-ingest -> good overlay loads (recovery).
// Manifest is ingested/verified BEFORE loader reset release
// (manifest-first ordering; flash manifest fetch itself is
// still open, soc_full8 REQUIRE_MANIFEST stays 0).
`default_nettype none
`timescale 1ns/1ps
module tb_loader_gate;
    reg clk = 0, rst_gate_n = 0, rst_load_n = 0;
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

    // ---------- SPI flash model (read 0x03, mode 0) ----------
    wire spi_sck, spi_mosi, spi_cs_n;
    reg spi_miso = 1'b1;
    reg [7:0] flash [0:1048575];
    reg [1023:0] flashfile;
    integer fi;
    initial begin
        for (fi = 0; fi < 1048576; fi = fi + 1) flash[fi] = 8'hFF;
        if (!$value$plusargs("FLASH=%s", flashfile))
            flashfile = "flash081.hex";
        $readmemh(flashfile, flash);
    end
    reg [31:0] shreg; reg [15:0] bitpos; reg [23:0] rdaddr;
    reg [7:0] outbyte; reg [2:0] outbit;
    always @(negedge spi_cs_n) begin
        bitpos <= 0; shreg <= 0; outbit <= 7;
    end
    always @(posedge spi_sck) begin
        if (!spi_cs_n) begin
            shreg <= {shreg[30:0], spi_mosi};
            bitpos <= bitpos + 1;
            if (bitpos == 31) begin
                rdaddr <= {shreg[22:0], spi_mosi};
                outbyte <= flash[{shreg[22:0], spi_mosi}];
                outbit <= 7;
            end
        end
    end
    always @(negedge spi_sck) begin
        if (!spi_cs_n && bitpos >= 32) begin
            spi_miso <= outbyte[outbit];
            if (outbit == 0) begin
                rdaddr <= rdaddr + 1;
                outbyte <= flash[rdaddr + 1];
                outbit <= 7;
            end else outbit <= outbit - 1;
        end
    end

    // ---------- loader + AES ----------
    wire imem_wr_en; wire [12:2] imem_wr_addr;
    wire [31:0] imem_wr_data;
    wire aes_req, aes_we; wire [5:2] aes_addr;
    wire [31:0] aes_wdata, aes_rdata;
    reg bus_req = 0, bus_we = 0; reg [5:2] bus_addr = 0;
    reg [31:0] bus_wdata = 0; wire [31:0] bus_rdata;
    wire boot_done, boot_fail, boot_slot, overlay_valid, busy;
    wire [12:0] overlay_entry, resident_len, overlay_len;
    wire load_check_req, load_kind; wire [7:0] load_slot;
    wire [12:0] load_len, load_entry_off;
    wire manifest_load_ok, manifest_load_fail;

    boot_verify #(.PWR_DELAY(10), .REQUIRE_MANIFEST(1)) u_load (
        .clk(clk), .rst_n(rst_load_n),
        .spi_sck(spi_sck), .spi_mosi(spi_mosi),
        .spi_miso(spi_miso), .spi_cs_n(spi_cs_n),
        .imem_wr_en(imem_wr_en), .imem_wr_addr(imem_wr_addr),
        .imem_wr_data(imem_wr_data),
        .aes_req(aes_req), .aes_we(aes_we), .aes_addr(aes_addr),
        .aes_wdata(aes_wdata), .aes_rdata(aes_rdata),
        .otp_key(128'h2b7e151628aed2a6abf7158809cf4f3c),
        .otp_key_valid(1'b1),
        .bus_req(bus_req), .bus_we(bus_we), .bus_addr(bus_addr),
        .bus_wdata(bus_wdata), .bus_rdata(bus_rdata),
        .boot_done(boot_done), .boot_fail(boot_fail),
        .boot_slot(boot_slot), .overlay_valid(overlay_valid),
        .overlay_entry(overlay_entry),
        .resident_len(resident_len), .overlay_len(overlay_len),
        .busy(busy),
        .manifest_load_ok(manifest_load_ok),
        .manifest_load_fail(manifest_load_fail),
        .load_check_req(load_check_req), .load_kind(load_kind),
        .load_slot(load_slot), .load_len(load_len),
        .load_entry_off(load_entry_off));
    aes128 u_aes (.clk(clk), .rst_n(rst_load_n),
        .bus_req(aes_req), .bus_we(aes_we), .bus_addr(aes_addr),
        .bus_wdata(aes_wdata), .bus_rdata(aes_rdata), .irq());

    // imem capture + gate readback port (sync SRAM timing)
    reg [7:0] imem [0:8191];
    integer ii;
    initial for (ii = 0; ii < 8192; ii = ii + 1) imem[ii] = 0;
    always @(posedge clk) begin
        if (imem_wr_en) begin
            imem[{imem_wr_addr, 2'b00}]     <= imem_wr_data[7:0];
            imem[{imem_wr_addr, 2'b00} + 1] <= imem_wr_data[15:8];
            imem[{imem_wr_addr, 2'b00} + 2] <= imem_wr_data[23:16];
            imem[{imem_wr_addr, 2'b00} + 3] <= imem_wr_data[31:24];
        end
    end
    wire rb_req; wire [12:0] rb_addr;
    reg rb_valid = 0; reg [31:0] rb_data = 0;
    always @(posedge clk) begin
        rb_valid <= rb_req;
        if (rb_req)
            rb_data <= {imem[rb_addr+3], imem[rb_addr+2],
                        imem[rb_addr+1], imem[rb_addr]};
    end

    // ---------- manifest gate + glue ----------
    reg mf_start = 0, mf_valid = 0, mf_last = 0;
    reg [7:0] mf_data = 0;
    wire mf_ready, mf_error, manifest_verified;
    wire [255:0] manifest_digest, sig_pubkey, sig_digest;
    wire [15:0] manifest_abi;
    wire [5:0] manifest_sec_version, sig_ver;
    wire sig_req, rom_allow, rom_fail, rb_pend;
    reg sig_done = 0, sig_ok = 0, boot_success = 0, pwr_fault = 0;
    wire otp_cmd_valid; wire [2:0] otp_cmd;
    wire [9:0] otp_cmd_addr; wire otp_cmd_slot;
    reg otp_cmd_ready = 1, otp_cmd_done = 0, otp_cmd_error = 0;
    reg [1023:0] fuse_map;
    wire ld_start, ld_kind, ld_mac_ok;
    wire [7:0] ld_slot;
    wire [12:0] ld_len, ld_entry, ld_base;
    wire ld_busy, ld_done, ld_ok, ld_valid;
    wire [2:0] ld_error;

    manifest_loader_glue u_glue (
        .load_check_req(load_check_req), .load_kind(load_kind),
        .load_slot(load_slot), .load_len(load_len),
        .load_entry_off(load_entry_off),
        .ld_start(ld_start), .ld_kind(ld_kind), .ld_slot(ld_slot),
        .ld_len(ld_len), .ld_entry_off(ld_entry),
        .ld_mac_ok(ld_mac_ok), .ld_rb_base(ld_base),
        .ld_done(ld_done), .ld_ok(ld_ok),
        .manifest_load_ok(), .manifest_load_fail());
    /* NEG080: Mission080 level wiring */
    assign manifest_load_ok = ld_valid && ld_ok;
    assign manifest_load_fail = ld_valid && !ld_ok;

    manifest_gate u_gate (
        .clk(clk), .rst_n(rst_gate_n),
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

    integer rb_level;
    always @(posedge clk) begin
        otp_cmd_done <= otp_cmd_valid;
        if (otp_cmd_valid && otp_cmd == 3'd4) begin
            fuse_map[516 + rb_level*2] <= 1'b1;
            fuse_map[517 + rb_level*2] <= 1'b1;
            rb_level = rb_level + 1;
        end
    end
    localparam [255:0] MF_HASH =
        256'hf3f8cf209dd1713c70bf0f5938eec17e5e419a2988bf6a2372086bc94275d246;
    always @(posedge clk) begin
        sig_done <= sig_req && !sig_done;
        sig_ok <= sig_req && (sig_digest == MF_HASH) &&
                  (sig_ver == 6'd2) &&
                  (sig_pubkey[255:248] == 8'd0);
    end

    reg [7:0] mf [0:87];
    task load_manifest;
        integer i;
        begin
            @(negedge clk); mf_start = 1;
            @(negedge clk); mf_start = 0;
            for (i = 0; i < 88; i = i + 1) begin
                @(negedge clk);
                mf_valid = 1; mf_data = mf[i]; mf_last = (i == 87);
                @(posedge clk);
                while (!mf_ready) @(posedge clk);
            end
            @(negedge clk); mf_valid = 0; mf_last = 0;
            wait (manifest_verified || mf_error);
            repeat (4) @(negedge clk);
        end
    endtask

    // overlay_valid rise monitor (stale-verdict detector).
    // Armed only once the loader has dropped overlay_valid
    // for the new load, so the previous load's still-high
    // valid at trigger time is not counted; a stale-verdict
    // rise during gate hashing is.
    reg saw_valid = 0, mon_en = 0, mon_armed = 0;
    always @(posedge clk) begin
        if (mon_en && busy && !overlay_valid) mon_armed <= 1'b1;
        if (mon_en && mon_armed && overlay_valid)
            saw_valid <= 1'b1;
    end
    task mon_reset;
        begin
            @(negedge clk);
            saw_valid = 0; mon_armed = 0; mon_en = 1;
        end
    endtask

    task trigger_overlay; input [23:0] addr;
        begin
            @(negedge clk);
            bus_req = 1; bus_we = 1; bus_addr = 4'd1;
            bus_wdata = {8'd0, addr};
            @(negedge clk);
            bus_addr = 4'd0; bus_wdata = {16'd0, 8'd3, 7'd0, 1'b1};
            @(negedge clk);
            bus_req = 0; bus_we = 0; bus_wdata = 0;
        end
    endtask

    task wait_idle; integer t;
        begin
            t = 0;
            while (!busy && t < 1000) begin @(posedge clk); t = t + 1; end
            t = 0;
            while (busy && t < 2000000) begin @(posedge clk); t = t + 1; end
            repeat (4) @(negedge clk);
        end
    endtask

    initial begin
        fuse_map = 1024'd0;
        fuse_map[255:0] =
            256'h630dcd2966c4336691125448bbb25b4ff412a49c732db2c8abc1b8581bd710dd;
        fuse_map[512] = 1'b1;
        fuse_map[516] = 1'b1; fuse_map[517] = 1'b1;
        rb_level = 1;
        begin : mf_init
            reg [703:0] hexv;
            hexv = 704'h534d4d460100010002000000000040000000ce7ccfd59b8c3d5ca8bb16d35920e9373a5742e0017ca2e2eceafc44324cc6570301300000000a116864e079d4be5411e1b308e5f819bf30df7fe7d8eee80dcb3c36f204611f;
            for (fi = 0; fi < 88; fi = fi + 1)
                mf[fi] = hexv[703 - fi*8 -: 8];
        end
        repeat (4) @(negedge clk); rst_gate_n = 1;
        load_manifest;
        check(manifest_verified, "manifest verified pre-boot");

        // boot resident through loader+gate
        @(negedge clk); rst_load_n = 1;
        wait_idle;
        check(boot_done && !boot_fail && resident_len == 13'd64,
              "resident boot via gate");

        // good overlay
        mon_reset;
        trigger_overlay(24'h0D1000); wait_idle;
        check(overlay_valid && saw_valid && overlay_len == 13'd48,
              "good overlay loads");

        // good -> OLD overlay (valid MAC): must reject, and
        // overlay_valid must NEVER rise during the load
        mon_reset;
        trigger_overlay(24'h0D2000); wait_idle;
        check(!overlay_valid && !saw_valid && ld_error == 3'd4,
              "old overlay rejected, valid never rose");

        // failed -> good overlay: stale failure must not
        // reject the next good load
        mon_reset;
        trigger_overlay(24'h0D1000); wait_idle;
        check(overlay_valid && saw_valid,
              "good overlay after failure loads");

        // pwr_fault mid gate-hash: load fails, valid never
        // rises, manifest dropped
        mon_reset;
        trigger_overlay(24'h0D1000);
        wait (ld_busy);
        repeat (12) @(negedge clk);
        pwr_fault = 1;
        @(negedge clk); pwr_fault = 0;
        wait_idle;
        check(!overlay_valid && !saw_valid && ld_error == 3'd6 &&
              !manifest_verified,
              "pwr fault mid-hash fails load");

        // recovery: re-ingest manifest, good overlay loads
        load_manifest;
        check(manifest_verified, "manifest re-ingest recovery");
        mon_reset;
        trigger_overlay(24'h0D1000); wait_idle;
        mon_en = 0;
        check(overlay_valid && saw_valid,
              "good overlay after pwr recovery");

        $display("CASES %0d ERRORS %0d", cases, errors);
        if (errors == 0) $display("ALL PASS");
        else $display("FAILURES %0d", errors);
        $finish;
    end
    initial begin
        #50000000; $display("FAIL timeout"); $finish;
    end
endmodule
`default_nettype wire
