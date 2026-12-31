`timescale 1ns/1ps
module tb;
  reg clk=0,rst_n=0,valid=0; reg signed [17:0] v=0;
  wire signed [63:0] p,q,v2,i2,in2; wire [31:0] period,qc; wire done;
  metrology_v4 #(.WINDOW(256)) dut(.clk(clk),.rst_n(rst_n),.sample_valid(valid),
    .v_sample(v),.i_sample(18'sd0),.in_sample(18'sd0),.p_sum(p),.q_sum(q),
    .v2_sum(v2),.i2_sum(i2),.in2_sum(in2),.period_samples(period),.q_count(qc),.window_done(done));
  always #5 clk=~clk;
  task samp(input signed [17:0] x); begin @(negedge clk); v=x; valid=1;
    @(negedge clk); valid=0; repeat(113) @(posedge clk); end endtask
  initial begin
    repeat(4) @(posedge clk); @(negedge clk); rst_n=1;
    samp(-100000); samp(-100000);
    // jump counter to saturation edge (directed, avoids 131k samples)
    dut.since_zc = 17'd131070; dut.v_prev_neg = 1'b1;
    samp(100000); // rising ZC: period = min(131071, 131070+1)
    #1 $display("period after ZC at edge = %0d (expect 131071)",period);
    dut.since_zc = 17'h1FFFF; dut.v_prev_neg = 1'b0;
    samp(-100000); samp(-100000); // no ZC, counter must saturate not wrap
    #1 $display("since_zc saturated = %0d (expect 131071)",dut.since_zc);
    if (period==131071 && dut.since_zc==131071) $display("PERIOD_SAT PASS");
    else $display("PERIOD_SAT FAIL");
    $finish;
  end
endmodule
