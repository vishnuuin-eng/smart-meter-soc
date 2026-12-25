// Mission077 prototype -- UNFROZEN baseline, production HOLD.
// Iterative SHA-256 (FIPS 180-4) restricted to ONE compression
// block: messages of 0..55 bytes. That covers hashing a 32-byte
// presented public key in rom_verifier; it is NOT a general
// image-hash engine (image digest/signature algorithm is still
// unselected -- see rom_verifier.v). No side-channel claim.
//
// Interface: pulse start with msg/msg_len_bytes held that cycle.
// msg[439:432] is message byte 0, byte 1 at [431:424], etc.;
// bytes past msg_len_bytes are ignored. busy while running,
// done pulses one cycle with digest valid (digest then holds).
// msg_len_bytes > 55: done pulses with err=1, digest=0.
`default_nettype none
module sha256_1block (
    input  wire         clk,
    input  wire         rst_n,          // synchronous, active low
    input  wire         start,
    input  wire [439:0] msg,
    input  wire [5:0]   msg_len_bytes,  // 0..55
    output reg          busy,
    output reg          done,
    output reg          err,
    output reg  [255:0] digest
);
    reg [31:0] w [0:63];
    reg [31:0] a,b,c,d,e,f,g,h;
    reg [6:0]  t;                       // round 0..63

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
    reg [511:0] blk;
    reg [31:0] wt, s0, s1, ch, maj, t1, t2, na, ne;
    always @(posedge clk) begin
        if (!rst_n) begin
            busy <= 1'b0; done <= 1'b0; err <= 1'b0;
            digest <= 256'd0; t <= 7'd0;
        end else begin
            done <= 1'b0;
            if (!busy) begin
                if (start) begin
                    if (msg_len_bytes > 6'd55) begin
                        err <= 1'b1; digest <= 256'd0; done <= 1'b1;
                    end else begin
                        err <= 1'b0;
                        // Padding: msg bits, 1, zeros, 64b bitlen.
                        blk = 512'd0;
                        for (i = 0; i < 440; i = i + 1)
                            if (i < msg_len_bytes * 8)
                                blk[511 - i] = msg[439 - i];
                        blk[511 - msg_len_bytes * 8] = 1'b1;
                        blk[63:0] = {58'd0, msg_len_bytes} << 3;
                        for (i = 0; i < 16; i = i + 1)
                            w[i] <= blk[511 - i*32 -: 32];
                        a<=32'h6a09e667; b<=32'hbb67ae85;
                        c<=32'h3c6ef372; d<=32'ha54ff53a;
                        e<=32'h510e527f; f<=32'h9b05688c;
                        g<=32'h1f83d9ab; h<=32'h5be0cd19;
                        t <= 7'd0; busy <= 1'b1;
                    end
                end
            end else begin
                if (t < 7'd16) wt = w[t[5:0]];
                else begin
                    s0 = rotr(w[t-15],7) ^ rotr(w[t-15],18) ^
                         (w[t-15] >> 3);
                    s1 = rotr(w[t-2],17) ^ rotr(w[t-2],19) ^
                         (w[t-2] >> 10);
                    wt = s1 + w[t-7] + s0 + w[t-16];
                    w[t[5:0]] <= wt;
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
                    digest <= {32'h6a09e667 + na, 32'hbb67ae85 + a,
                               32'h3c6ef372 + b,  32'ha54ff53a + c,
                               32'h510e527f + ne, 32'h9b05688c + e,
                               32'h1f83d9ab + f,  32'h5be0cd19 + g};
                    busy <= 1'b0; done <= 1'b1; t <= 7'd0;
                end else t <= t + 7'd1;
            end
        end
    end
endmodule
`default_nettype wire
