`timescale 1ns/1ps
module tb;
  reg clk=0,rst_n=0,in_valid=0;
  reg signed [17:0] v_in=0,i_in=0,n_in=0;
  wire out_valid,sat; wire signed [17:0] v_out,i_out,n_out;
  droop_comp dut(.clk(clk),.rst_n(rst_n),.in_valid(in_valid),
    .v_in(v_in),.i_in(i_in),.n_in(n_in),.out_valid(out_valid),
    .v_out(v_out),.i_out(i_out),.n_out(n_out),.sat(sat));
  always #5 clk=~clk;
  integer k,seed;
  task send(input signed [17:0] a,b,c); begin
    @(negedge clk); v_in=a;i_in=b;n_in=c;in_valid=1;
    @(negedge clk); in_valid=0;
    wait(out_valid); @(posedge clk); #1;
    $display("O %0d %0d %0d sat=%b",v_out,i_out,n_out,sat);
    repeat(3) @(posedge clk); end endtask
  initial begin
    seed=32'hD153;
    rst_n=1; repeat(2) @(posedge clk); @(negedge clk); rst_n=0; repeat(4) @(posedge clk); @(negedge clk); rst_n=1; repeat(600) @(posedge clk); // flush dummies
    send(131071,131071,131071); send(131071,-131072,0); send(-131072,-131072,-131072);
    send(0,0,0); send(1,-1,65536);
    for(k=0;k<40;k=k+1) send($random(seed),$random(seed),$random(seed));
    for(k=0;k<10;k=k+1) send(100000,-100000,50000); // DC settle
    for(k=0;k<10;k=k+1) send(-131072,131071,-131072);
    $display("DONE"); $finish;
  end
endmodule
