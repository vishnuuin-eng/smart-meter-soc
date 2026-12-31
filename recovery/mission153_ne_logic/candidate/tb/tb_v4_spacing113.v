`timescale 1ns/1ps
// Testbench for robustness_v4.py: prints one line per window_done.
// Sample file path passed as plusarg FILE=.
module tb;
  reg clk=0, rst_n=0, valid=0;
  reg signed [17:0] v=0,i=0,inn=0;
  wire signed [63:0] p_sum,q_sum,v2_sum,i2_sum,in2_sum;
  wire [31:0] period, qcount; wire done;
  metrology_v4 dut(.clk(clk),.rst_n(rst_n),.sample_valid(valid),
    .v_sample(v),.i_sample(i),.in_sample(inn),.p_sum(p_sum),.q_sum(q_sum),
    .v2_sum(v2_sum),.i2_sum(i2_sum),.in2_sum(in2_sum),
    .period_samples(period),.q_count(qcount),.window_done(done));
  always #5 clk=~clk;
  integer f,code,n; reg [31:0] vv,ii; reg [1023:0] fname;
  initial begin
    if (!$value$plusargs("FILE=%s", fname)) fname = "samples.hex";
    f=$fopen(fname,"r");
    if (f==0) begin $display("ERROR cannot open %0s", fname); $finish; end
    repeat(4) @(posedge clk); rst_n=1;
    for(n=0;n<25600;n=n+1) begin
      code=$fscanf(f,"%h %h\n",vv,ii);
      @(posedge clk); v<=vv[17:0]; i<=ii[17:0]; inn<=ii[17:0]; valid<=1;
      @(posedge clk); valid<=0; repeat(113) @(posedge clk);
    end
    repeat(20) @(posedge clk);
    $finish;
  end
  always @(posedge done) begin
    #1 $display("P=%0d Q=%0d V2=%0d I2=%0d IN2=%0d PERIOD=%0d QCOUNT=%0d",
               p_sum,q_sum,v2_sum,i2_sum,in2_sum,period,qcount);
  end
endmodule
