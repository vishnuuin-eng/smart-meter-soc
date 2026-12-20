`timescale 1ns/1ps
// CP003 bounded chip_top extension: actual rtl/cic_decimator.v +
// rtl/droop_comp.v cascaded with chip_top mclk-domain wiring/timing
// (cic en = bit_valid strobe 1-in-16 mclk, droop in_valid = cic_valid)
// + rtl/metrology_engine.v (WINDOW=256 override, v=i=droop v_out).
// Full chip_top (soc_full/CPU/CDC/firmware) is NOT simulated.
// Bits from BITS=; droop outputs to OUT= ("v sat"); metrology sums
// printed at window_done.
module tb;
  reg clk = 0, rst_n = 0, en = 0, bit_in = 0;
  wire signed [17:0] cic_out; wire cic_valid;
  wire signed [17:0] v_out, i_out, n_out; wire out_valid, sat;
  wire signed [63:0] p_sum, v2_sum, i2_sum; wire window_done;
  integer fbits, fout, code, nbits = 0, nout = 0, k;
  cic_decimator #(.R(128)) u_cic (.clk(clk), .rst_n(rst_n), .en(en),
    .bit_in(bit_in), .sample_out(cic_out), .sample_valid(cic_valid));
  droop_comp u_droop (.clk(clk), .rst_n(rst_n), .in_valid(cic_valid),
    .v_in(cic_out), .i_in(cic_out), .n_in(cic_out), .out_valid(out_valid),
    .v_out(v_out), .i_out(i_out), .n_out(n_out), .sat(sat));
  metrology_engine #(.WINDOW(256)) u_met (.clk(clk), .rst_n(rst_n),
    .sample_valid(out_valid), .v_sample(v_out), .i_sample(v_out),
    .p_sum(p_sum), .v2_sum(v2_sum), .i2_sum(i2_sum),
    .window_done(window_done));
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
      if (code == 1) begin
        nbits = nbits + 1;
        @(negedge clk); en = 1;
        @(negedge clk); en = 0;
        repeat (14) @(negedge clk);
      end
    end
    repeat (3000) @(negedge clk);
    $fclose(fbits); $fclose(fout);
    $display("TB_CASCADE_CP003 DONE nbits=%0d nout=%0d", nbits, nout);
    $finish;
  end
  always @(negedge clk) begin
    if (rst_n && out_valid) begin
      $fwrite(fout, "%0d %0d\n", v_out, sat); nout = nout + 1;
    end
    if (rst_n && window_done)
      $display("METROLOGY p_sum=%0d v2_sum=%0d i2_sum=%0d", p_sum, v2_sum, i2_sum);
  end
endmodule
