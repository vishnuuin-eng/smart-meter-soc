// SoC memories (milestone 5d; SRAM macros 5z).
//   imem_rom : 16 KB instruction memory, word addr [13:2] (5an:
//     die/imem decision 2026-12-19, firmware 16,011 B).
//   dmem_ram : 4 KB data memory, word addr [11:2], byte-enable write.
// Simulation (default): behavioural arrays, async read, $readmemh
// firmware preload for imem.
// Synthesis for PnR (`GF180_SRAM_MACRO, set in pnr/config.yaml):
// gf180mcu_ocd_ip_sram__sram1024x8m8wm1 macros (1024x8, 301.30 x
// 515.81 um = 0.1554 mm2 each, 3.3 V corners) --
//   imem: 4 banks x 4 byte lanes = 16 macros = 2.487 mm2
//   dmem: 1 bank  x 4 byte lanes = 4 macros = 0.622 mm2
// (The GF foundry gf180mcu_fd_ip_sram__sram512x8m8wm1 would be
// 24 macros / 5.03 mm2 for the same capacity -- 2.7x the area;
// OCD macro chosen on PPA, see pnr/PNR_RESULTS.md.)
// Macro read is SYNCHRONOUS (Q valid the cycle after the address):
// cpu_rv32imc fetch takes an address cycle + data cycle (5z
// fetch_wait) and soc_full inserts one bus wait cycle on dmem
// loads. Behavioural models keep async read; the extra cycles are
// harmless there, so one RTL serves both.
// Boot load (5aa): imem has a write port driven by boot_loader.v
// (SPI NOR A/B slots + CRC32) while the CPU is held in reset.
// Signature verification remains a production decision (see
// boot_loader.v header).
`default_nettype none

module imem_rom (
    input  wire        clk,
    input  wire [13:2] addr,     // word address (16 KB)
    output wire [31:0] rdata,
    // boot-loader write port (5aa); CPU held in reset while active
    input  wire        wr_en,
    input  wire [13:2] wr_addr,
    input  wire [31:0] wr_data
);
`ifdef GF180_SRAM_MACRO
    wire [31:0] q_bank0, q_bank1, q_bank2, q_bank3;
    reg [1:0] bank_sel;
    always @(posedge clk) bank_sel <= addr[13:12];
    wire [9:0] macro_addr = wr_en ? wr_addr[11:2] : addr[11:2];
    genvar lane;
    generate
        for (lane = 0; lane < 4; lane = lane + 1) begin : g_lane
            gf180mcu_ocd_ip_sram__sram1024x8m8wm1 u_b0 (
                .CLK(clk), .CEN(1'b0),
                .GWEN(~(wr_en && wr_addr[13:12] == 2'b00)),
                .WEN(wr_en ? 8'h00 : 8'hFF),
                .A(macro_addr), .D(wr_data[8*lane +: 8]),
                .Q(q_bank0[8*lane +: 8]));
            gf180mcu_ocd_ip_sram__sram1024x8m8wm1 u_b1 (
                .CLK(clk), .CEN(1'b0),
                .GWEN(~(wr_en && wr_addr[13:12] == 2'b01)),
                .WEN(wr_en ? 8'h00 : 8'hFF),
                .A(macro_addr), .D(wr_data[8*lane +: 8]),
                .Q(q_bank1[8*lane +: 8]));
            gf180mcu_ocd_ip_sram__sram1024x8m8wm1 u_b2 (
                .CLK(clk), .CEN(1'b0),
                .GWEN(~(wr_en && wr_addr[13:12] == 2'b10)),
                .WEN(wr_en ? 8'h00 : 8'hFF),
                .A(macro_addr), .D(wr_data[8*lane +: 8]),
                .Q(q_bank2[8*lane +: 8]));
            gf180mcu_ocd_ip_sram__sram1024x8m8wm1 u_b3 (
                .CLK(clk), .CEN(1'b0),
                .GWEN(~(wr_en && wr_addr[13:12] == 2'b11)),
                .WEN(wr_en ? 8'h00 : 8'hFF),
                .A(macro_addr), .D(wr_data[8*lane +: 8]),
                .Q(q_bank3[8*lane +: 8]));
        end
    endgenerate
    assign rdata = (bank_sel == 2'b00) ? q_bank0 :
                   (bank_sel == 2'b01) ? q_bank1 :
                   (bank_sel == 2'b10) ? q_bank2 : q_bank3;
`elsif SYNTH
    assign rdata = 32'd0;   // logic-only synthesis PPA (pre-5z flow)
`else
    reg [31:0] mem [0:4095];
    integer i;
    initial begin
        for (i = 0; i < 4096; i = i + 1) mem[i] = 32'h00000013; // nop
`ifdef SOC_TEST_HEX
        $readmemh(`SOC_TEST_HEX, mem);
`else
        $readmemh("tb/soc_test.hex", mem);
`endif
    end
    always @(posedge clk)
        if (wr_en) mem[wr_addr] <= wr_data;
    assign rdata = mem[addr];
`endif
endmodule

module dmem_ram (
    input  wire        clk,
    input  wire [11:2] addr,     // word address (4 KB window)
    input  wire [3:0]  be,
    input  wire [31:0] wdata,
    input  wire        we,
    output wire [31:0] rdata
);
`ifdef GF180_SRAM_MACRO
    genvar lane;
    generate
        for (lane = 0; lane < 4; lane = lane + 1) begin : g_lane
            gf180mcu_ocd_ip_sram__sram1024x8m8wm1 u_lane (
                .CLK(clk), .CEN(1'b0), .GWEN(~we),
                .WEN(be[lane] ? 8'h00 : 8'hFF),
                .A(addr), .D(wdata[8*lane +: 8]),
                .Q(rdata[8*lane +: 8]));
        end
    endgenerate
`elsif SYNTH
    assign rdata = 32'd0;
`else
    reg [31:0] mem [0:1023];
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
`endif
endmodule
`default_nettype wire
