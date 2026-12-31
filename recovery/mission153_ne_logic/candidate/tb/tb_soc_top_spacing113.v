`timescale 1ns/1ps
// Testbench for soc_top (USE_CIC=0, WINDOW=256 for fast sim).
// Drives synthetic 50 Hz waveforms (128 samples/cycle @ 6.4 kHz, PF 0.8)
// through the MMIO bus exactly as fw/main.c does, and checks:
//  - reset defaults (GAIN=16384, STATUS clear)
//  - window 1: STATUS.done + STATUS.first set, Q_COUNT = 256-31 = 225
//    (v4 warm-up gating), P_CAL == P_SUM at gain 1.0, no creep/tamper
//  - window 2: Q_COUNT = 256, STATUS.first clear
//  - creep: threshold above |P| -> FLAGS.creep=1 and P_CAL zeroed
// All stimulus is driven on negedge clk (race-free vs posedge DUT).
module tb;
  localparam integer WINDOW = 256;
  localparam integer SPC = 128;            // samples per mains cycle
  reg clk=0, rst_n=0, valid=0;
  reg signed [17:0] v=0, i=0, inn=0;
  reg bus_req=0, bus_we=0; reg [7:0] bus_addr=0; reg [31:0] bus_wdata=0;
  wire [31:0] bus_rdata; wire irq_w, irq_r, dbg_v;

  soc_top #(.WINDOW(WINDOW), .USE_CIC(0)) dut (
    .clk(clk), .rst_n(rst_n),
    .sample_valid(valid), .v_sample(v), .i_sample(i), .in_sample(inn),
    .v_bit(1'b0), .i_bit(1'b0), .in_bit(1'b0),
    .bus_req(bus_req), .bus_we(bus_we), .bus_addr(bus_addr),
    .bus_wdata(bus_wdata), .bus_rdata(bus_rdata),
    .irq_window(irq_w), .irq_result(irq_r), .dbg_sample_valid(dbg_v));
  always #5 clk = ~clk;

  integer errors = 0;
  task bus_write(input [7:0] a, input [31:0] d);
    begin
      @(negedge clk); bus_addr=a; bus_wdata=d; bus_we=1; bus_req=1;
      @(negedge clk); bus_req=0; bus_we=0;
    end
  endtask
  task bus_read(input [7:0] a, output [31:0] d);
    begin
      @(negedge clk); bus_addr=a; bus_we=0; bus_req=1;
      @(posedge clk); #1 d = bus_rdata;
      @(negedge clk); bus_req=0;
    end
  endtask
  task check(input cond, input [1023:0] msg);
    begin
      if (!cond) begin errors = errors + 1; $display("FAIL: %0s", msg); end
      else $display("ok: %0s", msg);
    end
  endtask

  // feed n samples of 230V/10A-class synthetic waveforms, PF 0.8 lag
  task feed(input integer n, input integer n0);
    integer k; real ph;
    begin
      for (k=0;k<n;k=k+1) begin
        ph = 6.283185307179586 * ((n0+k) % SPC) / SPC;
        @(negedge clk); v = $rtoi(100000.0*$sin(ph));
                        i = $rtoi(45000.0*$sin(ph-0.6435));
                        inn = $rtoi(45000.0*$sin(ph-0.6435));
                        valid = 1;
        @(negedge clk); valid = 0; repeat(113) @(posedge clk);
      end
    end
  endtask

  // poll a register bit with timeout (in clk cycles)
  task wait_bit(input [7:0] a, input integer bitn, input integer maxcyc,
                output integer ok);
    integer c; reg [31:0] r;
    begin
      ok = 0;
      for (c=0;c<maxcyc && !ok;c=c+1) begin
        bus_read(a, r); ok = r[bitn];
      end
    end
  endtask

  integer ok; reg [31:0] r, rlo, rhi; reg signed [63:0] p_sum_rd, p_cal_rd;
  initial begin
    repeat(4) @(posedge clk); rst_n = 1; repeat(2) @(posedge clk);

    // reset defaults
    bus_read(8'h48, r); check(r == 32'd16384, "GAIN_Q14 reset default 16384 (1.0)");
    bus_read(8'h04, r); check(r == 32'd0, "STATUS clear at reset");
    bus_read(8'h00, r); check(r == 32'd0, "CTRL clear at reset (DSP gated)");

    // configure like fw/main.c
    bus_write(8'h48, 32'd16384);          // gain 1.0
    bus_write(8'h4C, 32'd0); bus_write(8'h50, 32'd0);   // creep thresh 0
    bus_write(8'h54, 32'd0); bus_write(8'h58, 32'd0);   // tamper thresh 0
    bus_write(8'h00, 32'd3);              // enable | hpf_en

    // ---- window 1 (first window: HPF settling + Q warm-up) ----
    feed(WINDOW, 0);
    wait_bit(8'h04, 0, 1000, ok);
    check(ok==1, "window1: STATUS.done set (irq_window path)");
    check(irq_w==1'b1, "window1: irq_window asserted");
    bus_read(8'h04, r); check(r == 32'd3, "window1: STATUS.first set");
    bus_read(8'h44, r); check(r == 32'd225, "window1: Q_COUNT = WINDOW-31 = 225 (warm-up gating)");
    bus_read(8'h40, r);
    $display("  PERIOD=%0d (expect ~128)", r);
    check(r>=126 && r<=130, "window1: PERIOD ~128 samples/cycle");

    bus_write(8'h04, 32'd0);              // firmware clears STATUS
    wait_bit(8'h64, 2, 1000, ok);
    check(ok==1, "window1: FLAGS.valid set after meter_post_serial");
    bus_read(8'h14, rhi); bus_read(8'h10, rlo); p_sum_rd = $signed({rhi, rlo});
    bus_read(8'h60, rhi); bus_read(8'h5C, rlo); p_cal_rd = $signed({rhi, rlo});
    $display("  P_SUM=%0d P_CAL=%0d", p_sum_rd, p_cal_rd);
    check(p_sum_rd > 0, "window1: P_SUM positive (import, PF0.8 lag)");
    check(p_cal_rd == p_sum_rd, "window1: P_CAL == P_SUM at gain 1.0, creep 0");
    bus_read(8'h64, r); check(r == 32'd4, "window1: FLAGS = valid only (no creep/tamper)");

    // ---- window 2 (steady state) ----
    feed(WINDOW, WINDOW);
    wait_bit(8'h04, 0, 1000, ok);
    check(ok==1, "window2: STATUS.done set");
    bus_read(8'h04, r); check(r == 32'd1, "window2: STATUS.first clear");
    bus_read(8'h44, r); check(r == 32'd256, "window2: Q_COUNT = WINDOW = 256");
    bus_write(8'h04, 32'd0);
    wait_bit(8'h64, 2, 1000, ok);
    check(ok==1, "window2: FLAGS.valid set");

    // ---- creep suppression: threshold above |P| ----
    bus_write(8'h4C, 32'h0); bus_write(8'h50, 32'h4000_0000); // creep = 2^62
    feed(WINDOW, 2*WINDOW);
    wait_bit(8'h04, 0, 1000, ok);
    check(ok==1, "creep window: STATUS.done set");
    bus_write(8'h04, 32'd0);
    wait_bit(8'h64, 2, 1000, ok);
    check(ok==1, "creep window: FLAGS.valid set");
    bus_read(8'h64, r);
    check(r[0]==1'b1, "creep window: FLAGS.creep set");
    bus_read(8'h60, rhi); bus_read(8'h5C, rlo); p_cal_rd = $signed({rhi, rlo});
    check(p_cal_rd == 0, "creep window: P_CAL zeroed by hardware");

    if (errors==0) $display("SOC_TOP TEST PASS");
    else $display("SOC_TOP TEST FAIL (%0d errors)", errors);
    $finish;
  end
endmodule
