`timescale 1ns/1ps
// Unit test for rtl/spi.v (milestone 5s): loopback in all 4 modes,
// external slave model (bit-order + mode edge semantics), SCK divider
// timing, CS select/assert, 8-byte FIFO burst, RX/TX overrun stickies
// + W1C, IRQ sources.
// Build+run from project/meter/:
//   iverilog -o tb/sim_spi tb/tb_spi.v rtl/spi.v && vvp tb/sim_spi
module tb;
  reg clk = 0, rst_n = 0;
  wire sck, mosi, irq;
  reg  miso_r = 0;
  wire [3:0] cs_n;
  reg        bus_req = 0, bus_we = 0;
  reg [5:2]  bus_addr = 0;
  reg [31:0] bus_wdata = 0;
  wire [31:0] bus_rdata;

  spi dut (.clk(clk), .rst_n(rst_n), .sck(sck), .mosi(mosi),
           .miso(miso_r), .cs_n(cs_n),
           .bus_req(bus_req), .bus_we(bus_we), .bus_addr(bus_addr),
           .bus_wdata(bus_wdata), .bus_rdata(bus_rdata), .irq(irq));
  always #5 clk = ~clk;   // 10 MHz

  integer errors = 0;
  task check(input cond, input [1023:0] msg);
    begin
      if (!cond) begin errors = errors + 1; $display("FAIL: %0s", msg); end
      else $display("ok: %0s", msg);
    end
  endtask

  // CTRL bit positions (fw/spi_regs.h)
  localparam C_EN=0, C_CPOL=1, C_CPHA=2, C_LSB=3, C_LOOP=4,
             C_RXIRQ=5, C_TXIRQ=6, C_ERRIRQ=7;
  // STATUS bits
  localparam S_RXRDY=0, S_TXFULL=1, S_BUSY=2, S_TXEMPTY=3,
             S_RXOVR=4, S_TXOVR=5;

  task wr(input [5:2] a, input [31:0] d);
    begin
      @(negedge clk); bus_req = 1; bus_we = 1; bus_addr = a; bus_wdata = d;
      @(posedge clk); @(negedge clk); bus_req = 0; bus_we = 0;
    end
  endtask
  reg [31:0] rd_val;
  task rd(input [5:2] a);
    begin
      @(negedge clk); bus_req = 1; bus_we = 0; bus_addr = a;
      #1 rd_val = bus_rdata;
      @(posedge clk); @(negedge clk); bus_req = 0;
    end
  endtask
  // status read without FIFO side effects
  task status; begin rd(4'd2); end endtask

  task wait_idle;
    integer n;
    begin
      n = 0;
      status;
      while ((rd_val[S_BUSY] || !rd_val[S_TXEMPTY]) && n < 100000) begin
        repeat (4) @(posedge clk); status; n = n + 1;
      end
    end
  endtask

  // ---- external SPI slave model ----
  // cfg mirrors DUT mode; resp[] bytes shifted out on MISO, cap[] MOSI
  // bytes captured, both MSB- or LSB-first per cfg_lsb.
  reg cfg_cpol = 0, cfg_cpha = 0, cfg_lsb = 0;
  reg [7:0] resp [0:15];
  reg [7:0] cap  [0:15];
  integer resp_idx, cap_idx, bit_idx;
  reg [7:0] slave_tx, slave_rx;
  wire slave_active = (cs_n != 4'b1111);

  function [7:0] brev(input [7:0] b);
    brev = {b[0], b[1], b[2], b[3], b[4], b[5], b[6], b[7]};
  endfunction

  // CS assert: reset bit position; CPHA=0 presents first MISO bit now
  always @(negedge cs_n[0] or negedge cs_n[1] or negedge cs_n[2]
           or negedge cs_n[3]) begin
    bit_idx = 0; slave_rx = 0;
    slave_tx = cfg_lsb ? brev(resp[resp_idx]) : resp[resp_idx];
    if (!cfg_cpha) miso_r = slave_tx[7];
  end
  always @(sck) begin
    if (slave_active && rst_n) begin : slave_edge
      reg leading;
      leading = (sck != cfg_cpol);
      if (leading != cfg_cpha) begin          // sample edge
        slave_rx = {slave_rx[6:0], mosi};
        bit_idx = bit_idx + 1;
        if (bit_idx == 8) begin
          cap[cap_idx] = cfg_lsb ? brev(slave_rx) : slave_rx;
          cap_idx = cap_idx + 1;
          bit_idx = 0; slave_rx = 0;
          if (cfg_cpha) resp_idx = resp_idx + 1; // next byte on next shift
        end
      end else if (cfg_cpha) begin            // shift edge, CPHA=1
        if (bit_idx == 0)                     // byte start: load resp
          slave_tx = cfg_lsb ? brev(resp[resp_idx]) : resp[resp_idx];
        miso_r = slave_tx[7];
        slave_tx = {slave_tx[6:0], 1'b0};
      end else begin                          // shift edge, CPHA=0
        slave_tx = {slave_tx[6:0], 1'b0};
        miso_r = slave_tx[7];
        if (bit_idx == 0) begin               // byte boundary: next resp
          resp_idx = resp_idx + 1;
          slave_tx = cfg_lsb ? brev(resp[resp_idx]) : resp[resp_idx];
          miso_r = slave_tx[7];
        end
      end
    end
  end

  integer i, mode;
  reg [31:0] ctrl;
  integer t0, t1;
  initial begin
    resp_idx = 0; cap_idx = 0; bit_idx = 0;
    for (i = 0; i < 16; i = i + 1) begin resp[i] = 0; cap[i] = 0; end
    repeat (4) @(posedge clk); rst_n = 1;
    repeat (2) @(posedge clk);

    // ---- 1. loopback, all 4 modes, MSB first ----
    for (mode = 0; mode < 4; mode = mode + 1) begin
      cfg_cpol = mode[1]; cfg_cpha = mode[0]; cfg_lsb = 0;
      wr(4'd1, 32'd1);                        // DIV=1 -> SCK 2.5 MHz
      ctrl = (1<<C_LOOP) | (mode[0]<<C_CPHA) | (mode[1]<<C_CPOL);
      wr(4'd0, ctrl);                         // en=0 while configuring
      wr(4'd0, ctrl | (1<<C_EN) | (0<<8) | (1<<10)); // CS0 asserted
      check(cs_n === 4'b1110, "cs0 asserted in loopback mode test");
      check(sck === mode[1], "sck idles at cpol");
      wr(4'd3, 32'hA5);
      wait_idle;
      status; check(rd_val[S_RXRDY], "loopback rx ready");
      rd(4'd3);
      if (rd_val[7:0] !== 8'hA5)
        $display("  mode %0d loopback got %h", mode, rd_val[7:0]);
      check(rd_val[7:0] === 8'hA5, "loopback byte exact (all modes)");
      wr(4'd0, 32'd0);
      check(cs_n === 4'b1111, "cs released when disabled");
    end

    // ---- 2. external slave, mode 0 MSB: flash JEDEC-like exchange ----
    cfg_cpol = 0; cfg_cpha = 0; cfg_lsb = 0;
    resp[0] = 8'h00; resp[1] = 8'hEF; resp[2] = 8'h40; resp[3] = 8'h18;
    resp_idx = 0; cap_idx = 0;
    wr(4'd1, 32'd0);                          // DIV=0 -> SCK 5 MHz
    wr(4'd0, 32'd0);
    wr(4'd0, (1<<C_EN) | (2<<8) | (1<<10));   // CS2
    check(cs_n === 4'b1011, "cs2 selected");
    wr(4'd3, 32'h9F); wr(4'd3, 32'h00); wr(4'd3, 32'h00); wr(4'd3, 32'h00);
    wait_idle;
    $display("  slave cap: %h %h %h %h", cap[0], cap[1], cap[2], cap[3]);
    check(cap_idx == 4 && cap[0] === 8'h9F && cap[1] === 8'h00
          && cap[2] === 8'h00 && cap[3] === 8'h00,
          "slave captured cmd+3 dummy MSB-first");
    rd(4'd3); check(rd_val[7:0] === 8'h00, "rx[0] dummy during cmd");
    rd(4'd3); check(rd_val[7:0] === 8'hEF, "rx[1] JEDEC mfr EF");
    rd(4'd3); check(rd_val[7:0] === 8'h40, "rx[2] JEDEC type 40");
    rd(4'd3); check(rd_val[7:0] === 8'h18, "rx[3] JEDEC capacity 18");
    wr(4'd0, 32'd0);

    // ---- 3. external slave, mode 3 (CPOL=1,CPHA=1) + LSB first ----
    cfg_cpol = 1; cfg_cpha = 1; cfg_lsb = 1;
    resp[0] = 8'h3C; resp_idx = 0; cap_idx = 0;
    wr(4'd1, 32'd2);
    wr(4'd0, (1<<C_CPOL) | (1<<C_CPHA) | (1<<C_LSB));
    wr(4'd0, (1<<C_EN) | (1<<C_CPOL) | (1<<C_CPHA) | (1<<C_LSB)
             | (1<<8) | (1<<10));             // CS1
    check(cs_n === 4'b1101 && sck === 1'b1, "mode3 cs1 + sck idle high");
    wr(4'd3, 32'h96);                         // 1001_0110, LSB first
    wait_idle;
    $display("  mode3/lsb cap=%h", cap[0]);
    check(cap_idx == 1 && cap[0] === 8'h96, "slave captured LSB-first byte");
    rd(4'd3);
    check(rd_val[7:0] === 8'h3C, "rx LSB-first byte exact");
    wr(4'd0, 32'd0);

    // ---- 4. SCK divider timing: DIV=4 -> period 10 cycles = 100 ns ----
    cfg_cpol = 0; cfg_cpha = 0; cfg_lsb = 0;
    wr(4'd1, 32'd4);
    wr(4'd0, (1<<C_LOOP));
    wr(4'd0, (1<<C_EN) | (1<<C_LOOP) | (1<<10));
    wr(4'd3, 32'hFF);
    @(posedge sck); t0 = $time;
    @(posedge sck); t1 = $time;
    $display("  sck period DIV=4: %0d ns (expect 100)", t1 - t0);
    check(t1 - t0 == 100, "sck period = 2*(DIV+1) cycles");
    wait_idle; rd(4'd3);
    check(rd_val[7:0] === 8'hFF, "divider test loopback byte");
    wr(4'd0, 32'd0);

    // ---- 5. FIFO burst + IRQ + overruns ----
    wr(4'd1, 32'd0);
    wr(4'd0, (1<<C_LOOP));
    wr(4'd0, (1<<C_EN) | (1<<C_LOOP) | (1<<C_RXIRQ) | (1<<C_ERRIRQ)
             | (1<<10));
    check(irq === 1'b0, "irq low when idle (rx empty)");
    for (i = 0; i < 8; i = i + 1) wr(4'd3, 32'h10 + i);
    status;
    check(rd_val[15:12] + rd_val[11:8] >= 4'd7, "burst queued in FIFOs");
    wait_idle;
    check(irq === 1'b1, "rx irq asserted with 8 bytes ready");
    begin : burst_check
      integer bad; bad = 0;
      for (i = 0; i < 8; i = i + 1) begin
        rd(4'd3);
        if (rd_val[7:0] !== (8'h10 + i[7:0])) begin
          bad = bad + 1; $display("  burst[%0d] got %h", i, rd_val[7:0]);
        end
      end
      check(bad == 0, "burst bytes in order");
    end
    status; check(!rd_val[S_RXRDY] && irq === 1'b0, "rx drained, irq low");

    // RX overrun: 9 loopback bytes without reading (slow SCK so all
    // 9 queue: push 8, wait 1 done, push 9th -> rx fills to 8, the
    // 9th completion overruns)
    wr(4'd1, 32'd20);
    for (i = 0; i < 8; i = i + 1) wr(4'd3, 32'h50 + i);
    status;
    while (rd_val[11:8] == 4'd0) begin repeat (10) @(posedge clk); status; end
    wr(4'd3, 32'h58);                         // 9th byte
    wait_idle;
    status;
    $display("  rx level=%0d status=%h", rd_val[11:8], rd_val);
    check(rd_val[11:8] === 4'd8, "rx fifo full at 8 after 9 bytes");
    check(rd_val[S_RXOVR] === 1'b1, "rx overrun sticky set");
    check(irq === 1'b1, "err irq asserted on overrun");
    wr(4'd2, (1<<S_RXOVR));                   // W1C
    for (i = 0; i < 8; i = i + 1) rd(4'd3);   // drain (order kept)
    status;
    check(rd_val[S_RXOVR] === 1'b0, "rx overrun W1C cleared");

    // TX overrun: fill TX FIFO while disabled, 9th push dropped+sticky
    wr(4'd0, (1<<C_LOOP) | (1<<C_ERRIRQ));    // en=0: engine stopped
    for (i = 0; i < 9; i = i + 1) wr(4'd3, 32'h70 + i);
    status;
    check(rd_val[S_TXFULL] === 1'b1, "tx fifo full at 8");
    check(rd_val[S_TXOVR] === 1'b1, "tx overrun sticky on 9th push");
    wr(4'd2, (1<<S_TXOVR));
    status; check(rd_val[S_TXOVR] === 1'b0, "tx overrun W1C cleared");
    // flush: enable loopback fast, drain both sides
    wr(4'd1, 32'd0);
    wr(4'd0, (1<<C_EN) | (1<<C_LOOP) | (1<<10));
    wait_idle;
    for (i = 0; i < 8; i = i + 1) rd(4'd3);
    wr(4'd0, 32'd0);

    // TX-empty IRQ source
    wr(4'd0, (1<<C_EN) | (1<<C_LOOP) | (1<<C_TXIRQ));
    repeat (4) @(posedge clk);
    check(irq === 1'b1, "tx-empty irq when enabled+idle");
    wr(4'd0, 32'd0);
    repeat (4) @(posedge clk);
    check(irq === 1'b0, "irq low when disabled");

    if (errors == 0) $display("tb_spi PASS");
    else $display("tb_spi FAIL (%0d errors)", errors);
    $finish;
  end

  initial begin
    #2000000; $display("tb_spi TIMEOUT"); $finish;
  end
endmodule
