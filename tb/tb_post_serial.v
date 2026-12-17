`timescale 1ns/1ps
module tb;
  reg clk=0,rst_n=0,wd=0;
  reg signed [63:0] p=0,i2=0,in2=0;
  wire signed [63:0] p_cal; wire creep,tamper,valid;
  meter_post_serial dut(.clk(clk),.rst_n(rst_n),.window_done(wd),.p_sum(p),
    .i2_sum(i2),.in2_sum(in2),.gain_q14(16'd18022), // 1.1x
    .creep_thresh(64'd1000000),.tamper_thresh(64'd1000000),
    .p_cal(p_cal),.creep_active(creep),.tamper_flag(tamper),.result_valid(valid));
  always #5 clk=~clk;
  task run; begin @(posedge clk); wd<=1; @(posedge clk); wd<=0;
    wait(valid); @(posedge clk);
    $display("p_cal=%0d creep=%b tamper=%b",p_cal,creep,tamper); end endtask
  initial begin
    repeat(3) @(posedge clk); rst_n=1;
    p=10000000; i2=5000000; in2=5000000; run;   // normal, gain 1.1 -> 11000013 (trunc)
    p=500000;   i2=5000000; in2=5000000; run;   // creep -> 0
    p=10000000; i2=5000000; in2=1000000; run;   // tamper (neutral low)
    $finish;
  end
endmodule
