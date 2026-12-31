`timescale 1ns/1ps
// M153 candidate-only: saturating thresh50 + p_cal readback (de-latch).
module tb;
  reg clk=0,rst_n=0,bus_req=0,bus_we=0; reg [7:0] bus_addr=0; reg [31:0] bus_wdata=0;
  wire [31:0] bus_rdata; wire irq_w,irq_r,dbg_v;
  integer errors=0;
  soc_top #(.WINDOW(256),.USE_CIC(0)) dut(.clk(clk),.rst_n(rst_n),
    .sample_valid(1'b0),.v_sample(18'sd0),.i_sample(18'sd0),.in_sample(18'sd0),
    .v_bit(1'b0),.i_bit(1'b0),.in_bit(1'b0),
    .bus_req(bus_req),.bus_we(bus_we),.bus_addr(bus_addr),.bus_wdata(bus_wdata),
    .bus_rdata(bus_rdata),.irq_window(irq_w),.irq_result(irq_r),.dbg_sample_valid(dbg_v));
  always #5 clk=~clk;
  task wr(input [7:0] a, input [31:0] d); begin
    @(negedge clk); bus_addr=a;bus_wdata=d;bus_we=1;bus_req=1;
    @(negedge clk); bus_req=0;bus_we=0; end endtask
  task chk(input [7:0] a, input [31:0] exp, input [1023:0] msg); reg [31:0] d; begin
    @(negedge clk); bus_addr=a;bus_we=0;bus_req=1; @(posedge clk); #1 d=bus_rdata;
    @(negedge clk); bus_req=0;
    if (d!==exp) begin errors=errors+1; $display("FAIL %0s addr=%h got=%h exp=%h",msg,a,d,exp); end
    else $display("ok %0s = %h",msg,d); end endtask
  initial begin
    repeat(4) @(posedge clk); @(negedge clk); rst_n=1; repeat(2) @(posedge clk);
    // p_cal readback after reset = 0 (post p_cal reset)
    chk(8'h5C,32'd0,"p_cal_lo reset"); chk(8'h60,32'd0,"p_cal_hi reset");
    // normal thresh write/readback
    wr(8'h4C,32'hDEADBEEF); wr(8'h50,32'h00012345);
    chk(8'h4C,32'hDEADBEEF,"creep lo normal"); chk(8'h50,32'h00012345,"creep hi normal");
    // exactly 2^50 -> saturate
    wr(8'h50,32'h00040000);
    chk(8'h4C,32'hFFFFFFFF,"creep lo saturated at 2^50"); chk(8'h50,32'h0003FFFF,"creep hi saturated at 2^50");
    // low write while overflow: still saturated
    wr(8'h4C,32'h00000007);
    chk(8'h4C,32'hFFFFFFFF,"creep still saturated after low write");
    // clear overflow with max legal high: true low revealed
    wr(8'h50,32'h0003FFFF);
    chk(8'h4C,32'h00000007,"creep low revealed"); chk(8'h50,32'h0003FFFF,"creep hi max legal");
    // huge high write -> saturate; then high=0 -> low only
    wr(8'h50,32'hFFFFFFFF);
    chk(8'h50,32'h0003FFFF,"creep hi saturated huge");
    wr(8'h50,32'd0); chk(8'h4C,32'd7,"creep low only"); chk(8'h50,32'd0,"creep hi zero");
    // tamper same
    wr(8'h54,32'h12345678); wr(8'h58,32'h80000000);
    chk(8'h54,32'hFFFFFFFF,"tamper lo saturated"); chk(8'h58,32'h0003FFFF,"tamper hi saturated");
    wr(8'h58,32'h00000001);
    chk(8'h54,32'h12345678,"tamper low revealed"); chk(8'h58,32'd1,"tamper hi legal");
    if (errors==0) $display("THRESH_SOC PASS"); else $display("THRESH_SOC FAIL %0d",errors);
    $finish;
  end
endmodule
