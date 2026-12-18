`timescale 1ns/1ps
// Unit testbench for rtl/rtc.v (milestone 5q). Internal-prescaler mode
// (PRESCALE=0 => one tick per clk, 32768 clks per RTC second) unless a
// check says otherwise. Run from project/meter/:
//   iverilog -o tb/sim_rtc tb/tb_rtc.v rtl/rtc.v && vvp tb/sim_rtc
module tb;
  reg clk=0, rst_n=0, rtc_clk=0;
  reg req=0, we=0;
  reg [5:2] addr=0;
  reg [31:0] wdata=0;
  wire [31:0] rdata;
  wire irq_alarm, irq_sec;

  rtc dut (.clk(clk), .rst_n(rst_n), .rtc_clk(rtc_clk),
           .bus_req(req), .bus_we(we), .bus_addr(addr),
           .bus_wdata(wdata), .bus_rdata(rdata),
           .irq_alarm(irq_alarm), .irq_sec(irq_sec));
  always #5 clk = ~clk;

  integer errors = 0;
  task check(input cond, input [1023:0] msg);
    begin
      if (!cond) begin errors = errors + 1; $display("FAIL: %0s", msg); end
      else $display("ok: %0s", msg);
    end
  endtask

  task wr(input [5:2] a, input [31:0] v);
    begin
      @(negedge clk); addr = a; wdata = v; req = 1; we = 1;
      @(posedge clk); @(negedge clk); req = 0; we = 0;
    end
  endtask

  task rd(input [5:2] a, output [31:0] v);
    begin
      @(negedge clk); addr = a; #1 v = rdata;
    end
  endtask

  // register indices
  localparam R_CTRL=4'd0, R_PRE=4'd1, R_SEC=4'd2, R_MIN=4'd3, R_HOUR=4'd4,
             R_DAY=4'd5, R_MON=4'd6, R_YEAR=4'd7, R_SUB=4'd8,
             R_ALMS=4'd9, R_ALMM=4'd10, R_ALMH=4'd11, R_STAT=4'd12, R_TRIM=4'd13;

  reg [31:0] v0, v1, v2, v3, v4, v5, v6;
  integer cyc, prev_sec, ticks_between;

  // wait until SECONDS changes value (next second boundary); returns cycles waited
  task wait_sec_change(output integer waited);
    integer cur, guard;
    begin
      rd(R_SEC, v0); cur = v0[5:0]; waited = 0; guard = 0;
      while (guard < 200000) begin
        @(posedge clk); waited = waited + 1; guard = guard + 1;
        // peek without bus task overhead: read dut register directly
        if (dut.seconds != cur[5:0]) guard = 200000;
      end
    end
  endtask

  initial begin
    repeat(4) @(posedge clk); rst_n = 1; repeat(2) @(posedge clk);

    // ---- reset defaults ----
    rd(R_YEAR, v0); check(v0 == 0, "reset YEAR=0 (2024)");
    rd(R_MON, v0);  check(v0 == 1, "reset MONTH=1");
    rd(R_DAY, v0);  check(v0 == 1, "reset DAYS=1");
    rd(R_CTRL, v0); check(v0[0] == 0, "reset CTRL.en=0 (stopped)");

    // ---- disabled: subsec frozen ----
    repeat(100) @(posedge clk);
    rd(R_SUB, v0); check(v0 == 0, "disabled: SUBSEC stays 0");

    // ---- enable, prescale=0: 32768 clks per second ----
    wr(R_PRE, 32'd0);
    wr(R_CTRL, 32'd1);  // en, internal
    // leap-year rollover: 2024-02-28 23:59:59 -> 2024-02-29 00:00:00
    wr(R_YEAR, 32'd0); wr(R_MON, 32'd2); wr(R_DAY, 32'd28);
    wr(R_HOUR, 32'd23); wr(R_MIN, 32'd59); wr(R_SEC, 32'd59);
    wait_sec_change(cyc);
    rd(R_DAY, v0); rd(R_HOUR, v1); rd(R_MIN, v2); rd(R_SEC, v3);
    check(v0 == 29 && v1 == 0 && v2 == 0 && v3 == 0,
          "leap rollover 2024-02-28 23:59:59 -> 02-29 00:00:00");

    // non-leap rollover: 2025-02-28 23:59:59 -> 2025-03-01
    wr(R_YEAR, 32'd1); wr(R_MON, 32'd2); wr(R_DAY, 32'd28);
    wr(R_HOUR, 32'd23); wr(R_MIN, 32'd59); wr(R_SEC, 32'd59);
    wait_sec_change(cyc);
    rd(R_DAY, v0); rd(R_MON, v1);
    check(v0 == 1 && v1 == 3, "non-leap rollover 2025-02-28 -> 03-01");

    // year rollover: 2024-12-31 23:59:59 -> 2025-01-01
    wr(R_YEAR, 32'd0); wr(R_MON, 32'd12); wr(R_DAY, 32'd31);
    wr(R_HOUR, 32'd23); wr(R_MIN, 32'd59); wr(R_SEC, 32'd59);
    wait_sec_change(cyc);
    rd(R_DAY, v0); rd(R_MON, v1); rd(R_YEAR, v2);
    check(v0 == 1 && v1 == 1 && v2 == 1, "year rollover 2024-12-31 -> 2025-01-01");

    // ---- sec_pend set + W1C clear ----
    rd(R_STAT, v0);
    check(v0[1] == 1, "STATUS.sec_pend set after second rollover");
    wr(R_STAT, 32'd2);
    rd(R_STAT, v0);
    check(v0[1] == 0, "STATUS.sec_pend W1C cleared");

    // ---- alarm: set time 00:00:10, alarm at 00:00:12 ----
    wr(R_SEC, 32'd10); wr(R_MIN, 32'd0); wr(R_HOUR, 32'd0);
    wr(R_ALMS, 32'd12); wr(R_ALMM, 32'd0); wr(R_ALMH, 32'd0);
    wr(R_STAT, 32'd3);  // clear any pendings
    wr(R_CTRL, 32'd1 | 32'd4 | 32'd8);  // en + alarm_en + sec_irq_en
    cyc = 0;
    while (cyc < 200000 && !irq_alarm) begin @(posedge clk); cyc = cyc + 1; end
    check(irq_alarm == 1, "irq_alarm fires at alarm time");
    rd(R_SEC, v0);
    check(v0[5:0] == 6'd12, "alarm fired at SECONDS==12");
    check(irq_sec == 1, "irq_sec level high (sec_pend & sec_irq_en)");
    wr(R_STAT, 32'd1);  // clear alarm_pend only
    rd(R_STAT, v0);
    check(v0[0] == 0 && v0[1] == 1, "STATUS W1C: alarm cleared, sec_pend kept");
    wr(R_CTRL, 32'd1);  // alarm_en off, sec_irq_en off
    check(irq_alarm == 0 && irq_sec == 0, "irqs gated off by CTRL enables");

    // ---- TRIM: +32 => 32 extra ticks/s => second in 32736 raw ticks ----
    wr(R_TRIM, 32'd32);
    wait_sec_change(ticks_between);          // sync to a boundary
    rd(R_SEC, v0); prev_sec = v0[5:0];
    cyc = 0;
    while (dut.seconds == prev_sec[5:0] && cyc < 200000) begin
      @(posedge clk); cyc = cyc + 1;
    end
    check(cyc >= 32730 && cyc <= 32742,
          "TRIM +32: second lasts ~32736 ticks (30.5ppm x32)");
    $display("  trim+32 measured second = %0d clks (expect ~32736)", cyc);
    wr(R_TRIM, 32'd0);

    // ---- external 32.768kHz mode ----
    wr(R_CTRL, 32'd1 | 32'd2);  // en + ext
    rd(R_SUB, v0); prev_sec = v0;
    // 200 rtc_clk cycles, period 200 clks each (100 high / 100 low)
    fork
      begin : drive_ext
        integer k;
        for (k = 0; k < 200; k = k + 1) begin
          repeat(100) @(posedge clk); rtc_clk = 1;
          repeat(100) @(posedge clk); rtc_clk = 0;
        end
      end
    join
    rd(R_SUB, v0);
    ticks_between = v0 - prev_sec;
    check(ticks_between >= 196 && ticks_between <= 204,
          "ext mode: SUBSEC advanced ~200 over 200 crystal cycles");
    $display("  ext mode subsec delta = %0d (expect ~200)", ticks_between);
    wr(R_CTRL, 32'd0);

    if (errors == 0) $display("TB_RTC PASS (all checks)");
    else $display("TB_RTC FAIL: %0d errors", errors);
    $finish;
  end
endmodule
