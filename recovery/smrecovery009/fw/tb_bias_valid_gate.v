`timescale 1ns/1ps
// SM-RECOVERY-009 offline bench for bias_valid_gate proposal.
// DWELL scaled to 20 cycles (default 200 = 20 us @10 MHz provisional).
// Checks: reset inhibit, delayed qualification, glitch rejection,
// CDC async-phase stimulus, brownout async inhibit + relay safe
// state, sticky fault + clear-only-when-healthy, re-dwell after
// loss, first-window discard.  POR42 not executed.
module tb;
  reg clk = 0, rst_n = 0, bias_valid = 0, brownout_n = 0;
  reg window_done = 0, fault_clear = 0;
  wire metering_enable, relay_inhibit, discard, fault_pend, bv_sync;
  integer errors = 0, checks = 0, i, cyc;

  bias_valid_gate #(.DWELL_CYCLES(20)) dut (
    .clk(clk), .rst_n(rst_n), .bias_valid_async(bias_valid),
    .brownout_n_async(brownout_n), .window_done(window_done),
    .fault_clear(fault_clear), .metering_enable(metering_enable),
    .relay_inhibit(relay_inhibit), .first_window_discard(discard),
    .bias_fault_pend(fault_pend), .bias_valid_sync(bv_sync));

  always #50 clk = ~clk;   // 10 MHz

  // relay safe-state model: command accepted only when not inhibited;
  // coil drive forced off by inhibit even mid-pulse.
  reg relay_cmd = 0, coil_pulse = 0;
  wire cmd_accepted = relay_cmd && !relay_inhibit;
  wire coil_drive   = coil_pulse && !relay_inhibit;

  task check(input cond, input [8*64-1:0] name);
    begin
      checks = checks + 1;
      if (cond) $display("ok: %0s", name);
      else begin errors = errors + 1; $display("FAIL: %0s", name); end
    end
  endtask

  task step(input integer n);
    begin for (i = 0; i < n; i = i + 1) @(posedge clk); #1; end
  endtask

  initial begin
    // 1. reset: everything inhibited, relay safe
    step(3);
    check(!metering_enable && relay_inhibit, "reset: metering+relay inhibited");
    relay_cmd = 1; coil_pulse = 1; #1;
    check(!cmd_accepted && !coil_drive, "reset: relay cmd rejected, coil off");
    relay_cmd = 0; coil_pulse = 0;
    rst_n = 1; brownout_n = 1;   // supply ok, bias not yet valid
    step(30);
    check(!metering_enable, "bias invalid: no metering after 30 cyc");

    // 2. glitch shorter than dwell must not qualify (async phase)
    #37 bias_valid = 1; step(10); #23 bias_valid = 0; step(30);
    check(!metering_enable, "10-cyc bias glitch rejected (dwell=20)");

    // 3. sustained bias qualifies after sync(2)+dwell(20) cycles
    #37 bias_valid = 1; cyc = 0;
    while (!metering_enable && cyc < 60) begin @(posedge clk); #1; cyc = cyc + 1; end
    $display("  qualified after %0d clk from async rise", cyc);
    check(metering_enable && !relay_inhibit, "sustained bias: metering enabled");
    check(cyc >= 20 && cyc <= 26, "qualification latency = dwell+sync (20..26)");
    check(discard === 1'b1, "first window discard armed at enable");
    relay_cmd = 1; #1;
    check(cmd_accepted, "healthy: relay cmd accepted");
    relay_cmd = 0;

    // first window dropped, second accepted
    @(posedge clk); window_done = 1; @(posedge clk); window_done = 0; #1;
    check(discard === 1'b0, "discard cleared after first window_done");

    // 4. bias loss: metering drops within sync latency, fault pends
    #41 bias_valid = 0; step(4);
    check(!metering_enable && relay_inhibit, "bias loss: metering inhibited");
    check(fault_pend === 1'b1, "bias loss: sticky fault pended");
    check(discard === 1'b1, "bias loss: discard re-armed");
    // clear attempt while unhealthy must not clear
    fault_clear = 1; step(2); fault_clear = 0;
    check(fault_pend === 1'b1, "fault clear refused while unhealthy");

    // 5. re-qualification requires full dwell again
    bias_valid = 1; step(15);
    check(!metering_enable, "recovery: still dwelling at 15 cyc");
    step(15);
    check(metering_enable, "recovery: re-qualified after full dwell");
    fault_clear = 1; step(2); fault_clear = 0;
    check(fault_pend === 1'b0, "fault cleared once healthy");

    // 6. brownout: ASYNC inhibit (no clk edge needed), relay safe
    coil_pulse = 1; #1;
    check(coil_drive === 1'b1, "healthy: coil drive on");
    #30 brownout_n = 0; #2;   // mid-cycle, before next posedge
    check(!metering_enable && relay_inhibit, "brownout: async inhibit mid-cycle");
    check(!coil_drive, "brownout: coil forced off (latching state held)");
    relay_cmd = 1; #1;
    check(!cmd_accepted, "brownout: relay cmd rejected");
    relay_cmd = 0; coil_pulse = 0;
    step(5);
    check(fault_pend === 1'b1, "brownout: sticky fault pended");
    // supply returns but bias_valid still high: full re-dwell required
    brownout_n = 1; step(15);
    check(!metering_enable, "brownout recovery: re-dwell enforced");
    step(15);
    check(metering_enable, "brownout recovery: re-qualified");

    // 7. async reset mid-operation
    #30 rst_n = 0; #2;
    check(!metering_enable && relay_inhibit, "async reset: immediate inhibit");
    rst_n = 1; step(30);
    check(metering_enable, "post-reset: re-qualified after dwell");

    // 8. repeated short dropouts never accumulate dwell credit
    for (cyc = 0; cyc < 4; cyc = cyc + 1) begin
      bias_valid = 0; step(3); bias_valid = 1; step(15);
    end
    check(!metering_enable, "dropout train: no dwell credit accumulation");
    step(15);
    check(metering_enable, "dropout train: qualifies when finally stable");

    $display("checks=%0d errors=%0d", checks, errors);
    if (errors == 0) $display("BIAS_VALID_GATE TEST PASS");
    else $display("BIAS_VALID_GATE TEST FAIL");
    $finish;
  end
endmodule
