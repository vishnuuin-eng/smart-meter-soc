`timescale 1ns/1ps
module tb;
  reg clk=0, rst_n=0, valid=0;
  reg signed [17:0] v=0, i=0;
  wire signed [63:0] p_sum, v2_sum, i2_sum;
  wire done;
  metrology_engine_mux dut(.clk(clk),.rst_n(rst_n),.sample_valid(valid),
    .v_sample(v),.i_sample(i),.p_sum(p_sum),.v2_sum(v2_sum),
    .i2_sum(i2_sum),.window_done(done));
  always #5 clk=~clk;
  integer f, code, n;
  reg [17:0] vv, ii;
  initial begin
    f=$fopen("tb/samples.hex","r");
    repeat(4) @(posedge clk); rst_n=1;
    for(n=0;n<12800;n=n+1) begin
      code=$fscanf(f,"%h %h\n",vv,ii);
      @(posedge clk); v<=vv; i<=ii; valid<=1; @(posedge clk); valid<=0; repeat(4) @(posedge clk);
    end
    @(posedge clk); valid<=0;
    repeat(20) @(posedge clk);
    $display("P_SUM=%0d V2_SUM=%0d I2_SUM=%0d", p_sum, v2_sum, i2_sum);
    $finish;
  end
endmodule
