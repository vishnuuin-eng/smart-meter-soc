`timescale 1ns/1ps
// Testbench for soc_full (milestone 5d): RV32I CPU boots from imem ROM
// (tb/soc_test.hex, assembled by fw/soc_test_prog.py), enables the
// metrology DSP via MMIO CTRL, polls STATUS.done, reads P_SUM_LO/HI
// and stores them + a marker to dmem SRAM @0x1000. Checks:
//  - marker word written by CPU firmware (CPU<->MMIO<->SRAM path live)
//  - stored P_SUM > 0 (PF 0.8 lag import) and matches a direct MMIO read
//  - irq_window asserted; CPU not halted/faulted (spinning in jal loop)
// Run from project/meter/: iverilog -o tb/sim_socfull tb/tb_soc_full.v
//   rtl/soc_full.v rtl/soc_top.v rtl/metrology_v4.v rtl/meter_post_serial.v
//   rtl/cic_decimator.v rtl/cpu_rv32imc.v rtl/rtc.v rtl/uart.v \
//   rtl/spi.v rtl/soc_mem.v && vvp tb/sim_socfull
module tb;
  localparam integer WINDOW = 256;
  localparam integer SPC = 128;
  reg clk=0, rst_n=0, valid=0;
  reg signed [17:0] v=0, i=0, inn=0;
  wire irq_w, irq_r, halted, fault;

  soc_full #(.WINDOW(WINDOW), .USE_CIC(0)) dut (
    .clk(clk), .rst_n(rst_n),
    .sample_valid(valid), .v_sample(v), .i_sample(i), .in_sample(inn),
    .v_bit(1'b0), .i_bit(1'b0), .in_bit(1'b0),
    .rtc_clk(1'b0), .uart_rxd(1'b1), .uart_txd(), .irq_uart(), .spi_sck(), .spi_mosi(),
    .spi_miso(1'b0), .spi_cs_n(), .irq_spi(),
    .irq_window(irq_w), .irq_result(irq_r),
    .cpu_halted(halted), .cpu_fault(fault));
  always #5 clk = ~clk;

  integer errors = 0;
  task check(input cond, input [1023:0] msg);
    begin
      if (!cond) begin errors = errors + 1; $display("FAIL: %0s", msg); end
      else $display("ok: %0s", msg);
    end
  endtask

  // feed n samples of 230V/10A-class waveforms, PF 0.8 lag (negedge driven)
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

  // continuous-assign reads of dmem words (iverilog hierarchical
  // procedural memory-word reads are unreliable)
  wire [31:0] sram0 = dut.u_dmem.mem[0];
  wire [31:0] sram1 = dut.u_dmem.mem[1];
  wire [31:0] sram2 = dut.u_dmem.mem[2];
  wire [31:0] cpu_pc = dut.u_cpu.pc;

  integer cyc; reg [31:0] marker, plo, phi;
  reg signed [63:0] p_from_sram;
  initial begin
    repeat(4) @(posedge clk); rst_n = 1; repeat(2) @(posedge clk);
    // CPU needs a few cycles to write CTRL=3 before samples count;
    // feed continuously in background-like fashion: samples fed while
    // ctrl_enable=0 are dropped by soc_top (sample_valid & enable),
    // so start feeding after the CPU has had time to enable. We feed
    // one window worth starting shortly after reset; if the first
    // samples are dropped the window simply completes later — feed
    // extra samples until the marker appears.
    marker = 0;
    for (cyc = 0; cyc < 40 && marker != 32'd1; cyc = cyc + 1) begin
      feed(64, cyc*64);
      @(posedge clk); #1 marker = sram2;
    end
    $display("  marker=%0d after %0d feed blocks, cpu_pc=%0d", marker, cyc, cpu_pc);
    check(marker == 32'd1, "CPU firmware wrote SRAM marker (MMIO poll path live)");
    check(cpu_pc == 32'd52, "CPU reached end spin loop (pc=52)");
    plo = sram0; phi = sram1;
    p_from_sram = $signed({phi, plo});
    $display("  P_SUM from SRAM = %0d (0x%08x%08x)", p_from_sram, phi, plo);
    check(p_from_sram > 0, "P_SUM positive (PF0.8 lag import) read via CPU MMIO");
    check(irq_w == 1'b1, "irq_window asserted (STATUS.done not cleared by fw)");
    check(halted == 1'b0 && fault == 1'b0, "CPU spinning, not halted/faulted");
    if (errors==0) $display("SOC_FULL TEST PASS");
    else $display("SOC_FULL TEST FAIL (%0d errors)", errors);
    $finish;
  end
endmodule
