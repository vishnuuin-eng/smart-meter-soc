// Mission073 timing-accurate GF180 SRAM macro model (TB only).
// Synchronous read: Q updates at the clock edge AFTER the address
// is presented, unlike the async behavioural arrays in soc_mem.v /
// soc_mem8.v (assign rdata = mem[addr]), which hide port-collision
// timing bugs. On a write cycle Q HOLDS its previous value
// (stale) -- the worst case for a colliding read; real macro Q
// during write is not a valid read of the requested address.
`timescale 1ns/1ps
module gf180mcu_ocd_ip_sram__sram1024x8m8wm1 (
    input wire CLK, input wire CEN, input wire GWEN,
    input wire [7:0] WEN, input wire [9:0] A,
    input wire [7:0] D, output wire [7:0] Q);
    reg [7:0] mem [0:1023];
    reg [7:0] q_r;
    integer i;
    initial begin
        for (i = 0; i < 1024; i = i + 1) mem[i] = 8'h00;
        q_r = 8'h00;
    end
    assign Q = q_r;
    always @(posedge CLK) begin
        if (!CEN) begin
            if (!GWEN) begin
                if (!WEN[0]) mem[A] <= D;
                // Q holds stale value during write cycle
            end else begin
                q_r <= mem[A];
            end
        end
    end
endmodule
