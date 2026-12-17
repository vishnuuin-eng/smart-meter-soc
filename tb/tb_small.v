`timescale 1ns/1ps
module tb;
  reg clk=0, rst_n=0, valid=0;
  reg signed [17:0] v=1000, i=2000;
  wire signed [63:0] p_sum, v2_sum, i2_sum; wire done;
  metrology_engine_mux #(.WINDOW(10)) dut(.clk(clk),.rst_n(rst_n),.sample_valid(valid),
    .v_sample(v),.i_sample(i),.p_sum(p_sum),.v2_sum(v2_sum),.i2_sum(i2_sum),.window_done(done));
  always #5 clk=~clk;
  integer n;
  initial begin
    repeat(4) @(posedge clk); rst_n=1;
    for(n=0;n<10;n=n+1) begin
      @(posedge clk); valid<=1; @(posedge clk); valid<=0; repeat(4) @(posedge clk);
      $display("n=%0d count=%0d busy=%b done=%b", n, dut.count, dut.busy, done);
    end
    repeat(10) @(posedge clk);
    $display("P=%0d V2=%0d I2=%0d done=%b", p_sum, v2_sum, i2_sum, done);
    $finish;
  end
endmodule
