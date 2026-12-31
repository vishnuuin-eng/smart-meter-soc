`timescale 1ns/1ps
module tb;
  reg clk=0,rst_n=0,wd=0;
  reg signed [63:0] p=0,i2=0,in2=0;
  reg [15:0] gain=16384; reg [63:0] creep_t=0,tamper_t=0;
  wire signed [63:0] p_cal; wire creep,tamper,valid;
  meter_post_serial dut(.clk(clk),.rst_n(rst_n),.window_done(wd),.p_sum(p),
    .i2_sum(i2),.in2_sum(in2),.gain_q14(gain),
    .creep_thresh(creep_t),.tamper_thresh(tamper_t),
    .p_cal(p_cal),.creep_active(creep),.tamper_flag(tamper),.result_valid(valid));
  always #5 clk=~clk;
  task run; begin @(negedge clk); wd=1; @(negedge clk); wd=0;
    wait(valid); @(posedge clk); #1;
    $display("p=%0d gain=%0d ct=%0d tt=%0d -> p_cal=%0d creep=%b tamper=%b",p,gain,creep_t,tamper_t,p_cal,creep,tamper);
    repeat(3) @(posedge clk); end endtask
  initial begin
    repeat(3) @(posedge clk); @(negedge clk); rst_n=1;
    // normal / creep boundary / tamper boundary
    p=10000000;i2=5000000;in2=5000000;gain=18022;creep_t=1000000;tamper_t=1000000;run;
    p=909090;i2=0;in2=0;gain=18022;creep_t=1000000;tamper_t=0;run; // p_abs near thresh
    p=-10000000;i2=6000000;in2=5000000;gain=16384;creep_t=10000000;tamper_t=1000000;run; // ==thresh both
    p=-10000000;i2=6000001;in2=5000000;gain=16384;creep_t=10000001;tamper_t=1000000;run;
    // 49b extremes: p = +/-(2^47.65 class), use 2^48-1 and -2^48
    p=64'sd281474976710655;i2=64'sd281474976710655;in2=0;gain=65535;creep_t=64'd1125899906842623;tamper_t=64'd281474976710655;run;
    p=-64'sd281474976710656;i2=0;in2=64'sd281474976710655;gain=65535;creep_t=0;tamper_t=64'd281474976710654;run;
    p=-64'sd281474976710656;i2=0;in2=0;gain=1;creep_t=64'd17179869184;tamper_t=0;run;
    p=64'sd281474976710655;i2=0;in2=0;gain=0;creep_t=1;tamper_t=0;run;
    p=1;i2=1;in2=0;gain=16383;creep_t=0;tamper_t=0;run;
    p=-1;i2=0;in2=1;gain=16385;creep_t=0;tamper_t=1;run;
    p=0;i2=0;in2=0;gain=16384;creep_t=0;tamper_t=0;run;
    p=0;i2=0;in2=0;gain=16384;creep_t=1;tamper_t=0;run;
    p=64'sd140737488355328;i2=0;in2=0;gain=16384;creep_t=0;tamper_t=0;run; // 2^47 audit-variant defect case
    p=-64'sd140737488355328;i2=0;in2=0;gain=24576;creep_t=0;tamper_t=0;run;
    $display("DONE"); $finish;
  end
endmodule
