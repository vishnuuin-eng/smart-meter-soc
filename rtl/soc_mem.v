// SoC memories (milestone 5d). Behavioural models for simulation;
// marked blackbox for yosys so synthesis reports logic PPA with the
// memories as macros (SRAM compiler / GF180 macro port is a later step).
//   imem_rom : 8 KB instruction ROM, async read, $readmemh init in sim.
//     (5y: grown from 4 KB -- the DLMS HDLC/GET stack does not fit
//     beside the rest of the firmware in 4 KB; see SUCCESS_PLAN 5y.)
//   dmem_ram : 4 KB data SRAM, async read, byte-enable write.
`default_nettype none

(* blackbox *)
module imem_rom (
    input  wire        clk,
    input  wire [12:2] addr,     // word address (8 KB)
    output wire [31:0] rdata
);
`ifndef SYNTH
    reg [31:0] mem [0:2047];
    integer i;
    initial begin
        for (i = 0; i < 2048; i = i + 1) mem[i] = 32'h00000013; // nop
`ifdef SOC_TEST_HEX
        $readmemh(`SOC_TEST_HEX, mem);
`else
        $readmemh("tb/soc_test.hex", mem);
`endif
    end
    assign rdata = mem[addr];
`else
    assign rdata = 32'd0;
`endif
endmodule

(* blackbox *)
module dmem_ram (
    input  wire        clk,
    input  wire [11:2] addr,     // word address (4 KB window)
    input  wire [3:0]  be,
    input  wire [31:0] wdata,
    input  wire        we,
    output wire [31:0] rdata
);
`ifndef SYNTH
    reg [31:0] mem [0:2047];
    integer i;
    initial for (i = 0; i < 1024; i = i + 1) mem[i] = 32'd0;
    always @(posedge clk) begin
        if (we) begin
            if (be[0]) mem[addr][7:0]   <= wdata[7:0];
            if (be[1]) mem[addr][15:8]  <= wdata[15:8];
            if (be[2]) mem[addr][23:16] <= wdata[23:16];
            if (be[3]) mem[addr][31:24] <= wdata[31:24];
        end
    end
    assign rdata = mem[addr];
`else
    assign rdata = 32'd0;
`endif
endmodule
`default_nettype wire
