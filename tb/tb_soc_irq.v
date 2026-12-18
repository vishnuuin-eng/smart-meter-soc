`timescale 1ns/1ps
// Integration test for milestone 5e: soc_full with cpu_rv32im.
// Firmware (fw/soc_irq_prog.py -> tb/soc_irq_test.hex, compiled with
// -DSOC_TEST_HEX='"tb/soc_irq_test.hex"') sets mtvec/mie/mstatus.MIE,
// enables metrology, then WFI-loops. The window-done IRQ must wake the
// CPU from WFI, vector to the handler, which stores P_SUM + counter +
// mul/div/rem results to SRAM, clears STATUS and MRETs.
// Checks: handler counter >= 1, P_SUM > 0, mul/div/rem exact,
// CPU observed sleeping in WFI at some point, no fault/halt.
// Run from repo root:
// iverilog -DSOC_TEST_HEX='"tb/soc_irq_test.hex"' -o /tmp/sim_socirq \
//   tb/tb_soc_irq.v rtl/soc_full.v rtl/soc_top.v rtl/metrology_v4.v \
//   rtl/meter_post_serial.v rtl/cic_decimator.v rtl/cpu_rv32imc.v \
//   rtl/rtc.v rtl/uart.v rtl/spi.v rtl/soc_mem.v
// && vvp /tmp/sim_socirq
module tb;
  localparam integer WINDOW = 256;
  localparam integer SPC = 128;
  reg clk=0, rst_n=0, valid=0;
  reg signed [17:0] v=0, i=0, inn=0;
  wire irq_w, irq_r, halted, fault, sleeping;

  soc_full #(.WINDOW(WINDOW), .USE_CIC(0)) dut (
    .clk(clk), .rst_n(rst_n),
    .sample_valid(valid), .v_sample(v), .i_sample(i), .in_sample(inn),
    .v_bit(1'b0), .i_bit(1'b0), .in_bit(1'b0),
    .rtc_clk(1'b0), .uart_rxd(1'b1), .uart_txd(), .irq_uart(), .spi_sck(), .spi_mosi(),
    .spi_miso(1'b0), .spi_cs_n(), .irq_spi(),
    .irq_window(irq_w), .irq_result(irq_r),
    .cpu_halted(halted), .cpu_fault(fault), .cpu_sleeping(sleeping));
  always #5 clk = ~clk;

  integer errors = 0;
  task check(input cond, input [1023:0] msg);
    begin
      if (!cond) begin errors = errors + 1; $display("FAIL: %0s", msg); end
      else $display("ok: %0s", msg);
    end
  endtask

  task feed(input integer n, input integer n0);
    integer k; real ph;
    begin
      for (k=0;k<n;k=k+1) begin
        ph = 6.283185307179586 * ((n0+k) % SPC) / SPC;
        @(negedge clk); v = $rtoi(100000.0*$sin(ph));
                        i = $rtoi(45000.0*$sin(ph-0.6435));
                        inn = $rtoi(45000.0*$sin(ph-0.6435));
                        valid = 1;
        @(negedge clk); valid = 0; repeat(6) @(posedge clk);
      end
    end
  endtask

  wire [31:0] sram0 = dut.u_dmem.mem[0];
  wire [31:0] sram1 = dut.u_dmem.mem[1];
  wire [31:0] sram2 = dut.u_dmem.mem[2];
  wire [31:0] sram3 = dut.u_dmem.mem[3];
  wire [31:0] sram4 = dut.u_dmem.mem[4];
  wire [31:0] sram5 = dut.u_dmem.mem[5];

  integer cyc; reg seen_sleep = 0;
  reg signed [63:0] p_from_sram;
  initial begin
    repeat(4) @(posedge clk); rst_n = 1; repeat(2) @(posedge clk);
    for (cyc = 0; cyc < 60 && sram2 == 32'd0; cyc = cyc + 1) begin
      feed(64, cyc*64);
      @(posedge clk); #1 if (sleeping) seen_sleep = 1;
    end
    $display("  handler counter=%0d after %0d feed blocks, seen_sleep=%0d", sram2, cyc, seen_sleep);
    check(sram2 >= 32'd1, "window IRQ woke CPU from WFI and handler ran (counter>=1)");
    check(seen_sleep == 1'b1, "CPU observed in WFI sleep state before wake");
    p_from_sram = $signed({sram1, sram0});
    $display("  P_SUM from SRAM = %0d", p_from_sram);
    check(p_from_sram > 0, "P_SUM positive (PF0.8) read in IRQ handler");
    check(sram3 == 32'd83810205, "handler MUL 12345*6789 exact in SoC");
    check(sram4 == 32'd83810, "handler DIV exact in SoC");
    check(sram5 == 32'd205, "handler REM exact in SoC");
    check(halted == 1'b0 && fault == 1'b0, "CPU not halted/faulted after MRET");
    if (errors==0) $display("SOC_IRQ TEST PASS");
    else $display("SOC_IRQ TEST FAIL (%0d errors)", errors);
    $finish;
  end
  // watchdog the sleeping flag continuously (feed gaps may miss it)
  always @(posedge clk) if (sleeping) seen_sleep = 1;
endmodule
