// Mission069 candidate: 8 KB imem = 5 KB resident + 3 KB overlay
// window, 8 SRAM macros (2 banks x 4 byte lanes) vs production
// 16 KB / 16 macros. Production rtl/soc_mem.v untouched.
//
// Map (instruction + assist write port):
//   0x0000-0x13FF  resident (5 KB) -- written ONLY by boot_verify
//                  before boot_done; CPU bus writes to imem space
//                  are denied in soc_full8 (fail-closed W^X).
//   0x1400-0x1FFF  overlay window (3 KB) -- written ONLY by
//                  boot_verify overlay loads; fetch gated by
//                  overlay_valid in soc_full8.
// Bank0 = 0x0000-0x0FFF (4 macros), bank1 = 0x1000-0x1FFF
// (4 macros); the 5/3 split crosses bank1 at 0x1400 -- decode is
// a comparator in the assist/glue, macro count unchanged.
// dmem_ram is reused from production rtl/soc_mem.v (4 KB, now
// pure data: overlay no longer executes from dmem top, stack
// regains 1152 B).
`default_nettype none

module imem8 (
    input  wire        clk,
    input  wire [12:2] addr,     // word address (8 KB)
    output wire [31:0] rdata,
    // boot_verify write port (sole writer; CPU has no imem write)
    input  wire        wr_en,
    input  wire [12:2] wr_addr,
    input  wire [31:0] wr_data
);
`ifdef GF180_SRAM_MACRO
    wire [31:0] q_bank0, q_bank1;
    reg bank_sel;
    always @(posedge clk) bank_sel <= addr[12];
    // Per-bank address: fetch/read bank0 while assist writes
    // bank1 (overlay load) must not disturb bank0 Q. Same-bank
    // read/write collision is prevented in glue (fetch gate +
    // bus stall during assist busy).
    wire [9:0] addr_b0 = (wr_en && !wr_addr[12]) ? wr_addr[11:2]
                                                 : addr[11:2];
    wire [9:0] addr_b1 = (wr_en &&  wr_addr[12]) ? wr_addr[11:2]
                                                 : addr[11:2];
    genvar lane;
    generate
        for (lane = 0; lane < 4; lane = lane + 1) begin : g_lane
            gf180mcu_ocd_ip_sram__sram1024x8m8wm1 u_b0 (
                .CLK(clk), .CEN(1'b0),
                .GWEN(~(wr_en && !wr_addr[12])),
                .WEN(wr_en ? 8'h00 : 8'hFF),
                .A(addr_b0), .D(wr_data[8*lane +: 8]),
                .Q(q_bank0[8*lane +: 8]));
            gf180mcu_ocd_ip_sram__sram1024x8m8wm1 u_b1 (
                .CLK(clk), .CEN(1'b0),
                .GWEN(~(wr_en && wr_addr[12])),
                .WEN(wr_en ? 8'h00 : 8'hFF),
                .A(addr_b1), .D(wr_data[8*lane +: 8]),
                .Q(q_bank1[8*lane +: 8]));
        end
    endgenerate
    assign rdata = bank_sel ? q_bank1 : q_bank0;
`elsif SYNTH
    assign rdata = 32'd0;
`else
    reg [31:0] mem [0:2047];
    integer i;
    initial for (i = 0; i < 2048; i = i + 1) mem[i] = 32'h00000013;
    always @(posedge clk)
        if (wr_en) mem[wr_addr] <= wr_data;
    assign rdata = mem[addr];
`endif
endmodule
`default_nettype wire
