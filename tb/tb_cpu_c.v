`timescale 1ns/1ps
// Unit test for cpu_rv32imc C extension (milestone 5f): runs the
// fw/cpu_c_prog.S battery (GAS-assembled, fw/cpu_c_prog.py builds
// tb/cpu_c.hex), results in dmem @0x1000, compared against
// tb/cpu_c_expected.vh. Ends on c.ebreak (halted).
// Run from repo root: iverilog -o /tmp/sim_cpuc tb/tb_cpu_c.v rtl/cpu_rv32imc.v && vvp /tmp/sim_cpuc
module tb;
  reg clk=0, rst_n=0;
  wire [31:0] imem_addr, bus_addr, bus_wdata;
  wire bus_we; wire [3:0] bus_be;
  reg [31:0] imem_rdata, bus_rdata;
  wire halted, fault, sleeping;

  reg [31:0] imem [0:1023];
  reg [31:0] dmem [0:1023];
  integer i;
  initial begin
    for (i=0;i<1024;i=i+1) begin imem[i]=32'h00000013; dmem[i]=32'd0; end
    $readmemh("tb/cpu_c.hex", imem);
  end
  always @* begin
    imem_rdata = imem[imem_addr[11:2]];
    bus_rdata = dmem[bus_addr[11:2]];
  end
  always @(posedge clk) begin
    if (bus_we) begin
      if (bus_be[0]) dmem[bus_addr[11:2]][7:0]   <= bus_wdata[7:0];
      if (bus_be[1]) dmem[bus_addr[11:2]][15:8]  <= bus_wdata[15:8];
      if (bus_be[2]) dmem[bus_addr[11:2]][23:16] <= bus_wdata[23:16];
      if (bus_be[3]) dmem[bus_addr[11:2]][31:24] <= bus_wdata[31:24];
    end
  end

  cpu_rv32imc dut (.clk(clk), .rst_n(rst_n),
    .imem_addr(imem_addr), .imem_rdata(imem_rdata),
    .bus_addr(bus_addr), .bus_we(bus_we), .bus_be(bus_be), .bus_wdata(bus_wdata),
    .bus_rdata(bus_rdata), .bus_ready(1'b1), .irq_ext(10'b0000000000),
    .halted(halted), .fault(fault), .sleeping(sleeping));
  always #5 clk = ~clk;

  reg [31:0] exp [0:255];
  localparam integer NCASES = 21;
  integer errors = 0, cyc = 0, k;
  initial begin
`include "tb/cpu_c_expected.vh"
    repeat(4) @(posedge clk); rst_n = 1;
    while (!halted && cyc < 200000) begin @(posedge clk); cyc = cyc + 1; end
    if (!halted) begin $display("FAIL: CPU never halted (ebreak)"); errors = errors + 1; end
    if (fault) begin $display("FAIL: CPU fault set"); errors = errors + 1; end
    for (k = 0; k < NCASES; k = k + 1) begin
      if (dmem[k] !== exp[k]) begin
        errors = errors + 1;
        $display("FAIL: case %0d got %08x exp %08x", k, dmem[k], exp[k]);
      end
    end
    $display("  %0d C-extension cases checked in %0d cycles", NCASES, cyc);
    if (errors == 0) $display("CPU_C TEST PASS");
    else $display("CPU_C TEST FAIL (%0d errors)", errors);
    $finish;
  end
endmodule
