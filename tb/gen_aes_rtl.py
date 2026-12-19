#!/usr/bin/env python3
"""Generate rtl/aes128.v S-box case tables (avoid hand transcription).
Run from project/meter: python3 tb/gen_aes_rtl.py > rtl/aes128.v
The generated file is the checked-in source; this script documents
where the tables came from and can regenerate it byte-identically.
"""
import sys
sys.path.insert(0, "tb")
from aes_model import SBOX, INV_SBOX

HEADER = r'''// AES-128 hardware accelerator (milestone 5ai) for the GF180MCU
// smart-meter SoC: DLMS/COSEM security suite 0 (IS 15959) needs
// AES-128 for GCM ciphering + key wrap; in software that measured
// 4,064 B of firmware text (5ah), which does not fit the 8 KB imem
// alongside selective access (5af). This block prices the hardware
// alternative: byte-serial datapath, one S-box + one inverse S-box,
// on-the-fly key schedule in both directions (no 176 B round-key
// store), 576 cycles/block encrypt, 776 decrypt -- at the 10 MHz
// sysclk a 256 B DLMS frame is <2 ms of AES, irrelevant next to
// 9600-baud HDLC. PPA: clock-gate friendly, toggles only while busy;
// idle cost is leakage of ~440 flops;
// KEY/DATA MMIO writes land directly in rk/st (no duplicate
// key/data register copies -- PPA and fewer key copies).
//
// Algorithm mirrors tb/aes_model.py exactly (validated vs FIPS-197
// there, then RTL vs same vectors in tb/tb_aes128.v):
//   state/key index i = col*4 + row, byte 0 = first FIPS-197 byte.
//   Encrypt: AddRoundKey0, rounds 1-9 expand+Sub/Shift/Mix/Add,
//   round 10 expand+Sub/Shift/Add.
//   Decrypt: expand key to round 10 first, AddRoundKey10, rounds
//   9-1 reverse-expand+InvShift/InvSub/Add/InvMix, round 0
//   reverse-expand+InvShift/InvSub/Add.
//   Reverse key expansion (rk_r -> rk_{r-1}) in place: i=15..4
//   rk[i]^=rk[i-4], then temp=SubWord(RotWord(rk[12..15]))^Rcon[r],
//   then i=0..3 rk[i]^=temp[i]. Forward: temp first, i=0..15
//   rk[i]^= (i<4 ? col[i] : rk[i-4] already updated).
//
// MMIO: 64-byte window at 0x4000_0600 (soc_full decode), word
// registers, bus_addr[5:2] selects. Byte order big-endian per word:
// KEY0[31:24] is key byte 0, OUT0[31:24] is result byte 0.
//   0x00 CTRL (W) / STATUS (R)
//        W: bit0 start_enc, bit1 start_dec, bit2 irq_en,
//           bit3 zeroize (idle only: clears key/data/state),
//           bit4 clear_done
//        R: bit0 busy, bit1 done (sticky), bit2 irq_en
//   0x04..0x10 KEY0..3   write-only (read 0: key not readable)
//   0x14..0x20 DATA0..3  write-only (read 0)
//   0x24..0x30 OUT0..3   read result (valid when done=1)
// Writes to KEY/DATA/CTRL.start while busy are ignored. IRQ (level):
// done & irq_en -> cpu mip[24]. Firmware must zeroize after key use
// if key residency matters; GHASH/wrapper sequencing stays in
// firmware (fw/dlms_crypto.c), this block is the AES primitive only.
// Side channels: byte-serial with data-independent timing (fixed
// cycle count per direction); power/EM analysis resistance is NOT
// claimed -- suite-0 DLMS does not require it, revisit for HLS
// key-transfer hardening if a tender asks.
`default_nettype none
module aes128 (
    input  wire        clk,
    input  wire        rst_n,       // synchronous, active low (5ac)
    input  wire        bus_req,     // true load/store strobe (S_MEM)
    input  wire        bus_we,
    input  wire [5:2]  bus_addr,    // word index in the 64 B window
    input  wire [31:0] bus_wdata,
    output reg  [31:0] bus_rdata,
    output wire        irq
);
    // ---- S-box / inverse S-box (generated tables, see header) ----
    function [7:0] sbox;
        input [7:0] x;
        begin
            case (x)
@@SBOX@@
            endcase
        end
    endfunction
    function [7:0] inv_sbox;
        input [7:0] x;
        begin
            case (x)
@@INV_SBOX@@
            endcase
        end
    endfunction
    function [7:0] xtime;
        input [7:0] a;
        xtime = {a[6:0], 1'b0} ^ (a[7] ? 8'h1b : 8'h00);
    endfunction
    function [7:0] mul9;  input [7:0] a; reg [7:0] x2, x4;
        begin x2 = xtime(a); x4 = xtime(x2); mul9 = xtime(x4) ^ a; end
    endfunction
    function [7:0] mul11; input [7:0] a; reg [7:0] x2, x4;
        begin x2 = xtime(a); x4 = xtime(x2); mul11 = xtime(x4) ^ x2 ^ a; end
    endfunction
    function [7:0] mul13; input [7:0] a; reg [7:0] x2, x4;
        begin x2 = xtime(a); x4 = xtime(x2); mul13 = xtime(x4) ^ x4 ^ a; end
    endfunction
    function [7:0] mul14; input [7:0] a; reg [7:0] x2, x4;
        begin x2 = xtime(a); x4 = xtime(x2); mul14 = xtime(x4) ^ x4 ^ x2; end
    endfunction
    function [7:0] rcon;
        input [3:0] r;
        case (r)
            4'd1: rcon = 8'h01; 4'd2: rcon = 8'h02; 4'd3: rcon = 8'h04;
            4'd4: rcon = 8'h08; 4'd5: rcon = 8'h10; 4'd6: rcon = 8'h20;
            4'd7: rcon = 8'h40; 4'd8: rcon = 8'h80; 4'd9: rcon = 8'h1b;
            default: rcon = 8'h36;
        endcase
    endfunction

    // ---- registers ----
    reg [7:0] st [0:15];
    reg [7:0] tmp [0:15];
    reg [7:0] rk [0:15];
    reg [7:0] col [0:3];
    // col[0:3] doubles as key-schedule temp (phase-disjoint, PPA)
    reg irq_en, done_r;
    reg enc_mode;
    reg [3:0] round_r;
    reg [4:0] i_r;          // byte counter 0..15 (down-counts too)
    reg [1:0] c_r, row_r;   // column / row in gather

    localparam S_IDLE = 4'd0, S_ARK = 4'd2,
               S_KTEMP = 4'd3, S_KEXP = 4'd4, S_KREV = 4'd5,
               S_KREV0 = 4'd6, S_GATHER = 4'd7, S_MIXWR = 4'd8,
               S_COPY = 4'd9;
    reg [3:0] state;
    wire busy = (state != S_IDLE);
    assign irq = done_r & irq_en;
    // decrypt pre-expansion phase: expanding rk0->rk10 before ARK
    reg dec_pre;
    wire final_round = enc_mode ? (round_r == 4'd10)
                                : (round_r == 4'd0);

    // gather source: enc ShiftRows src_col=c+row, dec InvShift c-row
    // (2-bit arithmetic wraps mod 4 for free)
    wire [1:0] src_col = enc_mode ? (c_r + row_r) : (c_r - row_r);
    wire [3:0] src_idx = {src_col, row_r};
    wire [7:0] gather_byte = enc_mode ? sbox(st[src_idx])
                                      : inv_sbox(st[src_idx]);
    // key temp source rk[13,14,15,12] for i=0..3
    wire [3:0] ktemp_idx = {2'b11, i_r[1:0] + 2'b01};

    // ---- column mix (combinational, one column per S_MIXWR) ----
    reg [7:0] out0, out1, out2, out3;
    reg [7:0] d0, d1, d2, d3;
    always @* begin
        if (enc_mode) begin
            if (final_round) begin
                d0 = col[0]; d1 = col[1]; d2 = col[2]; d3 = col[3];
            end else begin
                d0 = xtime(col[0]) ^ (xtime(col[1]) ^ col[1]) ^ col[2] ^ col[3];
                d1 = col[0] ^ xtime(col[1]) ^ (xtime(col[2]) ^ col[2]) ^ col[3];
                d2 = col[0] ^ col[1] ^ xtime(col[2]) ^ (xtime(col[3]) ^ col[3]);
                d3 = (xtime(col[0]) ^ col[0]) ^ col[1] ^ col[2] ^ xtime(col[3]);
            end
            out0 = d0 ^ rk[{c_r, 2'b00}];
            out1 = d1 ^ rk[{c_r, 2'b01}];
            out2 = d2 ^ rk[{c_r, 2'b10}];
            out3 = d3 ^ rk[{c_r, 2'b11}];
        end else begin
            d0 = col[0] ^ rk[{c_r, 2'b00}];
            d1 = col[1] ^ rk[{c_r, 2'b01}];
            d2 = col[2] ^ rk[{c_r, 2'b10}];
            d3 = col[3] ^ rk[{c_r, 2'b11}];
            if (final_round) begin
                out0 = d0; out1 = d1; out2 = d2; out3 = d3;
            end else begin
                out0 = mul14(d0) ^ mul11(d1) ^ mul13(d2) ^ mul9(d3);
                out1 = mul9(d0) ^ mul14(d1) ^ mul11(d2) ^ mul13(d3);
                out2 = mul13(d0) ^ mul9(d1) ^ mul14(d2) ^ mul11(d3);
                out3 = mul11(d0) ^ mul13(d1) ^ mul9(d2) ^ mul14(d3);
            end
        end
    end

    // ---- MMIO read ----
    always @* begin
        case (bus_addr)
            4'd0:    bus_rdata = {29'd0, irq_en, done_r, busy};
            4'd9:    bus_rdata = {st[0], st[1], st[2], st[3]};
            4'd10:   bus_rdata = {st[4], st[5], st[6], st[7]};
            4'd11:   bus_rdata = {st[8], st[9], st[10], st[11]};
            4'd12:   bus_rdata = {st[12], st[13], st[14], st[15]};
            default: bus_rdata = 32'd0;  // KEY/DATA write-only
        endcase
    end

    integer k;
    always @(posedge clk) begin
        if (!rst_n) begin
            state <= S_IDLE; irq_en <= 1'b0; done_r <= 1'b0;
            enc_mode <= 1'b1; dec_pre <= 1'b0;
            round_r <= 4'd0; i_r <= 5'd0; c_r <= 2'd0; row_r <= 2'd0;
            for (k = 0; k < 16; k = k + 1) begin
                st[k] <= 8'd0; tmp[k] <= 8'd0; rk[k] <= 8'd0;
            end
            for (k = 0; k < 4; k = k + 1) begin
                col[k] <= 8'd0;
            end
        end else begin
            case (state)
            S_IDLE: begin
                if (bus_req && bus_we) begin
                    case (bus_addr)
                    4'd0: begin
                        irq_en <= bus_wdata[2];
                        if (bus_wdata[4]) done_r <= 1'b0;
                        if (bus_wdata[3]) begin  // zeroize
                                            done_r <= 1'b0;
                            for (k = 0; k < 16; k = k + 1) begin
                                st[k] <= 8'd0; tmp[k] <= 8'd0; rk[k] <= 8'd0;
                            end
                            for (k = 0; k < 4; k = k + 1) begin
                                col[k] <= 8'd0;
                            end
                        end else if (bus_wdata[0] || bus_wdata[1]) begin
                            enc_mode <= bus_wdata[0];
                            dec_pre <= bus_wdata[1];
                            done_r <= 1'b0;
                            round_r <= 4'd1;
                            i_r <= 5'd0;
                            state <= bus_wdata[0] ? S_ARK : S_KTEMP;
                        end
                    end
                    4'd1: begin rk[0]<=bus_wdata[31:24]; rk[1]<=bus_wdata[23:16]; rk[2]<=bus_wdata[15:8]; rk[3]<=bus_wdata[7:0]; end
                    4'd2: begin rk[4]<=bus_wdata[31:24]; rk[5]<=bus_wdata[23:16]; rk[6]<=bus_wdata[15:8]; rk[7]<=bus_wdata[7:0]; end
                    4'd3: begin rk[8]<=bus_wdata[31:24]; rk[9]<=bus_wdata[23:16]; rk[10]<=bus_wdata[15:8]; rk[11]<=bus_wdata[7:0]; end
                    4'd4: begin rk[12]<=bus_wdata[31:24]; rk[13]<=bus_wdata[23:16]; rk[14]<=bus_wdata[15:8]; rk[15]<=bus_wdata[7:0]; end
                    4'd5: begin st[0]<=bus_wdata[31:24]; st[1]<=bus_wdata[23:16]; st[2]<=bus_wdata[15:8]; st[3]<=bus_wdata[7:0]; end
                    4'd6: begin st[4]<=bus_wdata[31:24]; st[5]<=bus_wdata[23:16]; st[6]<=bus_wdata[15:8]; st[7]<=bus_wdata[7:0]; end
                    4'd7: begin st[8]<=bus_wdata[31:24]; st[9]<=bus_wdata[23:16]; st[10]<=bus_wdata[15:8]; st[11]<=bus_wdata[7:0]; end
                    4'd8: begin st[12]<=bus_wdata[31:24]; st[13]<=bus_wdata[23:16]; st[14]<=bus_wdata[15:8]; st[15]<=bus_wdata[7:0]; end
                    default: ;
                    endcase
                end
            end
            S_ARK: begin
                st[i_r[3:0]] <= st[i_r[3:0]] ^ rk[i_r[3:0]];
                if (i_r == 5'd15) begin
                    i_r <= 5'd0;
                    state <= enc_mode ? S_KTEMP : S_KREV;
                    if (!enc_mode) i_r <= 5'd15;
                end else i_r <= i_r + 5'd1;
            end
            S_KTEMP: begin
                // rcon index: forward round_r, reverse round_r+1
                col[i_r[1:0]] <= sbox(rk[ktemp_idx]) ^
                    ((i_r == 5'd0) ? rcon(dec_pre || enc_mode ? round_r
                                                             : round_r + 4'd1)
                                   : 8'd0);
                if (i_r == 5'd3) begin
                    i_r <= 5'd0;
                    state <= (enc_mode || dec_pre) ? S_KEXP : S_KREV0;
                end else i_r <= i_r + 5'd1;
            end
            S_KEXP: begin
                rk[i_r[3:0]] <= rk[i_r[3:0]] ^
                    ((i_r < 5'd4) ? col[i_r[1:0]] : rk[i_r[3:0] - 4'd4]);
                if (i_r == 5'd15) begin
                    i_r <= 5'd0; c_r <= 2'd0; row_r <= 2'd0;
                    if (dec_pre) begin
                        if (round_r == 4'd10) begin
                            dec_pre <= 1'b0;
                            round_r <= 4'd9;
                            state <= S_ARK;
                        end else begin
                            round_r <= round_r + 4'd1;
                            state <= S_KTEMP;
                        end
                    end else state <= S_GATHER;
                end else i_r <= i_r + 5'd1;
            end
            S_KREV: begin
                rk[i_r[3:0]] <= rk[i_r[3:0]] ^ rk[i_r[3:0] - 4'd4];
                if (i_r == 5'd4) begin
                    i_r <= 5'd0;
                    state <= S_KTEMP;
                end else i_r <= i_r - 5'd1;
            end
            S_KREV0: begin
                rk[i_r[3:0]] <= rk[i_r[3:0]] ^ col[i_r[1:0]];
                if (i_r == 5'd3) begin
                    i_r <= 5'd0; c_r <= 2'd0; row_r <= 2'd0;
                    state <= S_GATHER;
                end else i_r <= i_r + 5'd1;
            end
            S_GATHER: begin
                col[row_r] <= gather_byte;
                if (row_r == 2'd3) begin
                    row_r <= 2'd0;
                    state <= S_MIXWR;
                end else row_r <= row_r + 2'd1;
            end
            S_MIXWR: begin
                tmp[{c_r, 2'b00}] <= out0;
                tmp[{c_r, 2'b01}] <= out1;
                tmp[{c_r, 2'b10}] <= out2;
                tmp[{c_r, 2'b11}] <= out3;
                if (c_r == 2'd3) begin
                    c_r <= 2'd0; i_r <= 5'd0;
                    state <= S_COPY;
                end else begin
                    c_r <= c_r + 2'd1;
                    state <= S_GATHER;
                end
            end
            S_COPY: begin
                st[i_r[3:0]] <= tmp[i_r[3:0]];
                if (i_r == 5'd15) begin
                    i_r <= 5'd0;
                    if (final_round) begin
                        done_r <= 1'b1;
                        state <= S_IDLE;
                    end else if (enc_mode) begin
                        round_r <= round_r + 4'd1;
                        state <= S_KTEMP;
                    end else begin
                        round_r <= round_r - 4'd1;
                        i_r <= 5'd15;
                        state <= S_KREV;
                    end
                end else i_r <= i_r + 5'd1;
            end
            default: state <= S_IDLE;
            endcase
        end
    end
endmodule
`default_nettype wire
'''


def table(name, vals):
    lines = []
    for i in range(0, 256, 4):
        lines.append("                " + " ".join(
            f"8'h{i+j:02x}: {name} = 8'h{vals[i+j]:02x};"
            for j in range(4)))
    return "\n".join(lines)


out = HEADER.replace("@@SBOX@@", table("sbox", SBOX)) \
            .replace("@@INV_SBOX@@", table("inv_sbox", INV_SBOX))
sys.stdout.write(out)
