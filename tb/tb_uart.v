`timescale 1ns/1ps
// Unit test for rtl/uart.v (milestone 5r). Sim baud: BAUD_INC=16384 at
// 10 MHz sysclk -> 16x tick every 4 cycles, bit period 64 cycles.
// Checks: loopback 8N1 + IRQ, external 7E1 (IEC 62056-21 optical
// format), parity/framing/break sticky errors + W1C, RX FIFO overrun
// (9th byte), false-start glitch rejection, TX frame decode, and
// fractional-N baud accuracy at 9600 (BAUD_INC=1007, bit = 1041 cycles).
// Run from project/meter/:
//   iverilog -o tb/sim_uart tb/tb_uart.v rtl/uart.v && vvp tb/sim_uart
module tb;
  reg clk = 0, rst_n = 0, rxd = 1;
  wire txd, irq;
  reg bus_req = 0, bus_we = 0;
  reg [5:2] bus_addr = 0;
  reg [31:0] bus_wdata = 0;
  wire [31:0] bus_rdata;

  uart dut (.clk(clk), .rst_n(rst_n), .rxd(rxd), .txd(txd),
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
      @(negedge clk); bus_req = 1; bus_we = 1; bus_addr = a; bus_wdata = d;
      @(negedge clk); bus_req = 0; bus_we = 0;
    end
  endtask

  reg [31:0] rd_val;
  task rd(input [5:2] a);
    begin
      @(negedge clk); bus_req = 1; bus_we = 0; bus_addr = a;
      #1 rd_val = bus_rdata;              // combinational, pre-pop value
      @(negedge clk); bus_req = 0;
    end
  endtask

  // CTRL bits: en0 rxirq1 txirq2 errirq3 loop4 par[6:5] data7=7 stop2=8
  localparam CTRL_8N1_LB = 32'h0017;      // en|rxirq|errirq|loopback
  localparam CTRL_8N1    = 32'h0007;
  localparam CTRL_7E1    = 32'h00A7;      // en|rxirq|errirq|even|data7

  // drive one external frame at 64 cycles/bit
  task drive_frame(input [7:0] data, input integer nbits,
                   input integer parity, input stop_bit);
    integer i;
    begin
      rxd = 0; repeat (64) @(posedge clk);               // start
      for (i = 0; i < nbits; i = i + 1) begin
        rxd = data[i]; repeat (64) @(posedge clk);
      end
      if (parity >= 0) begin rxd = parity[0]; repeat (64) @(posedge clk); end
      rxd = stop_bit; repeat (64) @(posedge clk);        // stop
      rxd = 1; repeat (32) @(posedge clk);
    end
  endtask

  task wait_rx(input integer max_cyc);
    integer c;
    begin
      c = 0;
      rd(4'd2);
      while (!rd_val[0] && c < max_cyc) begin rd(4'd2); c = c + 2; end
    end
  endtask

  integer i, t0, t1;
  reg [9:0] tx_frame;
  initial begin
    repeat (4) @(posedge clk); rst_n = 1;
    wr(4'd1, 32'd16384);                  // 64 cycles/bit

    // ---- 1. loopback 8N1 ----
    wr(4'd0, CTRL_8N1_LB);
    wr(4'd3, 32'h55); wr(4'd3, 32'hA3);
    wait_rx(3000);
    check(rd_val[0] === 1'b1, "loopback: rx_ready");
    check(irq === 1'b1, "loopback: irq asserted (rx ready)");
    rd(4'd3); check(rd_val[7:0] === 8'h55, "loopback: byte0 0x55");
    wait_rx(3000);
    rd(4'd3); check(rd_val[7:0] === 8'hA3, "loopback: byte1 0xA3");
    rd(4'd2); check(rd_val[0] === 1'b0, "loopback: fifo drained");

    // ---- 2. external 7E1 (optical port format) ----
    wr(4'd0, CTRL_7E1);
    drive_frame(8'h41, 7, 0, 1);          // 'A', 2 ones -> even parity 0
    drive_frame(8'h7F, 7, 1, 1);          // 7 ones -> even parity 1
    wait_rx(100);
    rd(4'd3); check(rd_val[7:0] === 8'h41, "7E1: 'A' received");
    rd(4'd3); check(rd_val[7:0] === 8'h7F, "7E1: 0x7F received");
    rd(4'd2); check(rd_val[6:3] === 4'b0000, "7E1: no error flags");

    // ---- 3. parity error: sticky, byte still delivered, W1C ----
    drive_frame(8'h41, 7, 1, 1);         // wrong parity
    wait_rx(100);
    rd(4'd2); check(rd_val[4] === 1'b1, "parity error sticky set");
    rd(4'd3); check(rd_val[7:0] === 8'h41, "parity-error byte delivered");
    wr(4'd2, 32'h10);                     // W1C parity bit
    rd(4'd2); check(rd_val[4] === 1'b0, "parity sticky W1C cleared");

    // ---- 4. framing + break (8N1, all-zero, stop=0) ----
    wr(4'd0, CTRL_8N1);
    drive_frame(8'h00, 8, -1, 0);
    wait_rx(100);
    rd(4'd2);
    check(rd_val[5] === 1'b1, "framing error sticky set");
    check(rd_val[6] === 1'b1, "break sticky set");
    rd(4'd3);                             // drain 0x00
    wr(4'd2, 32'h60);
    rd(4'd2); check(rd_val[6:3] === 4'b0000, "framing/break W1C cleared");

    // ---- 5. false start glitch rejected ----
    rxd = 0; repeat (8) @(posedge clk); rxd = 1;
    repeat (800) @(posedge clk);
    rd(4'd2); check(rd_val[0] === 1'b0, "false-start glitch: no byte");

    // ---- 6. RX FIFO overrun: 9 bytes, no reads ----
    for (i = 0; i < 9; i = i + 1) drive_frame(i[7:0], 8, -1, 1);
    rd(4'd2);
    check(rd_val[11:8] === 4'd8, "overrun: rx level capped at 8");
    check(rd_val[3] === 1'b1, "overrun sticky set");
    for (i = 0; i < 8; i = i + 1) begin
      rd(4'd3);
      if (rd_val[7:0] !== i[7:0]) begin
        errors = errors + 1;
        $display("FAIL: fifo order byte %0d got %0d", i, rd_val[7:0]);
      end
    end
    $display("ok: fifo order 0..7 preserved");
    wr(4'd2, 32'h08);

    // ---- 7. TX frame decode (external pins, 8N1 0x96) ----
    fork
      begin : tx_capture
        @(negedge txd);                   // start bit edge
        repeat (32) @(posedge clk);       // mid-start
        for (i = 0; i < 10; i = i + 1) begin
          tx_frame[i] = txd;
          repeat (64) @(posedge clk);
        end
      end
      begin
        repeat (10) @(posedge clk);
        wr(4'd3, 32'h96);
      end
    join
    check(tx_frame[0] === 1'b0, "tx: start bit 0");
    check(tx_frame[8:1] === 8'h96, "tx: data 0x96 LSB-first");
    check(tx_frame[9] === 1'b1, "tx: stop bit 1");
    rd(4'd2); check(rd_val[2] === 1'b1, "tx: idle after frame");

    // ---- 8. fractional-N baud accuracy: 9600 @10MHz, inc=1007 ----
    wr(4'd1, 32'd1007);
    fork
      begin : baud_meas
        @(negedge txd); t0 = $time;
        @(posedge txd); t1 = $time;       // 0xFF: start bit then data 1
      end
      begin
        repeat (10) @(posedge clk);
        wr(4'd3, 32'hFF);
      end
    join
    // bit period = 16*65536/1007 = 1041.3 cycles = 10413 ns
    $display("  9600 baud start-bit width: %0d ns (expect ~10413)", t1 - t0);
    check((t1 - t0) > 10300 && (t1 - t0) < 10530,
          "baud: 9600 start bit within 1%");

    if (errors == 0) $display("tb_uart PASS");
    else $display("tb_uart FAIL (%0d errors)", errors);
    $finish;
  end

  initial begin
    #5000000; $display("tb_uart TIMEOUT"); $finish;
  end
endmodule
