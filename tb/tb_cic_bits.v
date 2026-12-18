`timescale 1ns/1ps
// Feed a 1-bit stream (one bit per clk, from $readmemb file given by
// plusarg BITS=...) into cic_decimator and dump every decimated
// sample (signed decimal, one per line) to the file given by
// plusarg OUT=...
module tb;
  reg clk=0, rst_n=0, bit_in=0;
  wire signed [17:0] sample_out;
  wire sample_valid;
  integer fbits, fout, r, code;

  cic_decimator #(.R(128)) dut (
    .clk(clk), .rst_n(rst_n), .en(1'b1), .bit_in(bit_in),
    .sample_out(sample_out), .sample_valid(sample_valid));

  always #5 clk = ~clk;

  reg [1023:0] bits_path, out_path;
  initial begin
    if (!$value$plusargs("BITS=%s", bits_path)) begin
      $display("FAIL: no BITS= plusarg"); $finish;
    end
    if (!$value$plusargs("OUT=%s", out_path)) begin
      $display("FAIL: no OUT= plusarg"); $finish;
    end
    fbits = $fopen(bits_path, "r");
    fout  = $fopen(out_path, "w");
    if (fbits == 0 || fout == 0) begin
      $display("FAIL: cannot open files"); $finish;
    end
    repeat(4) @(posedge clk);
    @(negedge clk); rst_n = 1;   // avoid release race at posedge
    while (!$feof(fbits)) begin
      code = $fscanf(fbits, "%b\n", bit_in);
      if (code == 1) @(posedge clk);
    end
    repeat(4) @(posedge clk);
    $fclose(fbits); $fclose(fout);
    $display("TB_CIC_BITS DONE");
    $finish;
  end

  always @(posedge clk) begin
    if (sample_valid) $fwrite(fout, "%0d\n", sample_out);
  end
endmodule
