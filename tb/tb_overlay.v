`timescale 1ns/1ps
// Testbench for SPI-overlay fetch path (5bd): imem program
// (tb/overlay_test.hex, fw/gen_overlay_test.py) stores a payload
// into dmem 0x4C00, calls it (fetch from dmem), payload does
// addi/store/load/addi/ret; main stores result + marker to mailbox.
// Expect mailbox[0]=43 (35+7 stored, loaded back, +1),
// mailbox[1]=42 (payload store), mailbox[2]=1 (done), no fault.
// Run: iverilog -DSOC_TEST_HEX='"tb/overlay_test.hex"' -o tb/sim_overlay \
//   tb/tb_overlay.v rtl/soc_full.v rtl/soc_top.v rtl/metrology_v4.v \
//   rtl/meter_post_serial.v rtl/cic_decimator.v rtl/cpu_rv32imc.v \
//   rtl/rtc.v rtl/uart.v rtl/spi.v rtl/lcd.v rtl/relay.v rtl/aes128.v \
//   rtl/trng.v rtl/ro_entropy.v rtl/boot_loader.v rtl/soc_mem.v \
//   && vvp tb/sim_overlay
module tb;
  reg clk=0, rst_n=0;
  wire halted, fault;
  soc_full #(.WINDOW(256), .USE_CIC(0)) dut (
    .clk(clk), .rst_n(rst_n),
    .sample_valid(1'b0), .v_sample(18'sd0), .i_sample(18'sd0),
    .in_sample(18'sd0), .v_bit(1'b0), .i_bit(1'b0), .in_bit(1'b0),
    .rtc_clk(1'b0), .uart_rxd(1'b1), .uart_txd(), .irq_uart(),
    .spi_sck(), .spi_mosi(), .spi_miso(1'b0), .spi_cs_n(), .irq_spi(),
    .lcd_com(), .lcd_seg(), .lcd_pol(),
    .relay_zc(1'b0), .relay_fb(1'b0), .relay_coil_set(),
    .relay_coil_reset(),
    .irq_window(), .irq_result(), .irq_rtc_alarm(), .irq_rtc_sec(),
    .irq_lcd(), .irq_relay(), .irq_aes(), .irq_trng(),
    .cpu_halted(halted), .cpu_fault(fault), .cpu_sleeping());
  always #5 clk = ~clk;
  wire [31:0] mb0 = dut.u_dmem.mem[0];
  wire [31:0] mb1 = dut.u_dmem.mem[1];
  wire [31:0] mb2 = dut.u_dmem.mem[2];
  integer errors = 0, cyc;
  task check(input cond, input [1023:0] msg);
    begin
      if (!cond) begin errors = errors + 1; $display("FAIL: %0s", msg); end
      else $display("ok: %0s", msg);
    end
  endtask
  initial begin
    repeat(4) @(posedge clk); rst_n = 1;
    for (cyc = 0; cyc < 2000 && mb2 !== 32'd1; cyc = cyc + 1)
      @(posedge clk);
    check(mb2 === 32'd1, "overlay call returned, done marker set");
    check(mb0 === 32'd43, "result 43 = ((35+7) stored+loaded)+1");
    check(mb1 === 32'd42, "payload store to mailbox from overlay");
    check(!fault && !halted, "no fault/halt");
    if (errors == 0) $display("tb_overlay PASS");
    else $display("tb_overlay FAIL (%0d errors)", errors);
    $finish;
  end
endmodule
