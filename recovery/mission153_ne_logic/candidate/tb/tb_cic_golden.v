`timescale 1ns/1ps
module tb;
  reg clk=0,rst_n=0,bit_in=0,en=1;
  wire signed [17:0] sample_out; wire sample_valid;
  cic_decimator #(.R(128)) dut(.clk(clk),.rst_n(rst_n),.en(en),.bit_in(bit_in),
    .sample_out(sample_out),.sample_valid(sample_valid));
  always #5 clk=~clk;
  integer n,seed,mode;
  always @(posedge clk) if (sample_valid) $display("S %0d",sample_out);
  initial begin
    if (!$value$plusargs("MODE=%d",mode)) mode=0;
    seed=32'hC1C153;
    repeat(4) @(posedge clk); @(negedge clk); rst_n=1;
    for(n=0;n<128*40;n=n+1) begin
      @(negedge clk);
      case(mode) 0: bit_in=$random(seed); 1: bit_in=1; 2: bit_in=0;
        default: bit_in=(n%3!=0); endcase
      en = !(mode==3 && n>=1000 && n<1100); // en gap
    end
    // reset with clk running (sync-reset contract), then rerun ones
    @(negedge clk); rst_n=0; bit_in=1; en=1;
    repeat(10) @(posedge clk); @(negedge clk); rst_n=1;
    for(n=0;n<128*5;n=n+1) begin @(negedge clk); bit_in=1; end
    repeat(10) @(posedge clk);
    $display("DONE mode=%0d",mode); $finish;
  end
endmodule
