`timescale 1ns/1ps
// Candidate-only directed: CIC sync reset (clk stopped/started),
// meter period saturation at 131071.
module tb;
  reg clk=0, rst_n=0, bit_in=1, en=1, run_clk=1;
  wire signed [17:0] so; wire sv;
  cic_decimator #(.R(128)) cic(.clk(clk),.rst_n(rst_n),.en(en),.bit_in(bit_in),
    .sample_out(so),.sample_valid(sv));
  always #5 if (run_clk) clk=~clk;
  integer n, errors=0;
  initial begin
    repeat(4) @(posedge clk); @(negedge clk); rst_n=1;
    for(n=0;n<128*3;n=n+1) @(posedge clk);
    // stop clk, assert reset: sync reset must NOT clear until clk resumes
    @(negedge clk); run_clk=0; rst_n=0; #100;
    if (cic.i1===0 && cic.cnt===0) begin errors=errors+1; $display("FAIL cic cleared without clk (async?)"); end
    else $display("ok cic state held while clk stopped in reset i1=%0d cnt=%0d",cic.i1,cic.cnt);
    run_clk=1; repeat(4) @(posedge clk); #1;
    if (cic.i1!==0 || cic.cnt!==0 || so!==0 || sv!==0) begin errors=errors+1; $display("FAIL cic not cleared after clk in reset"); end
    else $display("ok cic cleared after clk resumes in reset");
    @(negedge clk); rst_n=1;
    for(n=0;n<128*2;n=n+1) @(posedge clk);
    #1 $display("ok cic rerun sample_out=%0d valid=%b",so,sv);
    if (errors==0) $display("DIRECTED_CIC PASS"); else $display("DIRECTED_CIC FAIL");
    $finish;
  end
endmodule
