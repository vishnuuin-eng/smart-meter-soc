`timescale 1ns/1ps
// Relay driver unit test (milestone 5u). TICK_DIV=10: 1 "ms" = 10 clk.
// Checks: arm interlock (un-armed + wrong-magic + expired-arm commands
// rejected, no coil drive), zero-cross-synchronised disconnect pulse
// of programmed width, busy/cooldown rejection, welded-contact fault
// from aux feedback mismatch, W1C pendings, zero-cross timeout firing
// anyway with zc_missed, op counter, coils never both on, IRQ.
// Build+run from project/meter/:
//   iverilog -o tb/sim_relay tb/tb_relay.v rtl/relay.v && vvp tb/sim_relay
module tb;
  reg clk = 0, rst_n = 0, zc = 0, fb = 1;
  reg bus_req = 0, bus_we = 0;
  reg [5:2] bus_addr = 0;
  reg [31:0] bus_wdata = 0;
  wire [31:0] bus_rdata;
  wire coil_set, coil_reset, irq;

  relay #(.TICK_DIV(10)) dut (
    .clk(clk), .rst_n(rst_n), .zc_in(zc), .relay_fb(fb),
    .coil_set(coil_set), .coil_reset(coil_reset),
    .bus_req(bus_req), .bus_we(bus_we), .bus_addr(bus_addr),
    .bus_wdata(bus_wdata), .bus_rdata(bus_rdata), .irq(irq));
  always #5 clk = ~clk;

  integer errors = 0;
  task check(input cond, input [1023:0] msg);
    begin
      if (!cond) begin errors = errors + 1; $display("FAIL: %0s", msg); end
      else $display("ok: %0s", msg);
    end
  endtask

  task wr(input [5:2] a, input [31:0] d);
    begin
      @(negedge clk); bus_addr = a; bus_wdata = d;
      bus_req = 1; bus_we = 1;
      @(negedge clk); bus_req = 0; bus_we = 0;
    end
  endtask
  reg [31:0] rd_val;
  task rd(input [5:2] a);
    begin @(negedge clk); bus_addr = a; #1; rd_val = bus_rdata; end
  endtask

  // coil mutual exclusion + pulse width measurement
  integer both_on = 0, pulse_clks = 0, measuring = 0;
  always @(posedge clk) begin
    if (coil_set && coil_reset) both_on = both_on + 1;
    if (coil_reset || coil_set) begin measuring = 1; pulse_clks = pulse_clks + 1; end
  end

  integer i;
  initial begin
    repeat (4) @(posedge clk); rst_n = 1;
    repeat (2) @(posedge clk);
    rd(3); check(rd_val[0] === 1'b1 && rd_val[1] === 1'b0,
                 "reset: state=connected, idle");
    check(coil_set === 1'b0 && coil_reset === 1'b0, "reset: coils off");

    // configure: pulse 5 ms, zc timeout 3, cooldown 4, arm window 20
    wr(4, 32'd5);
    wr(5, {8'd0, 8'd20, 8'd4, 8'd3});
    wr(0, 32'b1111);                    // en | irq | zc | fb

    // un-armed command must be rejected, no coil
    wr(1, 32'd0);
    repeat (30) @(posedge clk);
    rd(3); check(rd_val[5] === 1'b1, "un-armed CMD rejected (pend)");
    check(coil_reset === 1'b0 && rd_val[0] === 1'b1,
          "un-armed CMD: no pulse, still connected");
    check(irq === 1'b1, "irq on reject pend");
    wr(3, 32'h20);                      // W1C reject
    rd(3); check(rd_val[5] === 1'b0, "reject pend W1C clears");

    // wrong magic does not arm
    wr(2, 32'h1234);
    rd(2); check(rd_val[0] === 1'b0, "wrong magic: not armed");

    // armed disconnect, waits for zero crossing
    wr(2, 32'hA55A);
    rd(2); check(rd_val[0] === 1'b1, "magic arms window");
    wr(1, 32'd0);                       // disconnect
    repeat (15) @(posedge clk);         // < zc timeout (3 ms = 30 clk)
    check(coil_reset === 1'b0, "zc_en: coil waits for zero crossing");
    rd(3); check(rd_val[7] === 1'b1 && rd_val[1] === 1'b1,
                 "STATUS zc_wait + busy");
    pulse_clks = 0;
    @(negedge clk); zc = 1;             // zero crossing edge
    repeat (5) @(posedge clk);
    check(coil_reset === 1'b1 && coil_set === 1'b0,
          "pulse fires on zero crossing (reset coil)");
    // command during pulse/cooldown rejected even if armed
    wr(2, 32'hA55A); wr(1, 32'd1);
    wait (coil_reset === 1'b0);
    $display("  disconnect pulse width = %0d clk (expect ~50)", pulse_clks);
    check(pulse_clks >= 50 && pulse_clks <= 60,
          "pulse width >= PULSE_MS ticks");
    rd(3);
    check(rd_val[0] === 1'b0 && rd_val[3] === 1'b1,
          "state=disconnected, done pend");
    check(rd_val[5] === 1'b1, "busy CMD rejected during pulse");
    rd(6); check(rd_val[15:0] === 16'd1, "op_count = 1");

    // fb still 1 (welded contact) -> fault at cooldown end
    repeat (60) @(posedge clk);         // cooldown 4 ms = 40 clk
    rd(3); check(rd_val[4] === 1'b1 && rd_val[1] === 1'b0,
                 "fb mismatch (welded) -> fault pend, back to idle");
    wr(3, 32'h138);                     // W1C done+fault+reject+zc_missed
    rd(3); check(rd_val[5:3] === 3'b000, "pendings W1C clear");

    // arm window expiry: arm_window = 2 ms
    wr(5, {8'd0, 8'd2, 8'd4, 8'd3});
    wr(2, 32'hA55A);
    repeat (40) @(posedge clk);         // 4 ms > window
    wr(1, 32'd1);
    repeat (10) @(posedge clk);
    rd(3); check(rd_val[5] === 1'b1 && coil_set === 1'b0,
                 "expired arm: CMD rejected, no pulse");
    wr(3, 32'h20);

    // zero-cross timeout: connect with no zc edge -> fires anyway
    fb = 0;                             // contact really open now
    wr(5, {8'd0, 8'd20, 8'd4, 8'd3});
    wr(2, 32'hA55A);
    pulse_clks = 0;
    wr(1, 32'd1);                       // connect; zc stays 1 (no edge)
    repeat (20) @(posedge clk);
    check(coil_set === 1'b0, "timeout path: still waiting at 2 ms");
    wait (coil_set === 1'b1);
    check(1'b1, "zc timeout fires pulse anyway (disconnect safety)");
    fb = 1;                             // contact closes
    wait (coil_set === 1'b0);
    repeat (60) @(posedge clk);
    rd(3);
    check(rd_val[0] === 1'b1 && rd_val[8] === 1'b1,
          "state=connected, zc_missed pended");
    check(rd_val[4] === 1'b0, "fb matches state: no fault");
    rd(6); check(rd_val[15:0] === 16'd2, "op_count = 2");
    check(both_on == 0, "coils never both on");

    // disable mid-idle: coils off, command rejected
    wr(0, 32'b0000);
    wr(2, 32'hA55A); wr(1, 32'd0);
    repeat (20) @(posedge clk);
    check(coil_reset === 1'b0, "disabled: no coil drive");

    if (errors == 0) $display("tb_relay PASS");
    else $display("tb_relay FAIL (%0d errors)", errors);
    $finish;
  end

  initial begin
    #2000000; $display("tb_relay TIMEOUT"); $finish;
  end
endmodule
