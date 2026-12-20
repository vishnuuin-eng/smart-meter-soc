`timescale 1ns/1ps
// CP003: feed 3 channels of CIC-output counts (VIN=/IIN=/NIN= files,
// one signed decimal/line) into actual rtl/droop_comp.v, dump every
// out_valid triple + sat (OUT=, "v i n sat" per line).
module tb;
  reg clk = 0, rst_n = 0, in_valid = 0;
  reg signed [17:0] v_in = 0, i_in = 0, n_in = 0;
  wire out_valid, sat;
  wire signed [17:0] v_out, i_out, n_out;
  integer fv, fi, fn, fout, code, nin = 0, nout = 0, guard;
  droop_comp dut (.clk(clk), .rst_n(rst_n), .in_valid(in_valid),
    .v_in(v_in), .i_in(i_in), .n_in(n_in), .out_valid(out_valid),
    .v_out(v_out), .i_out(i_out), .n_out(n_out), .sat(sat));
  always #5 clk = ~clk;
  reg [4095:0] vp, ip, np_, op;
  initial begin
    if (!$value$plusargs("VIN=%s", vp)) begin $display("FAIL no VIN"); $finish; end
    if (!$value$plusargs("IIN=%s", ip)) begin $display("FAIL no IIN"); $finish; end
    if (!$value$plusargs("NIN=%s", np_)) begin $display("FAIL no NIN"); $finish; end
    if (!$value$plusargs("OUT=%s", op)) begin $display("FAIL no OUT"); $finish; end
    fv = $fopen(vp, "r"); fi = $fopen(ip, "r"); fn = $fopen(np_, "r");
    fout = $fopen(op, "w");
    if (fv == 0 || fi == 0 || fn == 0 || fout == 0) begin $display("FAIL fopen"); $finish; end
    repeat (4) @(negedge clk); rst_n = 1;
    repeat (600) @(negedge clk);  // 2-sample reset flush
    while (!$feof(fv)) begin
      code = $fscanf(fv, "%d\n", v_in);
      if (code == 1) begin
        code = $fscanf(fi, "%d\n", i_in);
        code = $fscanf(fn, "%d\n", n_in);
        nin = nin + 1;
        @(negedge clk); in_valid = 1;
        @(negedge clk); in_valid = 0;
        guard = 0;
        while (!out_valid && guard < 400) begin @(negedge clk); guard = guard + 1; end
        if (!out_valid) begin $display("FAIL no out_valid at %0d", nin); $finish; end
        $fwrite(fout, "%0d %0d %0d %0d\n", v_out, i_out, n_out, sat);
        nout = nout + 1;
        @(negedge clk);
      end
    end
    $fclose(fv); $fclose(fi); $fclose(fn); $fclose(fout);
    $display("TB_DROOP_CP003 DONE nin=%0d nout=%0d", nin, nout);
    $finish;
  end
endmodule
