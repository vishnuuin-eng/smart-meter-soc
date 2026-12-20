`timescale 1ns/1ps
// CP003: feed exact bitstream (BITS= file, one bit/line) into actual
// rtl/cic_decimator.v, en=1 (clk==fs), dump every sample_out (OUT=).
// Bits driven/sampled on negedge to avoid races.
module tb;
  reg clk = 0, rst_n = 0, bit_in = 0;
  wire signed [17:0] sample_out;
  wire sample_valid;
  integer fbits, fout, code, nbits = 0, nout = 0;
  cic_decimator #(.R(128)) dut (.clk(clk), .rst_n(rst_n), .en(1'b1),
    .bit_in(bit_in), .sample_out(sample_out), .sample_valid(sample_valid));
  always #5 clk = ~clk;
  reg [4095:0] bits_path, out_path;
  initial begin
    if (!$value$plusargs("BITS=%s", bits_path)) begin $display("FAIL no BITS"); $finish; end
    if (!$value$plusargs("OUT=%s", out_path)) begin $display("FAIL no OUT"); $finish; end
    fbits = $fopen(bits_path, "r"); fout = $fopen(out_path, "w");
    if (fbits == 0 || fout == 0) begin $display("FAIL fopen"); $finish; end
    repeat (4) @(negedge clk); rst_n = 1;
    while (!$feof(fbits)) begin
      code = $fscanf(fbits, "%b\n", bit_in);
      if (code == 1) begin nbits = nbits + 1; @(negedge clk); end
    end
    repeat (4) @(negedge clk);
    $fclose(fbits); $fclose(fout);
    $display("TB_CIC_CP003 DONE nbits=%0d nout=%0d", nbits, nout);
    $finish;
  end
  always @(negedge clk) begin
    if (rst_n && sample_valid) begin
      $fwrite(fout, "%0d\n", sample_out); nout = nout + 1;
    end
  end
endmodule
