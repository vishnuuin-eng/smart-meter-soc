`timescale 1ns/1ps
// M153 golden: same TB compiled against base and candidate RTL, outputs diffed.
// Spacing 115 cy/sample satisfies candidate serial latency (~103 cy).
module tb;
  parameter WINDOW = 256;
  parameter NSAMP = 768;
  reg clk=0, rst_n=0, valid=0;
  reg signed [17:0] v=0,i=0,inn=0;
  wire signed [63:0] p_sum,q_sum,v2_sum,i2_sum,in2_sum;
  wire [31:0] period,qcount; wire done;
  metrology_v4 #(.WINDOW(WINDOW)) dut(.clk(clk),.rst_n(rst_n),.sample_valid(valid),
    .v_sample(v),.i_sample(i),.in_sample(inn),.p_sum(p_sum),.q_sum(q_sum),
    .v2_sum(v2_sum),.i2_sum(i2_sum),.in2_sum(in2_sum),
    .period_samples(period),.q_count(qcount),.window_done(done));
  always #5 clk=~clk;
  integer n, mode, seed, cyc=0, last_valid_cyc=0;
  reg signed [17:0] pat [0:7];
  always @(posedge clk) cyc=cyc+1;
  always @(posedge done) #1 $display("WIN P=%0d Q=%0d V2=%0d I2=%0d IN2=%0d PERIOD=%0d QCOUNT=%0d LAT=%0d",
      p_sum,q_sum,v2_sum,i2_sum,in2_sum,period,qcount,cyc-last_valid_cyc);
  initial begin
    if (!$value$plusargs("MODE=%d",mode)) mode=0;
    pat[0]=-131072; pat[1]=131071; pat[2]=0; pat[3]=1;
    pat[4]=-1; pat[5]=65536; pat[6]=-65536; pat[7]=131071;
    seed=32'h153153;
    repeat(4) @(posedge clk); @(negedge clk); rst_n=1;
    for(n=0;n<NSAMP;n=n+1) begin
      @(negedge clk);
      case(mode)
        0: begin v=$random(seed); i=$random(seed); inn=$random(seed); end
        1: begin v=(n%2)?-131072:131071; i=(n%2)?131071:-131072; inn=(n%2)?-131072:131071; end
        2: begin v=-131072; i=-131072; inn=131071; end
        3: begin v=pat[n%8]; i=pat[(n+3)%8]; inn=pat[(n+5)%8]; end
        default: begin v=131071; i=131071; inn=131071; end
      endcase
      valid=1; last_valid_cyc=cyc;
      @(negedge clk); valid=0; repeat(113) @(posedge clk);
    end
    repeat(200) @(posedge clk);
    $display("DONE mode=%0d",mode); $finish;
  end
endmodule
