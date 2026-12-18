// boot_loader.v -- hardware SPI-NOR boot loader (milestone 5aa).
//
// Closes the 5z tapeout blocker: imem is SRAM (OCD macros), so the
// firmware image must be loaded at power-on. A small FSM (no boot
// ROM, no CPU involvement -- the CPU is held in reset until
// boot_done) reads the image from the external SPI NOR flash on
// CS0, the same flash the SPI peripheral later uses for
// load-profile storage. PPA: one FSM + CRC32, no ROM macro, no
// extra pins; SCK = clk/2 (5 MHz at the 10 MHz system clock, well
// inside any NOR read spec).
//
// Flash layout: two image slots (A/B) for safe field update via
// DLMS image transfer -- write the inactive slot, bump seq, reboot;
// a corrupt/interrupted write falls back to the other slot.
//   slot A @ 0x000000, slot B @ 0x020000 (128 KB apart, 64 KB
//   erase-block aligned; header+image <= 8 KB + 16 B per slot)
//   header 16 B, little-endian words:
//     [0] magic bytes 'S','M','E','T'  (word 0x54454D53)
//     [1] image length in bytes (multiple of 4, 4..8192)
//     [2] sequence number, low 16 bits (higher wins; unsigned
//         compare; wrap after 65535 updates is a non-issue at
//         meter firmware-update rates)
//     [3] CRC-32 (IEEE, reflected) of the image bytes
//   image bytes follow the header, loaded to imem word 0 upward.
// Pack images with fw/pack_boot_image.py.
//
// Boot sequence: 1 ms flash power-up delay, read both headers,
// pick the valid slot with the higher seq, stream the image into
// imem while computing CRC-32, verify; on CRC failure try the
// other valid slot; if neither works, retry the whole sequence
// 3x (transient flash/power issues) then assert boot_fail with
// the CPU still held in reset (fail-safe: a meter that cannot
// verify its firmware must not run unverified code).
//
// SECURITY LIMIT (honest): CRC-32 is integrity, not authenticity.
// Production needs a signature check (e.g. Ed25519 verify in a
// mask-ROM first stage, or eFuse-keyed HMAC) before BIS/DLMS
// security sign-off; that is a product decision, not silently
// assumed here. This loader is the integrity + A/B update path.
`default_nettype none
module boot_loader #(
    parameter [23:0] SLOT_A = 24'h000000,
    parameter [23:0] SLOT_B = 24'h020000,
    parameter integer IMEM_BYTES = 8192,
    parameter integer PWR_DELAY = 10000   // cycles @10MHz = 1 ms
) (
    input  wire        clk,
    input  wire        rst_n,
    // SPI NOR flash (CS0), mode 0
    output reg         spi_sck,
    output reg         spi_mosi,
    input  wire        spi_miso,
    output reg         spi_cs_n,
    // imem write port (CPU held in reset while this is active)
    output reg         imem_wr_en,
    output reg  [12:2] imem_wr_addr,
    output reg  [31:0] imem_wr_data,
    // status
    output reg         boot_done,   // image loaded+verified, release CPU
    output reg         boot_fail,   // no valid image; CPU stays held
    output reg         boot_slot    // 0 = slot A, 1 = slot B (valid at done)
);
    localparam [31:0] MAGIC = 32'h54454D53; // 'S','M','E','T' LE

    // CRC-32 IEEE reflected, one byte per call.
    function [31:0] crc32_byte;
        input [31:0] crc_in;
        input [7:0]  data;
        integer i;
        reg [31:0] c;
        begin
            c = crc_in ^ {24'd0, data};
            for (i = 0; i < 8; i = i + 1)
                c = c[0] ? ((c >> 1) ^ 32'hEDB88320) : (c >> 1);
            crc32_byte = c;
        end
    endfunction

    // stages
    localparam ST_DELAY = 3'd0, ST_CMD = 3'd1, ST_DATA = 3'd2,
               ST_END   = 3'd3, ST_DONE = 3'd4, ST_FAIL = 3'd5,
               ST_GAP   = 3'd6;  // CS-high gap between transactions
    // transaction kinds
    localparam TX_HDR_A = 2'd0, TX_HDR_B = 2'd1, TX_IMG = 2'd2;

    reg [2:0]  state;
    reg [1:0]  txn;
    reg        phase;            // 0: sck low/drive, 1: sck high/sample
    reg [13:0] delay_cnt;
    reg [23:0] cmd_addr;         // flash address for current txn
    reg [5:0]  bit_cnt;          // cmd bits remaining / data bit in byte
    reg [13:0] byte_cnt;         // bytes remaining in transaction
    reg [7:0]  rx_shift;
    reg [23:0] word_buf;         // first 3 bytes of current word
    reg [1:0]  byte_in_word;
    reg [10:0] word_idx;         // imem word index (image load)
    reg [31:0] crc;
    reg [1:0]  attempt;
    reg        tried_fallback;
    reg [1:0]  hdr_word;         // header word index being received
    reg        magic_ok, len_ok; // capture flags for current header

    // Slim per-slot header storage (5aa PPA: full 4-word headers +
    // sel/other copies cost 557 flops / 0.066 mm2; only len/seq/crc
    // + valid are needed, sel/other are combinational muxes).
    reg [13:0] len_a, len_b;
    reg [15:0] seq_a, seq_b;
    reg [31:0] crc_a, crc_b;
    reg        valid_a, valid_b;

    reg        sel_slot;
    wire [13:0] sel_len   = sel_slot ? len_b : len_a;
    wire [31:0] sel_crc   = sel_slot ? crc_b : crc_a;
    wire [13:0] other_len = sel_slot ? len_a : len_b;
    wire        other_valid = sel_slot ? valid_a : valid_b;

    // byte completing this cycle (last data bit sampled now)
    wire [7:0] rx_byte = {rx_shift[6:0], spi_miso};
    wire byte_done = (state == ST_DATA) && phase && (bit_cnt == 0);

    reg [1:0]  pend_kind;
    reg [23:0] pend_addr;
    reg [13:0] pend_len;
    reg [1:0]  gap_cnt;
    // Queue next transaction after a CS-high gap (NOR flash needs CS
    // to rise between commands; back-to-back start_txn would keep CS
    // asserted and the second command would be ignored).
    task queue_txn;
        input [1:0]  kind;
        input [23:0] addr;
        input [13:0] nbytes;
        begin
            pend_kind <= kind; pend_addr <= addr; pend_len <= nbytes;
            gap_cnt <= 2'd0;
            state <= ST_GAP;
        end
    endtask

    task start_txn;
        input [1:0]  kind;
        input [23:0] addr;
        input [13:0] nbytes;
        begin
            txn       <= kind;
            cmd_addr  <= addr;
            byte_cnt  <= nbytes;
            bit_cnt   <= 6'd31;
            phase     <= 1'b0;
            byte_in_word <= 2'd0;
            hdr_word  <= 2'd0;
            word_idx  <= 11'd0;
            crc       <= 32'hFFFFFFFF;
            magic_ok  <= 1'b0;
            len_ok    <= 1'b0;
            spi_cs_n  <= 1'b0;
            spi_sck   <= 1'b0;
            state     <= ST_CMD;
        end
    endtask

    always @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state <= ST_DELAY; txn <= TX_HDR_A; phase <= 1'b0;
            delay_cnt <= 0; attempt <= 0; tried_fallback <= 1'b0;
            spi_sck <= 1'b0; spi_mosi <= 1'b0; spi_cs_n <= 1'b1;
            imem_wr_en <= 1'b0; imem_wr_addr <= 0; imem_wr_data <= 0;
            boot_done <= 1'b0; boot_fail <= 1'b0; boot_slot <= 1'b0;
            sel_slot <= 1'b0; valid_a <= 1'b0; valid_b <= 1'b0;
        end else begin
            imem_wr_en <= 1'b0;   // single-cycle pulse, set below
            case (state)
            ST_DELAY: begin
                spi_cs_n <= 1'b1; spi_sck <= 1'b0;
                if (delay_cnt >= PWR_DELAY[13:0]) begin
                    delay_cnt <= 0;
                    start_txn(TX_HDR_A, SLOT_A, 14'd16);
                end else
                    delay_cnt <= delay_cnt + 14'd1;
            end
            ST_CMD: begin
                if (!phase) begin
                    spi_sck  <= 1'b0;
                    // cmd 0x03 then 24-bit address, MSB first
                    spi_mosi <= (bit_cnt >= 6'd24) ?
                        ((bit_cnt == 6'd25) || (bit_cnt == 6'd24)) :
                        cmd_addr[bit_cnt[4:0]];
                    phase    <= 1'b1;
                end else begin
                    spi_sck   <= 1'b1;
                    phase     <= 1'b0;
                    if (bit_cnt == 0) begin
                        bit_cnt <= 6'd7;
                        state   <= ST_DATA;
                    end else
                        bit_cnt <= bit_cnt - 6'd1;
                end
            end
            ST_DATA: begin
                if (!phase) begin
                    spi_sck  <= 1'b0;
                    spi_mosi <= 1'b0;
                    phase    <= 1'b1;
                end else begin
                    spi_sck  <= 1'b1;
                    rx_shift <= {rx_shift[6:0], spi_miso};
                    phase    <= 1'b0;
                    if (bit_cnt != 0) begin
                        bit_cnt <= bit_cnt - 6'd1;
                    end else begin
                        bit_cnt <= 6'd7;
                        // ---- byte complete: rx_byte ----
                        if (txn == TX_IMG)
                            crc <= crc32_byte(crc, rx_byte);
                        if (byte_in_word != 2'd3) begin
                            word_buf[8*byte_in_word +: 8] <= rx_byte;
                            byte_in_word <= byte_in_word + 2'd1;
                        end else begin
                            byte_in_word <= 2'd0;
                            if (txn != TX_IMG) begin
                                // header word capture (slim, see regs)
                                case (hdr_word)
                                2'd0: magic_ok <=
                                    ({rx_byte, word_buf} == MAGIC);
                                2'd1: begin
                                    len_ok <= ({rx_byte, word_buf} >= 4) &&
                                        ({rx_byte, word_buf} <= IMEM_BYTES) &&
                                        (word_buf[1:0] == 2'b00);
                                    if (txn == TX_HDR_A)
                                        len_a <= word_buf[13:0];
                                    else
                                        len_b <= word_buf[13:0];
                                end
                                2'd2: if (txn == TX_HDR_A)
                                        seq_a <= word_buf[15:0];
                                      else
                                        seq_b <= word_buf[15:0];
                                default: begin
                                    if (txn == TX_HDR_A) begin
                                        crc_a <= {rx_byte, word_buf};
                                        valid_a <= magic_ok && len_ok;
                                    end else begin
                                        crc_b <= {rx_byte, word_buf};
                                        valid_b <= magic_ok && len_ok;
                                    end
                                end
                                endcase
                                hdr_word <= hdr_word + 2'd1;
                            end else begin
                                imem_wr_en   <= 1'b1;
                                imem_wr_addr <= word_idx;
                                imem_wr_data <= {rx_byte, word_buf};
                                word_idx     <= word_idx + 11'd1;
                            end
                        end
                        if (byte_cnt == 14'd1) begin
                            byte_cnt <= 0;
                            state    <= ST_END;
                        end else
                            byte_cnt <= byte_cnt - 14'd1;
                    end
                end
            end
            ST_END: begin
                spi_cs_n <= 1'b1;
                spi_sck  <= 1'b0;
                phase    <= 1'b0;
                case (txn)
                TX_HDR_A: queue_txn(TX_HDR_B, SLOT_B, 14'd16);
                TX_HDR_B: begin
                    // pick slot: valid + higher seq wins, tie -> A
                    if (valid_a && valid_b) begin
                        sel_slot <= (seq_b > seq_a);
                        queue_txn(TX_IMG,
                            ((seq_b > seq_a) ? SLOT_B : SLOT_A) + 24'd16,
                            (seq_b > seq_a) ? len_b : len_a);
                    end else if (valid_a) begin
                        sel_slot <= 1'b0;
                        queue_txn(TX_IMG, SLOT_A + 24'd16, len_a);
                    end else if (valid_b) begin
                        sel_slot <= 1'b1;
                        queue_txn(TX_IMG, SLOT_B + 24'd16, len_b);
                    end else if (attempt != 2'd2) begin
                        attempt <= attempt + 2'd1;
                        state   <= ST_DELAY;
                    end else begin
                        boot_fail <= 1'b1;
                        state     <= ST_FAIL;
                    end
                end
                default: begin // TX_IMG complete: verify CRC
                    if ((~crc) == sel_crc) begin
                        boot_slot <= sel_slot;
                        boot_done <= 1'b1;
                        state     <= ST_DONE;
                    end else if (other_valid && !tried_fallback) begin
                        tried_fallback <= 1'b1;
                        sel_slot  <= ~sel_slot;
                        queue_txn(TX_IMG,
                                  (sel_slot ? SLOT_A : SLOT_B) + 24'd16,
                                  other_len);
                    end else if (attempt != 2'd2) begin
                        attempt <= attempt + 2'd1;
                        tried_fallback <= 1'b0;
                        state   <= ST_DELAY;
                    end else begin
                        boot_fail <= 1'b1;
                        state     <= ST_FAIL;
                    end
                end
                endcase
            end
            ST_GAP: begin
                spi_cs_n <= 1'b1; spi_sck <= 1'b0;
                if (gap_cnt == 2'd1)
                    start_txn(pend_kind, pend_addr, pend_len);
                else
                    gap_cnt <= gap_cnt + 2'd1;
            end
            ST_DONE: begin
                spi_cs_n <= 1'b1; spi_sck <= 1'b0;
            end
            default: begin // ST_FAIL: hold CPU, wait for reset
                spi_cs_n <= 1'b1; spi_sck <= 1'b0;
            end
            endcase
        end
    end
endmodule
`default_nettype wire
