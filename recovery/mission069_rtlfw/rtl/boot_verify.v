// Mission069 candidate: hardware verify assist + boot/overlay
// loader. Replaces production boot_loader.v (CRC32-only) and the
// software overlay loader (fw/overlay.c CRC32 into dmem) in the
// 8 KB imem architecture. Production files untouched.
//
// One engine, two modes:
//  BOOT (auto at reset, CPU held): read A/B headers from SPI NOR
//    CS0, pick valid higher-seq slot, stream resident image
//    (<=5 KB) to imem 0x0000 while computing AES-128 CBC-MAC
//    through the EXISTING aes128 core (MMIO-master mux in glue;
//    no second AES core, no resident verifier firmware). Release
//    CPU only on tag match; else try other slot; else retry x3
//    then boot_fail with CPU held (fail-closed, as production).
//  OVERLAY (resident FW trigger via MMIO 0x4000_0800): stream a
//    slot (<=3 KB) to imem window 0x1400, same MAC; overlay_valid
//    drops at start and rises only on tag+ABI+slot-id match.
//    Glue gates overlay fetch on overlay_valid (illegal instr
//    otherwise), so unverified/stale overlay code cannot execute
//    even if resident FW is buggy. CPU has NO imem write path.
//
// Image header v2 (32 B, little-endian words), pack with
// fw/pack_image2.py:
//   [0] magic 'SMT2' (boot) / 'OVL2' (overlay)
//   [1] payload length bytes
//   [2] seq[15:0] | abi_ver[23:16] | slot_id[31:24]
//   [3] entry_off (overlay; 0 for boot)
//   [4..7] tag = AES-128 CBC-MAC, IV=0, over
//          block0 = header words [0..3] bytes || payload
//          zero-padded to 16 B. Length+magic+seq+abi+slot in
//          block0 gives domain separation and blocks CBC-MAC
//          truncation/extension. Overlay abi_ver must equal the
//          booted resident's abi_ver (resident/overlay binding
//          production overlays lack); slot_id must equal the
//          value resident FW requested (slot substitution).
//
// SECURITY LIMITS (retained FAILs, do not overclaim):
//  - Key comes from otp_key port: NO OTP/eFuse block exists yet;
//    candidate TB drives a test key. With key tied/known this is
//    integrity-only like CRC. Production needs OTP key storage +
//    provisioning + debug lockout (owner/foundry decision).
//  - Anti-rollback: seq is MAC'd but an older validly-MAC'd
//    image still boots; needs OTP monotonic counter.
//  - CBC-MAC with length prefix is sound here (fixed format,
//    verify-only, tag 128 b); it is not CMAC -- chosen to avoid
//    subkey-derivation FSM. Side channels not claimed.
//  - AES core is shared with DLMS: while assist is busy the glue
//    owns SPI pins + AES port; CPU SPI/AES MMIO is gated off.
//    Resident ISR uses neither (checked fw/main.c) so metrology
//    latency is unaffected; main-loop DLMS waits for the load.
// Mission080: optional manifest gate hook. With
// REQUIRE_MANIFEST=1, a MAC tag match alone no longer raises
// boot_done/overlay_valid: the loader pulses load_check_req
// (kind/slot/len/entry) and waits in S_WAIT_MANIFEST for the
// manifest_gate SRAM-readback verdict (manifest_load_ok /
// manifest_load_fail). Interim MAC is necessary, never
// sufficient; an old validly-tagged overlay is rejected by
// the gate hash. Default 0 = Mission069/079 behaviour
// (interim MAC only) until manifest fetch + readback port
// arbitration are wired in soc_full8 -- do not claim the
// signed manifest gates production boot yet.
// Mission081 handshake correction (owner integration probe):
// manifest_load_ok/fail MUST be driven from the gate's
// ld_done pulse (ld_done&&ld_ok / ld_done&&!ld_ok, see
// manifest_loader_glue.v), NEVER from the ld_valid level.
// ld_valid/ld_ok hold the PREVIOUS load's verdict until the
// gate samples load_check_req and clears them, but this
// loader enters S_WAIT_MANIFEST on the same edge it pulses
// load_check_req and samples manifest_load_* one cycle
// before that clear -- level wiring accepts a stale verdict
// (old overlay accepted after a good load; good load
// rejected after a failed one). ld_done pulses exactly once
// per check with ld_ok already updated, so it cannot be
// stale. REQUIRE_MANIFEST stays 0 in soc_full8 until the
// gate is actually wired there.
// Mission079 EXECUTED == VERIFIED requirement: code executes
// only from the on-chip imem copy whose bytes were MAC'd as
// they were written (never XIP from flash). resident_len /
// overlay_len are latched ONLY on tag match and cleared when
// a (re)load starts; exec_window_guard uses them so stale
// SRAM tail bytes beyond a shorter verified image cannot
// execute. A flash swap after verification is irrelevant
// until a reload, and every reload re-verifies before
// overlay_valid rises. Future signature design must sign a
// manifest (version+abi+per-slot length/entry/hash table)
// and re-check each load against it -- see
// mission079_exec_verified/EXECUTED_EQUALS_VERIFIED.md.
// Latency (sequential candidate, SCK=clk/2, AES 576 cyc/block):
//  per 16 B block ~256 (SPI) + ~590 (AES+bus) cycles; 3 KB
//  overlay ~16 ms @10 MHz, 5 KB boot ~27 ms. Double-buffering
//  would cut to AES-bound ~11/18 ms; not in candidate.
`default_nettype none
module boot_verify #(
    parameter [23:0] SLOT_A = 24'h000000,
    parameter [23:0] SLOT_B = 24'h020000,
    parameter integer RESIDENT_BYTES = 5120,
    parameter integer OVERLAY_BYTES  = 3072,
    parameter [12:0]  OVERLAY_BASE   = 13'h1400,
    parameter integer PWR_DELAY = 10000,
    parameter integer REQUIRE_MANIFEST = 0
) (
    input  wire        clk,
    input  wire        rst_n,          // synchronous, active low
    output reg         spi_sck,
    output reg         spi_mosi,
    input  wire        spi_miso,
    output reg         spi_cs_n,
    output reg         imem_wr_en,
    output reg  [12:2] imem_wr_addr,
    output reg  [31:0] imem_wr_data,
    output reg         aes_req,
    output reg         aes_we,
    output reg  [5:2]  aes_addr,
    output reg  [31:0] aes_wdata,
    input  wire [31:0] aes_rdata,
    input  wire [127:0] otp_key,       // [127:120] = key byte 0
    input  wire        otp_key_valid,
    input  wire        bus_req,
    input  wire        bus_we,
    input  wire [5:2]  bus_addr,
    input  wire [31:0] bus_wdata,
    output reg  [31:0] bus_rdata,
    output reg         boot_done,
    output reg         boot_fail,
    output reg         boot_slot,
    output reg         overlay_valid,
    output reg  [12:0] overlay_entry,
    output reg  [12:0] resident_len,   // verified bytes, 0 until boot tag ok
    output reg  [12:0] overlay_len,    // verified bytes, 0 unless overlay_valid
    output wire        busy,
    // Mission080/081 manifest gate hook (REQUIRE_MANIFEST=1).
    // Drive from ld_done pulse ONLY (manifest_loader_glue.v);
    // ld_valid&&ld_ok level wiring is a stale-verdict bug.
    input  wire        manifest_load_ok,   // gate ld_done&&ld_ok
    input  wire        manifest_load_fail, // gate ld_done&&!ld_ok
    output reg         load_check_req,     // pulse on MAC match
    output reg         load_kind,          // 0 resident 1 overlay
    output reg  [7:0]  load_slot,
    output reg  [12:0] load_len,
    output reg  [12:0] load_entry_off
);
    localparam [31:0] MAGIC_BOOT = 32'h32544D53; // 'SMT2' LE
    localparam [31:0] MAGIC_OVL  = 32'h324C564F; // 'OVL2' LE
    localparam S_DELAY=4'd0, S_HDR=4'd1, S_GAP=4'd2, S_STREAM=4'd3,
               S_AESW=4'd4, S_AESP=4'd5, S_AESR=4'd6, S_CMP=4'd7,
               S_IDLE=4'd8, S_FAIL=4'd9, S_PAUSE=4'd10, S_WAIT_MANIFEST=4'd11;
    reg [3:0] state, ret_state;
    reg mode_ovl, tried_other, sel_slot, fallback_pend;
    reg hdr_checked, pick_done, load_started, ovl_hdr_pend;
    reg final_blk, pause_req;
    reg [1:0] attempt;
    reg [13:0] delay_cnt;
    reg [31:0] hdr [0:7];
    reg [12:0] len_a, len_b;
    reg [15:0] seq_a, seq_b;
    reg [7:0]  abi_a, abi_b, boot_abi;
    reg [15:0] boot_seq;
    reg        valid_a, valid_b;
    reg [127:0] tag_a, tag_b;
    reg [31:0] hdr0_a,hdr1_a,hdr2_a,hdr3_a,hdr0_b,hdr1_b,hdr2_b,hdr3_b;
    reg [12:0] img_len, byte_pos, img_entry_off;
    reg [127:0] mac_x, blk, tag_expect, aes_out;
    reg [4:0]  blk_fill;
    reg        blk_is_hdr;
    reg [7:0]  expect_slot_id;
    reg        done_ok, err_flag;
    // SPI byte engine
    reg        spi_active;
    reg [1:0]  spi_phase;              // 0 cmd, 1 addr, 2 data
    reg [5:0]  bit_cnt;
    reg        sck_phase;
    reg [31:0] cmd_shift;              // {cmd, addr} MSB first
    reg [7:0]  rx_shift;
    reg [12:0] rx_left;
    wire rx_byte_done = spi_active && (spi_phase==2'd2) &&
                        sck_phase && (bit_cnt==0);
    wire [7:0] rx_byte = {rx_shift[6:0], spi_miso};
    // imem word assembly
    reg [23:0] word_buf;
    reg [1:0]  byte_in_word;
    reg [12:2] wr_ptr;
    reg [3:0]  aes_step;
    reg [23:0] ovl_slot_addr;
    reg        start_pend;
    reg [7:0]  start_slot_id;

    assign busy = (state != S_IDLE) && (state != S_FAIL);
    wire [12:0] sel_len = sel_slot ? len_b : len_a;
    wire other_valid = sel_slot ? valid_a : valid_b;

    task start_read;
        input [23:0] a;
        input [12:0] nbytes;
        begin
            spi_cs_n <= 1'b0; spi_active <= 1'b1;
            spi_phase <= 2'd0; bit_cnt <= 6'd7; sck_phase <= 1'b0;
            cmd_shift <= {8'h03, a};
            rx_left <= nbytes;
        end
    endtask

    task latch_hdr;
        input which;
        reg ok;
        begin
            ok = (hdr[0] == MAGIC_BOOT) && hdr[1] >= 32'd4 &&
                 hdr[1] <= RESIDENT_BYTES && otp_key_valid;
            if (!which) begin
                valid_a <= ok; len_a <= hdr[1][12:0];
                seq_a <= hdr[2][15:0]; abi_a <= hdr[2][23:16];
                tag_a <= {hdr[4],hdr[5],hdr[6],hdr[7]};
                hdr0_a <= hdr[0]; hdr1_a <= hdr[1];
                hdr2_a <= hdr[2]; hdr3_a <= hdr[3];
            end else begin
                valid_b <= ok; len_b <= hdr[1][12:0];
                seq_b <= hdr[2][15:0]; abi_b <= hdr[2][23:16];
                tag_b <= {hdr[4],hdr[5],hdr[6],hdr[7]};
                hdr0_b <= hdr[0]; hdr1_b <= hdr[1];
                hdr2_b <= hdr[2]; hdr3_b <= hdr[3];
            end
        end
    endtask

    function [31:0] bswap; input [31:0] w;
        bswap = {w[7:0], w[15:8], w[23:16], w[31:24]};
    endfunction

    // begin MAC+stream: block0 AES first, payload SPI armed paused.
    // blk0/tag arrive as LE header words; MAC byte stream is
    // header bytes in flash order, so byte-swap each word.
    task begin_payload;
        input [23:0] paddr;
        input [12:0] base;
        input [127:0] blk0;
        input [127:0] tag;
        input [12:0] len;
        begin
            img_len <= len;
            tag_expect <= {bswap(tag[127:96]), bswap(tag[95:64]),
                           bswap(tag[63:32]), bswap(tag[31:0])};
            blk <= {bswap(blk0[127:96]), bswap(blk0[95:64]),
                    bswap(blk0[63:32]), bswap(blk0[31:0])}; blk_is_hdr <= 1'b1; blk_fill <= 5'd16;
            mac_x <= 128'd0; final_blk <= 1'b0;
            byte_pos <= 13'd0; byte_in_word <= 2'd0;
            wr_ptr <= base[12:2];
            spi_cs_n <= 1'b0; spi_active <= 1'b0;
            spi_phase <= 2'd0; bit_cnt <= 6'd7; sck_phase <= 1'b0;
            cmd_shift <= {8'h03, paddr};
            rx_left <= len;
            aes_step <= 4'd0;
            state <= S_AESW;
        end
    endtask

    task retry_or_fail;
        begin
            if (attempt < 2'd2) begin
                attempt <= attempt + 2'd1;
                hdr_checked <= 1'b0; pick_done <= 1'b0;
                load_started <= 1'b0; tried_other <= 1'b0;
                fallback_pend <= 1'b0;
                valid_a <= 1'b0; valid_b <= 1'b0;
                delay_cnt <= 14'd100;
                state <= S_DELAY;
            end else state <= S_FAIL;
        end
    endtask

    always @(posedge clk) begin
        if (!rst_n) begin
            state <= S_DELAY; mode_ovl <= 1'b0; attempt <= 2'd0;
            tried_other <= 1'b0; sel_slot <= 1'b0;
            fallback_pend <= 1'b0; hdr_checked <= 1'b0;
            pick_done <= 1'b0; load_started <= 1'b0;
            ovl_hdr_pend <= 1'b0; final_blk <= 1'b0; pause_req <= 1'b0;
            delay_cnt <= PWR_DELAY[13:0];
            boot_done <= 1'b0; boot_fail <= 1'b0; boot_slot <= 1'b0;
            overlay_valid <= 1'b0; overlay_entry <= 13'd0;
            resident_len <= 13'd0; overlay_len <= 13'd0;
            spi_sck <= 1'b0; spi_mosi <= 1'b0; spi_cs_n <= 1'b1;
            spi_active <= 1'b0; imem_wr_en <= 1'b0;
            aes_req <= 1'b0; aes_we <= 1'b0;
            valid_a <= 1'b0; valid_b <= 1'b0;
            done_ok <= 1'b0; err_flag <= 1'b0; start_pend <= 1'b0;
            load_check_req <= 1'b0; load_kind <= 1'b0;
            load_slot <= 8'd0; load_len <= 13'd0;
            load_entry_off <= 13'd0;
            ovl_slot_addr <= 24'd0; boot_abi <= 8'd0; boot_seq <= 16'd0;
            byte_pos <= 13'd0;
        end else begin
            imem_wr_en <= 1'b0;
            aes_req <= 1'b0;
            load_check_req <= 1'b0;

            if (bus_req && bus_we && boot_done && state == S_IDLE) begin
                if (bus_addr == 4'd1) ovl_slot_addr <= bus_wdata[23:0];
                if (bus_addr == 4'd0 && bus_wdata[0]) begin
                    start_pend <= 1'b1;
                    start_slot_id <= bus_wdata[15:8];
                end
            end

            // SPI byte engine; pause_req stops it with SCK low
            // (NOR read tolerates clock pause, CS held).
            if (spi_active) begin
                if (!sck_phase) begin
                    spi_sck <= 1'b0;
                    spi_mosi <= cmd_shift[31];
                    sck_phase <= 1'b1;
                    if (pause_req) begin
                        spi_active <= 1'b0;
                        pause_req <= 1'b0;
                    end
                end else begin
                    spi_sck <= 1'b1;
                    sck_phase <= 1'b0;
                    rx_shift <= {rx_shift[6:0], spi_miso};
                    cmd_shift <= {cmd_shift[30:0], 1'b0};
                    if (bit_cnt == 0) begin
                        if (spi_phase == 2'd0) begin
                            spi_phase <= 2'd1; bit_cnt <= 6'd23;
                        end else if (spi_phase == 2'd1) begin
                            spi_phase <= 2'd2; bit_cnt <= 6'd7;
                        end else begin
                            bit_cnt <= 6'd7;
                            rx_left <= rx_left - 13'd1;
                            if (rx_left == 13'd1) begin
                                spi_active <= 1'b0;
                                spi_cs_n <= 1'b1;
                                spi_sck <= 1'b0;
                            end
                        end
                    end else bit_cnt <= bit_cnt - 6'd1;
                end
            end

            case (state)
            S_DELAY: begin
                if (delay_cnt == 0) begin
                    mode_ovl <= 1'b0;
                    byte_pos <= 13'd0;
                    ret_state <= S_GAP;
                    start_read(SLOT_A, 13'd32);
                    state <= S_HDR;
                end else delay_cnt <= delay_cnt - 14'd1;
            end

            S_HDR: begin
                if (rx_byte_done) begin
                    hdr[byte_pos[4:2]] <=
                        {rx_byte, hdr[byte_pos[4:2]][31:8]};
                    byte_pos <= byte_pos + 13'd1;
                end
                if (!spi_active && byte_pos == 13'd32)
                    state <= ret_state;
            end

            S_GAP: begin
                spi_cs_n <= 1'b1; spi_sck <= 1'b0;
                if (!boot_done && !mode_ovl) begin
                    if (!hdr_checked) begin
                        latch_hdr(1'b0);
                        hdr_checked <= 1'b1;
                        byte_pos <= 13'd0;
                        ret_state <= S_GAP;
                        start_read(SLOT_B, 13'd32);
                        state <= S_HDR;
                    end else if (!pick_done) begin
                        latch_hdr(1'b1);
                        pick_done <= 1'b1;
                    end else if (!load_started) begin
                        if (!valid_a && !valid_b) retry_or_fail;
                        else begin
                            if (!fallback_pend)
                                sel_slot <= (valid_a && valid_b) ?
                                            (seq_b > seq_a) : valid_b;
                            load_started <= 1'b1;
                        end
                    end else begin
                        begin_payload(
                            (sel_slot ? SLOT_B : SLOT_A) + 24'd32,
                            13'd0,
                            sel_slot ? {hdr0_b,hdr1_b,hdr2_b,hdr3_b}
                                     : {hdr0_a,hdr1_a,hdr2_a,hdr3_a},
                            sel_slot ? tag_b : tag_a,
                            sel_len);
                    end
                end else if (start_pend) begin
                    start_pend <= 1'b0;
                    mode_ovl <= 1'b1;
                    overlay_valid <= 1'b0; overlay_len <= 13'd0;
                    done_ok <= 1'b0; err_flag <= 1'b0;
                    expect_slot_id <= start_slot_id;
                    ovl_hdr_pend <= 1'b1;
                    byte_pos <= 13'd0;
                    ret_state <= S_STREAM;
                    start_read(ovl_slot_addr, 13'd32);
                    state <= S_HDR;
                end else state <= S_IDLE;
            end

            S_STREAM: begin
                if (ovl_hdr_pend) begin
                    ovl_hdr_pend <= 1'b0;
                    if (hdr[0] == MAGIC_OVL &&
                        hdr[1] >= 32'd4 && hdr[1] <= OVERLAY_BYTES &&
                        hdr[3] < hdr[1] && !hdr[3][0] &&
                        hdr[2][23:16] == boot_abi &&
                        hdr[2][31:24] == expect_slot_id &&
                        otp_key_valid) begin
                        img_entry_off <= hdr[3][12:0];
                        begin_payload(ovl_slot_addr + 24'd32,
                            OVERLAY_BASE,
                            {hdr[0],hdr[1],hdr[2],hdr[3]},
                            {hdr[4],hdr[5],hdr[6],hdr[7]},
                            hdr[1][12:0]);
                    end else begin
                        err_flag <= 1'b1; state <= S_IDLE;
                    end
                end else if (rx_byte_done) begin
                    blk <= {blk[119:0], rx_byte};
                    blk_fill <= blk_fill + 5'd1;
                    byte_pos <= byte_pos + 13'd1;
                    case (byte_in_word)
                    2'd0: word_buf[7:0]   <= rx_byte;
                    2'd1: word_buf[15:8]  <= rx_byte;
                    2'd2: word_buf[23:16] <= rx_byte;
                    default: begin
                        imem_wr_en <= 1'b1;
                        imem_wr_addr <= wr_ptr;
                        imem_wr_data <= {rx_byte, word_buf};
                        wr_ptr <= wr_ptr + 11'd1;
                    end
                    endcase
                    byte_in_word <= byte_in_word + 2'd1;
                    if (blk_fill == 5'd15 && byte_pos + 13'd1 < img_len) begin
                        pause_req <= 1'b1;
                        state <= S_PAUSE;
                    end
                end else if (!spi_active && byte_pos >= img_len) begin
                    if (blk_fill == 5'd16) begin
                        final_blk <= 1'b1;
                        aes_step <= 4'd0; state <= S_AESW;
                    end else if (blk_fill != 5'd0) begin
                        blk <= blk << (8 * (16 - blk_fill));
                        final_blk <= 1'b1;
                        aes_step <= 4'd0; state <= S_AESW;
                    end else state <= S_CMP;
                end
            end

            S_PAUSE: begin
                if (!spi_active) begin
                    aes_step <= 4'd0; state <= S_AESW;
                end
            end

            S_AESW: begin
                aes_req <= 1'b1; aes_we <= 1'b1;
                case (aes_step)
                4'd0: begin aes_addr<=4'd1; aes_wdata<=otp_key[127:96]; end
                4'd1: begin aes_addr<=4'd2; aes_wdata<=otp_key[95:64]; end
                4'd2: begin aes_addr<=4'd3; aes_wdata<=otp_key[63:32]; end
                4'd3: begin aes_addr<=4'd4; aes_wdata<=otp_key[31:0]; end
                4'd4: begin aes_addr<=4'd5;
                            aes_wdata<=mac_x[127:96]^blk[127:96]; end
                4'd5: begin aes_addr<=4'd6;
                            aes_wdata<=mac_x[95:64]^blk[95:64]; end
                4'd6: begin aes_addr<=4'd7;
                            aes_wdata<=mac_x[63:32]^blk[63:32]; end
                4'd7: begin aes_addr<=4'd8;
                            aes_wdata<=mac_x[31:0]^blk[31:0]; end
                default: begin aes_addr<=4'd0; aes_wdata<=32'd1; end
                endcase
                if (aes_step == 4'd8) begin
                    aes_step <= 4'd9; state <= S_AESP;
                end else aes_step <= aes_step + 4'd1;
            end

            S_AESP: begin
                aes_req <= 1'b1; aes_we <= 1'b0; aes_addr <= 4'd0;
                if (aes_rdata[1]) begin
                    aes_step <= 4'd10; state <= S_AESR;
                end
            end

            S_AESR: begin
                aes_req <= 1'b1; aes_we <= 1'b0;
                aes_addr <= aes_step - 4'd1; // 10..13 -> OUT0..3 (9..12)
                case (aes_step)
                4'd11: aes_out[127:96] <= aes_rdata;
                4'd12: aes_out[95:64]  <= aes_rdata;
                4'd13: aes_out[63:32]  <= aes_rdata;
                default: ;
                endcase
                if (aes_step == 4'd14) begin
                    aes_req <= 1'b1; aes_we <= 1'b1;   // zeroize
                    aes_addr <= 4'd0; aes_wdata <= 32'd8;
                    mac_x <= {aes_out[127:32], aes_rdata};
                    blk_fill <= 5'd0;
                    if (final_blk) begin
                        final_blk <= 1'b0;
                        state <= S_CMP;
                    end else begin
                        blk_is_hdr <= 1'b0;
                        if (byte_pos < img_len) spi_active <= 1'b1;
                        state <= S_STREAM;
                    end
                end else aes_step <= aes_step + 4'd1;
            end

            S_CMP: begin
                if (byte_in_word != 2'd0) begin
                    imem_wr_en <= 1'b1;
                    imem_wr_addr <= wr_ptr;
                    imem_wr_data <= (byte_in_word == 2'd1) ?
                        {24'd0, word_buf[7:0]} :
                        (byte_in_word == 2'd2) ?
                        {16'd0, word_buf[15:0]} :
                        {8'd0, word_buf};
                    byte_in_word <= 2'd0;
                end else if (mac_x == tag_expect &&
                              REQUIRE_MANIFEST != 0) begin
                    load_check_req <= 1'b1;
                    load_kind <= mode_ovl;
                    load_slot <= mode_ovl ? expect_slot_id : 8'd0;
                    load_len <= img_len;
                    load_entry_off <= mode_ovl ? img_entry_off
                                               : 13'd0;
                    state <= S_WAIT_MANIFEST;
                end else if (mac_x == tag_expect) begin
                    if (!mode_ovl) begin
                        boot_done <= 1'b1;
                        resident_len <= img_len;
                        boot_slot <= sel_slot;
                        boot_abi <= sel_slot ? abi_b : abi_a;
                        boot_seq <= sel_slot ? seq_b : seq_a;
                    end else begin
                        overlay_valid <= 1'b1;
                        overlay_len <= img_len;
                        overlay_entry <= OVERLAY_BASE + img_entry_off;
                        done_ok <= 1'b1;
                    end
                    mode_ovl <= 1'b0;
                    state <= S_IDLE;
                end else if (!mode_ovl) begin
                    if (!tried_other && other_valid) begin
                        tried_other <= 1'b1;
                        fallback_pend <= 1'b1;
                        sel_slot <= ~sel_slot;
                        load_started <= 1'b0;
                        state <= S_GAP;
                    end else retry_or_fail;
                end else begin
                    err_flag <= 1'b1;
                    overlay_valid <= 1'b0; overlay_len <= 13'd0;
                    mode_ovl <= 1'b0;
                    state <= S_IDLE;
                end
            end

            S_WAIT_MANIFEST: begin
                if (manifest_load_fail) begin
                    // Same disposition as MAC mismatch.
                    if (!mode_ovl) begin
                        if (!tried_other && other_valid) begin
                            tried_other <= 1'b1;
                            fallback_pend <= 1'b1;
                            sel_slot <= ~sel_slot;
                            load_started <= 1'b0;
                            state <= S_GAP;
                        end else retry_or_fail;
                    end else begin
                        err_flag <= 1'b1;
                        overlay_valid <= 1'b0; overlay_len <= 13'd0;
                        mode_ovl <= 1'b0;
                        state <= S_IDLE;
                    end
                end else if (manifest_load_ok) begin
                    if (!mode_ovl) begin
                        boot_done <= 1'b1;
                        resident_len <= img_len;
                        boot_slot <= sel_slot;
                        boot_abi <= sel_slot ? abi_b : abi_a;
                        boot_seq <= sel_slot ? seq_b : seq_a;
                    end else begin
                        overlay_valid <= 1'b1;
                        overlay_len <= img_len;
                        overlay_entry <= OVERLAY_BASE + img_entry_off;
                        done_ok <= 1'b1;
                    end
                    mode_ovl <= 1'b0;
                    state <= S_IDLE;
                end
            end
            S_IDLE: if (start_pend) state <= S_GAP;
            S_FAIL: boot_fail <= 1'b1;
            default: state <= S_FAIL;
            endcase
        end
    end

    always @* begin
        case (bus_addr)
        4'd0: bus_rdata = {8'd0, boot_abi, 2'b00, boot_fail,
                           boot_done, overlay_valid, err_flag,
                           done_ok, busy};
        4'd1: bus_rdata = {8'd0, ovl_slot_addr};
        4'd2: bus_rdata = {19'd0, overlay_entry};
        4'd3: bus_rdata = {boot_seq, 7'd0, boot_slot, boot_abi};
        default: bus_rdata = 32'hDEADBEEF;
        endcase
    end
endmodule
`default_nettype wire
