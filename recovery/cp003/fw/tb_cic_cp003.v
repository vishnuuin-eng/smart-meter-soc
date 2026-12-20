`timescale 1ns/1ps
// CP003-04 CIC saturation regression (self-checking).
// Sustained -1 (bit_in=0) must settle at -131072, sustained +1 at
// +131071 (clamped), never sign-flip. Pre-fix RTL maps both
// truncations 18'h20000 to +131071, so sustained -1 reads +131071.
// Also: near-FS patterns, overrange recovery, reset mid-stream,
// en strobe. Run: iverilog -o /tmp/tb_cic_cp003 rtl/cic_decimator.v
// recovery/cp003/fw/tb_cic_cp003.v && vvp /tmp/tb_cic_cp003
module tb;
  reg clk=0, rst_n=0, en=1, bit_in=0;
  wire signed [17:0] sample_out;
  wire sample_valid;
  integer errors=0, nvalid=0;
  reg signed [17:0] last;
  cic_decimator #(.R(128)) dut (.clk(clk), .rst_n(rst_n), .en(en),
    .bit_in(bit_in), .sample_out(sample_out), .sample_valid(sample_valid));
  always #5 clk = ~clk;
  always @(posedge clk) if (sample_valid) begin
    last <= sample_out; nvalid = nvalid + 1;
  end

  task run_bits(input b, input integer nclk);
    integer i;
    begin
      @(negedge clk); bit_in = b;
      for (i=0;i<nclk;i=i+1) @(posedge clk);
      #1;
    end
  endtask
  task check(input signed [17:0] exp, input [255:0] name);
    begin
      if (last === exp) $display("ok: %0s = %0d", name, last);
      else begin
        $display("FAIL: %0s = %0d expect %0d", name, last, exp);
        errors = errors + 1;
      end
    end
  endtask
  task do_reset;
    begin
      @(negedge clk); rst_n=0; bit_in=0;
      repeat(4) @(posedge clk);
      @(negedge clk); rst_n=1;
    end
  endtask

  integer i;
  initial begin
    do_reset;
    // sustained -1: 8 outputs (settle is 3 outputs for sinc3)
    run_bits(0, 128*8);
    check(-18'sd131072, "sustained -1 settles -131072");
    // sustained +1 (overrange recovery across full scale)
    run_bits(1, 128*8);
    check(18'sd131071, "sustained +1 clamps +131071");
    // back to sustained -1 (recovery other direction)
    run_bits(0, 128*8);
    check(-18'sd131072, "sustained -1 again -131072");
    // alternating bits: ~0 mean (pattern 10 -> exactly 0 in steady
    // state for even R? comb of period-2 sequence; allow +-2)
    for (i=0;i<128*8;i=i+1) begin
      @(negedge clk); bit_in = i[0]; @(posedge clk);
    end
    #1;
    if (last >= -2 && last <= 2) $display("ok: alternating ~0 (%0d)", last);
    else begin $display("FAIL: alternating = %0d", last); errors=errors+1; end
    // near-FS: 127 ones + 1 zero repeating (mean 126/128)
    // steady output = 131072*126/128 = 129024 exactly if aligned;
    // alignment phase shifts by <1 output step, allow +-2048.
    for (i=0;i<128*10;i=i+1) begin
      @(negedge clk); bit_in = ((i % 128) != 0); @(posedge clk);
    end
    #1;
    if (last > 127000 && last < 131071)
      $display("ok: near-FS positive %0d", last);
    else begin $display("FAIL: near-FS pos = %0d", last); errors=errors+1; end
    // near-FS negative: 127 zeros + 1 one
    for (i=0;i<128*10;i=i+1) begin
      @(negedge clk); bit_in = ((i % 128) == 0); @(posedge clk);
    end
    #1;
    if (last < -127000 && last > -131072)
      $display("ok: near-FS negative %0d", last);
    else begin $display("FAIL: near-FS neg = %0d", last); errors=errors+1; end
    // reset mid-stream then sustained -1
    run_bits(1, 128*4);
    do_reset;
    run_bits(0, 128*8);
    check(-18'sd131072, "after reset sustained -1");
    // en=0 freezes: no sample_valid while disabled
    begin : en_test
      integer before;
      before = nvalid;
      @(negedge clk); en=0; bit_in=1;
      repeat(300) @(posedge clk);
      @(negedge clk); en=1;
      if (nvalid == before) $display("ok: en=0 no valid pulses");
      else begin $display("FAIL: en=0 produced valid"); errors=errors+1; end
    end
    if (errors==0) $display("TB_CIC_CP003 PASS");
    else $display("TB_CIC_CP003 FAIL errors=%0d", errors);
    $finish;
  end
endmodule
