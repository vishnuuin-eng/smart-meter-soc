// Mission080 candidate -- UNFROZEN, production HOLD.
// Streaming SHA-256 (FIPS 180-4), byte interface, multi-block.
// Needed because sha256_1block (Mission077) caps at 55 B: a
// signed manifest (12 B header + 38 B/entry) and SRAM readback
// hashing of resident (<=5 KB) / overlay (<=3 KB) payloads are
// both longer. Iterative: 1 round/cycle, 64 cycles/block,
// circular 16-word message schedule. No side-channel claim.
//
// Interface: pulse start, then stream bytes with in_valid /
// in_ready; assert in_last with the final byte, or pulse
// finish (with no byte) for a zero-length / already-complete
// message. done pulses one cycle, digest then holds.
// Mission081: pulse abort to abandon a message mid-stream
// (power fault during manifest_gate readback hash): FSM
// returns to idle, busy drops, done does NOT pulse, digest
// is meaningless. Without abort the FSM would sit in S_RECV
// forever and ignore the next start (start is idle-only),
// wedging every later manifest/load check.
// Throughput: byte acceptance stalls while a block compresses
// (64 cycles per 64 B), so ~2 cycles/byte sustained; a 3 KB
// overlay readback hash is ~6k cycles (~0.6 ms @10 MHz),
// small vs the ~16 ms SPI+AES load it follows.
`default_nettype none
module sha256_stream (
    input  wire         clk,
    input  wire         rst_n,       // synchronous, active low
    input  wire         start,       // pulse: new message
    input  wire         abort,       // pulse: abandon message
    input  wire         in_valid,
    output wire         in_ready,
    input  wire [7:0]   in_data,
    input  wire         in_last,     // with final byte
    input  wire         finish,      // pulse: no more bytes
    output reg          busy,
    output reg          done,        // 1-cycle pulse
    output reg  [255:0] digest
);
    localparam S_IDLE=3'd0, S_RECV=3'd1, S_PAD=3'd2,
               S_COMP=3'd3, S_DONE=3'd4;
    reg [2:0] state, after_comp;
    reg [7:0] blk [0:63];
    reg [6:0] blk_len;               // 0..64
    reg [63:0] total_len;            // message bytes
    reg [31:0] h0,h1,h2,h3,h4,h5,h6,h7;
    reg [31:0] a,b,c,d,e,f,g,h;
    reg [31:0] w [0:15];
    reg [6:0] t;                     // round 0..63
    reg pad_started, len_written;

    assign in_ready = (state == S_RECV);

    function [31:0] kconst; input [6:0] i;
        case (i)
        7'd0:kconst=32'h428a2f98; 7'd1:kconst=32'h71374491; 7'd2:kconst=32'hb5c0fbcf; 7'd3:kconst=32'he9b5dba5;
        7'd4:kconst=32'h3956c25b; 7'd5:kconst=32'h59f111f1; 7'd6:kconst=32'h923f82a4; 7'd7:kconst=32'hab1c5ed5;
        7'd8:kconst=32'hd807aa98; 7'd9:kconst=32'h12835b01; 7'd10:kconst=32'h243185be; 7'd11:kconst=32'h550c7dc3;
        7'd12:kconst=32'h72be5d74; 7'd13:kconst=32'h80deb1fe; 7'd14:kconst=32'h9bdc06a7; 7'd15:kconst=32'hc19bf174;
        7'd16:kconst=32'he49b69c1; 7'd17:kconst=32'hefbe4786; 7'd18:kconst=32'h0fc19dc6; 7'd19:kconst=32'h240ca1cc;
        7'd20:kconst=32'h2de92c6f; 7'd21:kconst=32'h4a7484aa; 7'd22:kconst=32'h5cb0a9dc; 7'd23:kconst=32'h76f988da;
        7'd24:kconst=32'h983e5152; 7'd25:kconst=32'ha831c66d; 7'd26:kconst=32'hb00327c8; 7'd27:kconst=32'hbf597fc7;
        7'd28:kconst=32'hc6e00bf3; 7'd29:kconst=32'hd5a79147; 7'd30:kconst=32'h06ca6351; 7'd31:kconst=32'h14292967;
        7'd32:kconst=32'h27b70a85; 7'd33:kconst=32'h2e1b2138; 7'd34:kconst=32'h4d2c6dfc; 7'd35:kconst=32'h53380d13;
        7'd36:kconst=32'h650a7354; 7'd37:kconst=32'h766a0abb; 7'd38:kconst=32'h81c2c92e; 7'd39:kconst=32'h92722c85;
        7'd40:kconst=32'ha2bfe8a1; 7'd41:kconst=32'ha81a664b; 7'd42:kconst=32'hc24b8b70; 7'd43:kconst=32'hc76c51a3;
        7'd44:kconst=32'hd192e819; 7'd45:kconst=32'hd6990624; 7'd46:kconst=32'hf40e3585; 7'd47:kconst=32'h106aa070;
        7'd48:kconst=32'h19a4c116; 7'd49:kconst=32'h1e376c08; 7'd50:kconst=32'h2748774c; 7'd51:kconst=32'h34b0bcb5;
        7'd52:kconst=32'h391c0cb3; 7'd53:kconst=32'h4ed8aa4a; 7'd54:kconst=32'h5b9cca4f; 7'd55:kconst=32'h682e6ff3;
        7'd56:kconst=32'h748f82ee; 7'd57:kconst=32'h78a5636f; 7'd58:kconst=32'h84c87814; 7'd59:kconst=32'h8cc70208;
        7'd60:kconst=32'h90befffa; 7'd61:kconst=32'ha4506ceb; 7'd62:kconst=32'hbef9a3f7; 7'd63:kconst=32'hc67178f2;
        default:kconst=32'hc67178f2;
        endcase
    endfunction
    function [31:0] rotr; input [31:0] x; input integer n;
        rotr = (x >> n) | (x << (32 - n));
    endfunction

    integer i;
    reg [31:0] wt, s0, s1, ch, maj, t1, t2, na, ne;
    // w index helpers (circular buffer, t mod 16)
    wire [3:0] wi   = t[3:0];
    wire [3:0] wi15 = t[3:0] - 4'd15;
    wire [3:0] wi2  = t[3:0] - 4'd2;
    wire [3:0] wi7  = t[3:0] - 4'd7;

    task begin_comp;
        input [2:0] nxt;
        begin
            for (i = 0; i < 16; i = i + 1)
                w[i] <= {blk[i*4], blk[i*4+1], blk[i*4+2], blk[i*4+3]};
            a<=h0; b<=h1; c<=h2; d<=h3;
            e<=h4; f<=h5; g<=h6; h<=h7;
            t <= 7'd0;
            after_comp <= nxt;
            state <= S_COMP;
        end
    endtask

    always @(posedge clk) begin
        if (!rst_n) begin
            state <= S_IDLE; busy <= 1'b0; done <= 1'b0;
            digest <= 256'd0; blk_len <= 7'd0; total_len <= 64'd0;
            pad_started <= 1'b0; len_written <= 1'b0;
        end else if (abort) begin
            state <= S_IDLE; busy <= 1'b0; done <= 1'b0;
            blk_len <= 7'd0; total_len <= 64'd0;
            pad_started <= 1'b0; len_written <= 1'b0;
        end else begin
            done <= 1'b0;
            case (state)
            S_IDLE: begin
                busy <= 1'b0;
                if (start) begin
                    h0<=32'h6a09e667; h1<=32'hbb67ae85;
                    h2<=32'h3c6ef372; h3<=32'ha54ff53a;
                    h4<=32'h510e527f; h5<=32'h9b05688c;
                    h6<=32'h1f83d9ab; h7<=32'h5be0cd19;
                    blk_len <= 7'd0; total_len <= 64'd0;
                    pad_started <= 1'b0; len_written <= 1'b0;
                    busy <= 1'b1;
                    state <= S_RECV;
                end
            end
            S_RECV: begin
                if (in_valid) begin
                    blk[blk_len[5:0]] = in_data;
                    total_len <= total_len + 64'd1;
                    if (in_last) begin
                        if (blk_len == 7'd63) begin
                            blk_len <= 7'd64;
                            // compress full block, then pad fresh
                            begin_comp(S_PAD);
                        end else begin
                            blk_len <= blk_len + 7'd1;
                            state <= S_PAD;
                        end
                    end else if (blk_len == 7'd63) begin
                        blk_len <= 7'd0;
                        begin_comp(S_RECV);
                    end else blk_len <= blk_len + 7'd1;
                end else if (finish) begin
                    state <= S_PAD;
                end
            end
            S_PAD: begin
                // Append 0x80, zeros, 64-bit bit length.
                if (!pad_started) begin
                    blk[blk_len[5:0]] = 8'h80;
                    pad_started <= 1'b1;
                    blk_len <= blk_len + 7'd1;
                end else if (blk_len < 7'd56) begin
                    blk[blk_len[5:0]] = 8'h00;
                    blk_len <= blk_len + 7'd1;
                end else if (blk_len == 7'd56 && !len_written) begin
                    // write 8 length bytes in one cycle
                    blk[56] = (total_len << 3) >> 56;
                    blk[57] = (total_len << 3) >> 48;
                    blk[58] = (total_len << 3) >> 40;
                    blk[59] = (total_len << 3) >> 32;
                    blk[60] = (total_len << 3) >> 24;
                    blk[61] = (total_len << 3) >> 16;
                    blk[62] = (total_len << 3) >> 8;
                    blk[63] = (total_len << 3);
                    len_written <= 1'b1;
                    blk_len <= 7'd64;
                end else if (blk_len == 7'd64) begin
                    blk_len <= 7'd0;
                    begin_comp(len_written ? S_DONE : S_PAD);
                end else begin
                    // 57..63 with length not yet written: fill
                    // zeros to end of block, compress, pad again
                    blk[blk_len[5:0]] = 8'h00;
                    blk_len <= blk_len + 7'd1;
                end
            end
            S_COMP: begin
                if (t < 7'd16) wt = w[wi];
                else begin
                    s0 = rotr(w[wi15],7) ^ rotr(w[wi15],18) ^
                         (w[wi15] >> 3);
                    s1 = rotr(w[wi2],17) ^ rotr(w[wi2],19) ^
                         (w[wi2] >> 10);
                    wt = s1 + w[wi7] + s0 + w[wi];
                    w[wi] <= wt;
                end
                s1  = rotr(e,6) ^ rotr(e,11) ^ rotr(e,25);
                ch  = (e & f) ^ (~e & g);
                t1  = h + s1 + ch + kconst(t) + wt;
                s0  = rotr(a,2) ^ rotr(a,13) ^ rotr(a,22);
                maj = (a & b) ^ (a & c) ^ (b & c);
                t2  = s0 + maj;
                na = t1 + t2; ne = d + t1;
                h <= g; g <= f; f <= e; e <= ne;
                d <= c; c <= b; b <= a; a <= na;
                if (t == 7'd63) begin
                    h0 <= h0 + na; h1 <= h1 + a;
                    h2 <= h2 + b;  h3 <= h3 + c;
                    h4 <= h4 + ne; h5 <= h5 + e;
                    h6 <= h6 + f;  h7 <= h7 + g;
                    if (after_comp == S_DONE) begin
                        digest <= {h0 + na, h1 + a, h2 + b, h3 + c,
                                   h4 + ne, h5 + e, h6 + f, h7 + g};
                        state <= S_IDLE; busy <= 1'b0; done <= 1'b1;
                    end else state <= after_comp;
                    blk_len <= 7'd0; // comp always ends a block
                    t <= 7'd0;
                end else t <= t + 7'd1;
            end
            default: state <= S_IDLE;
            endcase
        end
    end
endmodule
`default_nettype wire
