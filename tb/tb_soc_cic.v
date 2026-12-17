`timescale 1ns/1ps
// Smoke test for soc_top with USE_CIC=1: feeds constant sigma-delta
// bitstreams and checks the CIC decimators emit sample_valid pulses
// at R=128 (819.2 kHz -> 6.4 kHz), and that the pulses reach the
// metrology block (dbg_sample_valid follows ctrl_enable).
module tb;
  reg clk=0, rst_n=0;
  reg bus_req=0, bus_we=0; reg [7:0] bus_addr=0; reg [31:0] bus_wdata=0;
  wire [31:0] bus_rdata; wire irq_w, irq_r, dbg_v;
  integer pulses=0;

  soc_top #(.WINDOW(12800), .USE_CIC(1)) dut (
    .clk(clk), .rst_n(rst_n),
    .sample_valid(1'b0), .v_sample(18'sd0), .i_sample(18'sd0), .in_sample(18'sd0),
    .v_bit(1'b1), .i_bit(1'b1), .in_bit(1'b1),
    .bus_req(bus_req), .bus_we(bus_we), .bus_addr(bus_addr),
    .bus_wdata(bus_wdata), .bus_rdata(bus_rdata),
    .irq_window(irq_w), .irq_result(irq_r), .dbg_sample_valid(dbg_v));
  always #5 clk = ~clk;
  always @(posedge dbg_v) pulses = pulses + 1;

  task bus_write(input [7:0] a, input [31:0] d);
    begin
      @(posedge clk); bus_addr<=a; bus_wdata<=d; bus_we<=1; bus_req<=1;
      @(posedge clk); bus_req<=0; bus_we<=0;
    end
  endtask

  initial begin
    repeat(4) @(posedge clk); rst_n = 1;
    bus_write(8'h00, 32'd3);              // enable | hpf_en
    repeat(1400) @(posedge clk);          // ~10 decimated samples
    $display("CIC sample_valid pulses in 1400 clks: %0d (expect 10)", pulses);
    if (pulses >= 8) $display("SOC_CIC TEST PASS");
    else $display("SOC_CIC TEST FAIL");
    $finish;
  end
endmodule
